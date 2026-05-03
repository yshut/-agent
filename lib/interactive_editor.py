"""
交互式SVG电气图编辑器
支持拖拽元件、绘制连线、保存为SVG
"""

import json
import os
import html
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path

from lib.electrical_symbols import ElectricalSymbols, ElectricalSymbolTheme


class InteractiveSVGEditor:
    """交互式SVG编辑器"""

    def __init__(self, output_dir: str = None):
        if output_dir is None:
            output_dir = str(Path(__file__).parent.parent / "output")
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        # 主题配置
        self.theme = {
            'bg_color': '#1a1a2e',
            'grid_color': '#2d2d44',
            'text_color': '#e0e0e0',
            'wire_positive': '#ff4444',
            'wire_negative': '#4488ff',
            'wire_signal': '#ffffff',
            'component_fill': '#2a2a4a',
            'component_stroke': '#6666aa',
            'highlight': '#ffcc00',
            'node_color': '#44ff88',
            'selection': '#3b82f6',
        }
        self.sym = ElectricalSymbols(ElectricalSymbolTheme(dark=True))

    def generate_from_circuit_data(self, circuit_data: Dict, title: str = "电气原理图") -> str:
        """根据电路数据生成SVG"""
        components = circuit_data.get('components', [])
        connections = circuit_data.get('connections', [])

        svg = self._create_svg_header(title, circuit_data.get('description', ''))
        svg += self._draw_grid()
        svg += self._draw_components(components)
        svg += self._draw_connections(connections, components)
        svg += self._draw_legend()
        svg += '\n</svg>'

        return svg

    def generate_interactive_svg(self, circuit_data: Dict, title: str = "电气原理图") -> str:
        """生成可交互的SVG（包含JavaScript）"""
        components = circuit_data.get('components', [])
        connections = circuit_data.get('connections', [])

        svg = self._create_interactive_svg_header(title, circuit_data.get('description', ''))
        svg += self._draw_grid()
        svg += '\n  <!-- 交互层 -->\n'
        svg += '  <g id="connections-layer">\n'
        svg += self._draw_connections(connections, components)
        svg += '  </g>\n'
        svg += '  <g id="components-layer">\n'
        svg += self._draw_interactive_components(components)
        svg += '  </g>\n'
        svg += self._draw_legend()
        svg += self._add_interaction_script()
        svg += '\n</svg>'

        return svg

    def save_svg(self, svg_content: str, filename: str = None) -> str:
        """保存SVG文件"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            filename = f"interactive_diagram_{timestamp}.svg"

        output_path = os.path.join(self.output_dir, filename)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(svg_content)

        return output_path

    def _create_svg_header(self, title: str, subtitle: str) -> str:
        """创建SVG头部"""
        title = html.escape(str(title))
        subtitle = html.escape(str(subtitle))
        return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     xmlns:xlink="http://www.w3.org/1999/xlink"
     viewBox="0 0 1400 900"
     width="1400" height="900">
  <defs>
    <style>
      .wire-positive {{ stroke: {self.theme['wire_positive']}; stroke-width: 3; fill: none; }}
      .wire-negative {{ stroke: {self.theme['wire_negative']}; stroke-width: 3; fill: none; }}
      .wire-signal {{ stroke: {self.theme['wire_signal']}; stroke-width: 2; fill: none; }}
      .wire-lv_power {{ stroke: #58a6ff; stroke-width: 2; fill: none; }}
      .wire-can {{ stroke: #3fb950; stroke-width: 1.7; fill: none; stroke-dasharray: 6 4; }}
      .pin-annotation-bg {{ fill: #0d1117; stroke: #58a6ff; stroke-width: 1; opacity: 0.92; }}
      .pin-annotation {{ fill: #c9d1d9; font-family: Consolas, Monaco, monospace; font-size: 9px; pointer-events: none; }}
      .wire-node {{ stroke: {self.theme['node_color']}; stroke-width: 2; fill: none; }}
      .component {{ stroke: {self.theme['component_stroke']}; stroke-width: 2; fill: {self.theme['component_fill']}; cursor: move; }}
      .component:hover {{ stroke: {self.theme['highlight']}; stroke-width: 2.5; }}
      .component-selected {{ stroke: {self.theme['selection']}; stroke-width: 3; fill: {self.theme['component_fill']}; }}
      .component-text {{ fill: {self.theme['text_color']}; font-family: Consolas, Monaco, monospace; font-size: 11px; text-anchor: middle; pointer-events: none; }}
      .component-label {{ fill: {self.theme['text_color']}; font-family: Consolas, Monaco, monospace; font-size: 10px; text-anchor: middle; pointer-events: none; }}
      .text-title {{ fill: {self.theme['highlight']}; font-family: Consolas, Monaco, monospace; font-size: 18px; font-weight: bold; }}
      .text-subtitle {{ fill: {self.theme['text_color']}; font-family: Consolas, Monaco, monospace; font-size: 12px; }}
      .text-label {{ fill: {self.theme['text_color']}; font-family: Consolas, Monaco, monospace; font-size: 10px; }}
      .grid {{ stroke: {self.theme['grid_color']}; stroke-width: 0.5; }}
      .legend-bg {{ fill: {self.theme['component_fill']}; stroke: {self.theme['component_stroke']}; }}
      .terminal {{ fill: {self.theme['highlight']}; stroke: none; }}
      .node {{ fill: {self.theme['node_color']}; stroke: none; }}
    </style>
  </defs>

  <!-- 背景 -->
  <rect width="1400" height="900" fill="{self.theme['bg_color']}"/>

  <!-- 标题栏 -->
  <rect x="0" y="0" width="1400" height="50" fill="{self.theme['component_fill']}" stroke="{self.theme['component_stroke']}"/>
  <text x="700" y="25" class="text-title" text-anchor="middle">{title}</text>
  <text x="700" y="42" class="text-subtitle" text-anchor="middle">{subtitle}</text>
  <text x="10" y="30" class="text-label">日期: {datetime.now().strftime("%Y-%m-%d")}</text>
  <text x="1390" y="30" class="text-label" text-anchor="end">可拖拽编辑</text>
'''

    def _create_interactive_svg_header(self, title: str, subtitle: str) -> str:
        """创建可交互SVG头部"""
        title = html.escape(str(title))
        subtitle = html.escape(str(subtitle))
        return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     xmlns:xlink="http://www.w3.org/1999/xlink"
     viewBox="0 0 1400 900"
     width="1400" height="900"
     id="interactive-svg">
  <defs>
    <style>
      .wire-positive {{ stroke: {self.theme['wire_positive']}; stroke-width: 3; fill: none; }}
      .wire-negative {{ stroke: {self.theme['wire_negative']}; stroke-width: 3; fill: none; }}
      .wire-signal {{ stroke: {self.theme['wire_signal']}; stroke-width: 2; fill: none; }}
      .wire-lv_power {{ stroke: #58a6ff; stroke-width: 2; fill: none; }}
      .wire-can {{ stroke: #3fb950; stroke-width: 1.7; fill: none; stroke-dasharray: 6 4; }}
      .pin-annotation-bg {{ fill: #0d1117; stroke: #58a6ff; stroke-width: 1; opacity: 0.92; }}
      .pin-annotation {{ fill: #c9d1d9; font-family: Consolas, Monaco, monospace; font-size: 9px; pointer-events: none; }}
      .wire-node {{ stroke: {self.theme['node_color']}; stroke-width: 2; fill: none; }}
      .component {{ stroke: {self.theme['component_stroke']}; stroke-width: 2; fill: {self.theme['component_fill']}; cursor: move; }}
      .component:hover {{ stroke: {self.theme['highlight']}; stroke-width: 2.5; }}
      .component-selected {{ stroke: {self.theme['selection']}; stroke-width: 3; fill: {self.theme['component_fill']}; }}
      .component-text {{ fill: {self.theme['text_color']}; font-family: Consolas, Monaco, monospace; font-size: 11px; text-anchor: middle; pointer-events: none; }}
      .component-label {{ fill: {self.theme['text_color']}; font-family: Consolas, Monaco, monospace; font-size: 10px; text-anchor: middle; pointer-events: none; }}
      .text-title {{ fill: {self.theme['highlight']}; font-family: Consolas, Monaco, monospace; font-size: 18px; font-weight: bold; }}
      .text-subtitle {{ fill: {self.theme['text_color']}; font-family: Consolas, Monaco, monospace; font-size: 12px; }}
      .text-label {{ fill: {self.theme['text_color']}; font-family: Consolas, Monaco, monospace; font-size: 10px; }}
      .grid {{ stroke: {self.theme['grid_color']}; stroke-width: 0.5; }}
      .legend-bg {{ fill: {self.theme['component_fill']}; stroke: {self.theme['component_stroke']}; }}
      .terminal {{ fill: {self.theme['highlight']}; stroke: none; }}
      .node {{ fill: {self.theme['node_color']}; stroke: none; }}
      .drag-hint {{ fill: {self.theme['text_color']}; font-family: Consolas, Monaco, monospace; font-size: 10px; opacity: 0.7; }}
    </style>
  </defs>

  <!-- 背景 -->
  <rect width="1400" height="900" fill="{self.theme['bg_color']}"/>

  <!-- 标题栏 -->
  <rect x="0" y="0" width="1400" height="50" fill="{self.theme['component_fill']}" stroke="{self.theme['component_stroke']}"/>
  <text x="700" y="25" class="text-title" text-anchor="middle">{title}</text>
  <text x="700" y="42" class="text-subtitle" text-anchor="middle">{subtitle}</text>
  <text x="10" y="30" class="text-label">日期: {datetime.now().strftime("%Y-%m-%d")}</text>
  <text x="1200" y="30" class="text-label">拖拽元件可移动位置</text>
  <text x="1390" y="30" class="text-label" text-anchor="end">V1.0</text>
'''

    def _draw_grid(self) -> str:
        """绘制网格"""
        svg = '  <g class="grid">\n'
        for x in range(0, 1400, 20):
            svg += f'    <line x1="{x}" y1="0" x2="{x}" y2="900"/>\n'
        for y in range(0, 900, 20):
            svg += f'    <line x1="0" y1="{y}" x2="1400" y2="{y}"/>\n'
        svg += '  </g>\n'
        return svg

    def _draw_components(self, components: List[Dict]) -> str:
        """绘制元件"""
        svg = '  <g id="components">\n'
        for comp in components:
            svg += self._draw_component(comp)
        svg += '  </g>\n'
        return svg

    def _draw_interactive_components(self, components: List[Dict]) -> str:
        """绘制可交互元件"""
        svg = ''
        pin_counts = {}
        for comp in components:
            svg += self._draw_interactive_component(comp)
        return svg

    def _draw_component(self, comp: Dict) -> str:
        """绘制单个元件"""
        comp_type = str(comp.get('type', 'generic'))
        x = float(comp.get('x', 100))
        y = float(comp.get('y', 100))
        label = str(comp.get('label', ''))
        comp_id = html.escape(str(comp.get('id', '')), quote=True)
        props = comp.get('properties') if isinstance(comp.get('properties'), dict) else {}
        symbol = self._draw_standard_symbol(comp_type, 0, 0, label, props)
        return f'  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">\n{symbol}\n  </g>\n'

    def _draw_standard_symbol(self, comp_type: str, x: float, y: float, label: str, props: Dict) -> str:
        """Draw one component using the shared IEC-style symbol library."""
        lower_label = label.lower()
        polarity = 'neg' if '-' in label or lower_label in {'bat-', 'p-'} else 'pos'
        desc = str(props.get('desc') or props.get('role') or props.get('model') or '')
        if comp_type == 'battery':
            return self.sym.battery_terminal(x, y, label or ('BAT-' if polarity == 'neg' else 'BAT+'), polarity)
        if comp_type == 'terminal':
            target = str(props.get('target') or props.get('role') or '')
            return self.sym.output_terminal(x, y, label, target, polarity)
        if comp_type == 'fuse':
            return self.sym.fuse(x, y, label, desc)
        if comp_type == 'contactor':
            return self.sym.contactor(x, y, label, desc)
        if comp_type == 'resistor':
            return self.sym.precharge_resistor(x, y, label or 'R', desc or '预充电阻')
        if comp_type == 'sensor':
            return self.sym.current_transformer(x, y, label or 'CT', desc or '电流传感器')
        if comp_type == 'msd':
            return self.sym.disconnect_switch(x, y, label or 'MSD', desc or '手动维修开关')
        if comp_type == 'motor':
            return self.sym.motor(x, y, label or 'M', desc or '电机控制器')
        if comp_type == 'bms':
            return self.sym.bms_controller(x, y, label or 'BMS', desc or '电池管理系统')
        if comp_type == 'insulation_detector':
            return self.sym.insulation_detector(x, y, label or 'IMD', desc or '绝缘检测仪')
        if comp_type == 'can_bridge':
            return self.sym.can_bridge(x, y, label or 'CAN桥', desc or 'CAN网桥')
        if comp_type == 'connector':
            pins = props.get('pins') if isinstance(props.get('pins'), list) else []
            return self.sym.connector(x, y, label or 'J', [str(pin) for pin in pins])
        if comp_type == 'bus':
            bus_polarity = 'neg' if '-' in label else 'pos'
            return self.sym.busbar(int(x - 55), int(y), int(x + 55), int(y), label, bus_polarity)
        if comp_type == 'node':
            return self.sym.hv_connection_point(x, y, label, polarity)
        if comp_type in {'ground', 'pe'} or 'PE' in label.upper() or '接地' in label:
            return self.sym.ground(x, y, label or 'PE')
        return self.sym.generic_box(x, y, label or comp_type, desc, width=110, height=54)

    def _draw_interactive_component(self, comp: Dict) -> str:
        """绘制可交互元件"""
        comp_type = comp.get('type', 'generic')
        x = comp.get('x', 100)
        y = comp.get('y', 100)
        label = html.escape(str(comp.get('label', '')))
        comp_id = html.escape(str(comp.get('id', '')), quote=True)

        # 基础元件组
        base = self._draw_component(comp)

        # 添加交互层
        # 获取元件尺寸，和标准符号库的可视尺寸保持一致
        w, h = self._component_size(str(comp_type))

        # 透明热区用于拖拽
        return f'''    <g class="interactive-component" data-id="{comp_id}" data-type="{comp_type}" transform="translate({x},{y})">
      <rect x="{-w//2}" y="{-h//2}" width="{w}" height="{h}" fill="transparent" class="drag-area"/>
    </g>
{base}
'''

    def _draw_connections(self, connections: List[Dict], components: List[Dict]) -> str:
        """绘制连接线"""
        if not connections:
            return ''

        # 创建元件位置映射
        comp_map = {c['id']: c for c in components}
        svg = ''
        pin_counts = {}

        for conn in connections:
            from_id = conn.get('from', '')
            to_id = conn.get('to', '')
            wire_type = conn.get('wire_type', 'signal')
            label = conn.get('label', '')

            from_comp = comp_map.get(from_id)
            to_comp = comp_map.get(to_id)

            if from_comp and to_comp:
                if wire_type == 'pin_annotation':
                    svg += self._draw_pin_annotation(conn, from_comp, to_comp, pin_counts)
                    continue
                fx, fy = self._connection_anchor(from_comp, conn.get('from_pin', ''), 'out')
                tx, ty = self._connection_anchor(to_comp, conn.get('to_pin', ''), 'in')

                svg += self._draw_connection(fx, fy, tx, ty, wire_type, label, from_id, to_id)

        return svg

    def _draw_connection(self, x1: int, y1: int, x2: int, y2: int, wire_type: str, label: str, from_id: str, to_id: str) -> str:
        """绘制单条连接线"""
        wire_class = f'wire-{wire_type}' if wire_type in ['positive', 'negative', 'signal', 'lv_power', 'can'] else 'wire-signal'
        label = html.escape(str(label))
        from_id = html.escape(str(from_id), quote=True)
        to_id = html.escape(str(to_id), quote=True)

        # 直线连接（带折点）
        mid_x = (x1 + x2) // 2

        # 多段线以避免直线穿过元件
        svg = f'  <path d="M {x1} {y1} L {mid_x} {y1} L {mid_x} {y2} L {x2} {y2}" class="{wire_class}" data-from="{from_id}" data-to="{to_id}"/>\n'

        # 添加标签
        if label:
            label_x = mid_x
            label_y = (y1 + y2) // 2 - 10
            svg += f'  <text x="{label_x}" y="{label_y}" class="text-label" text-anchor="middle">{label}</text>\n'

        return svg

    def _draw_pin_annotation(self, conn: Dict, from_comp: Dict, to_comp: Dict, pin_counts: Dict[str, int]) -> str:
        """Render a low-voltage/CAN relationship as mutual pin text, not as a wire."""
        from_id = str(conn.get('from', ''))
        to_id = str(conn.get('to', ''))
        from_pin = str(conn.get('from_pin') or '?')
        to_pin = str(conn.get('to_pin') or '?')
        label = str(conn.get('label') or '')
        from_label = str(to_comp.get('label') or to_id)
        to_label = str(from_comp.get('label') or from_id)
        from_text = f"{from_pin} -> {from_label} {to_pin}"
        to_text = f"{to_pin} <- {to_label} {from_pin}"
        if label:
            from_text += f" ({label})"
            to_text += f" ({label})"
        return (
            self._draw_pin_annotation_text(from_comp, from_text, pin_counts, 'out')
            + self._draw_pin_annotation_text(to_comp, to_text, pin_counts, 'in')
        )

    def _draw_pin_annotation_text(self, comp: Dict, text: str, pin_counts: Dict[str, int], side: str) -> str:
        comp_id = str(comp.get('id', 'component'))
        idx = pin_counts.get(comp_id, 0)
        pin_counts[comp_id] = idx + 1
        x = float(comp.get('x', 0))
        y = float(comp.get('y', 0))
        width, height = self._component_size(str(comp.get('type', 'generic')))
        box_w = min(245, max(110, len(text) * 5 + 20))
        row_h = 14
        offset_y = -height / 2 + 12 + idx * row_h
        if idx >= 7:
            offset_y = height / 2 + 18 + (idx - 7) * row_h
        if side == 'out':
            box_x = x + width / 2 + 12
            text_x = box_x + 6
            anchor = "start"
        else:
            box_x = x - width / 2 - 12 - box_w
            text_x = box_x + box_w - 6
            anchor = "end"
        box_y = y + offset_y - 10
        escaped = html.escape(text)
        return (
            f'  <rect x="{box_x:.1f}" y="{box_y:.1f}" width="{box_w:.1f}" height="13" rx="3" class="pin-annotation-bg"/>\n'
            f'  <text x="{text_x:.1f}" y="{box_y + 9:.1f}" class="pin-annotation" text-anchor="{anchor}">{escaped}</text>\n'
        )

    def _component_size(self, comp_type: str) -> tuple:
        sizes = {
            'battery': (68, 32),
            'fuse': (70, 45),
            'contactor': (70, 88),
            'resistor': (100, 60),
            'sensor': (64, 58),
            'motor': (60, 60),
            'msd': (66, 62),
            'charger': (70, 50),
            'bms': (140, 100),
            'insulation_detector': (120, 74),
            'can_bridge': (120, 66),
            'connector': (86, 130),
            'terminal': (74, 32),
            'bus': (120, 18),
            'node': (18, 18),
            'ground': (70, 50),
            'pe': (70, 50),
        }
        return sizes.get(comp_type, (110, 54))

    def _connection_anchor(self, comp: Dict, pin: str, direction: str) -> tuple:
        """Return an absolute connection point for a component pin."""
        x = float(comp.get('x', 0))
        y = float(comp.get('y', 0))
        comp_type = str(comp.get('type', 'generic'))
        pin_key = self._pin_key(pin)
        offsets = self._pin_offsets(comp_type)
        if pin_key in offsets:
            dx, dy = offsets[pin_key]
            return x + dx, y + dy

        if comp_type == 'bms':
            return (x + 65, y) if direction == 'out' else (x - 65, y)
        if comp_type == 'insulation_detector':
            return (x + 60, y) if direction == 'out' else (x - 60, y)
        if comp_type == 'can_bridge':
            return (x + 55, y) if direction == 'out' else (x - 55, y)
        if comp_type in ('terminal', 'node'):
            return x, y
        return (x + 55, y) if direction == 'out' else (x - 55, y)

    def _pin_key(self, pin: str) -> str:
        raw = str(pin or '').strip()
        aliases = {
            '端子1': 'T1',
            '端子2': 'T2',
            '输入+': 'INPUT+',
            '输出+': 'OUTPUT+',
            '车身/机壳': 'PE',
            '菊花链+': 'CANH',
            '菊花链-': 'CANL',
        }
        if raw in aliases:
            return aliases[raw]
        text = raw.upper()
        text = text.replace(' ', '').replace('_', '').replace('-', '').replace('/', '')
        return text

    def _pin_offsets(self, comp_type: str) -> Dict[str, tuple]:
        bms = {
            'J2PIN1': (-65, -10),
            'J2PIN2': (-65, 2),
            'J2PIN4': (-65, 14),
            'J2PIN5': (-65, 14),
            'J2PIN6': (-65, 26),
            'J2PIN13': (-65, 38),
            'J2PIN15': (-65, 38),
            'J2PIN23': (-65, 14),
            'J2PIN24': (-65, 26),
            'J2POWEROUTPUT': (-65, 26),
            'J2POWEROUTPUT1': (-65, 26),
            'J2POWEROUTPUT2': (-65, 14),
            'J2POWERL1': (-65, 38),
            'J2POWERL2': (-65, 38),
            'J2PWMOUTL1': (-65, 26),
            'J212V': (-65, -10),
            'J224V': (-65, 26),
            'J25V': (-65, 14),
            'J2GND': (-65, 2),
            'J3PIN7': (65, -10),
            'J3PIN8': (65, 2),
            'J3PIN10': (65, 14),
            'J3PIN11': (65, 26),
            'J3PIN25': (65, 38),
            'J3PIN26': (65, 38),
            'J3CAN1H': (65, -10),
            'J3CAN1L': (65, 2),
            'J3CAN2H': (65, 14),
            'J3CAN2L': (65, 26),
            'J3CAN3H': (65, 38),
            'J3CAN3L': (65, 38),
            'J1PIN1': (0, -50),
            'J1PIN8': (0, -50),
            'J1PIN10': (0, -50),
            'J1PIN15': (0, -50),
            'J1HVB+': (0, -50),
            'J1HVB': (0, -50),
            'J1HVB-': (0, -50),
            'J1HVP+': (0, -50),
            'J1HVP-': (0, -50),
        }
        insulation = {
            'VIN': (-55, -34),
            'GND': (-55, -34),
            'CANH': (-55, 30),
            'CANL': (-55, 30),
            'BAT+': (55, -34),
            'HV+': (55, -34),
            'HVB+': (55, -34),
            'BAT-': (55, -34),
            'HV-': (55, -34),
            'HVB-': (55, -34),
            'KE': (55, 30),
            'PE': (55, 30),
            'HVIL': (55, 30),
            'V+': (-40, -34),
            'V-': (-25, -34),
            'EG': (-10, -34),
            'LD': (5, -34),
            'VC': (20, -34),
            'I+': (35, -34),
            'I-': (48, -34),
            'LV': (-40, 30),
            'C': (-25, 30),
            'X': (-10, 30),
            'B': (5, 30),
            'A': (20, 30),
            'VS': (35, 30),
            'VI+': (48, 30),
        }
        can_bridge = {
            'VCC': (-55, 20),
            'GND': (-55, 32),
            'CANINH': (-55, -10),
            'CANINL': (-55, 2),
            'CANOUTH': (55, -10),
            'CANOUTL': (55, 2),
            'CAN1H': (-55, -10),
            'CAN1L': (-55, 2),
            'CAN2H': (55, -10),
            'CAN2L': (55, 2),
        }
        sensor = {
            'INPUT+': (-28, 0),
            'OUTPUT+': (28, 0),
            'VCC': (-10, -24),
            'DVCC': (-10, -24),
            'GND': (10, -24),
            'CGND': (10, -24),
            'BCANH': (-10, -24),
            'ACANL': (10, -24),
            'CANH': (-10, -24),
            'CANL': (10, -24),
        }
        terminal = {'+': (0, 0), '-': (0, 0)}
        generic = {
            'A1': (-12, -40),
            'A2': (12, -40),
            'T1': (-30, 0),
            'T2': (30, 0),
            '1': (-30, 0),
            '2': (30, 0),
            '+': (0, 0),
            '-': (0, 0),
        }
        maps = {
            'bms': bms,
            'insulation_detector': insulation,
            'can_bridge': can_bridge,
            'sensor': sensor,
            'terminal': terminal,
            'node': terminal,
            'generic': generic,
            'contactor': generic,
            'resistor': generic,
            'battery': terminal,
        }
        return maps.get(comp_type, generic)

    def _draw_battery(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制电池"""
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-40" y="-30" width="80" height="60" rx="8"/>
    <line x1="-30" y1="-20" x2="-30" y2="20" stroke="{self.theme['wire_positive']}" stroke-width="4"/>
    <line x1="-15" y1="-12" x2="-15" y2="12" stroke="{self.theme['wire_positive']}" stroke-width="2"/>
    <line x1="0" y1="-20" x2="0" y2="20" stroke="{self.theme['wire_negative']}" stroke-width="4"/>
    <line x1="15" y1="-12" x2="15" y2="12" stroke="{self.theme['wire_negative']}" stroke-width="2"/>
    <text x="35" y="-5" class="component-text" fill="{self.theme['wire_positive']}" font-size="12">+</text>
    <text x="20" y="-5" class="component-text" fill="{self.theme['wire_negative']}" font-size="12">-</text>
    <text x="0" y="50" class="component-label">{label}</text>
  </g>
