#!/usr/bin/env python3
"""
电气图生成Agent - Web服务
"""

import os
import sys
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# 添加lib目录到路径
sys.path.insert(0, str(Path(__file__).parent / "lib"))

from parser import InputParser
from generator import DiagramGenerator
from generator_dark import DiagramGenerator as DarkDiagramGenerator
from template_manager import TemplateManager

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

# 输出目录
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# 静态文件目录
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)


# ============ 数据模型 ============

class GenerateRequest(BaseModel):
    """生成请求"""
    text: str
    output_format: str = "svg"
    template_id: Optional[str] = None
    theme: str = "dark"  # dark 或 light


class TemplateRequest(BaseModel):
    """模板请求"""
    id: str
    name: str
    description: str
    circuit_type: str
    keywords: List[str]
    components: List[str]
    parameters: Dict = {}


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


@app.post("/api/templates")
async def add_template(template: TemplateRequest):
    """添加自定义模板"""
    template_manager.add_template(template.dict())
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
        use_dark = request.theme == "dark"
        gen = dark_generator if use_dark else generator
        output_path = gen.generate(
            template=template,
            parameters=parsed_data,
            output_format=request.output_format
        )
        
        # 生成文件ID
        file_id = Path(output_path).stem
        
        return {
            "success": True,
            "file_id": file_id,
            "filename": Path(output_path).name,
            "download_url": f"/api/download/{Path(output_path).name}",
            "circuit_type": parsed_data['circuit_type'],
            "components": parsed_data['components'],
            "parameters": parsed_data['parameters'],
            "template_used": template['name']
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/json")
async def generate_from_json(config: dict):
    """根据JSON配置生成电气图"""
    try:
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
        output_path = generator.generate(
            template=template,
            parameters=config,
            output_format=config.get('output_format', 'svg')
        )
        
        return {
            "success": True,
            "filename": Path(output_path).name,
            "download_url": f"/api/download/{Path(output_path).name}"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    """上传技术文档并解析"""
    try:
        # 读取文件内容
        content = await file.read()
        text = content.decode('utf-8', errors='ignore')
        
        # 解析内容
        parsed_data = parser.parse(text)
        
        return {
            "success": True,
            "filename": file.filename,
            "parsed_data": parsed_data,
            "suggested_template": template_manager.find_template(parsed_data['circuit_type'])
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/download/{filename}")
async def download_file(filename: str):
    """下载生成的电气图"""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="image/svg+xml"
    )


@app.get("/api/preview/{filename}")
async def preview_file(filename: str):
    """预览电气图"""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")
    
    return FileResponse(
        path=file_path,
        media_type="image/svg+xml"
    )


@app.delete("/api/files/{filename}")
async def delete_file(filename: str):
    """删除生成的文件"""
    file_path = OUTPUT_DIR / filename
    if file_path.exists():
        file_path.unlink()
        return {"success": True, "message": "文件已删除"}
    raise HTTPException(status_code=404, detail="文件不存在")


@app.get("/api/history")
async def get_history():
    """获取生成历史"""
    files = []
    for f in OUTPUT_DIR.glob("*.svg"):
        files.append({
            "filename": f.name,
            "created_at": datetime.fromtimestamp(f.stat().st_ctime).isoformat(),
            "size": f.stat().st_size,
            "download_url": f"/api/download/{f.name}"
        })
    
    # 按创建时间排序
    files.sort(key=lambda x: x['created_at'], reverse=True)
    return {"files": files}


# ============ 启动 ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
