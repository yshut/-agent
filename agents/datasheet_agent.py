"""Datasheet parsing agent.

Reads PDF/image/Excel/text files, extracts a rule-based draft, then asks the
configured LLM to produce structured component memory fields.
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

import httpx

from lib.llm_generator import LLMConfigurationError, load_local_env
from tools.excel_writer import read_excel
from tools.image_reader import read_image
from tools.pdf_reader import read_pdf


class DatasheetAgent:
    """Read datasheets and output standardized JSON drafts for memory."""

    CATEGORY_MAP = {
        "contactors": {
            "memory_id": "contactors",
            "keywords": ["contactor", "relay", "接触器", "继电器", "KM"],
        },
        "fuses": {
            "memory_id": "fuses",
            "keywords": ["fuse", "熔断器", "保险", "FU"],
        },
        "bms": {
            "memory_id": "bms_controller",
            "keywords": ["BMS", "BMU", "控制板", "采集板"],
        },
        "insulation": {
            "memory_id": "insulation_detector",
            "keywords": ["insulation", "绝缘检测", "绝缘监测", "IMD"],
        },
        "sensors": {
            "memory_id": "current_sensor",
            "keywords": ["sensor", "传感器", "霍尔", "shunt"],
        },
        "connectors": {
            "memory_id": "connectors",
            "keywords": ["connector", "连接器", "接插件", "端子", "J1", "J2", "J3"],
        },
        "resistors": {
            "memory_id": "precharge_resistor",
            "keywords": ["resistor", "电阻", "预充", "Ω", "ohm"],
        },
        "can": {
            "memory_id": "can_bridge",
            "keywords": ["CAN", "网桥", "通讯模块", "CTM"],
        },
        "battery": {
            "memory_id": "battery_pack",
            "keywords": ["battery", "电池", "PACK", "模组"],
        },
    }

    SUPPORTED_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".webp", ".xlsx", ".xlsm", ".txt", ".md", ".csv"}

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        use_llm: bool = True,
    ):
        load_local_env()
        import os

        self.api_key = api_key or os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or ""
        self.base_url = base_url or os.environ.get("OPENAI_API_BASE") or os.environ.get("LLM_API_BASE") or "https://api.openai.com/v1"
        self.model = model or os.environ.get("OPENAI_MODEL") or os.environ.get("LLM_MODEL") or "gpt-4o"
        self.use_llm = use_llm
        self.client = None

    def extract(self, path: str, use_llm: Optional[bool] = None) -> Dict:
        """Parse a single datasheet file."""
        file_path = Path(path)
        content = self._read_document(file_path)
        text = content.get("text", "")
        category = self._infer_category(file_path, text)
        fields = self._extract_fields(text, file_path)
        model = fields.get("model") or self._model_from_filename(file_path)

        result = {
            "source": str(file_path),
            "filename": file_path.name,
            "category": category,
            "memory_id": self.CATEGORY_MAP.get(category, {}).get("memory_id", category),
            "model": model,
            "fields": fields,
            "raw_text_excerpt": text[:1200],
            "reader": content,
            "confidence": self._confidence(category, fields, content),
            "status": "draft",
            "warnings": self._warnings(content, fields),
            "parser": "rules",
        }

        should_use_llm = self.use_llm if use_llm is None else use_llm
        if should_use_llm and self.api_key and text.strip():
            return self._merge_llm_result(result, text)
        if should_use_llm and not self.api_key:
            result["warnings"].append("未配置LLM API Key，已退回规则抽取草稿。")
        if should_use_llm and not text.strip():
            result["warnings"].append("未提取到文本，无法调用LLM解析；图片规格书需要OCR或文本版PDF。")
        return result

    def extract_many(self, paths: List[str], use_llm: Optional[bool] = None) -> List[Dict]:
        """Parse multiple files."""
        return [self.extract(path, use_llm=use_llm) for path in paths]

    def to_json(self, result: Dict) -> str:
        """Serialize parse result."""
        return json.dumps(result, indent=2, ensure_ascii=False)

    def _merge_llm_result(self, draft: Dict, text: str) -> Dict:
        try:
            llm_result = self._call_llm(draft, text)
        except Exception as exc:
            draft["warnings"].append(f"LLM解析失败，保留规则草稿: {exc}")
            return draft

        fields = llm_result.get("fields") if isinstance(llm_result.get("fields"), dict) else {}
        category = llm_result.get("category") or draft["category"]
        memory_id = llm_result.get("memory_id") or self.CATEGORY_MAP.get(category, {}).get("memory_id") or draft["memory_id"]
        model = llm_result.get("model") or fields.get("model") or draft["model"]

        merged = {
            **draft,
            "category": category,
            "memory_id": memory_id,
            "model": model,
            "fields": {**draft.get("fields", {}), **fields},
            "structured": {
                "summary": llm_result.get("summary", ""),
                "pins": llm_result.get("pins", []),
                "ratings": llm_result.get("ratings", {}),
                "selection_notes": llm_result.get("selection_notes", []),
                "open_questions": llm_result.get("open_questions", []),
                "source_evidence": llm_result.get("source_evidence", []),
            },
            "confidence": max(float(draft.get("confidence", 0)), float(llm_result.get("confidence", 0) or 0)),
            "status": "llm_draft",
            "warnings": [*draft.get("warnings", []), *llm_result.get("warnings", [])],
            "parser": "llm+rules",
        }
        return merged

    def _call_llm(self, draft: Dict, text: str) -> Dict:
        if not self.api_key:
            raise LLMConfigurationError("未配置LLM API Key")

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self._system_prompt()},
                {"role": "user", "content": json.dumps({
                    "draft": draft,
                    "datasheet_text": text[:30000],
                }, ensure_ascii=False)},
            ],
            "temperature": 0.1,
            "max_tokens": 4000,
            "response_format": {"type": "json_object"},
        }
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        response = self._get_client().post(url, headers=self._headers(), json=payload)
        if response.status_code >= 400 and "response_format" in response.text:
            payload.pop("response_format", None)
            response = self._get_client().post(url, headers=self._headers(), json=payload)
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return self._parse_json_response(content)

    def _system_prompt(self) -> str:
        schema = {
            "category": "contactors|fuses|bms|insulation|sensors|connectors|resistors|can|battery|unknown",
            "memory_id": "target memory file id, e.g. contactors",
            "model": "model name or 待确认",
            "summary": "what this component is",
            "fields": {
                "model": "model name",
                "rated_voltage": "value + unit",
                "rated_current": "value + unit",
                "coil_voltage": "value + unit",
                "power": "value + unit",
                "resistance": "value + unit",
                "communication": "CAN/RS485/etc",
            },
            "pins": [{"pin": "pin name/number", "signal": "signal name", "description": "meaning"}],
            "ratings": {"voltage": "value", "current": "value"},
            "selection_notes": ["engineering selection notes"],
            "open_questions": ["unknowns to confirm"],
            "source_evidence": [{"field": "field name", "quote": "short evidence from source"}],
            "warnings": ["parse warnings"],
            "confidence": 0.0,
        }
        return (
            "你是元器件规格书解析Agent。请根据datasheet_text提取结构化参数，"
            "用于写入电气Agent的memory/components/*.md。只输出合法JSON对象。"
            "不要编造规格书中没有的信息；没有明确依据的字段写 待确认。"
            "source_evidence.quote 每条不超过25个字。\n\n"
            f"输出结构：\n{json.dumps(schema, ensure_ascii=False, indent=2)}"
        )

    def _get_client(self):
        if self.client is None:
            self.client = httpx.Client(timeout=120.0)
        return self.client

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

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

    def _read_document(self, path: Path) -> Dict:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            return {"kind": "pdf", **read_pdf(str(path))}
        if suffix in {".png", ".jpg", ".jpeg", ".bmp", ".webp"}:
            return {"kind": "image", **read_image(str(path))}
        if suffix in {".xlsx", ".xlsm"}:
            result = read_excel(str(path))
            text = self._excel_to_text(result)
            return {"kind": "excel", "text": text, **result}
        if suffix in {".txt", ".md", ".csv"}:
            return {"kind": "text", "path": str(path), "text": path.read_text(encoding="utf-8", errors="ignore"), "error": None}
        return {"kind": "unsupported", "path": str(path), "text": "", "error": f"不支持的文件类型: {suffix}"}

    def _infer_category(self, path: Path, text: str) -> str:
        parts = " ".join(part.lower() for part in path.parts)
        text_lower = text.lower()
        for category, config in self.CATEGORY_MAP.items():
            if category in parts:
                return category
            if any(keyword.lower() in text_lower for keyword in config["keywords"]):
                return category
        return "unknown"

    def _extract_fields(self, text: str, path: Path) -> Dict:
        fields = {
            "model": self._extract_model(text) or self._model_from_filename(path),
            "voltage": self._find_values(text, r"(\d+(?:\.\d+)?)\s*(?:V|伏)"),
            "current": self._find_values(text, r"(\d+(?:\.\d+)?)\s*(?:A|安)"),
            "resistance": self._find_values(text, r"(\d+(?:\.\d+)?)\s*(?:Ω|欧姆|ohm)"),
            "power": self._find_values(text, r"(\d+(?:\.\d+)?)\s*(?:W|瓦)"),
            "can_signals": sorted(set(re.findall(r"CAN(?:IN|OUT|1|2)?[_-]?[HL]", text, re.IGNORECASE))),
            "pins": sorted(set(re.findall(r"\b(?:J\d+|KM\d+-|24V[+-]?|110V[+-]?|BAT[+-]|P[+-]|V[+-]|NC|EG|LD|LV|VC)\b", text, re.IGNORECASE))),
        }
        return {key: value for key, value in fields.items() if value not in (None, [], "")}

    def _extract_model(self, text: str) -> Optional[str]:
        patterns = [
            r"(?:型号|Model|Type)[:：\s]+([A-Za-z0-9][A-Za-z0-9._/-]{2,})",
            r"\b([A-Z]{2,}[A-Za-z0-9._/-]{2,})\b",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    def _model_from_filename(self, path: Path) -> str:
        stem = path.stem
        cleaned = re.sub(r"[_\s]+", "-", stem).strip("-")
        return cleaned or "待确认"

    def _find_values(self, text: str, pattern: str) -> List[float]:
        values = []
        for match in re.finditer(pattern, text, re.IGNORECASE):
            try:
                values.append(float(match.group(1)))
            except ValueError:
                continue
        return values[:10]

    def _excel_to_text(self, result: Dict) -> str:
        parts = []
        for sheet in result.get("sheets", []):
            parts.append(f"[{sheet.get('name', '')}]")
            for row in sheet.get("rows", []):
                parts.append(" ".join(str(cell) for cell in row if cell))
        return "\n".join(parts)

    def _confidence(self, category: str, fields: Dict, content: Dict) -> float:
        score = 0.2
        if category != "unknown":
            score += 0.25
        if fields.get("model"):
            score += 0.2
        if any(key in fields for key in ("voltage", "current", "resistance", "pins", "can_signals")):
            score += 0.2
        if content.get("text"):
            score += 0.15
        if content.get("error"):
            score -= 0.25
        return max(0.0, min(1.0, round(score, 2)))

    def _warnings(self, content: Dict, fields: Dict) -> List[str]:
        warnings = []
        if content.get("error"):
            warnings.append(content["error"])
        if not content.get("text"):
            warnings.append("未提取到文本，需要OCR或人工录入。")
        if not fields.get("model"):
            warnings.append("未识别到型号。")
        return warnings
