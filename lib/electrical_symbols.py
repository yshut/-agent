"""
电气符号库 - 基于DXF参考图纸 + IEC 60617标准
用于BMS高压配电箱原理图绘制

所有符号返回SVG字符串片段（<g>元素），调用方只需 translate 到目标坐标。
优先使用DXF参考文件中的符号样式，IEC标准作为补充。

DXF参考文件: 202604-高压箱原理图-机车电源.dxf
- 接触器: 圆弧(bubble)触点 + 线圈矩形
- 熔断器: 矩形框 + 水平连线
- 电流传感器: 双竖线(磁环) + 横穿母排
- 绝缘检测模块: 矩形框 + 顶部/底部引脚
"""

import html
from typing import Dict, List, Optional, Tuple


class ElectricalSymbolTheme:
    """符号配色方案"""

    def __init__(self, dark: bool = False):
        if dark:
            self.bg = '#1a1a2e'
            self.stroke = '#c9d1d9'
            self.fill = '#2a2a4a'
            self.text = '#e0e0e0'
            self.positive = '#ff4444'
            self.negative = '#4488ff'
            self.signal = '#ffffff'
            self.lv_power = '#58a6ff'
            self.can = '#3fb950'
            self.highlight = '#ffcc00'
            self.node = '#44ff88'
        else:
            self.bg = '#ffffff'
            self.stroke = '#333333'
            self.fill = '#ffffff'
            self.text = '#333333'
            self.positive = '#c41e3a'
            self.negative = '#1e5aa8'
            self.signal = '#666666'
            self.lv_power = '#2266aa'
            self.can = '#228b22'
            self.highlight = '#ff6600'
            self.node = '#333333'