'''

    def _draw_fuse(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制熔断器"""
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-25" y="-12" width="50" height="24" rx="4"/>
    <line x1="-15" y1="-8" x2="15" y2="8" stroke="{self.theme['highlight']}" stroke-width="2"/>
    <line x1="-15" y1="8" x2="15" y2="-8" stroke="{self.theme['highlight']}" stroke-width="2"/>
    <text x="0" y="30" class="component-label">{label}</text>
  </g>
'''

    def _draw_contactor(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制接触器"""
        # 处理多行标签
        lines = label.split('\n') if '\n' in label else [label]
        line1 = lines[0] if lines else ''
        line2 = lines[1] if len(lines) > 1 else ''

        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-35" y="-25" width="70" height="50" rx="5"/>
    <line x1="-20" y1="-25" x2="-20" y2="25" stroke="{self.theme['component_stroke']}" stroke-width="2"/>
    <line x1="20" y1="-25" x2="20" y2="25" stroke="{self.theme['component_stroke']}" stroke-width="2"/>
    <circle cx="0" cy="-30" r="6"/>
    <line x1="0" y1="-36" x2="0" y2="-30" class="wire-signal"/>
    <text x="0" y="5" class="component-text">{line1}</text>
    <text x="0" y="20" class="component-label">{line2}</text>
  </g>
'''

    def _draw_resistor(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制电阻"""
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-30" y="-15" width="60" height="30" rx="4"/>
    <text x="0" y="5" class="component-text">{label}</text>
  </g>
'''

    def _draw_sensor(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制传感器"""
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <circle cx="0" cy="0" r="22"/>
    <text x="0" y="5" class="component-text" font-size="14">A</text>
    <text x="0" y="35" class="component-label">{label}</text>
  </g>
'''

    def _draw_motor(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制电机"""
        lines = label.split('\n') if '\n' in label else [label]
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <circle cx="0" cy="0" r="28"/>
    <text x="0" y="6" class="component-text" font-size="16" font-weight="bold">M</text>
    <text x="0" y="45" class="component-label">{lines[0] if lines else ''}</text>
    <text x="0" y="60" class="component-label">{lines[1] if len(lines) > 1 else ''}</text>
  </g>
'''

    def _draw_msd(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制MSD"""
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-30" y="-15" width="60" height="30" rx="4"/>
    <line x1="-20" y1="-15" x2="-20" y2="15" stroke="{self.theme['component_stroke']}" stroke-width="2"/>
    <line x1="20" y1="-15" x2="20" y2="15" stroke="{self.theme['component_stroke']}" stroke-width="2"/>
    <line x1="-20" y1="0" x2="20" y2="0" stroke="{self.theme['component_stroke']}" stroke-width="2"/>
    <text x="0" y="35" class="component-label">{label}</text>
  </g>
'''

    def _draw_charger(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制充电器"""
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-35" y="-25" width="70" height="50" rx="5"/>
    <text x="0" y="5" class="component-text" font-size="14">⚡</text>
    <text x="0" y="40" class="component-label">{label}</text>
  </g>
'''

    def _draw_bms(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制BMS"""
        lines = label.split('\n') if '\n' in label else [label]
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-65" y="-56" width="130" height="112" rx="8"/>
    <text x="0" y="-36" class="component-text" font-size="14" font-weight="bold">BMS</text>
    <text x="0" y="-20" class="component-label">{lines[0] if lines else ''}</text>
    <text x="0" y="-6" class="component-label">{lines[1] if len(lines) > 1 else ''}</text>
    {self._draw_pin_labels([('-65','-36','J2 PWR'),('-65','-12','L1'),('-65','0','L2'),('-65','12','PWM'),('-65','36','J1 HVB+'),('-65','48','J1 HVB-')], 'left')}
    {self._draw_pin_labels([('65','-36','12V'),('65','-26','24V'),('65','-16','5V'),('65','-6','GND'),('65','12','CAN1H'),('65','24','CAN1L'),('65','36','CAN2H'),('65','48','CAN2L')], 'right')}
  </g>
'''

    def _draw_insulation_detector(self, x: int, y: int, label: str, comp_id: str) -> str:
        lines = self._label_lines(label, max_lines=2, max_chars=14)
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-75" y="-56" width="150" height="112" rx="8"/>
    <text x="0" y="-34" class="component-text" font-size="13" font-weight="bold">绝缘检测</text>
    <text x="0" y="-16" class="component-label">{lines[0] if lines else ''}</text>
    <text x="0" y="-2" class="component-label">{lines[1] if len(lines) > 1 else ''}</text>
    {self._draw_pin_labels([('-75','-32','BAT+'),('-75','-18','BAT-'),('-75','28','VIN'),('-75','42','GND')], 'left')}
    {self._draw_pin_labels([('75','-34','KE/PE'),('75','18','CANH'),('75','34','CANL')], 'right')}
  </g>
'''

    def _draw_can_bridge(self, x: int, y: int, label: str, comp_id: str) -> str:
        lines = self._label_lines(label, max_lines=2, max_chars=14)
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-75" y="-48" width="150" height="96" rx="8"/>
    <text x="0" y="-28" class="component-text" font-size="13" font-weight="bold">CAN网桥</text>
    <text x="0" y="-10" class="component-label">{lines[0] if lines else ''}</text>
    {self._draw_pin_labels([('-75','-34','VCC'),('-75','-20','GND'),('-75','-4','CANIN_H'),('-75','12','CANIN_L'),('-75','30','CAN1H'),('-75','44','CAN1L')], 'left')}
    {self._draw_pin_labels([('75','-4','CANOUT_H'),('75','12','CANOUT_L'),('75','30','CAN2H'),('75','44','CAN2L')], 'right')}
  </g>
'''

    def _draw_connector(self, x: int, y: int, label: str, comp_id: str) -> str:
        lines = self._label_lines(label, max_lines=5, max_chars=10)
        text = self._svg_text_lines(lines, start_y=-28, line_height=14, css_class="component-label")
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-55" y="-60" width="110" height="120" rx="5"/>
    <text x="0" y="-42" class="component-text" font-size="13" font-weight="bold">连接器</text>
{text}
  </g>
'''

    def _draw_pin_labels(self, pins: List[tuple], side: str) -> str:
        rows = []
        anchor = "end" if side == "left" else "start"
        text_x = -7 if side == "left" else 7
        for px, py, label in pins:
            rows.append(f'    <circle cx="{px}" cy="{py}" r="3.5" class="terminal"/>')
            rows.append(f'    <text x="{float(px) + text_x}" y="{float(py) + 3}" class="component-label" text-anchor="{anchor}">{html.escape(str(label))}</text>')
        return "\n".join(rows)

    def _draw_bus(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制汇流排"""
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-30" y="-5" width="60" height="10" rx="2"/>
    <text x="0" y="-15" class="component-label">{label}</text>
  </g>
'''

    def _draw_node(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制节点"""
        return f'''  <g class="component node" data-id="{comp_id}" transform="translate({x},{y})">
    <circle cx="0" cy="0" r="5"/>
  </g>
'''

    def _draw_generic(self, x: int, y: int, label: str, comp_id: str) -> str:
        """绘制通用元件"""
        lines = self._label_lines(label, max_lines=3, max_chars=12)
        text = self._svg_text_lines(lines, start_y=-8, line_height=16, css_class="component-text")
        return f'''  <g class="component" data-id="{comp_id}" transform="translate({x},{y})">
    <rect x="-55" y="-27" width="110" height="54" rx="5"/>
{text}
  </g>
'''

    def _label_lines(self, label: str, max_lines: int = 3, max_chars: int = 12) -> List[str]:
        """Split labels into short SVG text rows without relying on CSS wrapping."""
        raw_lines = [part.strip() for part in str(label or "").replace("\\n", "\n").splitlines() if part.strip()]
        if not raw_lines:
            return [""]
        lines: List[str] = []
        for raw in raw_lines:
            text = raw
            while text and len(lines) < max_lines:
                lines.append(text[:max_chars])
                text = text[max_chars:]
            if len(lines) >= max_lines:
                break
        if len(lines) == max_lines and any(len(part) > max_chars for part in raw_lines):
            lines[-1] = lines[-1][: max(1, max_chars - 1)] + "…"
        return [html.escape(line) for line in lines[:max_lines]]

    def _svg_text_lines(self, lines: List[str], start_y: int, line_height: int, css_class: str) -> str:
        rows = []
        for idx, line in enumerate(lines):
            rows.append(f'    <text x="0" y="{start_y + idx * line_height}" class="{css_class}">{line}</text>')
        return "\n".join(rows)

    def _draw_legend(self) -> str:
        """绘制图例"""
        x = 50
        y = 820

        return f'''
  <!-- 图例 -->
  <rect x="{x}" y="{y}" width="350" height="70" rx="8" class="legend-bg"/>
  <text x="{x + 10}" y="{y + 20}" class="text-label" font-weight="bold">图例：</text>
  <line x1="{x + 10}" y1="{y + 35}" x2="{x + 40}" y2="{y + 35}" class="wire-positive"/>
  <text x="{x + 50}" y="{y + 38}" class="text-label">高压正极</text>
  <line x1="{x + 120}" y1="{y + 35}" x2="{x + 150}" y2="{y + 35}" class="wire-negative"/>
  <text x="{x + 160}" y="{y + 38}" class="text-label">高压负极</text>
  <line x1="{x + 10}" y1="{y + 55}" x2="{x + 40}" y2="{y + 55}" class="wire-signal"/>
  <text x="{x + 50}" y="{y + 58}" class="text-label">信号线</text>
  <circle cx="{x + 135}" cy="{y + 55}" r="4" class="node"/>
  <text x="{x + 150}" y="{y + 58}" class="text-label">连接点</text>
'''

    def _add_interaction_script(self) -> str:
        """添加交互脚本"""
        return '''
  <!-- 交互脚本 -->
  <script type="text/javascript">
  <![CDATA[
    (function() {
      var svg = document.getElementById('interactive-svg');
      var components = svg.querySelectorAll('.component');
      var selectedComponent = null;
      var isDragging = false;
      var dragOffset = { x: 0, y: 0 };

      // 鼠标按下
      function onMouseDown(e) {
        var target = e.target.closest('.component, .interactive-component');
        if (!target) return;

        var compId = target.getAttribute('data-id');
        selectedComponent = svg.querySelector('.component[data-id="' + compId + '"]');

        if (selectedComponent) {
          isDragging = true;

          // 获取SVG的transform
          var pt = svg.createSVGPoint();
          pt.x = e.clientX;
          pt.y = e.clientY;
          var svgP = pt.matrixTransform(svg.getScreenCTM().inverse());

          var transform = selectedComponent.getAttribute('transform') || '';
          var match = transform.match(/translate\\(([^,]+),([^)]+)\\)/);
          var compX = match ? parseFloat(match[1]) : 0;
          var compY = match ? parseFloat(match[2]) : 0;

          dragOffset.x = svgP.x - compX;
          dragOffset.y = svgP.y - compY;

          selectedComponent.classList.add('component-selected');
          e.preventDefault();
        }
      }

      // 鼠标移动
      function onMouseMove(e) {
        if (!isDragging || !selectedComponent) return;

        var pt = svg.createSVGPoint();
        pt.x = e.clientX;
        pt.y = e.clientY;
        var svgP = pt.matrixTransform(svg.getScreenCTM().inverse());

        var newX = svgP.x - dragOffset.x;
        var newY = svgP.y - dragOffset.y;

        // 限制在画布内
        newX = Math.max(50, Math.min(1350, newX));
        newY = Math.max(60, Math.min(850, newY));

        selectedComponent.setAttribute('transform', 'translate(' + newX + ',' + newY + ')');

        // 更新交互层
        var interactive = svg.querySelector('.interactive-component[data-id="' + selectedComponent.getAttribute('data-id') + '"]');
        if (interactive) {
          interactive.setAttribute('transform', 'translate(' + newX + ',' + newY + ')');
        }

        e.preventDefault();
      }

      // 鼠标释放
      function onMouseUp(e) {
        if (selectedComponent) {
          selectedComponent.classList.remove('component-selected');
        }
        isDragging = false;
        selectedComponent = null;
      }

      // 添加事件监听
      svg.addEventListener('mousedown', onMouseDown);
      svg.addEventListener('mousemove', onMouseMove);
      svg.addEventListener('mouseup', onMouseUp);
      svg.addEventListener('mouseleave', onMouseUp);

      // 触摸支持
      svg.addEventListener('touchstart', function(e) {
        if (e.touches.length === 1) {
          var touch = e.touches[0];
          onMouseDown({ target: document.elementFromPoint(touch.clientX, touch.clientY), clientX: touch.clientX, clientY: touch.clientY, preventDefault: function() { e.preventDefault(); } });
        }
      }, { passive: false });

      svg.addEventListener('touchmove', function(e) {
        if (e.touches.length === 1 && isDragging) {
          var touch = e.touches[0];
          onMouseMove({ clientX: touch.clientX, clientY: touch.clientY, preventDefault: function() { e.preventDefault(); } });
        }
      }, { passive: false });

      svg.addEventListener('touchend', onMouseUp);

      console.log('Interactive SVG Editor loaded');
    })();
  ]]>
  </script>
'''


# 全局实例
editor = InteractiveSVGEditor()


if __name__ == "__main__":
    # 测试
    editor_instance = InteractiveSVGEditor()

    test_data = {
        "components": [
            {"id": "battery", "type": "battery", "label": "电池包\n320V", "x": 100, "y": 250},
            {"id": "fuse", "type": "fuse", "label": "FU1", "x": 250, "y": 180},
            {"id": "km1", "type": "contactor", "label": "KM1\n主正", "x": 400, "y": 180},
            {"id": "km2", "type": "contactor", "label": "KM2\n主负", "x": 400, "y": 320},
            {"id": "mcu", "type": "motor", "label": "MCU\n控制器", "x": 600, "y": 250},
            {"id": "bms", "type": "bms", "label": "BMS\n主控", "x": 250, "y": 80},
        ],
        "connections": [
            {"from": "battery", "to": "fuse", "wire_type": "positive", "label": "+"},
            {"from": "fuse", "to": "km1", "wire_type": "positive"},
            {"from": "battery", "to": "km2", "wire_type": "negative", "label": "-"},
            {"from": "km1", "to": "mcu", "wire_type": "positive"},
            {"from": "km2", "to": "mcu", "wire_type": "negative"},
        ],
        "description": "测试电路"
    }

    svg = editor_instance.generate_interactive_svg(test_data, "交互式电气原理图")
    path = editor_instance.save_svg(svg, "test_interactive.svg")
    print(f"SVG已生成: {path}")
