#!/usr/bin/env python3
"""
电气图生成Agent - Web服务
"""

import json
from datetime import datetime
from threading import Lock
from pathlib import Path
from typing import Optional, List, Dict, Literal

from fastapi import FastAPI, HTTPException, UploadFile, File, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from lib.parser import InputParser
from lib.generator import DiagramGenerator
from lib.generator_dark import DiagramGenerator as DarkDiagramGenerator
from lib.template_manager import TemplateManager
from lib.llm_generator import LLMConfigurationError, llm_generator
from lib.conversation_manager import conversation_manager
from lib.preference_learner import preference_learner
from lib.vision_reviewer import vision_reviewer
from lib.interactive_editor import editor
from lib.nlp_parser import nlp_parser
from lib.professional_generator import prof_generator
from lib.qet_generator import qet_generator
from lib.drawio_generator import DrawioGenerator
from lib.dxf_template_parser import DxfTemplateParser
from lib.dxf_reference_generator import dxf_reference_generator
from lib.component_memory import ComponentMemory
from agents.datasheet_agent import DatasheetAgent
from agents.memory_agent import MemoryAgent
from tools.connection_table_generator import connection_table_generator
from tools.svg_renderer import render_svg_to_png

# 初始化FastAPI
app = FastAPI(
    title="电气图生成Agent",
    description="根据技术协议/描述自动生成BMS高压配电箱电气原理图",
    version="1.0.0"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化组件
parser = InputParser()
generator = DiagramGenerator()
dark_generator = DarkDiagramGenerator()
template_manager = TemplateManager()
drawio_generator = DrawioGenerator()
dxf_template_parser = DxfTemplateParser()
component_memory = ComponentMemory()
datasheet_agent = DatasheetAgent()
memory_agent = MemoryAgent()
generation_lock = Lock()

# 输出目录
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)
OUTPUT_RETENTION_FILES = 100
OUTPUT_CLEANUP_EXTENSIONS = {".svg", ".drawio", ".json", ".png", ".xlsx", ".qet"}
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_DOCUMENT_BYTES = 20 * 1024 * 1024

# 静态文件目录
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)
DOCUMENTS_DIR = Path(__file__).parent / "documents"
DOCUMENTS_DIR.mkdir(exist_ok=True)

# 挂载output目录为静态文件（支持直接访问预览）
app.mount("/output", StaticFiles(directory=str(OUTPUT_DIR)), name="output")


# ============ 数据模型 ============

class GenerateRequest(BaseModel):
    """生成请求"""
    text: str = Field(..., min_length=1, max_length=5000)
    output_format: Literal["svg", "drawio"] = "svg"
    template_id: Optional[str] = None
    theme: Literal["dark", "light"] = "dark"


class MultiBranchBatteryRequest(BaseModel):
    """多支路电池配置请求"""
    num_branches: int = Field(2, ge=1, le=32)
    has_msd: bool = True
    connection_mode: Literal["direct", "relay_series_parallel", "parallel_only"] = "direct"
    has_precharge: bool = True
    branch_series: int = Field(1, ge=1, le=64)
    has_fuse: bool = True
    has_sensor: bool = True
    voltage: float = Field(320, gt=0, le=2000)
    current: float = Field(200, gt=0, le=5000)
    resistance: float = Field(100, gt=0, le=1_000_000)
    theme: Literal["dark", "light"] = "dark"