class ElectricalSymbols:
    """IEC标准电气符号绘制器"""

    def __init__(self, theme: Optional[ElectricalSymbolTheme] = None):
        self.t = theme or ElectricalSymbolTheme(dark=False)
        self.stroke_w = '1.5'
        self.stroke_w_thin = '1'
        self.stroke_w_thick = '2.5'

    # ========== 高压主回路符号 ==========

    def battery_terminal(self, x: int, y: int, label: str, polarity: str = 'pos') -> str:
        """DXF风格电池端子框（BAT+ / BAT-）
        来自参考图纸: 小矩形端子框 + 粗连线。
        不画电池图标，用矩形端子框表示。
        polarity: 'pos' 红底白字, 'neg' 蓝底白字
        """
        color = self.t.positive if polarity == 'pos' else self.t.negative
        bg = '#fff0f0' if polarity == 'pos' else '#f0f4ff'
        return f'''<g transform="translate({x},{y})">
  <rect x="-28" y="-13" width="56" height="26" rx="2" fill="{bg}" stroke="{color}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="5" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="12" font-weight="bold" fill="{color}">{html.escape(label)}</text>
  <line x1="28" y1="0" x2="40" y2="0" stroke="{color}" stroke-width="{self.stroke_w_thick}"/>
</g>'''

    def output_terminal(self, x: int, y: int, label: str, target: str = '', polarity: str = 'pos') -> str:
        """DXF风格输出端子框（P+ / P-）
        来自参考图纸: 小矩形端子框 + 独立标注，不合并。
        target 为输出目标设备名。
        """
        color = self.t.positive if polarity == 'pos' else self.t.negative
        bg = '#fff0f0' if polarity == 'pos' else '#f0f4ff'
        text = label
        if target:
            text = f'{label} ({target})'
        return f'''<g transform="translate({x},{y})">
  <rect x="-33" y="-13" width="66" height="26" rx="2" fill="{bg}" stroke="{color}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="5" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="11" font-weight="bold" fill="{color}">{html.escape(text)}</text>
  <line x1="-33" y1="0" x2="-45" y2="0" stroke="{color}" stroke-width="{self.stroke_w_thick}"/>
</g>'''

    def hv_connection_point(self, x: int, y: int, label: str = '', polarity: str = 'pos') -> str:
        """高压连接点（母排上的T形分支点）
        用粗圆点表示母排上的分支连接。
        """
        color = self.t.positive if polarity == 'pos' else self.t.negative
        svg = f'<circle cx="{x}" cy="{y}" r="5" fill="{color}" stroke="none"/>'
        if label:
            svg += f'\n<text x="{x}" y="{y - 12}" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="10" fill="{color}">{html.escape(label)}</text>'
        return svg

    def busbar(self, x1: int, y1: int, x2: int, y2: int, label: str = '', polarity: str = 'pos') -> str:
        """汇流排（粗横线）
        polarity: 'pos' 红色, 'neg' 蓝色
        """
        color = self.t.positive if polarity == 'pos' else self.t.negative
        svg = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="4" stroke-linecap="round"/>'
        if label:
            lx = x1
            ly = y1 - 10 if y1 == y2 else y1
            anchor = 'start'
            svg += f'\n<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-family="SimHei,黑体,Arial" font-size="11" font-weight="bold" fill="{color}">{html.escape(label)}</text>'
        return svg

    # ========== 熔断器符号 ==========

    def fuse(self, x: int, y: int, label: str = '', desc: str = '', orientation: str = 'horizontal') -> str:
        """DXF风格熔断器符号
        来自参考图纸: 矩形框(7x2.2) + 水平连线穿过。
        DXF几何: LWPOLYLINE rect + horizontal LINE through center
        orientation: 'horizontal' 水平, 'vertical' 垂直
        """
        if orientation == 'vertical':
            svg = f'''<g transform="translate({x},{y})">
  <rect x="-8" y="-18" width="16" height="36" rx="1" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="0" y1="-18" x2="0" y2="18" stroke="{self.t.stroke}" stroke-width="2"/>
  <line x1="0" y1="-18" x2="0" y2="-28" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="0" y1="18" x2="0" y2="28" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
</g>'''
        else:
            svg = f'''<g transform="translate({x},{y})">
  <rect x="-22" y="-8" width="44" height="16" rx="1" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-22" y1="0" x2="22" y2="0" stroke="{self.t.stroke}" stroke-width="2"/>
  <line x1="-22" y1="0" x2="-32" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="22" y1="0" x2="32" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
</g>'''
        if label:
            svg = svg.replace('</g>', f'  <text x="0" y="25" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="10" fill="{self.t.text}">{html.escape(label)}</text>\n</g>')
        if desc:
            svg = svg.replace('</g>', f'  <text x="0" y="37" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.signal}">{html.escape(desc)}</text>\n</g>')
        return svg

    # ========== 接触器符号 ==========

    def contactor(self, x: int, y: int, label: str = '', desc: str = '', nc: bool = False) -> str:
        """DXF风格接触器符号（气泡触点 + 线圈矩形）
        来自参考图纸: 圆弧(bubble)表示触点，上方矩形表示线圈。
        DXF几何: arcs at r=0.4, coil rectangle, A1/A2 labels
        nc: True=常闭, False=常开（默认）
        """
        # 主触点部分 - DXF风格：左右竖线(固定触点) + 半圆弧(动触点)
        if nc:
            # 常闭：半圆弧连接左右竖线
            contact_svg = f'''  <line x1="-22" y1="-18" x2="-22" y2="18" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="22" y1="-18" x2="22" y2="18" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <path d="M -22 0 A 6 6 0 0 1 -10 0 A 6 6 0 0 1 2 0 A 6 6 0 0 1 14 0 A 6 6 0 0 1 22 0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}" fill="none"/>
  <line x1="-22" y1="0" x2="22" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>'''
        else:
            # 常开：半圆弧不连接右竖线（DXF style bubble contacts）
            contact_svg = f'''  <line x1="-22" y1="-18" x2="-22" y2="18" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="22" y1="-18" x2="22" y2="18" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <path d="M -22 0 A 6 6 0 0 1 -10 0 A 6 6 0 0 1 2 0 A 6 6 0 0 1 14 0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}" fill="none"/>'''

        # 线圈（上方矩形）- DXF风格：窄矩形 + A1/A2文字
        svg = f'''<g transform="translate({x},{y})">
  <rect x="-14" y="-42" width="28" height="16" rx="2" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="-30" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="8" fill="{self.t.text}">A1 A2</text>
  <line x1="0" y1="-26" x2="0" y2="-18" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
{contact_svg}
  <line x1="-32" y1="0" x2="-22" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="22" y1="0" x2="32" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="32" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="10" fill="{self.t.text}">{html.escape(label)}</text>'''
        if desc:
            svg += f'\n  <text x="0" y="44" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.signal}">{html.escape(desc)}</text>'
        svg += '\n</g>'
        return svg

    def contactor_coil(self, x: int, y: int, label: str = '') -> str:
        """接触器线圈符号（独立）"""
        svg = f'''<g transform="translate({x},{y})">
  <rect x="-15" y="-10" width="30" height="20" rx="2" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="0" y1="-10" x2="0" y2="-18" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="0" y1="10" x2="0" y2="18" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="4" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.text}">{html.escape(label)}</text>
</g>'''
        return svg

    def contactor_contact_no(self, x: int, y: int, label: str = '') -> str:
        """常开触点符号（独立）"""
        svg = f'''<g transform="translate({x},{y})">
  <line x1="-15" y1="-15" x2="-15" y2="15" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="15" y1="-15" x2="15" y2="15" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-15" y1="5" x2="8" y2="-10" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-25" y1="0" x2="-15" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="15" y1="0" x2="25" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="30" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.text}">{html.escape(label)}</text>
</g>'''
        return svg

    def contactor_contact_nc(self, x: int, y: int, label: str = '') -> str:
        """常闭触点符号（独立）"""
        svg = f'''<g transform="translate({x},{y})">
  <line x1="-15" y1="-15" x2="-15" y2="15" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="15" y1="-15" x2="15" y2="15" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-15" y1="0" x2="15" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-25" y1="0" x2="-15" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="15" y1="0" x2="25" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="30" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.text}">{html.escape(label)}</text>
</g>'''
        return svg

    # ========== 电阻符号 ==========

    def resistor(self, x: int, y: int, label: str = '', desc: str = '', orientation: str = 'horizontal') -> str:
        """IEC标准电阻符号（矩形框）"""
        if orientation == 'vertical':
            svg = f'''<g transform="translate({x},{y})">
  <rect x="-10" y="-25" width="20" height="50" rx="2" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="0" y1="-25" x2="0" y2="-35" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="0" y1="25" x2="0" y2="35" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="15" y="4" text-anchor="start" font-family="SimSun,宋体,Arial" font-size="10" fill="{self.t.text}">{html.escape(label)}</text>
</g>'''
        else:
            svg = f'''<g transform="translate({x},{y})">
  <rect x="-30" y="-10" width="60" height="20" rx="2" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-30" y1="0" x2="-40" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="30" y1="0" x2="40" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="4" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="10" fill="{self.t.text}">{html.escape(label)}</text>'''
            if desc:
                svg += f'\n  <text x="0" y="24" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.signal}">{html.escape(desc)}</text>'
            svg += '\n</g>'
        return svg

    def precharge_resistor(self, x: int, y: int, label: str = 'R1', desc: str = '预充电阻') -> str:
        """预充电阻（带锯齿形波纹标记的矩形）"""
        svg = f'''<g transform="translate({x},{y})">
  <rect x="-35" y="-12" width="70" height="24" rx="2" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <path d="M -28 0 L -22 -8 L -16 8 L -10 -8 L -4 8 L 2 -8 L 8 8 L 14 -8 L 20 8 L 26 0" stroke="{self.t.stroke}" stroke-width="1.5" fill="none"/>
  <line x1="-35" y1="0" x2="-45" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="35" y1="0" x2="45" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="28" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="10" fill="{self.t.text}">{html.escape(label)}</text>
  <text x="0" y="40" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.signal}">{html.escape(desc)}</text>
</g>'''
        return svg

    # ========== 传感器符号 ==========

    def current_transformer(self, x: int, y: int, label: str = 'CT', desc: str = '电流传感器') -> str:
        """DXF风格电流传感器符号（双竖线磁环 + 横穿母排）
        来自参考图纸: 两条竖线(磁环壁) + 水平粗线(穿心母排)。
        DXF几何: two vertical lines at x offset ±2.8, horizontal bus through center.
        """
        svg = f'''<g transform="translate({x},{y})">
  <line x1="-18" y1="-16" x2="-18" y2="16" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="18" y1="-16" x2="18" y2="16" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-28" y1="0" x2="28" y2="0" stroke="{self.t.stroke}" stroke-width="3" stroke-linecap="round"/>
  <text x="24" y="-8" text-anchor="start" font-family="SimSun,宋体,Arial" font-size="10" fill="{self.t.text}">{html.escape(label)}</text>
  <text x="0" y="30" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.signal}">{html.escape(desc)}</text>
  <!-- 信号输出端子（顶部引出） -->
  <line x1="-10" y1="-16" x2="-10" y2="-24" stroke="{self.t.can}" stroke-width="{self.stroke_w}"/>
  <line x1="10" y1="-16" x2="10" y2="-24" stroke="{self.t.can}" stroke-width="{self.stroke_w}"/>
  <circle cx="-10" cy="-24" r="2.5" fill="{self.t.can}"/>
  <circle cx="10" cy="-24" r="2.5" fill="{self.t.can}"/>
  <text x="-14" y="-28" text-anchor="end" font-family="SimSun,宋体,Arial" font-size="8" fill="{self.t.can}">H</text>
  <text x="14" y="-28" text-anchor="start" font-family="SimSun,宋体,Arial" font-size="8" fill="{self.t.can}">L</text>
</g>'''
        return svg

    # ========== 开关/断路器符号 ==========

    def disconnect_switch(self, x: int, y: int, label: str = 'MSD', desc: str = '手动维修开关') -> str:
        """MSD手动维修开关符号（断路器）"""
        svg = f'''<g transform="translate({x},{y})">
  <line x1="-20" y1="-15" x2="-20" y2="15" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="20" y1="-15" x2="20" y2="15" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-20" y1="0" x2="12" y2="-18" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-20" y1="0" x2="-30" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="20" y1="0" x2="30" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="30" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="10" fill="{self.t.text}">{html.escape(label)}</text>
  <text x="0" y="42" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.signal}">{html.escape(desc)}</text>
</g>'''
        return svg

    # ========== 通用/模块符号 ==========

    def generic_box(self, x: int, y: int, label: str, desc: str = '', width: int = 80, height: int = 40) -> str:
        """通用元件方框（无型号元器件用方框+中文名称）"""
        hw, hh = width // 2, height // 2
        svg = f'''<g transform="translate({x},{y})">
  <rect x="-{hw}" y="-{hh}" width="{width}" height="{height}" rx="4" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="5" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="11" fill="{self.t.text}">{html.escape(label)}</text>'''
        if desc:
            svg += f'\n  <text x="0" y="{hh + 14}" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.signal}">{html.escape(desc)}</text>'
        svg += '\n</g>'
        return svg

    def bms_controller(self, x: int, y: int, label: str = 'BMS', desc: str = '电池管理系统') -> str:
        """BMS主控板符号（带J1/J2/J3引脚标注）"""
        svg = f'''<g transform="translate({x},{y})">
  <rect x="-65" y="-50" width="130" height="100" rx="6" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="-30" text-anchor="middle" font-family="SimHei,黑体,Arial" font-size="14" font-weight="bold" fill="{self.t.text}">{html.escape(label)}</text>
  <line x1="-55" y1="-18" x2="55" y2="-18" stroke="{self.t.signal}" stroke-width="0.5"/>
  <text x="0" y="-5" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.text}">{html.escape(desc)}</text>
  <!-- J1 高压采样（上方） -->
  <text x="-40" y="-42" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.negative}">J1-HVB+</text>
  <text x="-10" y="-42" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.negative}">J1-HVB-</text>
  <text x="20" y="-42" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.negative}">J1-HVP+</text>
  <text x="48" y="-42" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.negative}">J1-HVP-</text>
  <!-- J2 控制输出（左侧） -->
  <text x="-70" y="-10" text-anchor="end" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.lv_power}">J2-P1 12V</text>
  <text x="-70" y="2" text-anchor="end" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.lv_power}">J2-P2 12V</text>
  <text x="-70" y="14" text-anchor="end" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.lv_power}">J2-P5 24V</text>
  <text x="-70" y="26" text-anchor="end" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.lv_power}">J2-P6 24V</text>
  <text x="-70" y="38" text-anchor="end" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.lv_power}">J2-P15 L1</text>
  <!-- J3 CAN通讯（右侧） -->
  <text x="70" y="-10" text-anchor="start" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">J3-CAN1H</text>
  <text x="70" y="2" text-anchor="start" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">J3-CAN1L</text>
  <text x="70" y="14" text-anchor="start" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">J3-CAN2H</text>
  <text x="70" y="26" text-anchor="start" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">J3-CAN2L</text>
  <text x="70" y="38" text-anchor="start" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">J3-CAN3H</text>
</g>'''
        return svg

    def insulation_detector(self, x: int, y: int, label: str = 'IMD', desc: str = '绝缘检测仪') -> str:
        """DXF风格绝缘检测模块符号
        来自参考图纸"绝缘检测模块"block:
        - 矩形框 (58.7 x 33.2)
        - 顶部引脚行: V+, NC, V-, NC, EG, LD, VC (高压采样)
        - 底部引脚行: LV, C, X, B, A, VS (通讯/控制)
        - 侧面引脚: MOD, TXD, RUN, RXD (指示灯)
        - 电流引脚: I-, I+, VI+
        """
        svg = f'''<g transform="translate({x},{y})">
  <rect x="-55" y="-30" width="110" height="60" rx="3" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="-10" text-anchor="middle" font-family="SimHei,黑体,Arial" font-size="11" font-weight="bold" fill="{self.t.text}">{html.escape(label)}</text>
  <text x="0" y="6" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="8" fill="{self.t.signal}">{html.escape(desc)}</text>
  <!-- 顶部引脚 (HV采样) -->
  <text x="-40" y="-34" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.positive}">V+</text>
  <text x="-25" y="-34" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.negative}">V-</text>
  <text x="-10" y="-34" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.signal}">EG</text>
  <text x="5" y="-34" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.signal}">LD</text>
  <text x="20" y="-34" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.lv_power}">VC</text>
  <text x="35" y="-34" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.positive}">I+</text>
  <text x="48" y="-34" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.negative}">I-</text>
  <!-- 底部引脚 (通讯/控制) -->
  <text x="-40" y="40" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.lv_power}">LV</text>
  <text x="-25" y="40" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.signal}">C</text>
  <text x="-10" y="40" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.signal}">X</text>
  <text x="5" y="40" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">B</text>
  <text x="20" y="40" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">A</text>
  <text x="35" y="40" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.signal}">VS</text>
  <text x="48" y="40" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.positive}">VI+</text>
</g>'''
        return svg

    def can_bridge(self, x: int, y: int, label: str = 'CAN桥', desc: str = 'CAN网桥') -> str:
        """CAN网桥符号"""
        svg = f'''<g transform="translate({x},{y})">
  <rect x="-55" y="-30" width="110" height="60" rx="4" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="-10" text-anchor="middle" font-family="SimHei,黑体,Arial" font-size="12" font-weight="bold" fill="{self.t.text}">{html.escape(label)}</text>
  <text x="0" y="8" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.signal}">{html.escape(desc)}</text>
  <!-- 左侧输入 -->
  <text x="-60" y="-10" text-anchor="end" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">CANIN_H</text>
  <text x="-60" y="2" text-anchor="end" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">CANIN_L</text>
  <!-- 右侧输出 -->
  <text x="60" y="-10" text-anchor="start" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">CANOUT_H</text>
  <text x="60" y="2" text-anchor="start" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.can}">CANOUT_L</text>
  <!-- 电源 -->
  <text x="-60" y="20" text-anchor="end" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.lv_power}">VCC</text>
  <text x="-60" y="32" text-anchor="end" font-family="Consolas,Monaco,monospace" font-size="7" fill="{self.t.lv_power}">GND</text>
</g>'''
        return svg

    def connector(self, x: int, y: int, label: str = 'J1', pins: List[str] = None) -> str:
        """连接器符号（矩形+引脚列表）"""
        if pins is None:
            pins = ['1', '2', '3', '4']
        h = max(len(pins) * 14 + 24, 40)
        hw = 35
        hh = h // 2
        svg = f'''<g transform="translate({x},{y})">
  <rect x="-{hw}" y="-{hh}" width="{hw * 2}" height="{h}" rx="3" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="-{hh - 14}" text-anchor="middle" font-family="SimHei,黑体,Arial" font-size="11" font-weight="bold" fill="{self.t.text}">{html.escape(label)}</text>
'''
        for i, pin in enumerate(pins[:12]):
            py = -hh + 26 + i * 14
            svg += f'  <text x="0" y="{py}" text-anchor="middle" font-family="Consolas,Monaco,monospace" font-size="8" fill="{self.t.text}">{html.escape(pin)}</text>\n'
        svg += '</g>'
        return svg

    # ========== 接地/保护符号 ==========

    def ground(self, x: int, y: int, label: str = 'PE') -> str:
        """接地符号（三条横线+竖线）"""
        svg = f'''<g transform="translate({x},{y})">
  <line x1="0" y1="0" x2="0" y2="10" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-14" y1="10" x2="14" y2="10" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-9" y1="15" x2="9" y2="15" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-4" y1="20" x2="4" y2="20" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="18" y="16" text-anchor="start" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.text}">{html.escape(label)}</text>
</g>'''
        return svg

    def chassis_ground(self, x: int, y: int, label: str = 'GND') -> str:
        """机壳接地符号"""
        svg = f'''<g transform="translate({x},{y})">
  <line x1="0" y1="0" x2="0" y2="8" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="-10" y1="8" x2="10" y2="8" stroke="{self.t.stroke}" stroke-width="2"/>
  <text x="14" y="12" text-anchor="start" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.text}">{html.escape(label)}</text>
</g>'''
        return svg

    # ========== 信号/指示符号 ==========

    def hvil_loop(self, x: int, y: int, label: str = 'HVIL') -> str:
        """高压互锁回路符号（虚线方框+标记）"""
        svg = f'''<g transform="translate({x},{y})">
  <rect x="-25" y="-12" width="50" height="24" rx="3" fill="none" stroke="{self.t.signal}" stroke-width="{self.stroke_w}" stroke-dasharray="4 2"/>
  <text x="0" y="4" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.signal}">{html.escape(label)}</text>
  <line x1="-25" y1="0" x2="-35" y2="0" stroke="{self.t.signal}" stroke-width="{self.stroke_w}" stroke-dasharray="4 2"/>
  <line x1="25" y1="0" x2="35" y2="0" stroke="{self.t.signal}" stroke-width="{self.stroke_w}" stroke-dasharray="4 2"/>
</g>'''
        return svg

    # ========== 连线辅助 ==========

    def wire(self, x1: int, y1: int, x2: int, y2: int, wire_type: str = 'positive') -> str:
        """绘制连线
        wire_type: positive(红), negative(蓝), signal(灰虚), lv_power(蓝), can(绿虚)
        """
        colors = {
            'positive': (self.t.positive, '2.5', ''),
            'negative': (self.t.negative, '2.5', ''),
            'signal': (self.t.signal, '1.5', 'stroke-dasharray="5 3"'),
            'lv_power': (self.t.lv_power, '2', ''),
            'can': (self.t.can, '1.7', 'stroke-dasharray="6 4"'),
        }
        color, sw, dash = colors.get(wire_type, colors['signal'])
        if x1 == x2:
            return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}" {dash}/>'
        elif y1 == y2:
            return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}" {dash}/>'
        else:
            return f'<path d="M {x1} {y1} L {x2} {y1} L {x2} {y2}" stroke="{color}" stroke-width="{sw}" fill="none" {dash}/>'

    def node(self, x: int, y: int) -> str:
        """连接节点（实心圆点）"""
        return f'<circle cx="{x}" cy="{y}" r="3.5" fill="{self.t.node}" stroke="none"/>'

    def pin_annotation_panel(self, x: int, y: int, lines: List[str], title: str = '') -> str:
        """引脚互标注面板（不画线，只显示引脚对应关系）"""
        row_h = 14
        width = min(320, max(180, max((len(line) for line in lines), default=10) * 5.5 + 24))
        height = (22 if title else 8) + len(lines) * row_h + 4
        svg = f'''<g transform="translate({x},{y})">
  <rect x="0" y="0" width="{width}" height="{height}" rx="4" fill="#f8fbff" stroke="{self.t.lv_power}" stroke-width="1"/>'''
        if title:
            svg += f'\n  <text x="8" y="14" font-family="SimSun,宋体,Arial" font-size="9" font-weight="bold" fill="{self.t.lv_power}">{html.escape(title)}</text>'
        start_y = 26 if title else 12
        for idx, line in enumerate(lines):
            svg += f'\n  <text x="8" y="{start_y + idx * row_h}" font-family="Consolas,Monaco,monospace" font-size="8" fill="{self.t.text}">{html.escape(line)}</text>'
        svg += '\n</g>'
        return svg

    # ========== 电机符号 ==========

    def motor(self, x: int, y: int, label: str = 'MCU', desc: str = '电机控制器') -> str:
        """电机/电机控制器符号（双圆+M）"""
        svg = f'''<g transform="translate({x},{y})">
  <circle cx="0" cy="0" r="30" fill="{self.t.fill}" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <circle cx="0" cy="0" r="22" fill="none" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="7" text-anchor="middle" font-family="SimHei,黑体,Arial" font-size="16" font-weight="bold" fill="{self.t.text}">M</text>
  <line x1="-30" y1="0" x2="-40" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <line x1="30" y1="0" x2="40" y2="0" stroke="{self.t.stroke}" stroke-width="{self.stroke_w}"/>
  <text x="0" y="46" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="10" fill="{self.t.text}">{html.escape(label)}</text>
  <text x="0" y="58" text-anchor="middle" font-family="SimSun,宋体,Arial" font-size="9" fill="{self.t.signal}">{html.escape(desc)}</text>
</g>'''
        return svg


