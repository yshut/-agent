"""Vision-model review for generated electrical diagrams."""

import base64
import json
import os
import re
from pathlib import Path
from typing import Dict, Optional, Union

import httpx

from lib.llm_generator import LLMConfigurationError, load_local_env


class VisionReviewer:
    """Review rendered diagram images with an OpenAI-compatible vision API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        load_local_env()
        self.api_key = (
            api_key
            or os.environ.get("VISION_API_KEY")
            or os.environ.get("OPENAI_API_KEY")
            or os.environ.get("LLM_API_KEY")
            or ""
        )
        self.base_url = (
            base_url
            or os.environ.get("VISION_API_BASE")
            or os.environ.get("OPENAI_API_BASE")
            or os.environ.get("LLM_API_BASE")
            or "https://api.openai.com/v1"
        )
        self.model = (
            model
            or os.environ.get("VISION_MODEL")
            or os.environ.get("OPENAI_MODEL")
            or os.environ.get("LLM_MODEL")
            or ""
        )
        self.client = None

    def review_diagram(
        self,
        image_path: Union[str, Path],
        description: str = "",
        circuit_data: Optional[Dict] = None,
    ) -> Dict:
        """Ask the vision model to inspect a generated schematic PNG."""
        if not self.api_key:
            raise LLMConfigurationError("未配置视觉模型 API Key，请设置 VISION_API_KEY 或 OPENAI_API_KEY。")
        if not self.model:
            raise LLMConfigurationError("未配置视觉模型名称，请设置 VISION_MODEL 或 OPENAI_MODEL。")

        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"图片文件不存在: {path}")

        data_url = self._image_data_url(path)
        prompt = self._build_review_prompt(description, circuit_data or {})
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self._system_prompt()},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
            "temperature": 0.1,
            "max_tokens": 3000,
            "response_format": {"type": "json_object"},
        }

        url = f"{self.base_url.rstrip('/')}/chat/completions"
        response = self._get_client().post(url, headers=self._headers(), json=payload, timeout=180.0)
        if response.status_code >= 400 and "response_format" in response.text:
            payload.pop("response_format", None)
            response = self._get_client().post(url, headers=self._headers(), json=payload, timeout=180.0)
        response.raise_for_status()

        content = response.json()["choices"][0]["message"]["content"]
        result = self._parse_json_response(content)
        return self._normalize_review(result, path)

    def _get_client(self):
        if self.client is None:
            self.client = httpx.Client(timeout=180.0)
        return self.client

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _image_data_url(self, path: Path) -> str:
        mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}"

    def _system_prompt(self) -> str:
        return (
            "你是电气原理图视觉审核工程师。你需要根据图片判断图形是否专业、清晰、可读，"
            "并给出可执行的优化建议。只输出合法 JSON，不要输出 Markdown。"
        )

    def _build_review_prompt(self, description: str, circuit_data: Dict) -> str:
        compact_circuit = {
            "description": circuit_data.get("description", ""),
            "components": [
                {
                    "id": item.get("id"),
                    "type": item.get("type"),
                    "label": item.get("label"),
                    "x": item.get("x"),
                    "y": item.get("y"),
                }
                for item in circuit_data.get("components", [])[:80]
            ],
            "connections": [
                {
                    "from": item.get("from"),
                    "to": item.get("to"),
                    "wire_type": item.get("wire_type"),
                    "label": item.get("label"),
                }
                for item in circuit_data.get("connections", [])[:120]
            ],
        }
        schema = {
            "overall_score": 0,
            "summary": "一句话审图结论",
            "detected_issues": [
                {
                    "severity": "high|medium|low",
                    "category": "layout|label|wiring|symbol|topology|readability|safety",
                    "issue": "看到的问题",
                    "evidence": "图片中的可见依据",
                }
            ],
            "layout_suggestions": ["如何移动/分层/留白"],
            "wiring_suggestions": ["如何减少交叉、区分高压/低压/CAN"],
            "label_suggestions": ["哪些标签需要补全或缩短"],
            "topology_suggestions": ["疑似缺失或需要确认的电气连接"],
            "safety_warnings": ["可能的安全或工程风险"],
            "optimization_prompt": "给电路设计LLM的整体修改指令，要求具体到布局、连线、标签和分层",
        }
        return (
            "请审核这张由程序生成的电气原理图图片。重点检查：元器件重叠、文字遮挡、线束交叉、"
            "高压正负/低压供电/CAN通讯分层、接触器/熔断器/连接器/绝缘检测模块表达、"
            "引脚和网名是否清晰、是否像专业BMS高压箱原理图。\n\n"
            f"用户原始需求：{description or '未提供'}\n\n"
            "当前拓扑JSON摘要：\n"
            f"{json.dumps(compact_circuit, ensure_ascii=False, indent=2)}\n\n"
            "请按以下 JSON 结构输出：\n"
            f"{json.dumps(schema, ensure_ascii=False, indent=2)}"
        )

    def _parse_json_response(self, content: str) -> Dict:
        text = content.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if not match:
                raise
            return json.loads(match.group(0))

    def _normalize_review(self, data: Dict, image_path: Path) -> Dict:
        return {
            "overall_score": self._bounded_score(data.get("overall_score")),
            "summary": str(data.get("summary") or ""),
            "detected_issues": self._as_list(data.get("detected_issues")),
            "layout_suggestions": self._as_list(data.get("layout_suggestions")),
            "wiring_suggestions": self._as_list(data.get("wiring_suggestions")),
            "label_suggestions": self._as_list(data.get("label_suggestions")),
            "topology_suggestions": self._as_list(data.get("topology_suggestions")),
            "safety_warnings": self._as_list(data.get("safety_warnings")),
            "optimization_prompt": str(data.get("optimization_prompt") or ""),
            "source": {
                "reviewer": "vision_llm",
                "model": self.model,
                "image": image_path.name,
            },
        }

    def _bounded_score(self, value) -> int:
        try:
            score = int(float(value))
        except (TypeError, ValueError):
            score = 0
        return max(0, min(100, score))

    def _as_list(self, value):
        if value is None:
            return []
        if isinstance(value, list):
            return value
        return [value]


vision_reviewer = VisionReviewer()
