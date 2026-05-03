"""
DXF模板解析器 - 将参考DXF转换为标准化电路配置。
"""

import json
import math
import os
import re
import tempfile
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import ezdxf  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    ezdxf = None


Point = Tuple[float, float]


class DxfTemplateParser:
    """解析DXF中的图层、文本、元件候选和连线几何。"""

    SIGNAL_STYLES = {
        "high_voltage": {"color": 30, "stroke": "#c41e3a", "stroke_width": 3},
        "low_voltage_power": {"color": 244, "stroke": "#1e5aa8", "stroke_width": 2},
        "low_voltage_comm": {"color": 2, "stroke": "#2e8b57", "stroke_width": 1.5},
        "component": {"color": 7, "stroke": "#333333", "stroke_width": 1.5},
        "annotation": {"color": 3, "stroke": "#666666", "stroke_width": 1},
        "unknown": {"color": 7, "stroke": "#555555", "stroke_width": 1},
    }

    COMPONENT_PATTERNS = [
        ("contactor", re.compile(r"\bKM\d+\b|接触器|继电器", re.IGNORECASE)),
        ("fuse", re.compile(r"\bFU\d+\b|熔断器|保险|fuse", re.IGNORECASE)),
        ("resistor", re.compile(r"\bR\d+\b|电阻|resistor", re.IGNORECASE)),
        ("battery", re.compile(r"\bBAT\d*\b|电池|battery|pack", re.IGNORECASE)),
        ("connector", re.compile(r"\bJ\d+\b|连接器|接插件|端子", re.IGNORECASE)),
        ("can_bridge", re.compile(r"CAN网桥|CAN桥|CANIN|CANOUT|CAN\d", re.IGNORECASE)),
        ("insulation_detector", re.compile(r"绝缘检测|绝缘监测|IMD", re.IGNORECASE)),
        ("current_sensor", re.compile(r"电流传感器|霍尔|shunt|sensor", re.IGNORECASE)),
        ("msd", re.compile(r"\bMSD\b|服务断开", re.IGNORECASE)),
        ("terminal", re.compile(r"^(?:P[+-]|BAT[+-]|V[+-]|24V[+-]?|110V[+-]?|NC|EG|LD|LV|VC)$", re.IGNORECASE)),
    ]

    PIN_PATTERN = re.compile(
        r"^(?:CAN(?:IN|OUT|1|2)?[_-]?[HL]|24V[+-]?|110V[+-]?|BAT[+-]|V[+-]|KM\d+-|NC|EG|LD|LV|VC|P[+-])$",
        re.IGNORECASE,
    )

    def __init__(self, canvas_width: int = 1200, canvas_height: int = 900, margin: int = 40):
        self.canvas_width = canvas_width
        self.canvas_height = canvas_height
        self.margin = margin

    def parse_file(self, dxf_path: str, source_name: Optional[str] = None) -> Dict:
        """解析DXF文件。安装ezdxf时提取精确坐标；否则返回文本扫描降级结果。"""
        path = Path(dxf_path)
        source_name = source_name or path.name
        if ezdxf is None:
            return self._parse_fallback(path, source_name, "未安装 ezdxf，仅执行文本扫描，无法提取精确坐标。")

        try:
            doc = ezdxf.readfile(str(path))
        except Exception as exc:
            return self._parse_fallback(path, source_name, f"ezdxf 读取失败：{exc}")

        return self._parse_document(doc, source_name)

    def parse_bytes(self, content: bytes, filename: str = "uploaded.dxf") -> Dict:
        """解析上传的DXF二进制内容。"""
        suffix = Path(filename).suffix or ".dxf"
        tmp_name = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(content)
                tmp_name = tmp.name
            return self.parse_file(tmp_name, source_name=filename)
        finally:
            if tmp_name:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass

    def _parse_document(self, doc, source_name: str) -> Dict:
        modelspace = doc.modelspace()
        layers = self._extract_layers(doc)
        layer_lookup = {layer["name"]: layer for layer in layers}

        texts = []
        components = []
        connections = []
        modules = []
        symbols = []
        points = []
        entity_counts = Counter()
        warnings = []

        for entity in modelspace:
            dxftype = entity.dxftype()
            entity_counts[dxftype] += 1
            layer = self._entity_layer(entity)
            signal_type = self._classify_signal(layer)
            color = self._entity_color(entity, layer_lookup)

            try:
                if dxftype in {"TEXT", "MTEXT"}:
                    text_item = self._parse_text_entity(entity, dxftype, layer, signal_type, color)
                    if text_item["text"]:
                        texts.append(text_item)
                        points.append((text_item["position"]["x"], text_item["position"]["y"]))
                        component = self._component_from_label(text_item["text"], text_item["position"], layer, text_item["id"])
                        if component:
                            components.append(component)
                elif dxftype == "INSERT":
                    insert_item = self._parse_insert_entity(entity, layer, signal_type, color)
                    points.append((insert_item["position"]["x"], insert_item["position"]["y"]))
                    component = self._component_from_label(insert_item["label"], insert_item["position"], layer, insert_item["id"])
                    if component:
                        component["attributes"] = insert_item.get("attributes", {})
                        components.append(component)
                    if insert_item["type"] in {"insulation_detector", "can_bridge"}:
                        modules.append(insert_item)
                elif dxftype in {"LINE", "LWPOLYLINE", "POLYLINE"}:
                    connection = self._parse_wire_entity(entity, dxftype, layer, signal_type, color)
                    if connection["points"]:
                        connections.append(connection)
                        points.extend((point["x"], point["y"]) for point in connection["points"])
                elif dxftype in {"ARC", "CIRCLE"}:
                    symbol = self._parse_curve_entity(entity, dxftype, layer, signal_type, color)
                    symbols.append(symbol)
                    points.extend(symbol.get("bbox_points", []))
            except Exception as exc:
                warnings.append(f"{dxftype} 实体解析失败: {exc}")

        bounds = self._bounds(points)
        self._attach_canvas_positions(texts, bounds)
        self._attach_canvas_positions(components, bounds)
        self._attach_canvas_positions(connections, bounds, points_key="points")
        self._attach_canvas_positions(modules, bounds)
        self._attach_symbol_canvas_positions(symbols, bounds)

        connector_pins = self._extract_connector_pins(texts)
        features = self._infer_features(texts, components, layers)

        return {
            "circuit_type": "DXF参考电气图",
            "components": components,
            "connections": connections,
            "modules": modules,
            "symbols": symbols,
            "texts": texts,
            "layers": layers,
            "parameters": {},
            "layout": self._build_layout(bounds, connections, components),
            "full_config": {
                "source_type": "dxf",
                "features": features,
                "connector_pins": connector_pins,
                "signal_styles": self.SIGNAL_STYLES,
            },
            "diagnostics": {
                "parser": "ezdxf",
                "source": source_name,
                "entity_counts": dict(entity_counts),
                "warnings": warnings,
            },
            "raw_text": " ".join(item["text"] for item in texts),
        }

    def _extract_layers(self, doc) -> List[Dict]:
        layers = []
        for layer in doc.layers:
            name = layer.dxf.name
            signal_type = self._classify_signal(name)
            layers.append({
                "name": name,
                "color": int(getattr(layer.dxf, "color", 7) or 7),
                "lineweight": int(getattr(layer.dxf, "lineweight", -1) or -1),
                "linetype": str(getattr(layer.dxf, "linetype", "Continuous")),
                "signal_type": signal_type,
                "style": self.SIGNAL_STYLES[signal_type],
            })
        return layers

    def _parse_text_entity(self, entity, dxftype: str, layer: str, signal_type: str, color: int) -> Dict:
        if dxftype == "MTEXT":
            text = entity.plain_text() if hasattr(entity, "plain_text") else entity.text
            insert = entity.dxf.insert
        else:
            text = entity.dxf.text
            insert = entity.dxf.insert
        text = self._clean_text(text)
        return {
            "id": self._entity_id(entity),
            "text": text,
            "position": self._point_dict(insert),
            "layer": layer,
            "signal_type": signal_type,
            "color": color,
        }

    def _parse_insert_entity(self, entity, layer: str, signal_type: str, color: int) -> Dict:
        label = self._clean_text(entity.dxf.name)
        attributes = {}
        for attrib in getattr(entity, "attribs", []):
            attributes[str(attrib.dxf.tag)] = self._clean_text(attrib.dxf.text)
        return {
            "id": self._entity_id(entity),
            "label": label,
            "type": self._component_type(label),
            "position": self._point_dict(entity.dxf.insert),
            "layer": layer,
            "signal_type": signal_type,
            "color": color,
            "attributes": attributes,
        }

    def _parse_wire_entity(self, entity, dxftype: str, layer: str, signal_type: str, color: int) -> Dict:
        if dxftype == "LINE":
            points = [self._point_dict(entity.dxf.start), self._point_dict(entity.dxf.end)]
        elif dxftype == "LWPOLYLINE":
            points = [{"x": float(point[0]), "y": float(point[1])} for point in entity.get_points()]
        else:
            points = [self._point_dict(vertex.dxf.location) for vertex in entity.vertices]

        return {
            "id": self._entity_id(entity),
            "type": "wire",
            "geometry": dxftype.lower(),
            "layer": layer,
            "signal_type": signal_type,
            "style": self.SIGNAL_STYLES[signal_type],
            "color": color,
            "points": points,
            "length": self._polyline_length(points),
        }

    def _parse_curve_entity(self, entity, dxftype: str, layer: str, signal_type: str, color: int) -> Dict:
        center = self._point_dict(entity.dxf.center)
        radius = float(entity.dxf.radius)
        bbox_points = [
            (center["x"] - radius, center["y"] - radius),
            (center["x"] + radius, center["y"] + radius),
        ]
        item = {
            "id": self._entity_id(entity),
            "type": "symbol_curve",
            "geometry": dxftype.lower(),
            "center": center,
            "radius": radius,
            "layer": layer,
            "signal_type": signal_type,
            "color": color,
            "bbox_points": bbox_points,
        }
        if dxftype == "ARC":
            item["start_angle"] = float(entity.dxf.start_angle)
            item["end_angle"] = float(entity.dxf.end_angle)
        return item

    def _parse_fallback(self, path: Path, source_name: str, warning: str) -> Dict:
        content = path.read_bytes()
        decoded = self._decode_bytes(content)
        labels = self._extract_labels_from_text(decoded)
        layers = self._extract_known_layers(decoded)
        texts = [
            {
                "id": f"text_{idx + 1}",
                "text": label,
                "position": None,
                "layer": None,
                "signal_type": self._infer_signal_from_label(label),
                "color": None,
            }
            for idx, label in enumerate(labels)
        ]
        components = []
        for idx, label in enumerate(labels):
            component_type = self._component_type(label)
            if component_type != "unknown":
                components.append({
                    "id": f"component_{idx + 1}",
                    "label": label,
                    "type": component_type,
                    "position": None,
                    "layer": None,
                    "source_text_id": f"text_{idx + 1}",
                })

        return {
            "circuit_type": "DXF参考电气图",
            "components": components,
            "connections": [],
            "modules": [component for component in components if component["type"] in {"insulation_detector", "can_bridge"}],
            "symbols": [],
            "texts": texts,
            "layers": layers,
            "parameters": {},
            "layout": {
                "coordinate_space": "unavailable",
                "bounds": None,
                "canvas": {"width": self.canvas_width, "height": self.canvas_height},
                "bands": self._default_bands(),
            },
            "full_config": {
                "source_type": "dxf",
                "features": self._infer_features(texts, components, layers),
                "connector_pins": self._extract_connector_pins(texts),
                "signal_styles": self.SIGNAL_STYLES,
            },
            "diagnostics": {
                "parser": "fallback_text_scan",
                "source": source_name,
                "entity_counts": {},
                "warnings": [warning],
            },
            "raw_text": " ".join(labels),
        }

    def _component_from_label(self, label: str, position: Dict, layer: str, source_id: str) -> Optional[Dict]:
        component_type = self._component_type(label)
        if component_type == "unknown":
            return None
        return {
            "id": f"component_{source_id}",
            "label": label,
            "type": component_type,
            "position": position,
            "layer": layer,
            "source_text_id": source_id,
        }

    def _component_type(self, label: str) -> str:
        clean = self._clean_text(label)
        for component_type, pattern in self.COMPONENT_PATTERNS:
            if pattern.search(clean):
                return component_type
        return "unknown"

    def _extract_connector_pins(self, texts: Sequence[Dict]) -> List[Dict]:
        pins = []
        for item in texts:
            label = self._clean_text(item.get("text", ""))
            if self.PIN_PATTERN.match(label):
                pins.append({
                    "label": label,
                    "position": item.get("position"),
                    "canvas_position": item.get("canvas_position"),
                    "signal_type": self._infer_signal_from_label(label),
                    "source_text_id": item.get("id"),
                })
        return pins

    def _infer_features(self, texts: Sequence[Dict], components: Sequence[Dict], layers: Sequence[Dict]) -> Dict:
        labels = " ".join(str(item.get("text") or item.get("label") or "") for item in list(texts) + list(components))
        layer_names = " ".join(str(layer.get("name", "")) for layer in layers)
        return {
            "has_msd": bool(re.search(r"\bMSD\b|服务断开", labels, re.IGNORECASE)),
            "has_precharge": "预充" in labels or bool(re.search(r"\bR\d+\b", labels)),
            "has_fuse": bool(re.search(r"\bFU\d+\b|熔断器|保险", labels, re.IGNORECASE)),
            "has_sensor": "电流传感器" in labels or "霍尔" in labels,
            "has_insulation_detector": "绝缘检测" in labels,
            "has_can_bridge": "CAN网桥" in labels or "CAN桥" in labels or "CANIN" in labels,
            "has_connectors": bool(re.search(r"\bJ\d+\b|连接器|接插件", labels, re.IGNORECASE)),
            "has_high_voltage_layer": "高压线束" in layer_names,
            "has_low_voltage_power_layer": "低压供电线束" in layer_names,
            "has_low_voltage_comm_layer": "低压通讯线束" in layer_names,
        }

    def _build_layout(self, bounds: Optional[Dict], connections: Sequence[Dict], components: Sequence[Dict]) -> Dict:
        return {
            "coordinate_space": "dxf" if bounds else "unavailable",
            "bounds": bounds,
            "canvas": {"width": self.canvas_width, "height": self.canvas_height, "margin": self.margin},
            "bands": self._default_bands(),
            "connection_count": len(connections),
            "component_count": len(components),
        }

    def _default_bands(self) -> Dict:
        return {
            "precharge": {"relative_y": 0.12, "description": "预充回路 / 外总压检测+"},
            "positive_bus": {"relative_y": 0.18, "description": "主正铜排 P+"},
            "lv_power": {"relative_y": 0.38, "description": "110V/24V低压供电"},
            "can": {"relative_y": 0.52, "description": "CAN通讯与网桥"},
            "connectors": {"relative_y": 0.66, "description": "连接器和引脚表"},
            "negative_bus": {"relative_y": 0.86, "description": "主负铜排 P-"},
        }

    def _classify_signal(self, layer_name: Optional[str]) -> str:
        layer = layer_name or ""
        if "高压" in layer or "粗实线" in layer or "动力" in layer:
            return "high_voltage"
        if "低压供电" in layer or "供电" in layer:
            return "low_voltage_power"
        if "低压通讯" in layer or "通讯" in layer or "CAN" in layer.upper():
            return "low_voltage_comm"
        if "元件" in layer or "功能" in layer:
            return "component"
        if "文字" in layer or "标注" in layer or "尺寸" in layer:
            return "annotation"
        return "unknown"

    def _infer_signal_from_label(self, label: str) -> str:
        upper = label.upper()
        if any(token in upper for token in ["P+", "P-", "BAT+", "BAT-", "V+", "V-"]):
            return "high_voltage"
        if "CAN" in upper:
            return "low_voltage_comm"
        if "24V" in upper or "110V" in upper or upper in {"NC", "EG", "LD", "LV", "VC"}:
            return "low_voltage_power"
        return "unknown"

    def _attach_canvas_positions(self, items: Sequence[Dict], bounds: Optional[Dict], points_key: Optional[str] = None) -> None:
        if not bounds:
            return
        for item in items:
            if points_key:
                item["canvas_points"] = [self._normalize_point(point, bounds) for point in item.get(points_key, [])]
            elif item.get("position"):
                item["canvas_position"] = self._normalize_point(item["position"], bounds)

    def _attach_symbol_canvas_positions(self, symbols: Sequence[Dict], bounds: Optional[Dict]) -> None:
        if not bounds:
            return
        for symbol in symbols:
            if symbol.get("center"):
                symbol["canvas_center"] = self._normalize_point(symbol["center"], bounds)
            bbox_points = symbol.get("bbox_points") or []
            if len(bbox_points) >= 2:
                normalized = [self._normalize_point({"x": point[0], "y": point[1]}, bounds) for point in bbox_points[:2]]
                symbol["canvas_bbox_points"] = normalized
                symbol["canvas_radius"] = round(max(
                    abs(normalized[1]["x"] - normalized[0]["x"]),
                    abs(normalized[1]["y"] - normalized[0]["y"]),
                ) / 2, 2)

    def to_generator_config(self, parsed_data: Dict) -> Dict:
        """Convert parsed DXF data into the project's standard generator config."""
        diagnostics = parsed_data.get("diagnostics", {})
        components = []
        for index, component in enumerate(parsed_data.get("components", []), start=1):
            canvas_position = component.get("canvas_position") or {}
            if not canvas_position:
                continue
            source_type = component.get("type", "generic")
            components.append({
                "id": component.get("id") or f"dxf_component_{index}",
                "type": self._generator_component_type(source_type),
                "source_type": source_type,
                "label": component.get("label") or component.get("text") or f"C{index}",
                "x": round(float(canvas_position.get("x", 0)), 2),
                "y": round(float(canvas_position.get("y", 0)), 2),
                "position": component.get("position"),
                "canvas_position": canvas_position,
                "layer": component.get("layer"),
                "signal_type": component.get("signal_type") or self._infer_signal_from_label(component.get("label", "")),
                "source_text_id": component.get("source_text_id"),
                "attributes": component.get("attributes", {}),
            })

        connections = []
        for index, connection in enumerate(parsed_data.get("connections", []), start=1):
            points = connection.get("canvas_points") or []
            if not points:
                continue
            signal_type = connection.get("signal_type", "unknown")
            connections.append({
                "id": connection.get("id") or f"dxf_wire_{index}",
                "type": "wire_path",
                "geometry": connection.get("geometry", "polyline"),
                "points": points,
                "source_points": connection.get("points", []),
                "signal_type": signal_type,
                "wire_type": self._wire_type_from_signal(signal_type),
                "style": connection.get("style") or self.SIGNAL_STYLES.get(signal_type, self.SIGNAL_STYLES["unknown"]),
                "layer": connection.get("layer"),
                "length": connection.get("length"),
            })

        texts = []
        for index, text in enumerate(parsed_data.get("texts", []), start=1):
            canvas_position = text.get("canvas_position") or {}
            if not canvas_position:
                continue
            texts.append({
                "id": text.get("id") or f"dxf_text_{index}",
                "text": text.get("text", ""),
                "x": round(float(canvas_position.get("x", 0)), 2),
                "y": round(float(canvas_position.get("y", 0)), 2),
                "position": text.get("position"),
                "canvas_position": canvas_position,
                "layer": text.get("layer"),
                "signal_type": text.get("signal_type") or self._infer_signal_from_label(text.get("text", "")),
            })

        return {
            "circuit_type": "DXF参考电气图",
            "description": f"Converted from {diagnostics.get('source', 'uploaded DXF')}",
            "source_type": "dxf",
            "components": components,
            "connections": connections,
            "texts": texts,
            "symbols": parsed_data.get("symbols", []),
            "layers": parsed_data.get("layers", []),
            "parameters": parsed_data.get("parameters", {}),
            "layout": parsed_data.get("layout", {}),
            "full_config": parsed_data.get("full_config", {}),
            "dxf_reference": {
                "diagnostics": diagnostics,
                "raw_text": parsed_data.get("raw_text", ""),
                "features": parsed_data.get("full_config", {}).get("features", {}),
                "connector_pins": parsed_data.get("full_config", {}).get("connector_pins", []),
            },
            "counts": {
                "components": len(components),
                "connections": len(connections),
                "texts": len(texts),
                "layers": len(parsed_data.get("layers", [])),
            },
        }

    def _generator_component_type(self, component_type: str) -> str:
        mapping = {
            "current_sensor": "sensor",
            "insulation_detector": "bms",
            "can_bridge": "bms",
            "terminal": "node",
        }
        return mapping.get(component_type, component_type or "generic")

    def _wire_type_from_signal(self, signal_type: str) -> str:
        if signal_type == "high_voltage":
            return "positive"
        if signal_type == "low_voltage_comm":
            return "signal"
        if signal_type == "low_voltage_power":
            return "signal"
        return "signal"

    def _normalize_point(self, point: Dict, bounds: Dict) -> Dict:
        min_x = bounds["min_x"]
        min_y = bounds["min_y"]
        width = max(bounds["width"], 1.0)
        height = max(bounds["height"], 1.0)
        scale = min(
            (self.canvas_width - self.margin * 2) / width,
            (self.canvas_height - self.margin * 2) / height,
        )
        return {
            "x": round(self.margin + (point["x"] - min_x) * scale, 2),
            "y": round(self.canvas_height - self.margin - (point["y"] - min_y) * scale, 2),
        }

    def _bounds(self, points: Iterable[Point]) -> Optional[Dict]:
        point_list = [(float(x), float(y)) for x, y in points if math.isfinite(float(x)) and math.isfinite(float(y))]
        if not point_list:
            return None
        xs = [point[0] for point in point_list]
        ys = [point[1] for point in point_list]
        return {
            "min_x": min(xs),
            "max_x": max(xs),
            "min_y": min(ys),
            "max_y": max(ys),
            "width": max(xs) - min(xs),
            "height": max(ys) - min(ys),
        }

    def _polyline_length(self, points: Sequence[Dict]) -> float:
        length = 0.0
        for start, end in zip(points, points[1:]):
            length += math.hypot(end["x"] - start["x"], end["y"] - start["y"])
        return round(length, 3)

    def _entity_layer(self, entity) -> str:
        return str(getattr(entity.dxf, "layer", "0") or "0")

    def _entity_color(self, entity, layer_lookup: Dict[str, Dict]) -> int:
        color = int(getattr(entity.dxf, "color", 256) or 256)
        if color == 256:
            return int(layer_lookup.get(self._entity_layer(entity), {}).get("color", 7))
        return color

    def _entity_id(self, entity) -> str:
        return str(getattr(entity.dxf, "handle", "") or id(entity))

    def _point_dict(self, point) -> Dict:
        return {"x": float(point[0]), "y": float(point[1])}

    def _clean_text(self, text: str) -> str:
        text = str(text or "")
        text = re.sub(r"\\[A-Za-z0-9]+;?", "", text)
        text = text.replace("{", "").replace("}", "")
        text = text.replace("\\P", " ").replace("\n", " ")
        return re.sub(r"\s+", " ", text).strip()

    def _decode_bytes(self, content: bytes) -> str:
        best_text = ""
        best_score = -1
        keywords = [
            "高压线束", "低压供电线束", "低压通讯线束", "绝缘检测",
            "CAN网桥", "KM1", "FU1", "BAT", "J1",
        ]
        for encoding in ("utf-8", "gbk", "latin-1"):
            try:
                text = content.decode(encoding, errors="ignore")
            except Exception:
                continue
            keyword_hits = sum(text.count(keyword) for keyword in keywords)
            chinese_score = sum(1 for char in text if "\u4e00" <= char <= "\u9fff") // 200
            score = keyword_hits * 1000 + chinese_score
            if score > best_score:
                best_score = score
                best_text = text
        return best_text or content.decode(errors="ignore")

    def _extract_labels_from_text(self, decoded: str) -> List[str]:
        candidates = set()
        patterns = [
            r"KM\d+",
            r"FU\d+",
            r"BAT\d*[+-]?",
            r"J\d+",
            r"CAN(?:IN|OUT|1|2)?[_-]?[HL]?",
            r"24V[+-]?",
            r"110V[+-]?",
            r"P[+-]",
            r"V[+-]",
            r"绝缘检测模块?",
            r"预充接触器",
            r"电流传感器",
            r"熔断器",
            r"低压通讯线束",
            r"低压供电线束",
            r"高压线束",
        ]
        for pattern in patterns:
            candidates.update(match.group(0) for match in re.finditer(pattern, decoded, re.IGNORECASE))
        return sorted(candidates)

    def _extract_known_layers(self, decoded: str) -> List[Dict]:
        layer_names = []
        for name in ["高压线束", "低压供电线束", "低压通讯线束", "元件", "文字层", "粗实线层", "细实线层"]:
            if name in decoded:
                signal_type = self._classify_signal(name)
                layer_names.append({
                    "name": name,
                    "color": self.SIGNAL_STYLES[signal_type]["color"],
                    "lineweight": -1,
                    "linetype": "Continuous",
                    "signal_type": signal_type,
                    "style": self.SIGNAL_STYLES[signal_type],
                })
        return layer_names


if __name__ == "__main__":
    import argparse

    arg_parser = argparse.ArgumentParser(description="Parse a DXF file into standardized circuit JSON.")
    arg_parser.add_argument("dxf_path")
    args = arg_parser.parse_args()

    result = DxfTemplateParser().parse_file(args.dxf_path)
    print(json.dumps(result, indent=2, ensure_ascii=False))


def dxf_to_config(parsed_data: Dict) -> Dict:
    """Convenience wrapper for converting parsed DXF output into generator config."""
    return DxfTemplateParser().to_generator_config(parsed_data)