# 全局实例
symbols = ElectricalSymbols()
dark_symbols = ElectricalSymbols(ElectricalSymbolTheme(dark=True))


class DXFSymbolExtractor:
    """从DXF参考文件提取符号定义，转换为SVG渲染。

    使用ezdxf解析DXF文件中的BLOCK定义，提取几何实体（LINE, ARC, CIRCLE,
    LWPOLYLINE, MTEXT），转换为等效SVG元素。

    典型用法:
        extractor = DXFSymbolExtractor('path/to/reference.dxf')
        svg = extractor.render_block('绝缘检测模块', x=200, y=300)
    """

    def __init__(self, dxf_path: str, theme: Optional[ElectricalSymbolTheme] = None):
        self.dxf_path = dxf_path
        self.t = theme or ElectricalSymbolTheme(dark=False)
        self._doc = None
        self._blocks = {}

    def _load(self):
        if self._doc is not None:
            return
        try:
            import ezdxf
            self._doc = ezdxf.readfile(self.dxf_path)
            for block in self._doc.blocks:
                if block.name.startswith('*'):
                    continue
                name = self._fix_encoding(block.name)
                self._blocks[name] = list(block)
                # Also store under original name for lookup
                if name != block.name:
                    self._blocks[block.name] = self._blocks[name]
        except Exception as e:
            print(f"[DXFSymbolExtractor] Failed to load {self.dxf_path}: {e}")

    def _fix_encoding(self, text: str) -> str:
        """Fix encoding from CAXA-generated DXF.
        ezdxf may report GBK but actual names are UTF-8.
        """
        return text

    def list_blocks(self) -> List[str]:
        """List available block names."""
        self._load()
        return list(self._blocks.keys())

    def find_block(self, keyword: str) -> Optional[str]:
        """Find a block name containing the keyword (case-insensitive).
        Returns the block name or None.
        """
        self._load()
        kw = keyword.lower()
        for name in self._blocks:
            if kw in name.lower():
                return name
        return None

    def get_block_bounds(self, block_name: str) -> Optional[Tuple[float, float, float, float]]:
        """Get bounding box (min_x, min_y, max_x, max_y) of a block."""
        self._load()
        entities = self._blocks.get(block_name)
        if not entities:
            return None
        min_x = min_y = float('inf')
        max_x = max_y = float('-inf')
        for e in entities:
            if e.dxftype() == 'LINE':
                for pt in (e.dxf.start, e.dxf.end):
                    min_x, min_y = min(min_x, pt.x), min(min_y, pt.y)
                    max_x, max_y = max(max_x, pt.x), max(max_y, pt.y)
            elif e.dxftype() == 'CIRCLE':
                c, r = e.dxf.center, e.dxf.radius
                min_x, min_y = min(min_x, c.x - r), min(min_y, c.y - r)
                max_x, max_y = max(max_x, c.x + r), max(max_y, c.y + r)
            elif e.dxftype() == 'ARC':
                c, r = e.dxf.center, e.dxf.radius
                min_x, min_y = min(min_x, c.x - r), min(min_y, c.y - r)
                max_x, max_y = max(max_x, c.x + r), max(max_y, c.y + r)
            elif e.dxftype() == 'LWPOLYLINE':
                for pt in e.get_points():
                    min_x, min_y = min(min_x, pt[0]), min(min_y, pt[1])
                    max_x, max_y = max(max_x, pt[0]), max(max_y, pt[1])
        return (min_x, min_y, max_x, max_y)

    def render_block(self, block_name: str, x: int = 0, y: int = 0,
                     scale: float = 3.0, label_override: str = '') -> str:
        """Render a DXF block as SVG <g> element.

        Args:
            block_name: Name of the DXF block (GBK decoded).
            x, y: Translation offset for the SVG group.
            scale: Scale factor (DXF units are small, typically 1-70, need scaling).
            label_override: If set, replaces the block's title text.
        """
        self._load()
        entities = self._blocks.get(block_name)
        if not entities:
            return f'<!-- Block "{block_name}" not found -->'

        bounds = self.get_block_bounds(block_name)
        if not bounds:
            return f'<!-- Block "{block_name}" has no geometry -->'

        # Center offset
        bx = -(bounds[0] + bounds[2]) / 2
        by = -(bounds[1] + bounds[3]) / 2

        parts = [f'<g transform="translate({x},{y}) scale({scale})">']
        parts.append(f'<g transform="translate({bx:.1f},{by:.1f})">')

        for e in entities:
            svg = self._entity_to_svg(e)
            if svg:
                parts.append(svg)

        parts.append('</g></g>')
        return '\n'.join(parts)

    def _entity_to_svg(self, entity) -> str:
        """Convert a single DXF entity to SVG string."""
        etype = entity.dxftype()

        if etype == 'LINE':
            s, end = entity.dxf.start, entity.dxf.end
            return (f'<line x1="{s.x:.2f}" y1="{s.y:.2f}" '
                    f'x2="{end.x:.2f}" y2="{end.y:.2f}" '
                    f'stroke="{self.t.stroke}" stroke-width="0.5"/>')

        elif etype == 'CIRCLE':
            c = entity.dxf.center
            r = entity.dxf.radius
            return (f'<circle cx="{c.x:.2f}" cy="{c.y:.2f}" r="{r:.2f}" '
                    f'fill="none" stroke="{self.t.stroke}" stroke-width="0.5"/>')

        elif etype == 'ARC':
            return self._arc_to_svg(entity)

        elif etype == 'LWPOLYLINE':
            pts = list(entity.get_points())
            if len(pts) < 2:
                return ''
            d = f'M {pts[0][0]:.2f} {pts[0][1]:.2f}'
            for pt in pts[1:]:
                d += f' L {pt[0]:.2f} {pt[1]:.2f}'
            if entity.closed:
                d += ' Z'
            return f'<path d="{d}" fill="none" stroke="{self.t.stroke}" stroke-width="0.5"/>'

        elif etype == 'MTEXT':
            text = self._fix_encoding(entity.text[:80])
            # Strip DXF formatting like {\C4;...}
            import re
            text = re.sub(r'\{\\[^;]*;', '', text).rstrip('}')
            pos = entity.dxf.insert
            return (f'<text x="{pos.x:.2f}" y="{pos.y:.2f}" '
                    f'font-family="SimSun,宋体,Arial" font-size="2.5" '
                    f'fill="{self.t.text}">{html.escape(text)}</text>')

        return ''

    def _arc_to_svg(self, entity) -> str:
        """Convert ARC entity to SVG arc path."""
        import math
        c = entity.dxf.center
        r = entity.dxf.radius
        sa = math.radians(entity.dxf.start_angle)
        ea = math.radians(entity.dxf.end_angle)

        x1 = c.x + r * math.cos(sa)
        y1 = c.y + r * math.sin(sa)
        x2 = c.x + r * math.cos(ea)
        y2 = c.y + r * math.sin(ea)

        angle_diff = entity.dxf.end_angle - entity.dxf.start_angle
        if angle_diff < 0:
            angle_diff += 360
        large_arc = 1 if angle_diff > 180 else 0
        sweep = 1

        return (f'<path d="M {x1:.2f} {y1:.2f} '
                f'A {r:.2f} {r:.2f} 0 {large_arc} {sweep} {x2:.2f} {y2:.2f}" '
                f'fill="none" stroke="{self.t.stroke}" stroke-width="0.5"/>')


