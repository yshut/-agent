"""LLM-driven electrical circuit designer.

The LLM owns circuit intent, topology, component selection and connections.
Renderers only draw the JSON topology produced here.
"""

import json
import os
import re
from pathlib import Path
from typing import Dict, Generator, Iterable, List, Optional

import httpx

from lib.context_manager import CircuitContextBuilder


def load_local_env(env_path: Optional[Path] = None) -> None:
    """Load simple KEY=VALUE pairs from .env without an extra dependency."""
    if env_path is None:
        env_path = Path(__file__).parent.parent / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


class LLMConfigurationError(RuntimeError):
    """Raised when no compatible LLM endpoint is configured."""


class LLMCircuitGenerator:
    """Design circuit topology with an OpenAI-compatible chat API."""

    SUPPORTED_COMPONENT_TYPES = {
        "battery",
        "fuse",
        "contactor",
        "resistor",
        "sensor",
        "motor",
        "msd",
        "charger",
        "bms",
        "bus",
        "node",
        "connector",
        "terminal",
        "ground",
        "pe",
        "insulation_detector",
        "can_bridge",
        "generic",
    }

    SUPPORTED_WIRE_TYPES = {
        "positive",
        "negative",
        "signal",
        "hv_positive",
        "hv_negative",
        "lv_power",
        "can",
        "pin_annotation",
    }

    MEMORY_KEYWORDS = {
        "components/contactors.md": [
            "接触器", "继电器", "contactor", "relay", "km", "km1", "km2", "km3", "km4", "km5",
            "主正", "主负", "预充接触器", "外端并联",
        ],
        "components/precharge_resistor.md": [
            "预充", "预充电阻", "电阻", "resistor", "r1", "100ω", "100欧", "限流",
        ],
        "components/battery_pack.md": [
            "电池", "电池包", "电池簇", "battery", "bat", "bat+", "bat-", "gb1", "pack",
        ],
        "components/fuses.md": [
            "熔断器", "保险", "fuse", "fu", "fu1", "fu2", "保护",
        ],
        "components/bms_controller.md": [
            "bms", "bmu", "主控", "控制板", "j1", "j2", "j3", "hvil", "唤醒", "继电器驱动",
        ],
        "components/connectors.md": [
            "连接器", "接插件", "端子", "端子排", "connector", "pin", "引脚", "j1", "j2", "j3", "xt",
        ],
        "components/current_sensor.md": [
            "电流传感器", "霍尔", "磁通门", "current sensor", "ct", "ct1", "电流检测",
        ],
        "components/insulation_detector.md": [
            "绝缘", "绝缘检测", "绝缘仪", "imid", "stid", "hvs", "hvh", "pe", "外总压检测",
        ],
        "components/lecu.md": [
            "lecu", "cmu", "从控", "采样", "单体", "温度采集", "菊花链",
        ],
        "components/can_bridge.md": [
            "can网桥", "can桥", "can bridge", "can1", "can2", "canin", "canout", "通讯",
        ],
        "circuits/bms_hv_box.md": [
            "高压箱", "配电箱", "bms高压", "高压配电", "主回路", "p+", "p-", "完整bms",
        ],
        "circuits/lv_interconnections.md": [
            "low voltage", "lv", "lv_power", "can", "can1", "can2", "canin", "canout",
            "bms", "bmu", "j1", "j2", "j3", "km", "coil", "imd", "ct1", "lecu", "pdu",
            "低压", "互连", "控制", "线圈", "供电", "通信", "通讯", "采样", "绝缘",
            "电流传感器", "CAN网桥", "高压箱",
        ],
        "circuits/precharge_circuit.md": [
            "预充回路", "预充", "r1", "km3", "上电", "母线电容",
        ],
        "standards/wiring_rules.md": [
            "布线", "走线", "线束", "线号", "规范", "安全", "高压", "低压", "can", "布局",
        ],
    }

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        memory_dir: Optional[str] = None,
    ):
        load_local_env()
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or ""
        self.base_url = base_url or os.environ.get("OPENAI_API_BASE") or os.environ.get("LLM_API_BASE") or "https://api.openai.com/v1"
        self.model = model or os.environ.get("OPENAI_MODEL") or os.environ.get("LLM_MODEL") or "gpt-4o"
        self.memory_dir = Path(memory_dir) if memory_dir else Path(__file__).parent.parent / "memory"
        self.project_root = Path(__file__).parent.parent
        self.context_builder = CircuitContextBuilder(project_root=self.project_root, memory_dir=self.memory_dir)
        self.client = None

    def generate_circuit(
        self,
        description: str,
        existing_components: Optional[List[Dict]] = None,
        memory_context: Optional[str] = None,
        feedback: Optional[str] = None,
    ) -> Dict:
        """Ask the LLM to design a full circuit topology."""
        if not self.api_key:
            raise LLMConfigurationError(
                "未配置 LLM API Key。请设置 OPENAI_API_KEY/LLM_API_KEY，"
                "以及可选 OPENAI_API_BASE/LLM_API_BASE、OPENAI_MODEL/LLM_MODEL。"
            )

        context_packet = self.build_context_packet(description, memory_context)
        prompt = self._build_user_prompt(description, context_packet, existing_components, feedback)
        result = self._call_llm(prompt)
        return self._normalize_circuit(result, description)

    def _call_llm_stream(self, user_prompt: str) -> Dict:
        """Call LLM with streaming. Returns parsed JSON result."""
        client = self._get_client()
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self._system_prompt()},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 6000,
            "stream": True,
        }
        url = f"{self.base_url.rstrip('/')}/chat/completions"

        collected = []

        with client.stream("POST", url, headers=self._headers(), json=payload, timeout=180.0) as response:
            if response.status_code >= 400:
                error_body = ""
                for chunk in response.iter_text():
                    error_body += chunk
                payload.pop("stream", None)
                payload["response_format"] = {"type": "json_object"}
                resp = client.post(url, headers=self._headers(), json=payload)
                if resp.status_code >= 400 and "response_format" in resp.text:
                    payload.pop("response_format", None)
                    resp = client.post(url, headers=self._headers(), json=payload)
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                return self._parse_json_response(content)

            for line in response.iter_lines():
                if not line:
                    continue
                line = line.strip()
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            collected.append(content)
                    except json.JSONDecodeError:
                        continue

        full_content = "".join(collected)
        return self._parse_json_response(full_content)

    def revise_circuit(self, previous_circuit: Dict, feedback: str, description: str = "") -> Dict:
        """Run a second-pass LLM revision based on user feedback."""
        base_description = description or previous_circuit.get("description", "")
        feedback_prompt = (
            "用户要求修改已有电路设计。请在保留合理部分的基础上输出完整新版JSON。\n\n"
            f"原始需求：{base_description}\n\n"
            f"用户反馈：{feedback}\n\n"
            "已有电路JSON：\n"
            f"{json.dumps(previous_circuit, ensure_ascii=False, indent=2)}"
        )
        return self.generate_circuit(feedback_prompt, feedback=feedback)

    def optimize_circuit_with_review(self, previous_circuit: Dict, review: Dict, description: str = "") -> Dict:
        """Revise topology/layout from a vision-model review report."""
        feedback = self._build_vision_feedback(review)
        base_description = description or previous_circuit.get("description", "")
        optimization_prompt = (
            "请根据视觉大模型审图报告优化已有电气图。重点不是重新发明电路，而是在保留正确拓扑的基础上，"
            "修复图形可读性、布局分层、线束交叉、标签遮挡、连接器/引脚表达和高低压区分问题。"
            "必须输出完整的新 JSON，components 中要给出新的 x/y 坐标。\n\n"
            f"原始需求：{base_description}\n\n"
            f"视觉审图反馈：\n{feedback}\n\n"
            "已有电路JSON：\n"
            f"{json.dumps(previous_circuit, ensure_ascii=False, indent=2)}"
        )
        return self.generate_circuit(optimization_prompt, feedback=feedback)

    def _build_vision_feedback(self, review: Dict) -> str:
        if not isinstance(review, dict):
            return str(review)
        parts = []
        if review.get("overall_score") is not None:
            parts.append(f"视觉评分：{review.get('overall_score')}/100")
        if review.get("summary"):
            parts.append(f"总结：{review.get('summary')}")
        for key, title in [
            ("detected_issues", "识别到的问题"),
            ("layout_suggestions", "布局建议"),
            ("wiring_suggestions", "连线建议"),
            ("label_suggestions", "标签建议"),
            ("topology_suggestions", "拓扑建议"),
            ("safety_warnings", "安全风险"),
        ]:
            items = review.get(key) or []
            if items:
                parts.append(f"{title}：{json.dumps(items, ensure_ascii=False)}")
        if review.get("optimization_prompt"):
            parts.append(f"优化指令：{review.get('optimization_prompt')}")
        return "\n".join(parts) or json.dumps(review, ensure_ascii=False)

    def load_memory_context(
        self,
        query: str = "",
        max_chars: int = 9000,
        max_files: int = 7,
        return_metadata: bool = False,
    ):
        """Load only memory files relevant to the user requirement."""
        if not self.memory_dir.exists():
            message = "memory目录不存在，当前没有可用元器件记忆。"
            return (message, []) if return_metadata else message

        candidates = self._memory_candidates()
        scored = []
        for path in candidates:
            text = path.read_text(encoding="utf-8", errors="ignore").strip()
            if not self._is_useful_memory(text):
                continue
            rel = str(path.relative_to(self.memory_dir)).replace("\\", "/")
            score = self._score_memory_file(rel, text, query)
            if score < 5:
                continue
            scored.append({"path": rel, "path_obj": path, "score": score, "text": text})

        if not scored:
            for rel in ("circuits/bms_hv_box.md", "standards/wiring_rules.md"):
                path = self.memory_dir / rel
                if path.exists():
                    text = path.read_text(encoding="utf-8", errors="ignore").strip()
                    if self._is_useful_memory(text):
                        scored.append({"path": rel, "path_obj": path, "score": 1, "text": text})

        scored.sort(key=lambda item: (-item["score"], item["path"]))
        selected = scored[:max_files]

        chunks = []
        metadata = []
        used = 0
        for item in selected:
            text = self._compact_memory_text(item["text"], max_chars=2600)
            section = f"\n\n## MEMORY FILE: {item['path']} (score={item['score']})\n{text}"
            if used + len(section) > max_chars:
                remaining = max_chars - used
                if remaining > 600:
                    section = section[:remaining] + "\n\n[memory truncated]"
                else:
                    break
            chunks.append(section)
            used += len(section)
            metadata.append({"path": item["path"], "score": item["score"], "chars": len(text)})

        if not chunks:
            message = "memory目录存在，但未找到与当前需求相关的有效记忆内容。"
            return (message, []) if return_metadata else message
        memory = "".join(chunks)
        return (memory, metadata) if return_metadata else memory

    def _memory_candidates(self) -> List[Path]:
        paths = []
        index = self.memory_dir / "MEMORY.md"
        if index.exists():
            paths.append(index)
        for dirname in ("components", "circuits", "standards"):
            root = self.memory_dir / dirname
            if root.exists():
                paths.extend(sorted(root.glob("*.md")))
        return paths

    def _is_useful_memory(self, text: str) -> bool:
        if not text or len(text.strip()) < 80:
            return False
        lowered = text.lower()
        placeholder_markers = ["待录入", "暂无", "todo", "待补充", "示例占位"]
        has_structural_memory = any(marker in text for marker in ["## 绘图记忆", "## 拓扑记忆", "## 典型端子", "## 典型结构"])
        if len(text) < 900 and any(marker in lowered for marker in placeholder_markers) and not has_structural_memory:
            return False
        return True

    def _score_memory_file(self, rel_path: str, text: str, query: str) -> int:
        query_text = query.lower()
        score = 0
        if rel_path == "MEMORY.md":
            score += 1
        if rel_path in {"circuits/bms_hv_box.md", "circuits/lv_interconnections.md", "standards/wiring_rules.md"}:
            score += 2

        for configured_path, keywords in self.MEMORY_KEYWORDS.items():
            if rel_path != configured_path:
                continue
            for keyword in keywords:
                kw = keyword.lower()
                if kw and kw in query_text:
                    score += 5
            if score > 0:
                score += 6

        tokens = set(re.findall(r"[A-Za-z]{2,}\d*|\d+[A-Za-z]+|[\u4e00-\u9fff]{2,}", query_text))
        text_lower = text.lower()
        for token in tokens:
            if token in text_lower:
                score += 1
        return score

    def _compact_memory_text(self, text: str, max_chars: int = 2600) -> str:
        lines = []
        skipped_blank = False
        total = 0
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped:
                if skipped_blank:
                    continue
                skipped_blank = True
                lines.append("")
                total += 1
                continue
            skipped_blank = False
            if stripped.startswith("|") and len(stripped) > 180:
                stripped = stripped[:180] + "..."
            lines.append(stripped)
            total += len(stripped) + 1
            if total >= max_chars:
                break
        compact = "\n".join(lines).strip()
        if len(compact) > max_chars:
            compact = compact[:max_chars].rstrip() + "\n[memory file truncated]"
        return compact

    def build_context_packet(self, description: str, memory_context: Optional[str] = None) -> Dict:
        """Build a bounded xiaoduan-style context packet."""
        packet = self.context_builder.build(description)
        if memory_context is not None:
            packet["memory_context"] = memory_context
            packet["selected_memory"] = []
            packet["summary"]["memory_chars"] = len(memory_context)
            packet["summary"]["memory_files"] = []
        return packet

    def _build_user_prompt(
        self,
        description: str,
        context_packet,
        existing_components: Optional[List[Dict]],
        feedback: Optional[str],
    ) -> str:
        if isinstance(context_packet, str):
            context_packet = {
                "skill_context": self.load_skill_context(),
                "memory_context": context_packet,
                "tool_context": "",
                "summary": {"memory_chars": len(context_packet)},
            }
        payload = {
            "user_requirement": description,
            "retrieval_summary": context_packet.get("summary", {}),
            "keywords": context_packet.get("keywords", []),
            "skill_context": context_packet.get("skill_context", ""),
            "memory_context": context_packet.get("memory_context", ""),
            "tool_context": context_packet.get("tool_context", ""),
            "existing_components": existing_components or [],
            "feedback": feedback or "",
            "rendering_canvas": {"width": 1400, "height": 900, "origin": "top-left"},
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    def load_skill_context(self, max_chars: int = 6500) -> str:
        """Load the local electrical-diagram skill rules."""
        skill_path = Path(__file__).parent.parent / "skills" / "electrical-diagram" / "SKILL.md"
        if not skill_path.exists():
            return ""
        text = skill_path.read_text(encoding="utf-8", errors="ignore").strip()
        if len(text) > max_chars:
            text = text[:max_chars].rstrip() + "\n[skill truncated]"
        return text

    def generate_circuit_stream(
        self,
        description: str,
        existing_components: Optional[List[Dict]] = None,
        memory_context: Optional[str] = None,
        feedback: Optional[str] = None,
    ) -> Generator[Dict, None, None]:
        """Stream public progress events while generating a circuit."""
        if not self.api_key:
            raise LLMConfigurationError(
                "未配置 LLM API Key。请设置 OPENAI_API_KEY/LLM_API_KEY，"
                "以及可选 OPENAI_API_BASE/LLM_API_BASE、OPENAI_MODEL/LLM_MODEL。"
            )

        yield {"type": "status", "message": "正在按技能和关键词检索上下文..."}
        context_packet = self.build_context_packet(description, memory_context)
        summary = context_packet.get("summary", {})
        memory_files = summary.get("memory_files", [])
        skill_path = context_packet.get("skill", {}).get("path", "无")
        yield {
            "type": "status",
            "message": (
                f"已选技能：{skill_path}；memory片段 {summary.get('memory_chars', 0)} 字符；"
                f"工具摘要 {summary.get('tool_chars', 0)} 字符"
            ),
        }
        yield {"type": "status", "message": f"正在分析需求：{description[:80]}..."}
        yield {
            "type": "thinking",
            "content": (
                f"用户需求：{description}\n"
                f"关键词：{', '.join(context_packet.get('keywords', [])) or '无'}\n"
                f"技能：{skill_path}\n"
                f"memory片段：{', '.join(memory_files) or '无'}\n"
                f"上下文预算：skill={summary.get('skill_chars', 0)} / "
                f"memory={summary.get('memory_chars', 0)} / tool={summary.get('tool_chars', 0)} 字符"
            ),
        }

        prompt = self._build_user_prompt(description, context_packet, existing_components, feedback)
        yield {"type": "status", "message": "正在调用LLM设计电路拓扑..."}

        try:
            result = self._call_llm_stream(prompt)
        except Exception as exc:
            yield {"type": "status", "message": f"LLM调用失败: {exc}"}
            raise

        yield {"type": "status", "message": "正在解析LLM返回结果..."}
        normalized = self._normalize_circuit(result, description)
        comp_count = len(normalized.get("components", []))
        conn_count = len(normalized.get("connections", []))
        yield {"type": "status", "message": f"设计完成: {comp_count}个元器件, {conn_count}条连接"}
        yield {"type": "result", "data": normalized}

    def _system_prompt(self) -> str:
        return (
            "你是电气原理图拓扑设计Agent。根据 user_requirement、skill_context、"
            "memory_context 和 tool_context 设计电路拓扑、元器件、连接关系和布局。"
            "不要编造memory中没有的具体型号或规格，未知项写“待确认”。"
            "设计时必须遵守memory_context中“用户偏好记忆”和“用户画像”的规则；"
            "如果用户偏好与默认规则冲突，以用户偏好为准。"
            "只输出合法JSON，不要输出Markdown。\n"
            "JSON必须包含这些顶层字段：description, analysis_trace, assumptions, "
            "components, connections, layout, bill_of_materials, validation。\n"
            "components元素必须含 id,type,label,x,y,properties；connections元素必须含 "
            "from,to,wire_type,label,properties，并且from/to必须引用真实component id；"
            "低压供电、线圈驱动、CAN通讯、高压采样和PE连接必须填写from_pin/to_pin。"
            "低压供电、线圈驱动和CAN通讯不要画线，wire_type必须用pin_annotation，label写信号名或用途。"
            "渲染器会把pin_annotation显示为两端元件旁的引脚互标注，例如J2-Pin2 -> IMD VIN (12V供电)。"
            "符号规范必须遵守：电池使用BAT+/BAT-矩形端子框，不画电池图标；P+和P-独立端子标注，不能合并；"
            "接触器使用IEC简化符号（线圈矩形+A1/A2+常开触点）；熔断器使用矩形+单条对角线；"
            "MSD使用手动维修断开开关符号；电流传感器使用圆环穿心母排符号；预充电阻使用锯齿/矩形电阻符号；"
            "PE/车身地使用三横线接地符号；高压母排分支点用实心圆点。"
            "若存在BMS、绝缘仪、电流传感器、CAN网桥或LECU，必须输出对应低压连接："
            "BMS J2-Power_Output(12V/24V)->KM1/KM2/KM3 A1；BMS J2-Power_L1/L2/PWMOut_L1->KM线圈A2；"
            "BMS J2-12V->绝缘检测VIN；BMS J3-CAN1_H/L->绝缘检测CANH/CANL；"
            "BMS J3-CAN2_H/L->电流传感器CANH/CANL；BMS J2-24V->CAN网桥VCC；"
            "BMS J3-CAN->CAN网桥CANIN；LECU CAN->BMS CAN；绝缘检测HV+/HV-->BAT+/BAT-。"
            "CAN、低压供电和线圈电源都用wire_type=pin_annotation，不再用can/lv_power画线；采样/PE可用signal或pin_annotation。"
            "CT1电流传感器必须放在主回路和预充回路共用的公共电流路径；默认放主负公共回流BAT- -> KM2 -> CT1 -> P-。"
            "若CT1放正极，必须位于KM1主正输出与R1预充输出汇合之后、P+之前，禁止让预充支路绕过CT1。"
            "analysis_trace只写可公开摘要，不写隐藏推理链。"
        )

    def generate_from_connection_table(self, description: str, table_result: Dict) -> Dict:
        """Lay out a circuit from an audited Excel-style connection table."""
        prompt = self._build_connection_table_prompt(description, table_result)
        result = self._call_layout_llm(prompt)
        normalized = self._normalize_circuit(result, description)
        normalized.setdefault("source", {})
        normalized["source"]["workflow"] = "connection_table_to_layout"
        normalized["source"]["connection_table"] = table_result.get("filename", "")
        return normalized

    def chat_stream(
        self,
        messages: List[Dict],
        description: str = "",
        max_retries: int = 2,
    ) -> Generator[Dict, None, None]:
        """Generate or revise a circuit from multi-turn chat history."""
        if not self.api_key:
            raise LLMConfigurationError(
                "未配置 LLM API Key。请设置 OPENAI_API_KEY/LLM_API_KEY，"
                "以及可选 OPENAI_API_BASE/LLM_API_BASE、OPENAI_MODEL/LLM_MODEL。"
            )

        prepared = self._prepare_chat_messages(messages)
        prompt_description = description or self._latest_user_text(prepared)
        context_packet = self.build_context_packet(prompt_description)
        context_summary = context_packet.get("summary", {})
        memory_files = context_summary.get("memory_files", [])
        prepared.append({
            "role": "user",
            "content": (
                "本轮选择性检索上下文如下，请按这些memory和skill执行，不要全量臆测：\n"
                + json.dumps(
                    {
                        "keywords": context_packet.get("keywords", []),
                        "retrieval_summary": context_summary,
                        "skill_context": context_packet.get("skill_context", ""),
                        "memory_context": context_packet.get("memory_context", ""),
                        "tool_context": context_packet.get("tool_context", ""),
                    },
                    ensure_ascii=False,
                )
            ),
        })
        yield {
            "type": "status",
            "message": f"已载入多轮上下文：{len(prepared)} 条消息，正在按当前反馈生成新版电气图...",
        }
        yield {
            "type": "thinking",
            "content": (
                f"本轮关键词：{', '.join(context_packet.get('keywords', [])) or '无'}\n"
                f"选中memory：{', '.join(memory_files) or '无'}\n"
                f"上下文预算：skill={context_summary.get('skill_chars', 0)} / "
                f"memory={context_summary.get('memory_chars', 0)} / tool={context_summary.get('tool_chars', 0)} 字符"
            ),
        }

        last_result = {}
        last_issues: List[str] = []
        for attempt in range(max_retries + 1):
            if attempt:
                yield {"type": "status", "message": f"校验未通过，正在自动修正第 {attempt} 次..."}
            raw = self._call_chat_llm(prepared)
            normalized = self._normalize_circuit(raw, prompt_description)
            normalized.setdefault("source", {})
            normalized["source"]["workflow"] = "multi_turn_chat"
            issues = self._validate_circuit(normalized)
            last_result = normalized
            last_issues = issues
            if not issues:
                comp_count = len(normalized.get("components", []))
                conn_count = len(normalized.get("connections", []))
                yield {"type": "status", "message": f"多轮生成完成：{comp_count} 个元器件，{conn_count} 条连接/引脚标注。"}
                yield {"type": "result", "data": normalized}
                return
            if attempt < max_retries:
                prepared.append({"role": "assistant", "content": json.dumps(normalized, ensure_ascii=False)})
                prepared.append({
                    "role": "user",
                    "content": "校验发现这些问题，请只输出修正后的完整JSON，不要解释："
                    + json.dumps(issues, ensure_ascii=False),
                })

        validation = last_result.setdefault("validation", {})
        warnings = self._as_list(validation.get("warnings"))
        validation["warnings"] = warnings + [f"自动校验仍有问题：{issue}" for issue in last_issues]
        yield {"type": "status", "message": "已达到自动修正次数上限，返回最后一版并附带校验警告。"}
        yield {"type": "result", "data": last_result}

    def _prepare_chat_messages(self, messages: List[Dict]) -> List[Dict]:
        prepared = [{
            "role": "system",
            "content": (
                self._system_prompt()
                + "\n你正在执行多轮对话式电气图设计。用户后续的“继续”“这里不对”“把XX移到右边”"
                + "都应基于历史消息和上一版circuit JSON修改，不要丢失仍然正确的拓扑。"
                + "如果历史里包含上一版JSON，优先在该JSON基础上增量修正。"
            ),
        }]
        for item in messages[-18:]:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            if role not in {"user", "assistant", "system"}:
                continue
            content = str(item.get("content") or "").strip()
            if not content:
                continue
            if len(content) > 14000:
                content = content[:14000] + "\n[message truncated]"
            prepared.append({"role": role, "content": content})
        if len(prepared) == 1:
            prepared.append({"role": "user", "content": "请根据当前需求生成电气图JSON。"})
        return prepared

    def _latest_user_text(self, messages: List[Dict]) -> str:
        for item in reversed(messages):
            if item.get("role") == "user":
                return str(item.get("content") or "")
        return ""

    def _validate_circuit(self, circuit_data: Dict) -> List[str]:
        issues = []
        components = circuit_data.get("components") or []
        connections = circuit_data.get("connections") or []
        if not components:
            issues.append("components为空，必须至少包含用户需求中的核心元器件。")
        if len(components) > 1 and not connections:
            issues.append("connections为空，必须输出高压连接和低压引脚标注。")
        component_ids = {str(comp.get("id")) for comp in components if comp.get("id")}
        for index, conn in enumerate(connections, start=1):
            wire_type = conn.get("wire_type")
            if conn.get("from") not in component_ids or conn.get("to") not in component_ids:
                issues.append(f"connections第{index}行引用了不存在的元器件id。")
            if wire_type == "pin_annotation" and (not conn.get("from_pin") or not conn.get("to_pin")):
                issues.append(f"connections第{index}行是pin_annotation，但缺少from_pin或to_pin。")
            if wire_type in {"lv_power", "can"}:
                issues.append(f"connections第{index}行仍使用{wire_type}画低压线，应改为pin_annotation。")
        return issues

    def _build_connection_table_prompt(self, description: str, table_result: Dict) -> str:
        payload = {
            "user_requirement": description,
            "task": "把连接关系表转换为带坐标的components+connections JSON；拓扑已由表格确定，不要重新设计拓扑。",
            "component_list": table_result.get("component_list", []),
            "connection_table": table_result.get("connection_table", []),
            "drawing_rules": table_result.get("drawing_rules", []),
            "context_summary": table_result.get("context_summary", {}),
            "layout_requirements": {
                "canvas": {"width": 1400, "height": 900, "origin": "top-left"},
                "bands": {
                    "hv_positive": "y=120-260，BAT+、KM1、P+汇流点、P+主正链路",
                    "precharge": "y=300-400，KM3、R1预充链路，并到P+汇流点",
                    "control": "y=430-600，BMS、线圈驱动、低压供电",
                    "communication": "y=620-760，CAN、LECU、绝缘仪通讯",
                    "hv_negative": "y=720-820，BAT-、KM2、CT1、P-主负公共回流，默认电流采样位置",
                },
                "symbols": [
                    "BAT+和BAT-必须是两个独立符号。",
                    "P+和P-是终端符号，只标注输出端，不新增未要求的负载方框。",
                    "接触器用contactor类型，由渲染器画线圈矩形+A1/A2+常开触点。",
                    "熔断器用fuse类型，由渲染器画矩形+单条对角线。",
                    "MSD用msd类型，由渲染器画手动维修断开开关符号。",
                    "电流传感器用sensor类型，由渲染器画圆环穿心母排符号。",
                    "预充电阻用resistor类型，由渲染器画锯齿/矩形电阻符号。",
                    "PE/车身地用ground或pe类型，由渲染器画三横线接地符号。",
                    "高压连接点/汇流点用node或bus类型，用实心圆点和粗母排表示。",
                ],
            },
            "output_schema": {
                "description": "string",
                "analysis_trace": {
                    "requirement_understanding": [],
                    "memory_used": [],
                    "design_steps": [],
                    "topology_rationale": [],
                    "layout_rationale": [],
                    "validation_summary": [],
                },
                "assumptions": [],
                "components": [{"id": "string", "type": "string", "label": "string", "x": 0, "y": 0, "properties": {}}],
                "connections": [{"from": "string", "from_pin": "string", "to": "string", "to_pin": "string", "wire_type": "positive|negative|signal|pin_annotation", "label": "string", "properties": {}}],
                "layout": {},
                "bill_of_materials": [],
                "validation": {"warnings": [], "open_questions": []},
            },
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    def _layout_system_prompt(self) -> str:
        return (
            "你是电气原理图布局Agent。输入已经包含元器件清单和连接关系表，"
            "你只负责把表格转换为可渲染的JSON并分配x/y坐标。不要新增拓扑连接，"
            "不要删除连接表中的连接。每一行连接表都必须变成一条connections；"
            "必须逐字保留连接表的源引脚/目标引脚为from_pin/to_pin。"
            "所有connections.from/to必须引用components里的真实id。"
            "BMS、绝缘检测仪、电流传感器、CAN网桥、LECU之间的低压供电、CAN通讯、采样和PE关系不能省略；"
            "CAN、低压供电和线圈电源都用wire_type=pin_annotation，不画低压线，只保留from_pin/to_pin引脚互标注。"
            "符号类型必须便于标准符号库渲染：contactor画线圈+常开触点，fuse画矩形+单条对角线，"
            "sensor画圆环穿心母排，msd画断开开关，resistor画预充电阻，ground/pe画三横线接地，node画实心连接点。"
            "只输出合法JSON，不要输出Markdown。"
        )

    def _call_layout_llm(self, user_prompt: str) -> Dict:
        client = self._get_client()
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self._layout_system_prompt()},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.1,
            "max_tokens": 7000,
            "response_format": {"type": "json_object"},
        }
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        response = client.post(url, headers=self._headers(), json=payload)
        if response.status_code >= 400 and "response_format" in response.text:
            payload.pop("response_format", None)
            response = client.post(url, headers=self._headers(), json=payload)
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return self._parse_json_response(content)

    def _call_chat_llm(self, messages: List[Dict]) -> Dict:
        client = self._get_client()
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 7000,
            "response_format": {"type": "json_object"},
        }
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        response = client.post(url, headers=self._headers(), json=payload)
        if response.status_code >= 400 and "response_format" in response.text:
            payload.pop("response_format", None)
            response = client.post(url, headers=self._headers(), json=payload)
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return self._parse_json_response(content)

    def _call_llm(self, user_prompt: str) -> Dict:
        client = self._get_client()
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self._system_prompt()},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 6000,
            "response_format": {"type": "json_object"},
        }
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        response = client.post(url, headers=self._headers(), json=payload)
        if response.status_code >= 400 and "response_format" in response.text:
            payload.pop("response_format", None)
            response = client.post(url, headers=self._headers(), json=payload)
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return self._parse_json_response(content)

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
        content = self._strip_markdown_json(content)
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", content, re.DOTALL)
            if not match:
                raise
            return json.loads(match.group(0))

    def _strip_markdown_json(self, content: str) -> str:
        text = content.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return text.strip()

    def _normalize_circuit(self, data: Dict, description: str) -> Dict:
        components, id_aliases = self._normalize_components(data.get("components", []))
        component_ids = {component["id"] for component in components}
        connections = self._normalize_connections(data.get("connections", []), component_ids, id_aliases)

        return {
            "description": data.get("description") or description,
            "analysis_trace": self._normalize_analysis_trace(data.get("analysis_trace", {}), data, components, connections),
            "assumptions": self._as_list(data.get("assumptions")),
            "components": components,
            "connections": connections,
            "layout": data.get("layout", {}),
            "bill_of_materials": self._as_list(data.get("bill_of_materials")),
            "validation": data.get("validation", {}),
            "source": {
                "designer": "llm",
                "model": self.model,
                "memory_dir": str(self.memory_dir),
            },
        }

    def _normalize_analysis_trace(self, value, data: Optional[Dict] = None, components: Optional[List[Dict]] = None, connections: Optional[List[Dict]] = None) -> Dict:
        if not isinstance(value, dict):
            value = {}
        data = data or {}
        components = components or []
        connections = connections or []
        normalized = {
            "requirement_understanding": self._as_list(value.get("requirement_understanding")),
            "memory_used": self._as_list(value.get("memory_used")),
            "design_steps": self._as_list(value.get("design_steps")),
            "topology_rationale": self._as_list(value.get("topology_rationale")),
            "layout_rationale": self._as_list(value.get("layout_rationale")),
            "validation_summary": self._as_list(value.get("validation_summary")),
        }
        if not any(normalized.values()):
            normalized = {
                "requirement_understanding": [data.get("description") or "已根据用户输入生成电路拓扑。"],
                "memory_used": ["已读取memory目录；具体型号缺失时标为待确认。"],
                "design_steps": [
                    f"识别并放置 {len(components)} 个元器件。",
                    f"生成 {len(connections)} 条连接关系。",
                    "将高压、低压控制和通讯连接交给渲染器绘制为SVG。",
                ],
                "topology_rationale": [
                    "根据元器件角色和连接类型组织主回路、控制回路和信号回路。"
                ],
                "layout_rationale": [
                    "使用LLM输出的坐标作为布局输入；渲染器只负责绘制，不再决定电路逻辑。"
                ],
                "validation_summary": self._as_list((data.get("validation") or {}).get("warnings")) or ["未返回额外校验警告。"],
            }
        return normalized

    def _normalize_components(self, raw_components: Iterable[Dict]) -> tuple[List[Dict], Dict[str, str]]:
        components = []
        id_aliases = {}
        used_ids = set()
        for index, item in enumerate(raw_components, start=1):
            if not isinstance(item, dict):
                continue
            raw_id = str(item.get("id") or f"component_{index}")
            comp_id = self._safe_id(raw_id, used_ids)
            id_aliases[raw_id] = comp_id
            id_aliases[raw_id.strip()] = comp_id
            id_aliases[comp_id] = comp_id
            comp_type = str(item.get("type") or "generic")
            category_text = str((item.get("properties") or {}).get("category") or item.get("category") or item.get("label") or "")
            if comp_type == "generic":
                if any(key in category_text for key in ("绝缘", "insulation", "IMD", "STID")):
                    comp_type = "insulation_detector"
                elif any(key in category_text for key in ("CAN网桥", "CAN桥", "can bridge", "CAN通讯模块")):
                    comp_type = "can_bridge"
                elif any(key in category_text for key in ("BMS", "BMU", "主控")):
                    comp_type = "bms"
            if comp_type not in self.SUPPORTED_COMPONENT_TYPES:
                comp_type = "generic"
            components.append({
                "id": comp_id,
                "type": comp_type,
                "label": str(item.get("label") or comp_id),
                "x": self._bounded_number(item.get("x"), 80, 1320, 120 + index * 80),
                "y": self._bounded_number(item.get("y"), 70, 830, 160 + (index % 6) * 80),
                "properties": item.get("properties") if isinstance(item.get("properties"), dict) else {},
            })
        return components, id_aliases

    def _normalize_connections(self, raw_connections: Iterable[Dict], component_ids: set, id_aliases: Optional[Dict[str, str]] = None) -> List[Dict]:
        connections = []
        id_aliases = id_aliases or {}
        for index, item in enumerate(raw_connections, start=1):
            if not isinstance(item, dict):
                continue
            from_id = self._resolve_component_id(str(item.get("from") or ""), id_aliases)
            to_id = self._resolve_component_id(str(item.get("to") or ""), id_aliases)
            if from_id not in component_ids or to_id not in component_ids or from_id == to_id:
                continue
            wire_type = str(item.get("wire_type") or "signal")
            if wire_type in {"hv_positive", "高压正", "主正", "预充", "正极"}:
                wire_type = "positive"
            elif wire_type in {"hv_negative", "高压负", "主负", "负极"}:
                wire_type = "negative"
            elif wire_type in {"低压供电", "低压供电24V", "低压供电5V", "低边驱动", "供电", "lv"}:
                wire_type = "pin_annotation"
            elif wire_type.lower() in {"can", "canbus", "通讯"} or "can" in wire_type.lower():
                wire_type = "pin_annotation"
            elif wire_type.lower() in {"pin_annotation", "annotation", "pin", "引脚标注", "引脚互标"}:
                wire_type = "pin_annotation"
            elif wire_type in {"高压采样", "信号地", "采样", "信号"}:
                wire_type = "signal"
            elif wire_type not in self.SUPPORTED_WIRE_TYPES:
                wire_type = "signal"
            connections.append({
                "id": str(item.get("id") or f"wire_{index}"),
                "from": from_id,
                "from_pin": str(item.get("from_pin") or ""),
                "to": to_id,
                "to_pin": str(item.get("to_pin") or ""),
                "wire_type": wire_type,
                "label": str(item.get("label") or ""),
                "properties": item.get("properties") if isinstance(item.get("properties"), dict) else {},
            })
        return connections

    def _safe_id(self, value: str, used_ids: set) -> str:
        safe = re.sub(r"[^A-Za-z0-9_+\-]+", "_", value.strip()).strip("_") or "component"
        candidate = safe
        suffix = 2
        while candidate in used_ids:
            candidate = f"{safe}_{suffix}"
            suffix += 1
        used_ids.add(candidate)
        return candidate

    def _resolve_component_id(self, value: str, aliases: Dict[str, str]) -> str:
        raw = value.strip()
        if raw in aliases:
            return aliases[raw]
        safe = re.sub(r"[^A-Za-z0-9_+\-]+", "_", raw).strip("_")
        return aliases.get(safe, safe)

    def _bounded_number(self, value, minimum: float, maximum: float, fallback: float) -> float:
        try:
            number = float(value)
        except (TypeError, ValueError):
            number = float(fallback)
        return round(max(minimum, min(maximum, number)), 2)

    def _as_list(self, value) -> List:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        return [value]


llm_generator = LLMCircuitGenerator()


if __name__ == "__main__":
    generator = LLMCircuitGenerator()
    print(generator.load_memory_context(max_chars=2000))
