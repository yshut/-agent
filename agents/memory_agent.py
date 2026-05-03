"""记忆管理Agent。"""

import json
from pathlib import Path
from typing import Dict, List

from lib.component_memory import ComponentMemory


class MemoryAgent:
    """将规格书解析JSON写入 memory/。"""

    def __init__(self, memory_dir: str = None):
        self.memory = ComponentMemory(memory_dir)

    def apply_datasheet_result(self, result: Dict, dry_run: bool = False) -> Dict:
        """把单个解析结果追加到对应元器件记忆文件。"""
        memory_id = result.get("memory_id") or result.get("category") or "unknown"
        if memory_id == "unknown":
            return {
                "success": False,
                "source": result.get("source"),
                "error": "无法判断记忆目标，请先按类别放入 documents 子目录或补充关键词。",
            }

        note = self._format_note(result)
        if dry_run:
            return {
                "success": True,
                "dry_run": True,
                "target": f"components/{memory_id}.md",
                "note": note,
            }

        self.memory.append_note("components", memory_id, note, source=result.get("source", "datasheet_agent"))
        return {
            "success": True,
            "target": f"components/{memory_id}.md",
            "source": result.get("source"),
        }

    def apply_many(self, results: List[Dict], dry_run: bool = False) -> List[Dict]:
        """批量写入解析结果。"""
        return [self.apply_datasheet_result(result, dry_run=dry_run) for result in results]

    def save_report(self, results: List[Dict], output_path: str) -> str:
        """保存解析JSON报告。"""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        return str(path)

    def _format_note(self, result: Dict) -> str:
        fields = result.get("fields", {})
        structured = result.get("structured", {})
        lines = [
            f"文件：`{result.get('filename', '')}`",
            f"类别：`{result.get('category', '')}`",
            f"型号：`{result.get('model') or fields.get('model') or '待确认'}`",
            f"置信度：`{result.get('confidence', 0)}`",
            "",
            "### 抽取字段",
        ]
        if fields:
            for key, value in fields.items():
                lines.append(f"- `{key}`: {value}")
        else:
            lines.append("- 待确认")

        if structured:
            summary = structured.get("summary")
            if summary:
                lines.extend(["", "### LLM摘要", summary])

            ratings = structured.get("ratings", {})
            if ratings:
                lines.extend(["", "### 额定参数"])
                for key, value in ratings.items():
                    lines.append(f"- `{key}`: {value}")

            pins = structured.get("pins", [])
            if pins:
                lines.extend(["", "### 引脚/端子"])
                for pin in pins:
                    if isinstance(pin, dict):
                        lines.append(
                            f"- `{pin.get('pin', '待确认')}`: "
                            f"{pin.get('signal', '待确认')} - {pin.get('description', '')}"
                        )

            notes = structured.get("selection_notes", [])
            if notes:
                lines.extend(["", "### 选型注意事项"])
                lines.extend(f"- {note}" for note in notes)

            questions = structured.get("open_questions", [])
            if questions:
                lines.extend(["", "### 待确认问题"])
                lines.extend(f"- {question}" for question in questions)

            evidence = structured.get("source_evidence", [])
            if evidence:
                lines.extend(["", "### 来源证据"])
                for item in evidence:
                    if isinstance(item, dict):
                        lines.append(f"- `{item.get('field', '')}`: {item.get('quote', '')}")

        warnings = result.get("warnings", [])
        if warnings:
            lines.extend(["", "### 待确认/警告"])
            for warning in warnings:
                lines.append(f"- {warning}")

        excerpt = result.get("raw_text_excerpt")
        if excerpt:
            lines.extend(["", "### 原文摘录", "```text", excerpt[:800], "```"])
        return "\n".join(lines)
