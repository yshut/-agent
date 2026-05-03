"""Generate Excel connection tables from user requirements and memory snippets."""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from lib.context_manager import CircuitContextBuilder


class ConnectionTableGenerator:
    """Rule-backed first-pass topology table generator.

    This module intentionally produces an auditable Excel interface before the
    drawing LLM lays the schematic out.
    """

    def __init__(self, project_root: Optional[Path] = None, output_dir: Optional[Path] = None):
        self.project_root = Path(project_root) if project_root else Path(__file__).parent.parent
        self.output_dir = Path(output_dir) if output_dir else self.project_root / "output"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.context_builder = CircuitContextBuilder(project_root=self.project_root)

    def generate(self, description: str, output_path: Optional[Path] = None) -> Dict:
        context = self.context_builder.build(description)
        self._force_connection_table_skill(context)
        components = self._build_components(description)
        connections = self._build_connections(description, components)
        rules = self._drawing_rules(description)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = output_path or self.output_dir / f"connection_table_{timestamp}.xlsx"
        self.write_excel(path, components, connections, rules, description, context)
        return {
            "success": True,
            "filename": path.name,
            "path": str(path),
            "component_list": components,
            "connection_table": connections,
            "drawing_rules": rules,
            "context_summary": context.get("summary", {}),
            "selected_memory": context.get("selected_memory", []),
        }

    def _force_connection_table_skill(self, context: Dict) -> None:
        """Use the connection-table skill as the explicit procedure for this tool."""
        skill_path = self.project_root / "skills" / "connection-table" / "SKILL.md"
        if not skill_path.exists():
            return
        text = skill_path.read_text(encoding="utf-8", errors="ignore").strip()
        skill_context = text[:2200]
        lv_skill = self.project_root / "skills" / "lv-wiring" / "SKILL.md"
        if lv_skill.exists():
            lv_text = lv_skill.read_text(encoding="utf-8", errors="ignore").strip()
            if lv_text:
                skill_context += "\n\n## EXTRA SKILL: skills/lv-wiring/SKILL.md\n" + lv_text[:1400]
        context["skill_context"] = skill_context
        context["skill"] = {
            "path": "skills/connection-table/SKILL.md + skills/lv-wiring/SKILL.md",
            "score": 999,
            "chars": len(skill_context),
        }
        summary = context.setdefault("summary", {})
        summary["skill_chars"] = len(skill_context)
        summary["skill_path"] = "skills/connection-table/SKILL.md + skills/lv-wiring/SKILL.md"

    def write_excel(
        self,
        path: Path,
        components: List[Dict],
        connections: List[Dict],
        rules: List[str],
        description: str,
        context: Dict,
    ) -> None:
        try:
            import openpyxl  # type: ignore
            from openpyxl.styles import Alignment, Font, PatternFill
            from openpyxl.utils import get_column_letter
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(f"未安装openpyxl，无法写Excel: {exc}") from exc

        workbook = openpyxl.Workbook()
        ws1 = workbook.active
        ws1.title = "元器件清单"
        headers1 = ["位号", "产品名称", "型号", "类型", "引脚数", "来源", "备注"]
        ws1.append(headers1)
        for item in components:
            ws1.append([
                item.get("id", ""),
                item.get("name", ""),
                item.get("model", ""),
                item.get("category", ""),
                item.get("pins", ""),
                item.get("source", ""),
                item.get("notes", ""),
            ])

        ws2 = workbook.create_sheet("连接关系表")
        headers2 = ["序号", "源器件", "源引脚", "目标器件", "目标引脚", "线类型", "信号名", "说明"]
        ws2.append(headers2)
        for row in connections:
            ws2.append([
                row.get("index", ""),
                row.get("from", ""),
                row.get("from_pin", ""),
                row.get("to", ""),
                row.get("to_pin", ""),
                row.get("wire_type", ""),
                row.get("label", ""),
                row.get("description", ""),
            ])

        ws3 = workbook.create_sheet("绘图规则")
        ws3.append(["规则编号", "规则内容"])
        for idx, rule in enumerate(rules, start=1):
            ws3.append([f"R{idx}", rule])
        ws3.append([])
        ws3.append(["用户需求", description])
        ws3.append(["上下文摘要", str(context.get("summary", {}))])

        for sheet in workbook.worksheets:
            self._format_sheet(sheet, get_column_letter, Alignment, Font, PatternFill)

        path.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(str(path))

    def _format_sheet(self, sheet, get_column_letter, Alignment, Font, PatternFill) -> None:
        header_fill = PatternFill("solid", fgColor="1F4E78")
        header_font = Font(color="FFFFFF", bold=True)
        for cell in sheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        widths = {}
        for row in sheet.iter_rows():
            for cell in row:
                value = "" if cell.value is None else str(cell.value)
                widths[cell.column] = max(widths.get(cell.column, 10), min(max(len(value) + 2, 10), 34))
                cell.alignment = Alignment(vertical="center", wrap_text=True)
        for col_idx, width in widths.items():
            sheet.column_dimensions[get_column_letter(col_idx)].width = width
        sheet.freeze_panes = "A2"

    def _build_components(self, description: str) -> List[Dict]:
        text = description.lower()
        items = [
            self._component("BAT+", "电池包正极", "待确认", "高压电源", "1", "memory", "独立正极符号"),
            self._component("BAT-", "电池包负极", "待确认", "高压电源", "1", "memory", "独立负极符号"),
            self._component("KM1", "主正接触器", "待确认", "直流接触器", "4(A1/A2/1/2)", "memory", ""),
            self._component("KM2", "主负接触器", "待确认", "直流接触器", "4(A1/A2/1/2)", "memory", ""),
            self._component("KM3", "预充接触器", "待确认", "直流接触器", "4(A1/A2/1/2)", "memory", ""),
            self._component("R1", "预充电阻", "待确认", "电阻", "2", "memory", ""),
            self._component("P+", "正极输出端子", "-", "终端", "1", "用户需求", "功率输出P+"),
            self._component("P-", "负极输出端子", "-", "终端", "1", "用户需求", "功率输出P-"),
        ]
        if any(key in text for key in ["ct1", "霍尔", "电流传感器", "电流"]):
            items.append(self._component("CT1", "电流传感器", "CHCS-CAB-500A", "CAN传感器", "4(VCC/GND/CANH/CANL)", "memory", "来自current_sensor.md"))
        if any(key in text for key in ["绝缘", "绝缘仪", "imd", "u3"]):
            items.append(self._component("U3", "绝缘检测仪", "STID-HVS5", "绝缘检测", "8+6+2", "memory", "型号需按项目确认"))
        if any(key in text for key in ["bmu", "bms", "主控"]):
            items.append(self._component("BMS", "主控板", "BMU_4.6.0", "BMS主控", "J1+J2+J3", "memory", "接口定义来自BMU Excel记忆"))
        if any(key in text for key in ["lecu", "cmu", "采样板"]):
            items.append(self._component("LECU", "LECU采样板", "JG_BMS_G2.0_CMU(36S)_V3", "电池采样", "待确认", "memory", "用户明确要求包含"))
        if any(key in text for key in ["can网桥", "can桥", "can bridge", "网桥"]):
            items.append(self._component("CANBR", "CAN网桥", "待确认", "CAN通讯模块", "VCC/GND/CANIN/CANOUT", "memory", "用户明确要求包含"))
        return items

    def _build_connections(self, description: str, components: List[Dict]) -> List[Dict]:
        ids = {item["id"] for item in components}
        rows: List[Dict] = []

        def add(src, src_pin, dst, dst_pin, wire, label, desc):
            if src in ids and dst in ids:
                rows.append({
                    "index": len(rows) + 1,
                    "from": src,
                    "from_pin": src_pin,
                    "to": dst,
                    "to_pin": dst_pin,
                    "wire_type": wire,
                    "label": label,
                    "description": desc,
                })

        add("BAT+", "+", "KM1", "端子1", "高压正", "HV+", "主正触点输入")
        add("KM1", "端子2", "P+", "+", "高压正", "HV+", "主正触点输出到P+公共汇流点")
        add("BAT-", "-", "KM2", "端子1", "高压负", "HV-", "主负触点输入")
        add("KM2", "端子2", "CT1" if "CT1" in ids else "P-", "输入-" if "CT1" in ids else "-", "高压负", "HV-", "主负输出到公共电流采样点")
        add("CT1", "输出-", "P-", "-", "高压负", "P-", "电流传感器位于主负公共回流，覆盖主回路和预充电流")
        add("BAT+", "+", "KM3", "端子1", "高压正", "预充输入", "预充触点输入")
        add("KM3", "端子2", "R1", "端子1", "高压正", "预充中间", "预充触点输出到电阻")
        add("R1", "端子2", "P+", "+", "高压正", "预充输出", "预充电阻输出并联到P+公共汇流点，回流经过CT1")

        if "BMS" in ids:
            add("BMS", "J2-Power_Output", "KM1", "A1", "pin_annotation", "KM1线圈+", "BMS驱动主正接触器，引脚互标注不画线")
            add("BMS", "J2-Power_L1", "KM1", "A2", "pin_annotation", "KM1线圈-", "BMS低边驱动回路，引脚互标注不画线")
            add("BMS", "J2-Power_Output", "KM2", "A1", "pin_annotation", "KM2线圈+", "BMS驱动主负接触器，引脚互标注不画线")
            add("BMS", "J2-Power_L2", "KM2", "A2", "pin_annotation", "KM2线圈-", "BMS低边驱动回路，引脚互标注不画线")
            add("BMS", "J2-Power_Output", "KM3", "A1", "pin_annotation", "KM3线圈+", "BMS驱动预充接触器，引脚互标注不画线")
            add("BMS", "J2-PWMOut_L1", "KM3", "A2", "pin_annotation", "KM3线圈-", "BMS低边驱动回路，引脚互标注不画线")
            add("BMS", "J1-HVB+", "BAT+", "+", "高压采样", "HVB+", "BMU高压采样正")
            add("BMS", "J1-HVB-", "BAT-", "-", "高压采样", "HVB-", "BMU高压采样负")
        if "CT1" in ids and "BMS" in ids:
            add("CT1", "D-VCC", "BMS", "J2-5V", "pin_annotation", "5V", "电流传感器供电，引脚互标注不画线")
            add("CT1", "C-GND", "BMS", "J2-GND", "pin_annotation", "GND", "电流传感器地，引脚互标注不画线")
            add("CT1", "B-CANH", "BMS", "J3-CAN2_H", "pin_annotation", "CAN_H", "电流传感器CAN通讯，引脚互标注不画线")
            add("CT1", "A-CANL", "BMS", "J3-CAN2_L", "pin_annotation", "CAN_L", "电流传感器CAN通讯，引脚互标注不画线")
        if "U3" in ids and "BMS" in ids:
            add("U3", "VIN", "BMS", "J2-12V", "pin_annotation", "12V", "绝缘检测仪供电，引脚互标注不画线")
            add("U3", "CANH", "BMS", "J3-CAN1_H", "pin_annotation", "CAN1_H", "绝缘检测仪CAN通讯，引脚互标注不画线")
            add("U3", "CANL", "BMS", "J3-CAN1_L", "pin_annotation", "CAN1_L", "绝缘检测仪CAN通讯，引脚互标注不画线")
        if "U3" in ids:
            add("U3", "BAT+", "BAT+", "+", "高压采样", "HVB+", "绝缘检测高压采样正")
            add("U3", "BAT-", "BAT-", "-", "高压采样", "HVB-", "绝缘检测高压采样负")
            rows.append({
                "index": len(rows) + 1,
                "from": "U3",
                "from_pin": "KE",
                "to": "PE",
                "to_pin": "车身/机壳",
                "wire_type": "pin_annotation",
                "label": "PE",
                "description": "绝缘检测参考地，PE端子需在图中标注",
            })
        if "LECU" in ids and "BMS" in ids:
            add("LECU", "CANH/菊花链+", "BMS", "J3-CAN3_H", "pin_annotation", "LECU_CAN_H", "采样板通讯，引脚互标注不画线")
            add("LECU", "CANL/菊花链-", "BMS", "J3-CAN3_L", "pin_annotation", "LECU_CAN_L", "采样板通讯，引脚互标注不画线")
        if "CANBR" in ids and "BMS" in ids:
            add("BMS", "J2-24V", "CANBR", "VCC", "pin_annotation", "CANBR_VCC", "CAN网桥供电，引脚互标注不画线")
            add("BMS", "J2-GND", "CANBR", "GND", "pin_annotation", "CANBR_GND", "CAN网桥地，引脚互标注不画线")
            add("BMS", "J3-CAN_H", "CANBR", "CANIN_H", "pin_annotation", "CANIN_H", "BMS到CAN网桥输入H，引脚互标注不画线")
            add("BMS", "J3-CAN_L", "CANBR", "CANIN_L", "pin_annotation", "CANIN_L", "BMS到CAN网桥输入L，引脚互标注不画线")
        return rows

    def _drawing_rules(self, description: str) -> List[str]:
        return [
            "电池必须画成两个独立符号：BAT+（上）和BAT-（下），标注+和-。",
            "KM1/KM2触点画在高压层，线圈画在控制层。",
            "预充回路（KM3+R1）画在主正链路附近，并联到P+公共汇流点，预充回流必须经过CT1。",
            "CT1默认画在主负公共回流（KM2与P-之间）；若画在正极，必须放在KM1/R1汇流点与P+之间。",
            "P+/P-为终端符号，只标注输出对象，不画无需求的电机控制器方框。",
            "CAN通讯线画在通讯层，用绿色或细线表示。",
            "低压供电和低边驱动画在控制层，用蓝色或细线表示。",
            "高压正极线用红色粗线，高压负极线用深色/蓝色粗线。",
            "memory中没有具体型号的元器件用方框+中文标注，型号写待确认。",
        ]

    def _component(self, cid, name, model, category, pins, source, notes) -> Dict:
        return {
            "id": cid,
            "name": name,
            "model": model,
            "category": category,
            "pins": pins,
            "source": source,
            "notes": notes,
        }


connection_table_generator = ConnectionTableGenerator()
