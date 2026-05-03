"""Xiaoduan-style context retrieval for LLM circuit generation.

The key idea is retrieval by anchors, not dumping full files. A task gets:
- one matching skill document,
- a small set of memory snippets around matched keywords,
- a compact tool-context budget placeholder for future tool traces.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class CircuitContextBuilder:
    """Build bounded context packets for the circuit-design LLM."""

    MEMORY_KEYWORDS = {
        "components/contactors.md": [
            "接触器", "继电器", "直流接触器", "contactor", "relay", "km", "km1", "km2", "km3",
            "主正", "主负", "预充接触器", "外端并联",
        ],
        "components/precharge_resistor.md": ["预充", "预充电阻", "电阻", "resistor", "r1", "限流"],
        "components/battery_pack.md": ["电池", "电池包", "电池簇", "battery", "bat", "bat+", "bat-", "gb1"],
        "components/fuses.md": ["熔断器", "保险", "fuse", "fu", "fu1", "fu2"],
        "components/bms_controller.md": ["bms", "bmu", "主控", "控制板", "继电器驱动", "hvil", "j1", "j2", "j3"],
        "components/current_sensor.md": ["电流传感器", "霍尔", "磁通门", "current sensor", "ct", "ct1"],
        "components/insulation_detector.md": ["绝缘", "绝缘检测", "绝缘仪", "imid", "stid", "hvs", "hvh", "pe"],
        "components/lecu.md": ["lecu", "cmu", "从控", "采样", "单体", "温度采集", "菊花链"],
        "components/connectors.md": ["连接器", "接插件", "端子", "端子排", "connector", "pin", "引脚", "xt"],
        "components/can_bridge.md": ["can网桥", "can桥", "can bridge", "can1", "can2", "canin", "canout"],
        "circuits/bms_hv_box.md": ["高压箱", "配电箱", "bms高压", "高压配电", "主回路", "p+", "p-", "pdu"],
        "circuits/lv_interconnections.md": [
            "low voltage", "lv", "lv_power", "can", "can1", "can2", "canin", "canout",
            "bms", "bmu", "j1", "j2", "j3", "km", "coil", "imd", "ct1", "lecu", "pdu",
            "低压", "互连", "控制", "线圈", "供电", "通信", "通讯", "采样", "绝缘",
            "电流传感器", "CAN网桥", "高压箱",
        ],
        "circuits/precharge_circuit.md": ["预充回路", "预充", "r1", "km3", "母线电容"],
        "standards/wiring_rules.md": ["布线", "走线", "线束", "线号", "规范", "安全", "高压", "低压", "can", "布局"],
    }

    ALWAYS_HINTS = {"circuits/bms_hv_box.md", "standards/wiring_rules.md"}

    def __init__(self, project_root: Path, memory_dir: Optional[Path] = None, skills_dir: Optional[Path] = None):
        self.project_root = Path(project_root)
        self.memory_dir = Path(memory_dir) if memory_dir else self.project_root / "memory"
        self.skills_dir = Path(skills_dir) if skills_dir else self.project_root / "skills"

    def build(
        self,
        query: str,
        memory_budget: int = 3600,
        skill_budget: int = 2200,
        tool_budget: int = 900,
    ) -> Dict:
        keywords = self.extract_keywords(query)
        skill_context, skill_meta = self.retrieve_skill(query, budget=skill_budget)
        memory_context, memory_meta = self.retrieve_memory(query, keywords, budget=memory_budget)
        tool_context = self.build_tool_context([], budget=tool_budget)
        return {
            "keywords": keywords,
            "skill_context": skill_context,
            "skill": skill_meta,
            "memory_context": memory_context,
            "selected_memory": memory_meta,
            "tool_context": tool_context,
            "summary": {
                "skill_chars": len(skill_context),
                "memory_chars": len(memory_context),
                "tool_chars": len(tool_context),
                "memory_files": [item["path"] for item in memory_meta],
            },
        }

    def extract_keywords(self, query: str, limit: int = 10) -> List[str]:
        text = query.lower()
        explicit = []
        for token in re.findall(
            r"km\d+|fu\d+|ct\d+|r\d+|bat\+|bat-|p\+|p-|bmu|bms|lecu|cmu|can\d*|canin|canout|j[123]|imd|pdu|lv_power",
            text,
        ):
            if token not in explicit:
                explicit.append(token)
        chinese = re.findall(r"[\u4e00-\u9fff]{2,6}", query)
        stop = {"以及", "包含", "对应", "两个", "一个", "输出", "功率", "电路", "电动车"}
        for token in chinese:
            if token not in stop and token not in explicit:
                explicit.append(token)
        return explicit[:limit]

    def retrieve_skill(self, query: str, budget: int = 2200) -> Tuple[str, Dict]:
        candidates = []
        for path in self.skills_dir.glob("*/SKILL.md"):
            text = self._read(path)
            if not text:
                continue
            rel = str(path.relative_to(self.project_root)).replace("\\", "/")
            score = self._score_text(rel, text[:1200], query)
            if "电气" in rel or "electrical" in rel.lower():
                score += 12
            candidates.append((score, rel, path, text))
        if not candidates:
            return "", {}
        candidates.sort(key=lambda item: (-item[0], item[1]))
        score, rel, _path, text = candidates[0]
        selected_text = self._compact_text(text, budget)
        selected_rel = rel

        multi_skill = self.skills_dir / "multi-turn-chat" / "SKILL.md"
        if self._needs_multi_turn_context(query) and multi_skill.exists() and "multi-turn-chat" not in rel:
            multi_text = self._read(multi_skill)
            if multi_text:
                multi_budget = max(700, int(budget * 0.42))
                primary_budget = max(800, budget - multi_budget - 80)
                selected_text = (
                    self._compact_text(multi_text, multi_budget)
                    + "\n\n## EXTRA SKILL: "
                    + rel
                    + "\n"
                    + self._compact_text(text, primary_budget)
                )
                selected_rel = f"skills/multi-turn-chat/SKILL.md + {rel}"

        lv_skill = self.skills_dir / "lv-wiring" / "SKILL.md"
        if self._needs_lv_context(query) and lv_skill.exists() and "lv-wiring" not in selected_rel:
            lv_text = self._read(lv_skill)
            if lv_text:
                primary_budget = max(900, int(budget * 0.62))
                lv_budget = max(500, budget - primary_budget - 80)
                selected_text = (
                    self._compact_text(selected_text, primary_budget)
                    + "\n\n## EXTRA SKILL: skills/lv-wiring/SKILL.md\n"
                    + self._compact_text(lv_text, lv_budget)
                )
                selected_rel = f"{selected_rel} + skills/lv-wiring/SKILL.md"

        return selected_text, {"path": selected_rel, "score": score, "chars": len(selected_text)}

    def retrieve_memory(self, query: str, keywords: List[str], budget: int = 3600) -> Tuple[str, List[Dict]]:
        if not self.memory_dir.exists():
            return "memory目录不存在。", []

        scored = []
        for path in self._memory_files():
            rel = str(path.relative_to(self.memory_dir)).replace("\\", "/")
            text = self._read(path)
            if not text or not self._is_useful(text):
                continue
            score = self._score_memory_file(rel, text, query, keywords)
            if score <= 0:
                continue
            if rel.startswith("user/"):
                snippets = [self._compact_text(text, 1400)]
                scored.append({"path": rel, "score": score, "snippets": snippets})
                continue
            snippets = self._snippets(
                text,
                keywords + self._path_keywords(rel),
                per_file=1 if rel.startswith("components/") else 2,
                radius=220 if rel.startswith("components/") else 260,
            )
            if not snippets:
                snippets = [self._compact_text(text, 420)]
            scored.append({"path": rel, "score": score, "snippets": snippets})

        if not scored:
            for rel in self.ALWAYS_HINTS:
                path = self.memory_dir / rel
                text = self._read(path)
                if text:
                    scored.append({"path": rel, "score": 1, "snippets": [self._compact_text(text, 420)]})

        scored.sort(key=lambda item: (-item["score"], item["path"]))
        scored = scored[:8]
        chunks = []
        meta = []
        used = 0
        for item in scored:
            section = f"\n\n## MEMORY SNIPPETS: {item['path']} (score={item['score']})\n"
            section += "\n---\n".join(item["snippets"])
            if used + len(section) > budget:
                remaining = budget - used
                if remaining > 450:
                    section = section[:remaining].rstrip() + "\n[memory truncated]"
                else:
                    break
            chunks.append(section)
            used += len(section)
            meta.append({"path": item["path"], "score": item["score"], "chars": len(section)})
            if used >= budget:
                break
        return ("".join(chunks).strip() or "未找到相关memory片段。"), meta

    def build_tool_context(self, tool_events: List[Dict], budget: int = 900) -> str:
        if not tool_events:
            return "本轮未向LLM注入历史工具结果；工具输出只在需要时摘要化注入。"
        lines = []
        for event in tool_events[-6:]:
            name = event.get("name", "tool")
            ok = "ok" if not event.get("error") else "error"
            summary = str(event.get("summary") or event.get("result") or "")[:220]
            lines.append(f"- {name}: {ok}; {summary}")
        text = "\n".join(lines)
        return self._compact_text(text, budget)

    def _memory_files(self) -> List[Path]:
        paths = []
        index = self.memory_dir / "MEMORY.md"
        if index.exists():
            paths.append(index)
        user_dir = self.memory_dir / "user"
        if user_dir.exists():
            paths.extend(sorted(user_dir.glob("*.md")))
        for dirname in ("components", "circuits", "standards"):
            root = self.memory_dir / dirname
            if root.exists():
                paths.extend(sorted(root.glob("*.md")))
        return paths

    def _score_memory_file(self, rel: str, text: str, query: str, keywords: List[str]) -> int:
        query_lower = query.lower()
        score = 0
        if rel in self.ALWAYS_HINTS:
            score += 3
        if rel.startswith("user/"):
            score += 30
        if rel == "MEMORY.md":
            score += 1
        for kw in self._path_keywords(rel):
            if kw.lower() in query_lower:
                score += 8
        if rel.startswith("components/") and score > 0:
            score += 4
        if rel == "components/bms_controller.md" and any(k in query_lower for k in ("bmu", "bms")):
            score += 10
        if rel == "components/current_sensor.md" and any(k in query_lower for k in ("霍尔", "电流传感器", "ct1")):
            score += 10
        if rel == "components/insulation_detector.md" and any(k in query_lower for k in ("绝缘", "绝缘仪", "绝缘检测")):
            score += 10
        if rel == "components/lecu.md" and any(k in query_lower for k in ("lecu", "cmu", "采样板", "采样")):
            score += 10
        if rel == "circuits/lv_interconnections.md" and self._needs_lv_context(query_lower):
            score += 14
        text_lower = text.lower()
        for kw in keywords:
            if kw and kw.lower() in text_lower:
                score += 2
        return score

    def _needs_lv_context(self, query: str) -> bool:
        text = query.lower()
        markers = (
            "bms", "bmu", "pdu", "km", "can", "j1", "j2", "j3", "imd", "ct1", "lecu",
            "coil", "lv", "lv_power", "low voltage", "canin", "canout", "hvil",
            "低压", "互连", "线圈", "供电", "通信", "通讯", "采样", "绝缘",
            "电流传感器", "高压箱", "接触器", "主控",
        )
        return any(marker in text for marker in markers)

    def _needs_multi_turn_context(self, query: str) -> bool:
        text = query.lower()
        markers = (
            "继续", "修改", "上一版", "上一次", "这里不对", "不对", "修正", "调整",
            "往左", "往右", "上移", "下移", "移动", "补齐", "增加", "删除", "保持",
            "continue", "revise", "modify", "move", "again",
        )
        return any(marker in text for marker in markers)

    def _path_keywords(self, rel: str) -> List[str]:
        return self.MEMORY_KEYWORDS.get(rel, [])

    def _score_text(self, rel: str, text: str, query: str) -> int:
        haystack = f"{rel}\n{text}".lower()
        score = 0
        for kw in self.extract_keywords(query):
            if kw.lower() in haystack:
                score += 2
        return score

    def _snippets(self, text: str, keywords: List[str], per_file: int = 2, radius: int = 260) -> List[str]:
        lowered = text.lower()
        spans = []
        for kw in keywords:
            kw = kw.strip()
            if not kw:
                continue
            pos = lowered.find(kw.lower())
            if pos >= 0:
                start = max(0, pos - radius)
                end = min(len(text), pos + len(kw) + radius)
                spans.append((start, end))
        if not spans:
            return []
        spans.sort()
        snippets = []
        for start, end in spans:
            if snippets and start <= snippets[-1][1]:
                snippets[-1] = (snippets[-1][0], max(snippets[-1][1], end))
            else:
                snippets.append((start, end))
            if len(snippets) >= per_file:
                break
        return [self._clean_snippet(text[start:end]) for start, end in snippets[:per_file]]

    def _clean_snippet(self, text: str) -> str:
        return self._compact_text(text.replace("\r", ""), 620)

    def _compact_text(self, text: str, budget: int) -> str:
        text = re.sub(r"\n{3,}", "\n\n", text.strip())
        lines = []
        used = 0
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("|") and len(line) > 160:
                line = line[:160] + "..."
            if used + len(line) + 1 > budget:
                break
            lines.append(line)
            used += len(line) + 1
        compact = "\n".join(lines).strip()
        if len(compact) > budget:
            compact = compact[:budget].rstrip()
        return compact

    def _is_useful(self, text: str) -> bool:
        if len(text.strip()) < 80:
            return False
        placeholders = ["待录入", "暂无", "todo", "待补充", "示例占位"]
        structural = ["绘图记忆", "拓扑记忆", "典型端子", "典型结构", "参数表", "引脚"]
        if len(text) < 800 and any(item in text for item in placeholders) and not any(item in text for item in structural):
            return False
        return True

    def _read(self, path: Path) -> str:
        if not path.exists() or not path.is_file():
            return ""
        return path.read_text(encoding="utf-8", errors="ignore").strip()
