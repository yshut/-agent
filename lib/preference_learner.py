"""Learn and manage user preferences stored in memory/user/preferences.md."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List


class PreferenceLearner:
    """Extract durable user preference rules from corrective feedback."""

    CORRECTION_PATTERNS = [
        (r"(不要|别|不再).{0,8}电池.{0,8}(图标|符号)", "绘图偏好", "电池不画图标，用矩形端子框标注 `BAT+` / `BAT-`。"),
        (r"电池.{0,12}(端子框|矩形|BAT\+|BAT-)", "绘图偏好", "电池不画图标，用矩形端子框标注 `BAT+` / `BAT-`。"),
        (r"P\+.{0,20}P-.{0,12}(分开|独立|不要合并|不合并)", "绘图偏好", "`P+` 和 `P-` 必须分开独立标注，不合并。"),
        (r"CT1?.{0,10}(放|在).{0,8}(负极|主负|负回路|回流)", "电路拓扑偏好", "`CT1` 默认放主负公共回流：`BAT- -> KM2 -> CT1 -> P-`。"),
        (r"(预充|R1|KM3).{0,20}(采集不到|绕过).{0,12}(电流|CT1)", "电路拓扑偏好", "禁止让预充支路绕过 `CT1`，预充电流也必须被采集。"),
        (r"(低压|CAN|通讯|线圈).{0,16}(不要|别|不).{0,6}(画线|连线)", "绘图偏好", "低压连接、CAN通讯和线圈驱动不画跨组件长线，用引脚互标注，`wire_type=\"pin_annotation\"`。"),
        (r"(低压|CAN|通讯|线圈).{0,16}引脚(号|标注|互标)", "绘图偏好", "低压连接、CAN通讯和线圈驱动不画跨组件长线，用引脚互标注，`wire_type=\"pin_annotation\"`。"),
        (r"(方框|矩形).{0,12}(中文|名称|标注)", "绘图偏好", "无型号元器件用方框 + 中文名称表示。"),
        (r"(简洁|别废话|不要废话|直接结果|直接给结果)", "输出偏好", "回答尽量直接，优先给出结果和验证结论。"),
    ]

    SECTION_TITLES = {
        "绘图偏好": "## 绘图偏好",
        "电路拓扑偏好": "## 电路拓扑偏好",
        "布局偏好": "## 布局偏好",
        "输出偏好": "## 输出偏好",
    }

    def __init__(self, memory_dir: Path | None = None):
        self.memory_dir = Path(memory_dir) if memory_dir else Path(__file__).parent.parent / "memory"
        self.user_dir = self.memory_dir / "user"
        self.preferences_path = self.user_dir / "preferences.md"

    def extract_from_feedback(self, feedback: str) -> List[Dict[str, str]]:
        text = feedback.strip()
        if not text:
            return []
        rules = []
        seen = set()
        for pattern, category, rule in self.CORRECTION_PATTERNS:
            if re.search(pattern, text, flags=re.IGNORECASE):
                key = (category, rule)
                if key not in seen:
                    rules.append({"category": category, "rule": rule, "source": text[:160]})
                    seen.add(key)
        manual = self._extract_explicit_preference(text)
        if manual:
            key = (manual["category"], manual["rule"])
            if key not in seen:
                rules.append(manual)
        return rules

    def list_preferences(self) -> Dict:
        self._ensure_files()
        text = self.preferences_path.read_text(encoding="utf-8", errors="ignore")
        return {
            "path": str(self.preferences_path),
            "content": text,
            "rules": self._parse_rules(text),
        }

    def add_preference(self, rule: str, category: str = "绘图偏好", source: str = "用户手动指定") -> Dict:
        rule = self._normalize_rule(rule)
        if not rule:
            return {"added": False, "rule": "", "reason": "empty"}
        self.save_preferences([{"category": category or "绘图偏好", "rule": rule, "source": source}])
        return {"added": True, "rule": rule, "category": category or "绘图偏好"}

    def delete_preference(self, rule: str) -> Dict:
        self._ensure_files()
        target = self._normalize_rule(rule).lstrip("- ").rstrip("。")
        lines = self.preferences_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        new_lines = []
        removed = False
        for line in lines:
            normalized = self._normalize_rule(line).lstrip("- ").rstrip("。")
            if line.strip().startswith("- ") and normalized == target:
                removed = True
                continue
            new_lines.append(line)
        if removed:
            self.preferences_path.write_text("\n".join(new_lines).rstrip() + "\n", encoding="utf-8")
        return {"removed": removed, "rule": rule}

    def save_preferences(self, new_rules: List[Dict[str, str]]) -> List[Dict[str, str]]:
        self._ensure_files()
        if not new_rules:
            return []
        text = self.preferences_path.read_text(encoding="utf-8", errors="ignore")
        existing = {item["rule"].rstrip("。") for item in self._parse_rules(text)}
        added = []
        for item in new_rules:
            category = item.get("category") or "绘图偏好"
            rule = self._normalize_rule(item.get("rule", ""))
            if not rule or rule.lstrip("- ").rstrip("。") in existing:
                continue
            text = self._insert_rule(text, category, rule)
            existing.add(rule.lstrip("- ").rstrip("。"))
            added.append({"category": category, "rule": rule, "source": item.get("source", "")})
        if added:
            text = self._append_sources(text, added)
            self.preferences_path.write_text(text.rstrip() + "\n", encoding="utf-8")
        return added

    def _ensure_files(self) -> None:
        self.user_dir.mkdir(parents=True, exist_ok=True)
        if not self.preferences_path.exists():
            self.preferences_path.write_text("# 用户偏好记忆\n\n## 绘图偏好\n\n## 来源\n", encoding="utf-8")

    def _parse_rules(self, text: str) -> List[Dict[str, str]]:
        rules = []
        current = ""
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("## "):
                current = stripped[3:]
                continue
            if stripped.startswith("- ") and current and current != "来源":
                rules.append({"category": current, "rule": stripped[2:].strip()})
        return rules

    def _insert_rule(self, text: str, category: str, rule: str) -> str:
        heading = self.SECTION_TITLES.get(category, f"## {category}")
        lines = text.splitlines()
        if heading not in lines:
            insert_at = self._source_heading_index(lines)
            lines[insert_at:insert_at] = ["", heading, ""]
        heading_index = lines.index(heading)
        insert_at = heading_index + 1
        while insert_at < len(lines) and not lines[insert_at].startswith("## "):
            insert_at += 1
        while insert_at > heading_index + 1 and not lines[insert_at - 1].strip():
            insert_at -= 1
        lines.insert(insert_at, f"- {rule}")
        return "\n".join(lines)

    def _append_sources(self, text: str, added: List[Dict[str, str]]) -> str:
        lines = text.splitlines()
        if "## 来源" not in lines:
            lines.extend(["", "## 来源", ""])
        source_index = lines.index("## 来源")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        insert_at = len(lines)
        for index in range(source_index + 1, len(lines)):
            if lines[index].startswith("## "):
                insert_at = index
                break
        source_lines = [
            f"- {timestamp} 自动记录：{item['rule']}（来源：{item.get('source') or '用户反馈'}）"
            for item in added
        ]
        lines[insert_at:insert_at] = source_lines
        return "\n".join(lines)

    def _source_heading_index(self, lines: List[str]) -> int:
        return lines.index("## 来源") if "## 来源" in lines else len(lines)

    def _extract_explicit_preference(self, text: str) -> Dict[str, str] | None:
        match = re.search(r"(记住|偏好|规则)[:：]?\s*(.+)", text)
        if not match:
            return None
        rule = self._normalize_rule(match.group(2))
        if not rule:
            return None
        return {"category": "绘图偏好", "rule": rule, "source": text[:160]}

    def _normalize_rule(self, rule: str) -> str:
        rule = str(rule or "").strip()
        if rule.startswith("- "):
            rule = rule[2:].strip()
        return rule.rstrip("。") + "。" if rule else ""


preference_learner = PreferenceLearner()