class TemplateRequest(BaseModel):
    """模板请求"""
    id: str = Field(..., min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(..., min_length=1, max_length=120)
    description: str = Field("", max_length=1000)
    circuit_type: str = Field(..., min_length=1, max_length=120)
    keywords: List[str]
    components: List[str]
    parameters: Dict = Field(default_factory=dict)


class ReviseCircuitRequest(BaseModel):
    """LLM二次修改请求"""
    description: str = Field("", max_length=5000)
    feedback: str = Field(..., min_length=1, max_length=5000)
    circuit_data: Dict = Field(default_factory=dict)


class VisionOptimizeRequest(BaseModel):
    """视觉大模型审图和自动优化请求"""
    filename: str = Field(..., min_length=1, max_length=180)
    description: str = Field("", max_length=5000)
    circuit_data: Dict = Field(default_factory=dict)
    optimize: bool = True


class ConversationCreateRequest(BaseModel):
    """创建多轮对话请求"""
    title: str = Field("", max_length=120)


class ConversationChatRequest(BaseModel):
    """多轮对话消息请求"""
    message: str = Field(..., min_length=1, max_length=5000)
    circuit_data: Dict = Field(default_factory=dict)


class PreferenceRequest(BaseModel):
    """用户偏好增删请求"""
    rule: str = Field(..., min_length=1, max_length=500)
    category: str = Field("绘图偏好", max_length=40)


class QetExportRequest(BaseModel):
    """QElectroTech导出请求"""
    circuit_data: Dict = Field(default_factory=dict)
    filename: str = Field("", max_length=180)
    title: str = Field("", max_length=180)


def select_generator(theme: str):
    """根据主题选择SVG生成器。"""
    return dark_generator if theme == "dark" else generator


def model_to_dict(model: BaseModel) -> Dict:
    """将 Pydantic 模型转为字典。"""
    return model.model_dump()


def cleanup_output_dir(max_files: int = OUTPUT_RETENTION_FILES) -> None:
    """保留最近的输出文件，避免历史记录无限增长。"""
    files = [
        path for path in OUTPUT_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in OUTPUT_CLEANUP_EXTENSIONS
    ]
    if len(files) <= max_files:
        return

    files.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    for stale_file in files[max_files:]:
        try:
            stale_file.unlink()
        except OSError:
            pass


def safe_output_path(filename: str) -> Path:
    """限制下载/预览/删除只能访问 output 目录内的单个文件。"""
    file_path = (OUTPUT_DIR / Path(filename).name).resolve()
    output_root = OUTPUT_DIR.resolve()
    if file_path.parent != output_root:
        raise HTTPException(status_code=400, detail="非法文件名")
    return file_path


def save_output_json(data: Dict, prefix: str) -> Path:
    """保存结构化解析结果。"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output_path = OUTPUT_DIR / f"{prefix}_{timestamp}.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    cleanup_output_dir()
    return output_path


def load_circuit_json_for_svg(svg_path: Path) -> Dict:
    """读取与 SVG 同名的拓扑 JSON。"""
    json_path = OUTPUT_DIR / f"{svg_path.stem}.json"
    if not json_path.exists():
        return {}
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_llm_svg(circuit_data: Dict, filename: str, title: str) -> Dict:
    """Render topology JSON as SVG and persist its matching JSON."""
    svg_content = editor.generate_interactive_svg(circuit_data=circuit_data, title=title)
    with generation_lock:
        output_path = editor.save_svg(svg_content, filename)
        json_path = OUTPUT_DIR / f"{Path(filename).stem}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(circuit_data, f, indent=2, ensure_ascii=False)
        qet_path = Path(qet_generator.generate(
            circuit_data=circuit_data,
            title=title,
            filename=f"{Path(filename).stem}.qet",
        ))
        cleanup_output_dir()
    return {
        "output_path": output_path,
        "json_path": json_path,
        "qet_path": qet_path,
        "file_id": Path(output_path).stem,
        "filename": filename,
        "qet_filename": qet_path.name,
        "download_url": f"/output/{filename}",
        "preview_url": f"/api/preview/{filename}",
        "json_url": f"/output/{json_path.name}",
        "qet_url": f"/output/{qet_path.name}",
    }


def build_llm_artifact_response(circuit_data: Dict, artifact: Dict, circuit_type: str = "LLM设计电路") -> Dict:
    """Build the common response shape for LLM-rendered SVG artifacts."""
    return {
        "success": True,
        "file_id": artifact["file_id"],
        "filename": artifact["filename"],
        "qet_filename": artifact.get("qet_filename"),
        "download_url": artifact["download_url"],
        "preview_url": artifact["preview_url"],
        "json_url": artifact["json_url"],
        "qet_url": artifact.get("qet_url"),
        "circuit_type": circuit_type,
        "components": [c.get("id") for c in circuit_data.get("components", [])],
        "connections_count": len(circuit_data.get("connections", [])),
        "bill_of_materials": circuit_data.get("bill_of_materials", []),
        "validation": circuit_data.get("validation", {}),
        "assumptions": circuit_data.get("assumptions", []),
        "analysis_trace": circuit_data.get("analysis_trace", {}),
        "circuit_data": circuit_data,
        "interactive": True,
        "designer": circuit_data.get("source", {}),
    }


def review_svg_with_vision(svg_path: Path, description: str = "", circuit_data: Optional[Dict] = None) -> Dict:
    """Render SVG to PNG and run vision-model review."""
    png_path = OUTPUT_DIR / f"{svg_path.stem}.png"
    render_result = render_svg_to_png(svg_path, png_path)
    if not render_result.get("success"):
        raise HTTPException(status_code=503, detail=render_result)

    review = vision_reviewer.review_diagram(
        image_path=png_path,
        description=description,
        circuit_data=circuit_data or {},
    )
    report_path = save_output_json(
        {
            "svg_filename": svg_path.name,
            "png_filename": png_path.name,
            "description": description,
            "review": review,
        },
        "vision_review",
    )
    return {
        "render": render_result,
        "png_filename": png_path.name,
        "png_url": f"/output/{png_path.name}",
        "review": review,
        "report_filename": report_path.name,
        "report_url": f"/output/{report_path.name}",
    }


def safe_document_path(filename: str) -> Path:
    """Return a safe path inside documents/uploads."""
    safe_name = Path(filename or "uploaded").name
    target_dir = DOCUMENTS_DIR / "uploads"
    target_dir.mkdir(parents=True, exist_ok=True)
    path = (target_dir / safe_name).resolve()
    if path.parent != target_dir.resolve():
        raise HTTPException(status_code=400, detail="非法文件名")
    return path


# ============ API路由 ============

@app.get("/", response_class=HTMLResponse)
async def index():
    """主页"""
    html_path = Path(__file__).parent / "index.html"
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text(encoding='utf-8'))
    return HTMLResponse(content="<h1>电气图生成Agent</h1><p>请访问 /docs 查看API文档</p>")


@app.get("/api/health")
async def health():
    """健康检查"""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


@app.get("/api/templates")
async def list_templates():
    """列出所有模板"""
    templates = template_manager.list_templates()
    return {"templates": templates}


@app.get("/api/templates/{template_id}")
async def get_template(template_id: str):
    """获取模板详情"""
    template = template_manager.get_template_by_id(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    return template


@app.post("/api/generate/multi-branch")
async def generate_multi_branch_battery(request: MultiBranchBatteryRequest):
    """生成多支路电池模组电气图"""
    try:
        # 构建配置
        config = {
            'circuit_type': '多支路电池',
            'components': ['电池包', 'MSD', '主正继电器', '主负继电器', '预充继电器', '预充电阻'],
            'parameters': {
                'voltage': [request.voltage],
                'current': [request.current],
                'resistance': [request.resistance],
                'num_branches': request.num_branches,
                'branch_series': request.branch_series,
            },
            'battery_config': {
                'num_branches': request.num_branches,
                'has_msd': request.has_msd,
                'connection_mode': request.connection_mode,
                'has_precharge': request.has_precharge,
                'branch_series': request.branch_series,
                'has_fuse': request.has_fuse,
                'has_sensor': request.has_sensor,
            }
        }

        template = template_manager.get_template_by_id('multi_branch_battery')
        if not template:
            template = {
                'name': '多支路电池模组',
                'description': '多支路并联电池电气原理图',
                'circuit_type': '多支路电池'
            }

        # 生成电气图
        gen = select_generator(request.theme)
        with generation_lock:
            output_path = gen.generate(
                template=template,
                parameters=config,
                output_format="svg"
            )
            cleanup_output_dir()

        file_id = Path(output_path).stem

        return {
            "success": True,
            "file_id": file_id,
            "filename": Path(output_path).name,
            "download_url": f"/output/{Path(output_path).name}",
            "config": {
                "num_branches": request.num_branches,
                "has_msd": request.has_msd,
                "connection_mode": request.connection_mode,
                "has_precharge": request.has_precharge,
                "branch_series": request.branch_series,
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/templates")
async def add_template(template: TemplateRequest):
    """添加自定义模板"""
    template_manager.add_template(model_to_dict(template))
    return {"success": True, "message": "模板添加成功"}


@app.post("/api/generate")
async def generate_diagram(request: GenerateRequest):
    """根据文本生成电气图"""
    try:
        # 解析输入
        parsed_data = parser.parse(request.text)

        # 查找模板
        template = None
        if request.template_id:
            template = template_manager.get_template_by_id(request.template_id)
        else:
            template = template_manager.find_template(parsed_data['circuit_type'])

        if not template:
            # 使用默认模板
            template = {
                'name': '通用电路',
                'description': '通用电气原理图',
                'circuit_type': parsed_data['circuit_type']
            }

        # 生成电气图
        gen = select_generator(request.theme)
        with generation_lock:
            output_path = gen.generate(
                template=template,
                parameters=parsed_data,
                output_format=request.output_format
            )
            cleanup_output_dir()

        # 生成文件ID
        file_id = Path(output_path).stem

        return {
            "success": True,
            "file_id": file_id,
            "filename": Path(output_path).name,
            "download_url": f"/output/{Path(output_path).name}",
            "circuit_type": parsed_data['circuit_type'],
            "components": parsed_data['components'],
            "parameters": parsed_data['parameters'],
            "template_used": template['name']
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/json")
async def generate_from_json(config: dict):
    """根据JSON配置生成电气图"""
    try:
        output_format = config.get('output_format', 'svg')
        theme = config.get('theme', 'dark')
        if output_format not in {"svg", "drawio"}:
            raise HTTPException(status_code=422, detail="output_format 仅支持 svg 或 drawio")
        if theme not in {"dark", "light"}:
            raise HTTPException(status_code=422, detail="theme 仅支持 dark 或 light")

        # 查找模板
        circuit_type = config.get('circuit_type', '')
        template = template_manager.find_template(circuit_type)

        if not template:
            template = {
                'name': '自定义电路',
                'description': '自定义电气原理图',
                'circuit_type': circuit_type
            }

        # 生成电气图
        gen = select_generator(theme)
        with generation_lock:
            output_path = gen.generate(
                template=template,
                parameters=config,
                output_format=output_format
            )
            cleanup_output_dir()

        return {
            "success": True,
            "file_id": Path(output_path).stem,
            "filename": Path(output_path).name,
            "download_url": f"/output/{Path(output_path).name}"
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/nlp")
async def generate_from_natural_language(request: GenerateRequest):
    """自然语言生成电气图 - 输入中文描述自动生成专业电气原理图"""
    try:
        # 使用自然语言解析器
        nlp_result = nlp_parser.parse(request.text)

        # 根据格式选择生成器
        if request.output_format == "drawio":
            with generation_lock:
                output_path = drawio_generator.generate_from_nlp(nlp_result)
                # 同时生成SVG预览
                svg_path = prof_generator.generate_from_nlp(nlp_result)
                cleanup_output_dir()
            preview_path = svg_path
        else:
            with generation_lock:
                output_path = prof_generator.generate_from_nlp(nlp_result)
                cleanup_output_dir()
            preview_path = output_path

        return {
            "success": True,
            "filename": Path(output_path).name,
            "svg_filename": Path(preview_path).name,
            "download_url": f"/output/{Path(output_path).name}",
            "preview_url": f"/output/{Path(preview_path).name}",
            "circuit_type": nlp_result.get('circuit_type', '通用电路'),
            "components": [c['type'] for c in nlp_result.get('components', [])],
            "parameters": nlp_result.get('parameters', {}),
            "voltage": nlp_result.get('voltage_level'),
            "current": nlp_result.get('current_rating'),
            "config": nlp_result.get('full_config', {}),
            "parsed_text": {
                "circuit_type": nlp_result.get('circuit_type'),
                "detected_components": nlp_result.get('components', []),
                "extracted_parameters": nlp_result.get('parameters', {}),
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/ai")
async def generate_with_ai(request: GenerateRequest):
    """调用LLM读取memory并自主设计电路拓扑，再交给渲染器绘图。"""
    try:
        circuit_data = llm_generator.generate_circuit(description=request.text)

        svg_content = editor.generate_interactive_svg(
            circuit_data=circuit_data,
            title="LLM电气拓扑设计"
        )

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"llm_diagram_{timestamp}.svg"
        with generation_lock:
            output_path = editor.save_svg(svg_content, filename)
            json_path = OUTPUT_DIR / f"{Path(filename).stem}.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(circuit_data, f, indent=2, ensure_ascii=False)
            cleanup_output_dir()

        file_id = Path(output_path).stem

        return {
            "success": True,
            "file_id": file_id,
            "filename": filename,
            "download_url": f"/output/{filename}",
            "preview_url": f"/api/preview/{filename}",
            "json_url": f"/output/{json_path.name}",
            "circuit_type": "LLM设计电路",
            "components": [c['id'] for c in circuit_data.get('components', [])],
            "connections_count": len(circuit_data.get('connections', [])),
            "bill_of_materials": circuit_data.get("bill_of_materials", []),
            "validation": circuit_data.get("validation", {}),
            "assumptions": circuit_data.get("assumptions", []),
            "analysis_trace": circuit_data.get("analysis_trace", {}),
            "circuit_data": circuit_data,
            "interactive": True,
            "designer": circuit_data.get("source", {})
        }

    except LLMConfigurationError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/llm")
async def generate_with_llm(request: GenerateRequest):
    """LLM智能设计入口；等价于 /api/generate/ai，但命名更明确。"""
    return await generate_with_ai(request)


@app.post("/api/generate/connection-table")
async def generate_connection_table(request: GenerateRequest):
    """先把自然语言和memory转换成可审查的Excel连接关系表。"""
    try:
        table_result = connection_table_generator.generate(request.text)
        filename = table_result["filename"]
        return {
            "success": True,
            "filename": filename,
            "download_url": f"/output/{filename}",
            "excel_url": f"/output/{filename}",
            "component_list": table_result.get("component_list", []),
            "connection_table": table_result.get("connection_table", []),
            "drawing_rules": table_result.get("drawing_rules", []),
            "context_summary": table_result.get("context_summary", {}),
            "selected_memory": table_result.get("selected_memory", []),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/from-connection-table")
async def generate_from_connection_table_pipeline(request: GenerateRequest):
    """两步式生成：需求+memory -> Excel连接表 -> LLM布局 -> SVG。"""
    try:
        table_result = connection_table_generator.generate(request.text)
        circuit_data = llm_generator.generate_from_connection_table(request.text, table_result)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"connection_table_diagram_{timestamp}.svg"
        artifact = save_llm_svg(
            circuit_data=circuit_data,
            filename=filename,
            title="接口表驱动LLM布局",
        )
        response = build_llm_artifact_response(circuit_data, artifact, "接口表驱动LLM布局")
        response["connection_table"] = {
            "filename": table_result.get("filename"),
            "download_url": f"/output/{table_result.get('filename')}",
            "excel_url": f"/output/{table_result.get('filename')}",
            "component_list": table_result.get("component_list", []),
            "connection_table": table_result.get("connection_table", []),
            "drawing_rules": table_result.get("drawing_rules", []),
            "context_summary": table_result.get("context_summary", {}),
            "selected_memory": table_result.get("selected_memory", []),
        }
        return response
    except LLMConfigurationError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/export/qet")
async def export_qelectrotech_project(request: QetExportRequest):
    """把 circuit_data JSON 导出为 QElectroTech .qet 工程文件。"""
    try:
        circuit_data = request.circuit_data or {}
        if not circuit_data.get("components"):
            raise HTTPException(status_code=400, detail="缺少 circuit_data.components，无法导出QET")
        title = request.title or circuit_data.get("description") or "QElectroTech电气原理图"
        stem = Path(request.filename).stem if request.filename else ""
        if not stem:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            stem = f"qet_diagram_{timestamp}"
        filename = f"{stem}.qet"
        with generation_lock:
            output_path = Path(qet_generator.generate(circuit_data, title=title, filename=filename))
            cleanup_output_dir()
        return {
            "success": True,
            "filename": output_path.name,
            "download_url": f"/output/{output_path.name}",
            "qet_url": f"/output/{output_path.name}",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/llm/stream")
async def generate_with_llm_stream(request: GenerateRequest):
    """LLM智能设计入口（SSE流式），实时返回思考过程。"""
    from fastapi.responses import StreamingResponse

    def run_stream():
        try:
            for event in llm_generator.generate_circuit_stream(description=request.text):
                if event.get("type") == "result":
                    # Render SVG on server side
                    circuit_data = event["data"]
                    svg_content = editor.generate_interactive_svg(
                        circuit_data=circuit_data,
                        title="LLM电气拓扑设计"
                    )
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                    filename = f"llm_diagram_{timestamp}.svg"
                    artifact = save_llm_svg(
                        circuit_data=circuit_data,
                        filename=filename,
                        title="LLM电气拓扑设计",
                    )
                    file_id = artifact["file_id"]
                    result_event = {
                        "type": "complete",
                        "success": True,
                        "file_id": file_id,
                        "filename": filename,
                        "qet_filename": artifact.get("qet_filename"),
                        "download_url": f"/output/{filename}",
                        "preview_url": f"/api/preview/{filename}",
                        "json_url": artifact.get("json_url"),
                        "qet_url": artifact.get("qet_url"),
                        "circuit_type": "LLM设计电路",
                        "components": [c['id'] for c in circuit_data.get('components', [])],
                        "connections_count": len(circuit_data.get('connections', [])),
                        "bill_of_materials": circuit_data.get("bill_of_materials", []),
                        "validation": circuit_data.get("validation", {}),
                        "assumptions": circuit_data.get("assumptions", []),
                        "analysis_trace": circuit_data.get("analysis_trace", {}),
                        "circuit_data": circuit_data,
                        "designer": circuit_data.get("source", {}),
                    }
                    yield f"data: {json.dumps(result_event, ensure_ascii=False)}\n\n"
                else:
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except LLMConfigurationError as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        run_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/conversation/create")
async def create_conversation(request: Optional[ConversationCreateRequest] = None):
    """创建一个多轮电气图设计对话。"""
    title = request.title if request else ""
    conv_id = conversation_manager.create(title)
    return {
        "success": True,
        "conversation_id": conv_id,
        "state": conversation_manager.get_state(conv_id),
    }


@app.get("/api/conversation/{conv_id}/state")
async def get_conversation_state(conv_id: str):
    """获取多轮对话状态。"""
    try:
        return {"success": True, "state": conversation_manager.get_state(conv_id)}
    except KeyError:
        raise HTTPException(status_code=404, detail="conversation not found")


@app.get("/api/preferences")
async def get_preferences():
    """读取当前生效的用户偏好记忆。"""
    return {"success": True, **preference_learner.list_preferences()}


@app.post("/api/preferences")
async def add_preference(request: PreferenceRequest):
    """手动添加一条用户偏好。"""
    result = preference_learner.add_preference(
        request.rule,
        category=request.category or "绘图偏好",
        source="用户手动指定",
    )
    return {"success": True, **result, **preference_learner.list_preferences()}


@app.delete("/api/preferences")
async def delete_preference(request: PreferenceRequest):
    """删除一条用户偏好。"""
    result = preference_learner.delete_preference(request.rule)
    return {"success": True, **result, **preference_learner.list_preferences()}


@app.post("/api/conversation/{conv_id}/chat")
async def chat_conversation(conv_id: str, request: ConversationChatRequest):
    """多轮对话式生成/修改电气图，SSE返回状态和最终SVG。"""
    from fastapi.responses import StreamingResponse

    if not conversation_manager.exists(conv_id):
        raise HTTPException(status_code=404, detail="conversation not found")

    def run_stream():
        try:
            if request.circuit_data:
                conversation_manager.set_latest_circuit(conv_id, request.circuit_data)
                conversation_manager.add_message(
                    conv_id,
                    "assistant",
                    "上一版circuit_data：\n" + json.dumps(request.circuit_data, ensure_ascii=False),
                )
            conversation_manager.add_message(conv_id, "user", request.message)
            messages = conversation_manager.get_messages(conv_id)

            for event in llm_generator.chat_stream(messages, description=request.message):
                if event.get("type") == "result":
                    circuit_data = event["data"]
                    learned_preferences = preference_learner.save_preferences(
                        preference_learner.extract_from_feedback(request.message)
                    )
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                    filename = f"conversation_{conv_id[:8]}_{timestamp}.svg"
                    artifact = save_llm_svg(
                        circuit_data=circuit_data,
                        filename=filename,
                        title="多轮对话电气图",
                    )
                    response = build_llm_artifact_response(circuit_data, artifact, "多轮对话电气图")
                    response["type"] = "complete"
                    response["conversation_id"] = conv_id
                    response["learned_preferences"] = learned_preferences
                    conversation_manager.set_latest_circuit(conv_id, circuit_data, artifact)
                    conversation_manager.add_message(
                        conv_id,
                        "assistant",
                        "本轮生成circuit_data：\n" + json.dumps(circuit_data, ensure_ascii=False),
                    )
                    yield f"data: {json.dumps(response, ensure_ascii=False)}\n\n"
                else:
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except LLMConfigurationError as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        run_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/generate/ai-multi-branch")
async def generate_ai_multi_branch(request: MultiBranchBatteryRequest):
    """让LLM根据多支路参数自主设计拓扑，不使用硬编码多支路逻辑。"""
    try:
        mode_names = {
            'direct': '直接并联',
            'relay_series_parallel': '继电器串并联',
            'parallel_only': '纯并联'
        }
        description = (
            "请设计一个多支路电池/BMS高压配电电气原理图。"
            f"支路数量={request.num_branches}，支路串数={request.branch_series}，"
            f"连接模式={mode_names.get(request.connection_mode, request.connection_mode)}，"
            f"电压={request.voltage}V，电流={request.current}A，"
            f"预充电阻={request.resistance}Ω。"
            f"MSD={'需要' if request.has_msd else '不需要'}，"
            f"预充={'需要' if request.has_precharge else '不需要'}，"
            f"熔断器={'需要' if request.has_fuse else '不需要'}，"
            f"电流传感器={'需要' if request.has_sensor else '不需要'}。"
            "请从memory中选择可用元器件，memory没有的规格标为待确认，输出完整拓扑、BOM和校验风险。"
        )
        circuit_data = llm_generator.generate_circuit(description=description)

        svg_content = editor.generate_interactive_svg(
            circuit_data=circuit_data,
            title="LLM多支路电池拓扑设计"
        )

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"llm_multi_branch_{timestamp}.svg"
        with generation_lock:
            output_path = editor.save_svg(svg_content, filename)
            json_path = OUTPUT_DIR / f"{Path(filename).stem}.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(circuit_data, f, indent=2, ensure_ascii=False)
            cleanup_output_dir()

        file_id = Path(output_path).stem

        return {
            "success": True,
            "file_id": file_id,
            "filename": filename,
            "download_url": f"/output/{filename}",
            "preview_url": f"/api/preview/{filename}",
            "json_url": f"/output/{json_path.name}",
            "circuit_data": circuit_data,
            "interactive": True,
            "bill_of_materials": circuit_data.get("bill_of_materials", []),
            "validation": circuit_data.get("validation", {}),
            "assumptions": circuit_data.get("assumptions", []),
            "analysis_trace": circuit_data.get("analysis_trace", {}),
            "designer": circuit_data.get("source", {})
        }

    except LLMConfigurationError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/ai/revise")
async def revise_ai_diagram(request: ReviseCircuitRequest):
    """根据用户反馈让LLM重新设计拓扑并重新渲染。"""
    try:
        if not request.circuit_data:
            raise HTTPException(status_code=400, detail="缺少 circuit_data")

        revised_data = llm_generator.revise_circuit(
            previous_circuit=request.circuit_data,
            feedback=request.feedback,
            description=request.description,
        )
        svg_content = editor.generate_interactive_svg(
            circuit_data=revised_data,
            title="LLM电气拓扑修改版"
        )

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"llm_revised_{timestamp}.svg"
        with generation_lock:
            output_path = editor.save_svg(svg_content, filename)
            json_path = OUTPUT_DIR / f"{Path(filename).stem}.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(revised_data, f, indent=2, ensure_ascii=False)
            cleanup_output_dir()

        return {
            "success": True,
            "file_id": Path(output_path).stem,
            "filename": filename,
            "download_url": f"/output/{filename}",
            "preview_url": f"/api/preview/{filename}",
            "json_url": f"/output/{json_path.name}",
            "circuit_data": revised_data,
            "bill_of_materials": revised_data.get("bill_of_materials", []),
            "validation": revised_data.get("validation", {}),
            "assumptions": revised_data.get("assumptions", []),
            "analysis_trace": revised_data.get("analysis_trace", {}),
            "interactive": True,
            "designer": revised_data.get("source", {}),
        }

    except LLMConfigurationError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/vision/review")
async def review_diagram_with_vision(request: VisionOptimizeRequest):
    """把已生成SVG渲染成PNG，并用当前API模型进行视觉审图。"""
    try:
        svg_path = safe_output_path(request.filename)
        if not svg_path.exists():
            raise HTTPException(status_code=404, detail="文件不存在")
        if svg_path.suffix.lower() != ".svg":
            raise HTTPException(status_code=400, detail="视觉审图目前只支持SVG文件")

        circuit_data = request.circuit_data or load_circuit_json_for_svg(svg_path)
        review_result = review_svg_with_vision(
            svg_path=svg_path,
            description=request.description or circuit_data.get("description", ""),
            circuit_data=circuit_data,
        )
        return {
            "success": True,
            "filename": svg_path.name,
            "circuit_data": circuit_data,
            **review_result,
        }

    except LLMConfigurationError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/llm/optimize-image")
async def optimize_diagram_with_vision(request: VisionOptimizeRequest):
    """视觉大模型审图后，把审图意见反馈给LLM重新优化图形。"""
    try:
        svg_path = safe_output_path(request.filename)
        if not svg_path.exists():
            raise HTTPException(status_code=404, detail="文件不存在")
        if svg_path.suffix.lower() != ".svg":
            raise HTTPException(status_code=400, detail="视觉优化目前只支持SVG文件")

        original_circuit = request.circuit_data or load_circuit_json_for_svg(svg_path)
        if not original_circuit:
            raise HTTPException(status_code=400, detail="缺少与SVG对应的 circuit_data JSON")

        review_result = review_svg_with_vision(
            svg_path=svg_path,
            description=request.description or original_circuit.get("description", ""),
            circuit_data=original_circuit,
        )

        optimized_data = original_circuit
        optimized_artifact = None
        if request.optimize:
            optimized_data = llm_generator.optimize_circuit_with_review(
                previous_circuit=original_circuit,
                review=review_result["review"],
                description=request.description,
            )
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            optimized_filename = f"llm_vision_optimized_{timestamp}.svg"
            optimized_artifact = save_llm_svg(
                circuit_data=optimized_data,
                filename=optimized_filename,
                title="视觉大模型优化后的电气拓扑",
            )

        return {
            "success": True,
            "original_filename": svg_path.name,
            "review": review_result["review"],
            "png_filename": review_result["png_filename"],
            "png_url": review_result["png_url"],
            "review_report_url": review_result["report_url"],
            "optimized": bool(optimized_artifact),
            "optimized_artifact": optimized_artifact,
            "optimized_circuit_data": optimized_data,
        }

    except LLMConfigurationError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/circuit/{file_id}")
async def get_circuit_data(file_id: str):
    """获取电路数据（用于前端编辑）"""
    for svg_file in OUTPUT_DIR.glob("*.svg"):
        if file_id in svg_file.stem:
            json_file = OUTPUT_DIR / f"{svg_file.stem}.json"
            if json_file.exists():
                with open(json_file, 'r', encoding='utf-8') as f:
                    return JSONResponse(content=json.load(f))
            return JSONResponse(content={"error": "未找到电路数据"})
    raise HTTPException(status_code=404, detail="文件不存在")


@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    """上传技术文档并解析"""
    try:
        # 读取文件内容
        content = await file.read()
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="上传文件不能超过 2MB")

        filename = file.filename or "uploaded"
        if Path(filename).suffix.lower() == ".dxf":
            parsed_data = dxf_template_parser.parse_bytes(content, filename=filename)
            json_path = save_output_json(parsed_data, "dxf_template")
            return {
                "success": True,
                "filename": filename,
                "file_type": "dxf",
                "parsed_data": parsed_data,
                "json_filename": json_path.name,
                "json_url": f"/output/{json_path.name}",
            }

        text = content.decode('utf-8', errors='ignore')
        if not text.strip():
            raise HTTPException(status_code=400, detail="上传文件没有可解析文本")

        # 解析内容
        parsed_data = parser.parse(text)

        return {
            "success": True,
            "filename": filename,
            "file_type": "text",
            "parsed_data": parsed_data,
            "suggested_template": template_manager.find_template(parsed_data['circuit_type'])
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/parse/dxf")
async def parse_dxf_template(file: UploadFile = File(...)):
    """上传DXF并解析为标准化电路配置JSON。"""
    try:
        content = await file.read()
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="上传文件不能超过 2MB")
        filename = file.filename or "uploaded.dxf"
        if Path(filename).suffix.lower() != ".dxf":
            raise HTTPException(status_code=400, detail="请上传 .dxf 文件")

        parsed_data = dxf_template_parser.parse_bytes(content, filename=filename)
        json_path = save_output_json(parsed_data, "dxf_template")
        return {
            "success": True,
            "filename": filename,
            "parsed_data": parsed_data,
            "json_filename": json_path.name,
            "json_url": f"/output/{json_path.name}",
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/from-dxf")
async def generate_from_dxf_reference(file: UploadFile = File(...)):
    """上传参考DXF，按DXF坐标生成SVG预览和标准化配置。"""
    try:
        content = await file.read()
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="上传文件不能超过 2MB")

        filename = file.filename or "uploaded.dxf"
        if Path(filename).suffix.lower() != ".dxf":
            raise HTTPException(status_code=400, detail="请上传 .dxf 文件")

        parsed_data = dxf_template_parser.parse_bytes(content, filename=filename)
        generator_config = dxf_template_parser.to_generator_config(parsed_data)
        parsed_json_path = save_output_json(parsed_data, "dxf_parsed")
        config_json_path = save_output_json(generator_config, "dxf_config")

        with generation_lock:
            svg_path = Path(dxf_reference_generator.generate(generator_config))
            cleanup_output_dir()

        return {
            "success": True,
            "filename": filename,
            "svg_filename": svg_path.name,
            "download_url": f"/output/{svg_path.name}",
            "preview_url": f"/output/{svg_path.name}",
            "parsed_json_filename": parsed_json_path.name,
            "parsed_json_url": f"/output/{parsed_json_path.name}",
            "config_json_filename": config_json_path.name,
            "config_json_url": f"/output/{config_json_path.name}",
            "counts": generator_config.get("counts", {}),
            "features": generator_config.get("dxf_reference", {}).get("features", {}),
            "layout": generator_config.get("layout", {}),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/memory/auto-populate")
async def auto_populate_memory(
    apply: bool = Query(False, description="设为 true 时才会写入 memory/components"),
):
    """扫描 documents/ 并解析规格书，默认只生成 dry-run 报告。"""
    try:
        result = component_memory.auto_populate(apply=apply)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/documents/upload")
async def upload_datasheet_document(
    file: UploadFile = File(...),
    apply: bool = Query(False, description="设为 true 时写入 memory/components"),
    use_llm: bool = Query(True, description="设为 false 时仅使用规则抽取"),
):
    """上传规格书，解析为结构化记忆草稿，并可选择写入memory。"""
    try:
        content = await file.read()
        if len(content) > MAX_DOCUMENT_BYTES:
            raise HTTPException(status_code=413, detail="规格书文件不能超过 20MB")

        filename = file.filename or "uploaded_datasheet"
        suffix = Path(filename).suffix.lower()
        if suffix not in datasheet_agent.SUPPORTED_SUFFIXES:
            raise HTTPException(status_code=400, detail=f"不支持的规格书类型: {suffix}")

        document_path = safe_document_path(filename)
        document_path.write_bytes(content)

        parsed = datasheet_agent.extract(str(document_path), use_llm=use_llm)
        write_result = memory_agent.apply_datasheet_result(parsed, dry_run=not apply)
        report_path = save_output_json({
            "document": str(document_path),
            "apply": apply,
            "use_llm": use_llm,
            "parsed": parsed,
            "write": write_result,
        }, "datasheet_upload")

        return {
            "success": True,
            "filename": filename,
            "document_path": str(document_path),
            "apply": apply,
            "use_llm": use_llm,
            "parsed": parsed,
            "write": write_result,
            "report_filename": report_path.name,
            "report_url": f"/output/{report_path.name}",
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/download/{filename}")
async def download_file(filename: str):
    """下载生成的电气图"""
    file_path = safe_output_path(filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    media_types = {
        ".drawio": "application/xml",
        ".qet": "application/xml",
        ".json": "application/json",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".png": "image/png",
        ".svg": "image/svg+xml",
    }
    media_type = media_types.get(file_path.suffix.lower(), "application/octet-stream")
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type=media_type
    )


@app.get("/api/preview/{filename}")
async def preview_file(filename: str):
    """预览电气图"""
    file_path = safe_output_path(filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    return FileResponse(
        path=file_path,
        media_type="image/svg+xml"
    )


@app.delete("/api/files/{filename}")
async def delete_file(filename: str):
    """删除生成的文件"""
    file_path = safe_output_path(filename)
    if file_path.exists():
        file_path.unlink()
        return {"success": True, "message": "文件已删除"}
    raise HTTPException(status_code=404, detail="文件不存在")


@app.get("/api/history")
async def get_history():
    """获取生成历史"""
    files = []
    for f in list(OUTPUT_DIR.glob("*.svg")) + list(OUTPUT_DIR.glob("*.qet")):
        files.append({
            "filename": f.name,
            "created_at": datetime.fromtimestamp(f.stat().st_ctime).isoformat(),
            "size": f.stat().st_size,
            "download_url": f"/output/{f.name}"
        })

    # 按创建时间排序
    files.sort(key=lambda x: x['created_at'], reverse=True)
    return {"files": files}


# ============ 启动 ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
