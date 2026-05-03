"""
QElectroTech project generator.

Converts the agent's circuit_data JSON into a self-contained .qet XML project.
The generated project embeds a small IEC-style symbol set so it does not depend
on the user's local QElectroTech collection.
"""

import html
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


TerminalSpec = Tuple[str, float, float, str]


class QElectroTechGenerator:
    """Generate QElectroTech .qet files from circuit_data."""

    def __init__(self, output_dir: Optional[str] = None):
        if output_dir is None:
            output_dir = str(Path(__file__).parent.parent / "output")
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self._terminal_id = 1

    def generate(self, circuit_data: Dict, title: str = "", filename: Optional[str] = None) -> str:
        """Persist a .qet project and return the file path."""
        self._terminal_id = 1
        title = title or circuit_data.get("description") or "电气原理图"
        xml_text = self.to_xml(circuit_data, title=title)
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            filename = f"qet_diagram_{timestamp}.qet"
        elif not filename.lower().endswith(".qet"):
            filename = f"{Path(filename).stem}.qet"
        path = os.path.join(self.output_dir, Path(filename).name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(xml_text)
        return path

    def to_xml(self, circuit_data: Dict, title: str = "电气原理图") -> str:
        """Build a self-contained QElectroTech project XML string."""
        components = list(circuit_data.get("components") or [])
        connections = list(circuit_data.get("connections") or [])
        comp_map = {str(comp.get("id")): comp for comp in components if comp.get("id")}

        project = ET.Element("project", {
            "version": "0.80",
            "title": str(title),
        })
        self._add_new_diagrams_defaults(project)
        diagram = ET.SubElement(project, "diagram", {
            "title": str(title),
            "author": "电气agent",
            "date": datetime.now().strftime("%Y%m%d"),
            "filename": "",
            "folio": "%id/%total",
            "cols": "17",
            "colsize": "80",
            "rows": "11",
            "rowsize": "80",
            "height": "880",
            "displayrows": "true",
            "displaycols": "true",
        })
        ET.SubElement(diagram, "defaultconductor", {"type": "simple"})
        elements_el = ET.SubElement(diagram, "elements")
        conductors_el = ET.SubElement(diagram, "conductors")
        inputs_el = ET.SubElement(diagram, "inputs")

        placed_terminals: Dict[Tuple[str, str], int] = {}
        for comp in components:
            comp_id = str(comp.get("id") or "")
            comp_type = self._component_type(comp)
            x = self._num(comp.get("x"), 100)
            y = self._num(comp.get("y"), 100)
            label = str(comp.get("label") or comp_id or comp_type)
            symbol_path = f"embed://codex/{comp_type}.elmt"
            element = ET.SubElement(elements_el, "element", {
                "id": self._qet_id(comp_id),
                "x": self._fmt(x),
                "y": self._fmt(y),
                "type": symbol_path,
                "orientation": "1",
            })
            terminals_el = ET.SubElement(element, "terminals")
            for key, tx, ty, orient in self._terminal_specs(comp_type):
                terminal_id = self._next_terminal_id()
                placed_terminals[(comp_id, key)] = terminal_id
                ET.SubElement(terminals_el, "terminal", {
                    "id": str(terminal_id),
                    "x": self._fmt(tx),
                    "y": self._fmt(ty),
                    "orientation": orient,
                })
            inputs = ET.SubElement(element, "inputs")
            ET.SubElement(inputs, "input", {
                "x": "0",
                "y": "34",
                "text": label,
            })

        self._add_conductors(conductors_el, connections, comp_map, placed_terminals)
        self._add_pin_annotations(inputs_el, connections, comp_map)
        self._add_free_text(inputs_el, 50, 35, f"QElectroTech工程 - {title}")
        self._add_free_text(inputs_el, 50, 55, "由电气agent从 circuit_data JSON 自动导出")
        self._add_embedded_collection(project)

        ET.indent(project, space="  ")
        return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(project, encoding="unicode")

    def _add_new_diagrams_defaults(self, project: ET.Element) -> None:
        newdiagrams = ET.SubElement(project, "newdiagrams")
        ET.SubElement(newdiagrams, "border", {
            "cols": "17",
            "colsize": "80",
            "rows": "11",
            "rowsize": "80",
            "height": "880",
            "displayrows": "true",
            "displaycols": "true",
        })
        ET.SubElement(newdiagrams, "inset", {
            "title": "",
            "author": "电气agent",
            "date": "now",
            "filename": "",
            "folio": "%id/%total",
        })
        ET.SubElement(newdiagrams, "conductors", {"type": "simple"})

    def _add_conductors(
        self,
        conductors_el: ET.Element,
        connections: Iterable[Dict],
        comp_map: Dict[str, Dict],
        placed_terminals: Dict[Tuple[str, str], int],
    ) -> None:
        for conn in connections:
            wire_type = str(conn.get("wire_type") or "signal")
            if wire_type == "pin_annotation":
                continue
            from_id = str(conn.get("from") or "")
            to_id = str(conn.get("to") or "")
            from_comp = comp_map.get(from_id)
            to_comp = comp_map.get(to_id)
            if not from_comp or not to_comp:
                continue
            from_key = self._terminal_key(from_comp, conn.get("from_pin"), "out")
            to_key = self._terminal_key(to_comp, conn.get("to_pin"), "in")
            t1 = placed_terminals.get((from_id, from_key)) or placed_terminals.get((from_id, "PIN"))
            t2 = placed_terminals.get((to_id, to_key)) or placed_terminals.get((to_id, "PIN"))
            if not t1 or not t2:
                continue
            attrs = {
                "terminal1": str(t1),
                "terminal2": str(t2),
                "type": "simple",
            }
            label = str(conn.get("label") or "")
            if label:
                attrs["num"] = label
                attrs["type"] = "multi"
            conductor = ET.SubElement(conductors_el, "conductor", attrs)
            # Keep routing light; QElectroTech can recompute the path interactively.
            if wire_type in {"positive", "negative"}:
                ET.SubElement(conductor, "segment", {
                    "orientation": "horizontal",
                    "length": "40",
                })

    def _add_pin_annotations(self, inputs_el: ET.Element, connections: Iterable[Dict], comp_map: Dict[str, Dict]) -> None:
        counts: Dict[str, int] = {}
        for conn in connections:
            if str(conn.get("wire_type") or "") != "pin_annotation":
                continue
            from_id = str(conn.get("from") or "")
            to_id = str(conn.get("to") or "")
            from_comp = comp_map.get(from_id)
            to_comp = comp_map.get(to_id)
            if not from_comp or not to_comp:
                continue
            from_pin = str(conn.get("from_pin") or "?")
            to_pin = str(conn.get("to_pin") or "?")
            label = str(conn.get("label") or "")
            target_label = str(to_comp.get("label") or to_id)
            source_label = str(from_comp.get("label") or from_id)
            suffix = f" ({label})" if label else ""
            from_text = f"{from_pin} -> {target_label} {to_pin}{suffix}"
            to_text = f"{to_pin} <- {source_label} {from_pin}{suffix}"
            self._add_component_side_text(inputs_el, from_comp, from_text, counts, "out")
            self._add_component_side_text(inputs_el, to_comp, to_text, counts, "in")

    def _add_component_side_text(self, inputs_el: ET.Element, comp: Dict, text: str, counts: Dict[str, int], side: str) -> None:
        comp_id = str(comp.get("id") or "")
        idx = counts.get(comp_id, 0)
        counts[comp_id] = idx + 1
        comp_type = self._component_type(comp)
        x = self._num(comp.get("x"), 0)
        y = self._num(comp.get("y"), 0)
        width, height = self._component_size(comp_type)
        text_x = x + width / 2 + 14 if side == "out" else x - width / 2 - 210
        text_y = y - height / 2 + 14 + idx * 14
        if idx >= 8:
            text_y = y + height / 2 + 18 + (idx - 8) * 14
        self._add_free_text(inputs_el, text_x, text_y, text)

    def _add_free_text(self, inputs_el: ET.Element, x: float, y: float, text: str) -> None:
        ET.SubElement(inputs_el, "input", {
            "x": self._fmt(x),
            "y": self._fmt(y),
            "text": str(text).replace("\n", "&#xa;"),
        })

    def _add_embedded_collection(self, project: ET.Element) -> None:
        collection = ET.SubElement(project, "collection")
        category = ET.SubElement(collection, "category", {"name": "codex"})
        names = ET.SubElement(category, "names")
        ET.SubElement(names, "name", {"lang": "zh"}).text = "电气agent符号"
        ET.SubElement(names, "name", {"lang": "en"}).text = "Codex electrical symbols"
        for comp_type in [
            "battery",
            "terminal",
            "fuse",
            "contactor",
            "resistor",
            "sensor",
            "msd",
            "bms",
            "insulation_detector",
            "can_bridge",
            "connector",
            "ground",
            "bus",
            "node",
            "generic",
            "motor",
            "charger",
        ]:
            element = ET.SubElement(category, "element", {"name": f"{comp_type}.elmt"})
            element.append(self._definition(comp_type))

    def _definition(self, comp_type: str) -> ET.Element:
        width, height = self._component_size(comp_type)
        definition = ET.Element("definition", {
            "type": "element",
            "width": self._fmt(width),
            "height": self._fmt(height),
            "hotspot_x": self._fmt(width / 2),
            "hotspot_y": self._fmt(height / 2),
            "orientation": "dyyy",
        })
        names = ET.SubElement(definition, "names")
        ET.SubElement(names, "name", {"lang": "zh"}).text = self._symbol_name(comp_type)
        ET.SubElement(names, "name", {"lang": "en"}).text = comp_type
        desc = ET.SubElement(definition, "description")
        self._draw_symbol(desc, comp_type)
        for _key, x, y, orient in self._terminal_specs(comp_type):
            ET.SubElement(desc, "terminal", {
                "x": self._fmt(x),
                "y": self._fmt(y),
                "orientation": orient,
            })
        ET.SubElement(desc, "input", {
            "x": "0",
            "y": "34",
            "text": "",
        })
        return definition

    def _draw_symbol(self, desc: ET.Element, comp_type: str) -> None:
        style = "line-style:normal;line-weight:normal;filling:none;color:black"
        fill_white = "line-style:normal;line-weight:normal;filling:white;color:black"
        if comp_type in {"battery", "terminal"}:
            ET.SubElement(desc, "rect", {"x": "-35", "y": "-14", "width": "70", "height": "28", "style": fill_white})
            ET.SubElement(desc, "line", {"x1": "-45", "y1": "0", "x2": "45", "y2": "0", "style": style})
        elif comp_type == "fuse":
            ET.SubElement(desc, "rect", {"x": "-25", "y": "-8", "width": "50", "height": "16", "style": fill_white})
            ET.SubElement(desc, "line", {"x1": "-18", "y1": "-5", "x2": "18", "y2": "5", "style": style})
            ET.SubElement(desc, "line", {"x1": "-40", "y1": "0", "x2": "-25", "y2": "0", "style": style})
            ET.SubElement(desc, "line", {"x1": "25", "y1": "0", "x2": "40", "y2": "0", "style": style})
        elif comp_type == "contactor":
            ET.SubElement(desc, "rect", {"x": "-12", "y": "-40", "width": "24", "height": "14", "style": fill_white})
            ET.SubElement(desc, "text", {"x": "-12", "y": "-42", "size": "6", "text": "A1 A2"})
            ET.SubElement(desc, "line", {"x1": "-20", "y1": "-20", "x2": "-20", "y2": "20", "style": style})
            ET.SubElement(desc, "line", {"x1": "20", "y1": "-20", "x2": "20", "y2": "20", "style": style})
            ET.SubElement(desc, "line", {"x1": "-20", "y1": "5", "x2": "10", "y2": "-10", "style": style})
            ET.SubElement(desc, "line", {"x1": "-40", "y1": "0", "x2": "-20", "y2": "0", "style": style})
            ET.SubElement(desc, "line", {"x1": "20", "y1": "0", "x2": "40", "y2": "0", "style": style})
        elif comp_type == "resistor":
            ET.SubElement(desc, "rect", {"x": "-35", "y": "-12", "width": "70", "height": "24", "style": fill_white})
            ET.SubElement(desc, "polygon", {
                "x1": "-28", "y1": "0", "x2": "-22", "y2": "-8", "x3": "-16", "y3": "8",
                "x4": "-10", "y4": "-8", "x5": "-4", "y5": "8", "x6": "2", "y6": "-8",
                "x7": "8", "y7": "8", "x8": "14", "y8": "-8", "x9": "20", "y9": "8",
                "x10": "26", "y10": "0", "closed": "false", "style": style,
            })
            ET.SubElement(desc, "line", {"x1": "-45", "y1": "0", "x2": "-35", "y2": "0", "style": style})
            ET.SubElement(desc, "line", {"x1": "35", "y1": "0", "x2": "45", "y2": "0", "style": style})
        elif comp_type == "sensor":
            ET.SubElement(desc, "circle", {"x": "-22", "y": "-22", "diameter": "44", "style": style, "antialias": "true"})
            ET.SubElement(desc, "line", {"x1": "-40", "y1": "0", "x2": "40", "y2": "0", "style": "line-weight:normal;color:black"})
        elif comp_type == "msd":
            ET.SubElement(desc, "line", {"x1": "-20", "y1": "-15", "x2": "-20", "y2": "15", "style": style})
            ET.SubElement(desc, "line", {"x1": "20", "y1": "-15", "x2": "20", "y2": "15", "style": style})
            ET.SubElement(desc, "line", {"x1": "-20", "y1": "0", "x2": "12", "y2": "-18", "style": style})
            ET.SubElement(desc, "line", {"x1": "-40", "y1": "0", "x2": "-20", "y2": "0", "style": style})
            ET.SubElement(desc, "line", {"x1": "20", "y1": "0", "x2": "40", "y2": "0", "style": style})
        elif comp_type == "ground":
            ET.SubElement(desc, "line", {"x1": "0", "y1": "-20", "x2": "0", "y2": "-8", "style": style})
            ET.SubElement(desc, "line", {"x1": "-18", "y1": "-8", "x2": "18", "y2": "-8", "style": style})
            ET.SubElement(desc, "line", {"x1": "-12", "y1": "-2", "x2": "12", "y2": "-2", "style": style})
            ET.SubElement(desc, "line", {"x1": "-6", "y1": "4", "x2": "6", "y2": "4", "style": style})
        elif comp_type == "node":
            ET.SubElement(desc, "circle", {"x": "-5", "y": "-5", "diameter": "10", "style": "filling:black;color:black", "antialias": "true"})
        elif comp_type == "bus":
            ET.SubElement(desc, "line", {"x1": "-60", "y1": "0", "x2": "60", "y2": "0", "style": "line-weight:normal;color:black"})
        elif comp_type == "motor":
            ET.SubElement(desc, "circle", {"x": "-30", "y": "-30", "diameter": "60", "style": style, "antialias": "true"})
            ET.SubElement(desc, "text", {"x": "-8", "y": "6", "size": "18", "text": "M"})
        else:
            width, height = self._component_size(comp_type)
            ET.SubElement(desc, "rect", {
                "x": self._fmt(-width / 2 + 8),
                "y": self._fmt(-height / 2 + 8),
                "width": self._fmt(width - 16),
                "height": self._fmt(height - 16),
                "style": fill_white,
            })

    def _terminal_specs(self, comp_type: str) -> List[TerminalSpec]:
        specs = {
            "battery": [("PIN", 0, 0, "e"), ("+", 0, 0, "e"), ("-", 0, 0, "e")],
            "terminal": [("PIN", 0, 0, "w"), ("+", 0, 0, "w"), ("-", 0, 0, "w")],
            "fuse": [("T1", -40, 0, "w"), ("T2", 40, 0, "e")],
            "contactor": [("T1", -40, 0, "w"), ("T2", 40, 0, "e"), ("A1", -12, -40, "n"), ("A2", 12, -40, "n")],
            "resistor": [("T1", -45, 0, "w"), ("T2", 45, 0, "e")],
            "sensor": [("INPUT", -40, 0, "w"), ("OUTPUT", 40, 0, "e"), ("VCC", -18, -18, "n"), ("GND", 18, -18, "n"), ("CANH", -18, -18, "n"), ("CANL", 18, -18, "n")],
            "msd": [("T1", -40, 0, "w"), ("T2", 40, 0, "e")],
            "bms": [("J1PIN1", 0, -50, "n"), ("J1PIN8", 0, -50, "n"), ("J1PIN10", 0, -50, "n"), ("J1PIN15", 0, -50, "n"), ("J2PIN2", -65, 0, "w"), ("J2PIN23", -65, 14, "w"), ("J3PIN7", 65, -10, "e"), ("J3PIN8", 65, 2, "e"), ("J3PIN10", 65, 14, "e"), ("J3PIN11", 65, 26, "e"), ("PIN", 65, 0, "e")],
            "insulation_detector": [("VIN", -60, -15, "w"), ("GND", -60, -3, "w"), ("CANH", -60, 9, "w"), ("CANL", -60, 21, "w"), ("BAT+", 60, -15, "e"), ("BAT-", 60, -3, "e"), ("KE", 60, 9, "e"), ("PE", 60, 9, "e"), ("PIN", -60, 0, "w")],
            "can_bridge": [("VCC", -55, 20, "w"), ("GND", -55, 32, "w"), ("CANINH", -55, -10, "w"), ("CANINL", -55, 2, "w"), ("CANOUTH", 55, -10, "e"), ("CANOUTL", 55, 2, "e"), ("PIN", -55, 0, "w")],
            "ground": [("PIN", 0, -20, "n"), ("PE", 0, -20, "n")],
            "node": [("PIN", 0, 0, "e"), ("T1", 0, 0, "e"), ("T2", 0, 0, "w")],
            "bus": [("T1", -60, 0, "w"), ("T2", 60, 0, "e"), ("PIN", 0, 0, "e")],
            "motor": [("T1", -40, 0, "w"), ("T2", 40, 0, "e")],
        }
        return specs.get(comp_type, [("PIN", -55, 0, "w"), ("T1", -55, 0, "w"), ("T2", 55, 0, "e")])

    def _component_size(self, comp_type: str) -> Tuple[int, int]:
        sizes = {
            "battery": (90, 40),
            "terminal": (90, 40),
            "fuse": (90, 50),
            "contactor": (90, 100),
            "resistor": (100, 70),
            "sensor": (90, 80),
            "msd": (90, 70),
            "bms": (150, 120),
            "insulation_detector": (140, 90),
            "can_bridge": (130, 80),
            "connector": (100, 120),
            "ground": (70, 70),
            "bus": (140, 40),
            "node": (30, 30),
            "motor": (90, 90),
            "charger": (110, 70),
            "generic": (120, 70),
        }
        return sizes.get(comp_type, (120, 70))

    def _component_type(self, comp: Dict) -> str:
        raw = str(comp.get("type") or "generic")
        if raw == "pe":
            return "ground"
        if raw in {
            "battery", "terminal", "fuse", "contactor", "resistor", "sensor", "msd",
            "bms", "insulation_detector", "can_bridge", "connector", "ground", "bus",
            "node", "generic", "motor", "charger",
        }:
            return raw
        return "generic"

    def _terminal_key(self, comp: Dict, pin, direction: str) -> str:
        comp_type = self._component_type(comp)
        raw = str(pin or "").strip()
        key = self._pin_key(raw)
        available = {item[0] for item in self._terminal_specs(comp_type)}
        aliases = {
            "端子1": "T1",
            "端子2": "T2",
            "输入+": "INPUT",
            "输出+": "OUTPUT",
            "输入": "INPUT",
            "输出": "OUTPUT",
            "+": "+",
            "-": "-",
            "A1": "A1",
            "A2": "A2",
            "线圈+": "A1",
            "线圈-": "A2",
            "COIL+": "A1",
            "COIL-": "A2",
            "CAN_H": "CANH",
            "CAN_L": "CANL",
            "CANIN_H": "CANINH",
            "CANIN_L": "CANINL",
            "CANOUT_H": "CANOUTH",
            "CANOUT_L": "CANOUTL",
        }
        if raw in aliases:
            key = aliases[raw]
        if key in available:
            return key
        if comp_type == "battery":
            return "-" if "-" in str(comp.get("label") or "") else "+"
        if comp_type == "terminal":
            return "-" if "-" in str(comp.get("label") or "") else "+"
        if comp_type in {"fuse", "contactor", "resistor", "msd", "motor", "bus"}:
            return "T2" if direction == "out" else "T1"
        if comp_type == "sensor":
            return "OUTPUT" if direction == "out" else "INPUT"
        return "PIN"

    def _pin_key(self, value: str) -> str:
        text = value.upper()
        text = re.sub(r"[\s_\-/()]+", "", text)
        text = text.replace("PIN", "PIN")
        if text.startswith("J") and "PIN" in text:
            return text
        return text

    def _symbol_name(self, comp_type: str) -> str:
        names = {
            "battery": "电池端子",
            "terminal": "输出端子",
            "fuse": "熔断器",
            "contactor": "接触器",
            "resistor": "预充电阻",
            "sensor": "电流传感器",
            "msd": "手动维修开关",
            "bms": "BMS主控板",
            "insulation_detector": "绝缘检测仪",
            "can_bridge": "CAN网桥",
            "connector": "连接器",
            "ground": "PE接地",
            "bus": "汇流排",
            "node": "连接点",
            "generic": "通用元器件",
            "motor": "电机控制器",
            "charger": "充电接口",
        }
        return names.get(comp_type, comp_type)

    def _next_terminal_id(self) -> int:
        terminal_id = self._terminal_id
        self._terminal_id += 1
        return terminal_id

    def _qet_id(self, value: str) -> str:
        safe = re.sub(r"[^A-Za-z0-9_+\-]+", "_", str(value)).strip("_")
        return safe or "component"

    def _num(self, value, fallback: float) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return float(fallback)

    def _fmt(self, value: float) -> str:
        number = float(value)
        if number.is_integer():
            return str(int(number))
        return f"{number:.2f}".rstrip("0").rstrip(".")


qet_generator = QElectroTechGenerator()

