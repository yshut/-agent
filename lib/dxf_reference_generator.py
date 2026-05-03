"""Render parsed DXF references into an SVG preview.

This generator intentionally uses the coordinates extracted by
``DxfTemplateParser`` instead of the hard-coded schematic layouts. It is the
bridge for "upload a reference DXF and generate a visually aligned preview".
"""

import html
import math
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional


class DxfReferenceSvgGenerator:
    """Generate SVG from a DXF-derived generator config."""

    DEFAULT_STYLE = {"stroke": "#555555", "stroke_width": 1}

    COMPONENT_COLORS = {
        "contactor": "#fff3cd",
        "fuse": "#fde2e2",
        "resistor": "#ffe8cc",
        "battery": "#d7f5dd",
        "connector": "#e5f0ff",
        "sensor": "#f1e8ff",
        "bms": "#e8f8ff",
        "node": "#ffffff",
        "terminal": "#ffffff",
        "generic": "#f7f7f7",
    }

    def __init__(self, output_dir: Optional[str] = None):
        if output_dir is None:
            output_dir = str(Path(__file__).parent.parent / "output")
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate(self, config: Dict, filename: Optional[str] = None) -> str:
        svg = self.generate_svg(config)
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            filename = f"dxf_reference_{timestamp}.svg"
        output_path = Path(self.output_dir) / Path(filename).name
        output_path.write_text(svg, encoding="utf-8")
        return str(output_path)

    def generate_svg(self, config: Dict) -> str:
        layout = config.get("layout", {})
        canvas = layout.get("canvas", {})
        width = int(canvas.get("width", 1200))
        height = int(canvas.get("height", 900))
        title = html.escape(config.get("circuit_type", "DXF参考电气图"))
        source = html.escape(config.get("description", ""))
        counts = config.get("counts", {})

        parts = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
            "<defs>",
            "<style>",
            "text { font-family: 'Microsoft YaHei', SimSun, Arial, sans-serif; }",
            ".grid { stroke: #eeeeee; stroke-width: 0.5; }",
            ".title { font-size: 18px; font-weight: 700; fill: #111111; }",
            ".subtitle { font-size: 11px; fill: #666666; }",
            ".label { font-size: 9px; fill: #222222; }",
            ".component-label { font-size: 8px; fill: #111111; text-anchor: middle; }",
            "</style>",
            "</defs>",
            '<rect width="100%" height="100%" fill="#ffffff"/>',
            self._draw_grid(width, height),
            '<rect x="0" y="0" width="100%" height="42" fill="#f7f7f7" stroke="#d0d0d0"/>',
            f'<text x="{width / 2:.1f}" y="18" text-anchor="middle" class="title">{title}</text>',
            f'<text x="{width / 2:.1f}" y="34" text-anchor="middle" class="subtitle">{source}</text>',
            f'<text x="12" y="{height - 12}" class="subtitle">components={counts.get("components", 0)} wires={counts.get("connections", 0)} texts={counts.get("texts", 0)}</text>',
            '<g id="dxf-wires">',
            self._draw_connections(config.get("connections", [])),
            "</g>",
            '<g id="dxf-symbols">',
            self._draw_symbols(config.get("symbols", [])),
            "</g>",
            '<g id="dxf-components">',
            self._draw_components(config.get("components", [])),
            "</g>",
            '<g id="dxf-texts">',
            self._draw_texts(config.get("texts", [])),
            "</g>",
            "</svg>",
        ]
        return "\n".join(part for part in parts if part)

    def _draw_grid(self, width: int, height: int) -> str:
        lines = ['<g class="grid">']
        for x in range(0, width + 1, 20):
            lines.append(f'<line x1="{x}" y1="42" x2="{x}" y2="{height}"/>')
        for y in range(60, height + 1, 20):
            lines.append(f'<line x1="0" y1="{y}" x2="{width}" y2="{y}"/>')
        lines.append("</g>")
        return "\n".join(lines)

    def _draw_connections(self, connections: Iterable[Dict]) -> str:
        lines = []
        for connection in connections:
            points = connection.get("points") or []
            if len(points) < 2:
                continue
            style = connection.get("style") or self.DEFAULT_STYLE
            stroke = html.escape(str(style.get("stroke", self.DEFAULT_STYLE["stroke"])))
            stroke_width = float(style.get("stroke_width", self.DEFAULT_STYLE["stroke_width"]))
            point_text = " ".join(f'{self._num(p.get("x"))},{self._num(p.get("y"))}' for p in points)
            layer = html.escape(str(connection.get("layer") or ""))
            lines.append(
                f'<polyline points="{point_text}" fill="none" stroke="{stroke}" '
                f'stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round">'
                f'<title>{layer}</title></polyline>'
            )
        return "\n".join(lines)

    def _draw_symbols(self, symbols: Iterable[Dict]) -> str:
        lines = []
        for symbol in symbols:
            center = symbol.get("canvas_center") or {}
            x = center.get("x")
            y = center.get("y")
            if x is None or y is None:
                continue
            radius = float(symbol.get("canvas_radius") or 3)
            stroke = "#333333"
            geometry = symbol.get("geometry")
            if geometry == "circle":
                lines.append(
                    f'<circle cx="{self._num(x)}" cy="{self._num(y)}" r="{self._num(radius)}" '
                    f'fill="none" stroke="{stroke}" stroke-width="1"/>'
                )
            elif geometry == "arc":
                path = self._arc_path(float(x), float(y), radius, symbol.get("start_angle", 0), symbol.get("end_angle", 180))
                lines.append(f'<path d="{path}" fill="none" stroke="{stroke}" stroke-width="1"/>')
        return "\n".join(lines)

    def _draw_components(self, components: Iterable[Dict]) -> str:
        lines = []
        seen = set()
        for component in components:
            x = component.get("x")
            y = component.get("y")
            if x is None or y is None:
                continue
            key = (round(float(x), 1), round(float(y), 1), component.get("label"))
            if key in seen:
                continue
            seen.add(key)

            component_type = component.get("type", "generic")
            label = html.escape(str(component.get("label") or component.get("id") or ""))
            fill = self.COMPONENT_COLORS.get(component_type, self.COMPONENT_COLORS["generic"])
            width, height = self._component_size(component_type, label)
            left = float(x) - width / 2
            top = float(y) - height / 2
            lines.append(
                f'<g data-id="{html.escape(str(component.get("id", "")))}" data-type="{html.escape(str(component_type))}">'
                f'<rect x="{self._num(left)}" y="{self._num(top)}" width="{self._num(width)}" height="{self._num(height)}" '
                f'rx="2" fill="{fill}" stroke="#333333" stroke-width="0.8" opacity="0.78"/>'
                f'<text x="{self._num(x)}" y="{self._num(float(y) + 3)}" class="component-label">{label}</text>'
                f'</g>'
            )
        return "\n".join(lines)

    def _draw_texts(self, texts: Iterable[Dict]) -> str:
        lines = []
        for text in texts:
            label = str(text.get("text") or "").strip()
            if not label:
                continue
            x = text.get("x")
            y = text.get("y")
            if x is None or y is None:
                continue
            signal_type = text.get("signal_type")
            fill = {
                "high_voltage": "#8f1028",
                "low_voltage_power": "#174a89",
                "low_voltage_comm": "#1d6d43",
            }.get(signal_type, "#333333")
            lines.append(
                f'<text x="{self._num(x)}" y="{self._num(y)}" class="label" fill="{fill}">'
                f'{html.escape(label)}</text>'
            )
        return "\n".join(lines)

    def _component_size(self, component_type: str, label: str) -> tuple:
        text_width = max(22, min(110, len(label) * 6 + 10))
        base = {
            "contactor": (40, 20),
            "fuse": (34, 18),
            "resistor": (42, 18),
            "battery": (46, 22),
            "connector": (34, 18),
            "sensor": (42, 22),
            "bms": (58, 26),
            "node": (24, 14),
        }.get(component_type, (text_width, 18))
        return max(base[0], text_width), base[1]

    def _arc_path(self, cx: float, cy: float, radius: float, start_angle: float, end_angle: float) -> str:
        start = math.radians(float(start_angle))
        end = math.radians(float(end_angle))
        x1 = cx + radius * math.cos(start)
        y1 = cy - radius * math.sin(start)
        x2 = cx + radius * math.cos(end)
        y2 = cy - radius * math.sin(end)
        large_arc = 1 if abs(float(end_angle) - float(start_angle)) > 180 else 0
        sweep = 0
        return f'M {self._num(x1)} {self._num(y1)} A {self._num(radius)} {self._num(radius)} 0 {large_arc} {sweep} {self._num(x2)} {self._num(y2)}'

    def _num(self, value) -> str:
        number = float(value or 0)
        if number.is_integer():
            return str(int(number))
        return f"{number:.2f}".rstrip("0").rstrip(".")


dxf_reference_generator = DxfReferenceSvgGenerator()