if __name__ == "__main__":
    import sys
    from pathlib import Path

    s = ElectricalSymbols()
    preview = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 900" width="1400" height="900">
  <rect width="1400" height="900" fill="#ffffff"/>
  <text x="700" y="30" text-anchor="middle" font-size="18" font-weight="bold" fill="#333">DXF风格电气符号库预览</text>
'''
    # 第一行：主回路符号
    preview += s.battery_terminal(100, 100, 'BAT+', 'pos')
    preview += s.battery_terminal(100, 180, 'BAT-', 'neg')
    preview += s.fuse(250, 100, 'FU1', '主熔断器')
    preview += s.contactor(400, 100, 'KM1', '主正接触器')
    preview += s.contactor(400, 200, 'KM2', '主负接触器')
    preview += s.current_transformer(550, 100, 'CT1', '电流传感器')
    preview += s.output_terminal(680, 100, 'P+', '电机控制器', 'pos')
    preview += s.output_terminal(680, 200, 'P-', '电机控制器', 'neg')

    # 第二行：预充和保护
    preview += s.precharge_resistor(250, 300, 'R1', '100Ω/50W')
    preview += s.contactor(400, 300, 'KM3', '预充接触器')
    preview += s.disconnect_switch(550, 300, 'MSD', '手动维修开关')
    preview += s.resistor(680, 300, '100Ω')

    # 第三行：低压模块
    preview += s.bms_controller(200, 500, 'BMS', 'BMU_4.6.0')
    preview += s.insulation_detector(450, 500, 'IMD', 'STID-HVS9')
    preview += s.can_bridge(700, 500, 'CAN桥', 'CAN网桥')

    # 第四行：连接器和接地
    preview += s.connector(100, 700, 'J2', ['Pin1 12V', 'Pin2 12V', 'Pin5 24V', 'Pin6 24V', 'Pin15 L1', 'Pin23 5V'])
    preview += s.connector(250, 700, 'J3', ['CAN1H', 'CAN1L', 'CAN2H', 'CAN2L', 'CAN3H', 'CAN3L'])
    preview += s.connector(400, 700, 'J1', ['HVB+', 'HVB-', 'HVP+', 'HVP-'])
    preview += s.ground(550, 700, 'PE')
    preview += s.chassis_ground(620, 700, 'GND')
    preview += s.hvil_loop(750, 700, 'HVIL')

    # 引脚标注面板
    preview += s.pin_annotation_panel(850, 100, [
        'J2-Pin6 → KM1 A1 (24V驱动)',
        'J2-Pin15 → KM1 A2 (低边回流)',
        'J2-Pin5 → KM2 A1 (24V驱动)',
        'J2-Pin13 → KM2 A2 (低边回流)',
        'J2-Pin2 → IMD VIN (12V供电)',
        'J2-Pin23 → CT VCC (5V供电)',
    ], 'BMS J2 引脚互标注')

    preview += s.pin_annotation_panel(850, 300, [
        'J3-Pin7 → CAN桥 CANIN_H (CAN1)',
        'J3-Pin8 → CAN桥 CANIN_L (CAN1)',
        'J3-Pin10 → IMD CANH (CAN2)',
        'J3-Pin11 → IMD CANL (CAN2)',
        'CT CANH/CANL → BMS CAN2',
    ], 'CAN 引脚互标注')

    # 尝试加载DXF参考块
    dxf_path = Path(__file__).parent.parent / '202604-高压箱原理图-机车电源.dxf'
    if dxf_path.exists():
        extractor = DXFSymbolExtractor(str(dxf_path))
        blocks = extractor.list_blocks()
        if len(blocks) > 1:
            # 渲染绝缘检测模块
            preview += extractor.render_block('绝缘检测模块', x=1000, y=500, scale=2.5)
            preview += '\n<text x="1000" y="580" text-anchor="middle" font-size="10" fill="#333">DXF: 绝缘检测模块</text>'

    preview += '\n</svg>'
    out = Path(__file__).parent.parent / 'output' / 'symbol_preview.svg'
    out.parent.mkdir(exist_ok=True)
    out.write_text(preview, encoding='utf-8')
    print(f'符号预览已生成: {out}')
