"""
专业电气图生成器 - 生成符合行业标准的电气原理图
支持高压配电箱、预充回路、主回路等
"""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from lib.electrical_symbols import ElectricalSymbols, ElectricalSymbolTheme


class ProfessionalDiagramGenerator:
    """专业电气图生成器"""

    def __init__(self, output_dir: str = None):
        if output_dir is None:
            output_dir = str(Path(__file__).parent.parent / "output")
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        # 专业配色方案
        self.colors = {
            'background': '#ffffff',
            'grid': '#e8e8e8',
            'wire': '#333333',
            'wire_positive': '#c41e3a',  # 红色高压正极
            'wire_negative': '#1e5aa8',  # 蓝色高压负极
            'wire_signal': '#666666',    # 灰色信号线
            'wire_lv_power': '#1f77b4',   # 蓝色低压供电
            'wire_can': '#2ca02c',        # 绿色CAN通讯
            'component_stroke': '#333333',
            'component_fill': '#ffffff',
            'text': '#333333',
            'title': '#000000',
            'highlight': '#ff6600',      # 橙色高亮
            'busbar': '#daa520',         # 金色汇流排
            'title_bg': '#f5f5f5',
        }

        # 标准尺寸
        self.sizes = {
            'contactor': (100, 80),
            'fuse': (60, 40),
            'resistor': (80, 40),
            'sensor': (60, 60),
            'battery': (80, 60),
            'motor': (80, 80),
            'bms': (120, 100),
            'msd': (60, 40),
            'busbar': (120, 15),
            'connector': (40, 40),
        }
        self.sym = ElectricalSymbols(ElectricalSymbolTheme(dark=False))

    def generate(self, config: Dict, output_format: str = "svg") -> str:
        """生成电气图"""
        svg = self._generate_svg(config)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"electrical_{timestamp}.{output_format}"
        path = os.path.join(self.output_dir, filename)

        with open(path, 'w', encoding='utf-8') as f:
            f.write(svg)

        return path

    def generate_from_nlp(self, nlp_result: Dict, output_format: str = "svg") -> str:
        """从NLP解析结果生成电气图"""
        config = nlp_result.get('full_config', {})
        config['circuit_type'] = nlp_result.get('circuit_type', '通用电路')
        config['components'] = nlp_result.get('components', [])

        return self.generate(config, output_format)

    def _generate_svg(self, config: Dict) -> str:
        """生成SVG内容"""
        circuit_type = config.get('circuit_type', '通用电路')
        voltage = config.get('voltage', 320)
        current = config.get('current', 200)

        width, height = 1400, 900
        svg = self._create_header(width, height, circuit_type, voltage, current)

        # 绘制网格
        svg += self._draw_grid(width, height)

        # 根据电路类型绘制
        if '完整BMS' in circuit_type or 'BMS高压配电箱' in circuit_type:
            svg += self._draw_complete_bms(config)
        elif '主回路' in circuit_type or '高压配电' in circuit_type:
            svg += self._draw_main_loop(config)
        elif '预充' in circuit_type and '主' not in circuit_type:
            svg += self._draw_precharge_only(config)
        elif '充电' in circuit_type:
            svg += self._draw_charging_loop(config)
        elif '多支路' in circuit_type:
            svg += self._draw_multi_branch(config)
        else:
            svg += self._draw_generic(config)

        # 绘制图例
        svg += self._draw_legend()

        # 结束
        svg += '\n</svg>'

        return svg

    def _create_header(self, width: int, height: int, circuit_type: str, voltage: float, current: float) -> str:
        """创建SVG头部"""
        date_str = datetime.now().strftime("%Y-%m-%d")

        return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     xmlns:xlink="http://www.w3.org/1999/xlink"
     viewBox="0 0 {width} {height}"
     width="{width}" height="{height}">
  <defs>
    <style>
      .wire {{ stroke: {self.colors['wire']}; stroke-width: 2; fill: none; stroke-linecap: round; }}
      .wire-pos {{ stroke: {self.colors['wire_positive']}; stroke-width: 2.5; fill: none; }}
      .wire-neg {{ stroke: {self.colors['wire_negative']}; stroke-width: 2.5; fill: none; }}
      .wire-signal {{ stroke: {self.colors['wire_signal']}; stroke-width: 1.5; fill: none; stroke-dasharray: 5,3; }}
      .wire-lv {{ stroke: {self.colors['wire_lv_power']}; stroke-width: 1.8; fill: none; }}
      .wire-can {{ stroke: {self.colors['wire_can']}; stroke-width: 1.5; fill: none; stroke-dasharray: 6,4; }}
      .component {{ stroke: {self.colors['component_stroke']}; stroke-width: 1.5; fill: {self.colors['component_fill']}; }}
      .component-fill {{ fill: {self.colors['component_fill']}; }}
      .label {{ font-family: "SimSun", "宋体", Arial, sans-serif; font-size: 11px; fill: {self.colors['text']}; text-anchor: middle; }}
      .label-small {{ font-family: "SimSun", "宋体", Arial, sans-serif; font-size: 9px; fill: {self.colors['text']}; text-anchor: middle; }}
      .label-left {{ font-family: "SimSun", "宋体", Arial, sans-serif; font-size: 11px; fill: {self.colors['text']}; text-anchor: start; }}
      .title {{ font-family: "SimHei", "黑体", Arial, sans-serif; font-size: 16px; font-weight: bold; fill: {self.colors['title']}; text-anchor: middle; }}
      .subtitle {{ font-family: "SimSun", "宋体", Arial, sans-serif; font-size: 12px; fill: {self.colors['text']}; text-anchor: middle; }}
      .grid-line {{ stroke: {self.colors['grid']}; stroke-width: 0.5; }}
      .title-bg {{ fill: {self.colors['title_bg']}; stroke: {self.colors['component_stroke']}; stroke-width: 1; }}
      .node {{ fill: {self.colors['wire']}; stroke: none; }}
      .busbar {{ stroke: {self.colors['busbar']}; stroke-width: 4; fill: none; }}
      .highlight {{ fill: {self.colors['highlight']}; }}
    </style>
  </defs>

  <!-- 背景 -->
  <rect width="{width}" height="{height}" fill="{self.colors['background']}"/>

  <!-- 标题栏 -->
  <rect x="0" y="0" width="{width}" height="55" class="title-bg"/>
  <line x1="0" y1="55" x2="{width}" y2="55" class="wire"/>

  <text x="{width//2}" y="25" class="title">{circuit_type}</text>
  <text x="{width//2}" y="45" class="subtitle">电压: {voltage}V | 电流: {current}A | 日期: {date_str}</text>

  <!-- 边框 -->
  <rect x="5" y="5" width="{width-10}" height="{height-10}" fill="none" stroke="{self.colors['wire']}" stroke-width="1"/>
'''

    def _draw_grid(self, width: int, height: int) -> str:
        """绘制网格"""
        svg = '  <g class="grid" opacity="0.5">\n'
        for x in range(0, width, 20):
            svg += f'    <line x1="{x}" y1="60" x2="{x}" y2="{height-30}"/>\n'
        for y in range(60, height-30, 20):
            svg += f'    <line x1="0" y1="{y}" x2="{width}" y2="{y}"/>\n'
        svg += '  </g>\n'
        return svg

    def _draw_main_loop(self, config: Dict) -> str:
        """绘制主回路"""
        svg = ''
        voltage = config.get('voltage', 320)
        current = config.get('current', 200)

        has_msd = config.get('has_msd', False)
        has_fuse = config.get('has_fuse', True)
        has_precharge = config.get('has_precharge', False)
        has_sensor = config.get('has_sensor', False)
        has_mcu = config.get('has_mcu', True)
        has_bms = config.get('has_bms', True)

        x_start = 150
        y_base = 450
        spacing = 150

        # ===== 绘制主正回路（上方）=====
        y_pos = 180

        # 电池包正极
        svg += self._draw_battery_symbol(x_start - 80, y_base, 'BAT+', '动力电池包\n正极', 'pos')

        # 连接线到主正
        svg += self._draw_wire(x_start - 40, y_base - 20, x_start - 40, y_pos, 'pos')
        svg += self._draw_wire(x_start - 40, y_pos, x_start, y_pos, 'pos')

        # 熔断器
        if has_fuse:
            svg += self._draw_fuse_symbol(x_start + spacing * 0.5, y_pos, 'FU1', '主回路熔断器\n500V/300A')
            svg += self._draw_wire(x_start, y_pos, x_start + spacing * 0.5 - 30, y_pos, 'pos')

        # 主正接触器 KM1
        km1_x = x_start + spacing * 1.5
        svg += self._draw_contactor_symbol(km1_x, y_pos, 'KM1', '主正接触器\n(常开)')

        if has_fuse:
            svg += self._draw_wire(x_start + spacing * 0.5 + 30, y_pos, km1_x - 50, y_pos, 'pos')
        else:
            svg += self._draw_wire(x_start, y_pos, km1_x - 50, y_pos, 'pos')

        # 到MCU的连接
        svg += self._draw_wire(km1_x + 50, y_pos, km1_x + 150, y_pos, 'pos')

        # ===== 绘制主负回路（下方）=====
        y_neg = 700

        # 电池包负极
        svg += self._draw_battery_symbol(x_start - 80, y_base + 50, 'BAT-', '动力电池包\n负极', 'neg')

        # 主负连接
        svg += self._draw_wire(x_start - 40, y_base + 30, x_start - 40, y_neg, 'neg')
        svg += self._draw_wire(x_start - 40, y_neg, x_start, y_neg, 'neg')

        # 主负熔断器
        if has_fuse:
            svg += self._draw_fuse_symbol(x_start + spacing * 0.5, y_neg, 'FU2', '主回路熔断器\n500V/300A')
            svg += self._draw_wire(x_start, y_neg, x_start + spacing * 0.5 - 30, y_neg, 'neg')

        # 主负接触器 KM2
        km2_x = x_start + spacing * 1.5
        svg += self._draw_contactor_symbol(km2_x, y_neg, 'KM2', '主负接触器\n(常开)')

        if has_fuse:
            svg += self._draw_wire(x_start + spacing * 0.5 + 30, y_neg, km2_x - 50, y_neg, 'neg')
        else:
            svg += self._draw_wire(x_start, y_neg, km2_x - 50, y_neg, 'neg')

        # 电流传感器
        if has_sensor:
            svg += self._draw_sensor_symbol(km2_x + 150, y_neg, 'CT1', '电流传感器')
            svg += self._draw_wire(km2_x + 50, y_neg, km2_x + 150 - 30, y_neg, 'neg')

        # 到MCU的连接
        ct_x = km2_x + 150 if has_sensor else km2_x + 50
        svg += self._draw_wire(ct_x + 30, y_neg, ct_x + 150, y_neg, 'neg')

        # ===== 绘制预充回路（中间）=====
        if has_precharge:
            y_pre = y_base + 20
            pre_x = km1_x + 250

            svg += self._draw_wire(x_start - 40, y_base - 20, x_start - 40, y_pre, 'pos')
            svg += self._draw_wire(x_start - 40, y_pre, pre_x - 100, y_pre, 'pos')

            # 预充接触器 KM3
            svg += self._draw_contactor_symbol(pre_x - 80, y_pre, 'KM3', '预充接触器')
            svg += self._draw_wire(pre_x - 100, y_pre, pre_x - 80 - 50, y_pre, 'pos')

            # 预充电阻
            svg += self._draw_resistor_symbol(pre_x + 20, y_pre, 'R1', f'预充电阻\n100Ω/{voltage}V')

            svg += self._draw_wire(pre_x - 80 + 50, y_pre, pre_x + 20 - 40, y_pre, 'pos')
            svg += self._draw_wire(pre_x + 20 + 40, y_pre, pre_x + 120, y_pre, 'pos')
            svg += self._draw_wire(pre_x + 120, y_pre, pre_x + 120, y_neg, 'pos')

        # ===== 绘制电机控制器 MCU =====
        mcu_x = km1_x + 300
        svg += self._draw_motor_symbol(mcu_x, y_base, 'MCU', f'电机控制器\n{voltage}V/{current}A')

        # 连接MCU
        svg += self._draw_wire(km1_x + 50, y_pos, mcu_x - 40, y_pos, 'pos')
        svg += self._draw_wire(mcu_x - 40, y_pos, mcu_x - 40, y_base - 30, 'pos')
        svg += self._draw_wire(mcu_x - 40, y_base - 30, mcu_x - 40, y_base - 30, 'pos')

        mcu_neg_y = ct_x + 150 if has_sensor else km2_x + 200
        svg += self._draw_wire(ct_x + 150 + 30, y_neg, mcu_x - 40, y_neg, 'neg')
        svg += self._draw_wire(mcu_x - 40, y_neg, mcu_x - 40, y_base + 30, 'neg')

        # ===== 绘制BMS =====
        if has_bms:
            svg += self._draw_bms_symbol(x_start + spacing * 0.5, y_base - 120, 'BMS', '电池管理系统')

        # ===== 标注 =====
        svg += self._draw_annotation(50, y_pos, '主正回路 L+', 'pos')
        svg += self._draw_annotation(50, y_neg, '主负回路 L-', 'neg')

        return svg

    def _draw_precharge_only(self, config: Dict) -> str:
        """绘制纯预充回路"""
        svg = ''
        voltage = config.get('voltage', 320)

        x_center = 700
        y_center = 400

        # 电池
        svg += self._draw_battery_symbol(x_center - 200, y_center, 'BAT', '动力电池', 'both')

        # 预充接触器
        svg += self._draw_contactor_symbol(x_center, y_center - 100, 'KM3', '预充接触器')

        # 预充电阻
        svg += self._draw_resistor_symbol(x_center + 150, y_center - 100, 'R1', f'预充电阻\n100Ω')

        # 负载（代表后级电路）
        svg += self._draw_load_symbol(x_center + 350, y_center, 'LOAD', '后级负载')

        # 连线
        svg += self._draw_wire(x_center - 160, y_center - 20, x_center - 50, y_center - 20, 'pos')
        svg += self._draw_wire(x_center - 50, y_center - 20, x_center - 50, y_center - 100, 'pos')

        return svg

    def _draw_charging_loop(self, config: Dict) -> str:
        """绘制充电回路"""
        svg = ''
        svg += self._draw_main_loop(config)
        # 后续添加充电相关元件
        return svg

    def _draw_multi_branch(self, config: Dict) -> str:
        """绘制多支路电池"""
        svg = ''
        num_branches = config.get('num_branches', 2)
        voltage = config.get('voltage', 320)
        current = config.get('current', 200)
        has_msd = config.get('has_msd', False)
        has_precharge = config.get('has_precharge', False)
        has_fuse = config.get('has_fuse', True)
        has_sensor = config.get('has_sensor', True)
        branch_series = config.get('branch_series', 1)

        x_start = 150
        y_base = 450
        branch_spacing = 120

        # 电池包
        svg += self._draw_battery_symbol(x_start - 80, y_base, 'PACK', f'动力电池包\n{voltage}V', 'both')

        # 汇流排
        y_pos = 200
        y_neg = 700

        # 主正汇流排
        svg += self._draw_busbar(x_start + 50, y_pos, '主正汇流排 L+')
        svg += self._draw_wire(x_start - 40, y_base - 20, x_start - 40, y_pos, 'pos')
        svg += self._draw_wire(x_start - 40, y_pos, x_start + 50 - 60, y_pos, 'pos')

        # 主负汇流排
        svg += self._draw_busbar(x_start + 50, y_neg, '主负汇流排 L-')
        svg += self._draw_wire(x_start - 40, y_base + 30, x_start - 40, y_neg, 'neg')
        svg += self._draw_wire(x_start - 40, y_neg, x_start + 50 - 60, y_neg, 'neg')

        # MSD
        if has_msd:
            svg += self._draw_msd_symbol(x_start + 100, y_pos, 'MSD', '服务断开')
            svg += self._draw_wire(x_start + 50 + 60, y_pos, x_start + 100 - 30, y_pos, 'pos')

        # 主正接触器
        km1_x = x_start + 200
        svg += self._draw_contactor_symbol(km1_x, y_pos, 'KM1', '主正接触器')
        if has_msd:
            svg += self._draw_wire(x_start + 100 + 30, y_pos, km1_x - 50, y_pos, 'pos')
        else:
            svg += self._draw_wire(x_start + 50 + 60, y_pos, km1_x - 50, y_pos, 'pos')

        # 主负接触器
        km2_x = x_start + 200
        svg += self._draw_contactor_symbol(km2_x, y_neg, 'KM2', '主负接触器')
        svg += self._draw_wire(x_start + 50 + 60, y_neg, km2_x - 50, y_neg, 'neg')

        # 电池支路
        for i in range(num_branches):
            bx = x_start + 350 + i * branch_spacing

            if has_fuse:
                # 支路熔断器
                svg += self._draw_fuse_symbol(bx, y_pos - 30, f'FU{i+1}', f'{voltage}V/{current//num_branches}A')
                svg += self._draw_wire(km1_x + 50, y_pos, bx - 30, y_pos, 'pos')
                svg += self._draw_wire(bx - 30, y_pos, bx - 30, y_pos - 30, 'pos')

            # 电池模组
            batt_y = y_pos - 30 - (50 if has_fuse else 0)
            svg += self._draw_battery_symbol(bx, batt_y, f'B{i+1}', f'电池模组\n{voltage}V', 'pos')
            svg += self._draw_wire(bx - 30, y_pos if has_fuse else y_pos, bx - 40, batt_y - 20, 'pos')

            # 到负极的连接
            svg += self._draw_wire(bx - 40, batt_y + 20, bx - 40, y_neg, 'neg')

        # 预充回路
        if has_precharge:
            pre_x = x_start + 350 + num_branches * branch_spacing + 100
            svg += self._draw_contactor_symbol(pre_x, y_pos - 30, 'KM3', '预充接触器')
            svg += self._draw_resistor_symbol(pre_x + 100, y_pos - 30, 'R1', f'预充电阻\n100Ω')
            svg += self._draw_wire(km1_x + 50, y_pos, pre_x - 50, y_pos, 'pos')
            svg += self._draw_wire(pre_x - 50, y_pos, pre_x - 50, y_pos - 30, 'pos')
            svg += self._draw_wire(pre_x + 50, y_pos - 30, pre_x + 100 - 40, y_pos - 30, 'pos')
            svg += self._draw_wire(pre_x + 100 + 40, y_pos - 30, pre_x + 200, y_pos - 30, 'pos')
            svg += self._draw_wire(pre_x + 200, y_pos - 30, pre_x + 200, y_neg, 'pos')

        # 电流传感器
        if has_sensor:
            svg += self._draw_sensor_symbol(km2_x + 150, y_neg, 'CT', '电流传感器')
            svg += self._draw_wire(km2_x + 50, y_neg, km2_x + 150 - 30, y_neg, 'neg')

        # MCU
        mcu_x = pre_x + 300 if has_precharge else x_start + 350 + num_branches * branch_spacing + 100
        svg += self._draw_motor_symbol(mcu_x, y_base, 'MCU', f'电机控制器\n{voltage}V')

        svg += self._draw_wire(km1_x + 50, y_pos, mcu_x - 40, y_pos, 'pos')
        svg += self._draw_wire(mcu_x - 40, y_pos, mcu_x - 40, y_base - 30, 'pos')

        ct_end_x = km2_x + 150 + 30 if has_sensor else km2_x + 200
        svg += self._draw_wire(ct_end_x, y_neg, mcu_x - 40, y_neg, 'neg')
        svg += self._draw_wire(mcu_x - 40, y_neg, mcu_x - 40, y_base + 30, 'neg')

        # BMS
        svg += self._draw_bms_symbol(x_start + 100, y_pos - 150, 'BMS', '电池管理系统')

        return svg

    def _draw_generic(self, config: Dict) -> str:
        """绘制通用电路"""
        svg = ''
        svg += self._draw_main_loop(config)
        return svg

    def _draw_complete_bms(self, config: Dict) -> str:
        """绘制完整BMS高压配电箱原理图（匹配DXF参考图）

        布局结构（从上到下）：
        - 正极主铜排 (Y=160)
        - 正极区：BAT1+ → Fuse → KM1 → 电流传感器 → P+
        - 预充区：KM3 + 预充电阻
        - 并联区：BAT2+ → KM4/KM5 并联接触器
        - 低压区：110V/24V供电, CAN网桥, 绝缘检测模块
        - 连接器区：J1, J2, J3
        - 负极主铜排 (Y=760)
        - 负极区：BAT- → KM2 → P-
        """
        svg = ''
        voltage = config.get('voltage', 320)
        current = config.get('current', 200)
        resistance = config.get('resistance', 100)
        num_branches = config.get('num_branches', 2)

        # ===== 布局常量 =====
        y_pos_bus = 160      # 正极主铜排 Y
        y_neg_bus = 760      # 负极主铜排 Y
        y_fuse = 230         # 熔断器行
        y_km1 = 230          # KM1 行
        y_sensor = y_neg_bus # 电流传感器默认放主负公共回流，采集预充电流
        y_precharge = 380    # 预充回路行
        y_parallel = 310     # 并联接触器行
        y_lv_power = 500     # 低压供电行
        y_can = 560          # CAN网桥行
        y_insulation = 640   # 绝缘检测模块行
        y_connector = 450    # 连接器行

        x_start = 120        # 左侧起始
        x_bat1 = 200         # BAT1 位置
        x_bat2 = 420         # BAT2 位置
        x_fuse = 540         # 熔断器位置
        x_km1 = 680          # KM1 位置
        x_sensor = 830       # 电流传感器位置
        x_msd = 1000         # MSD 位置
        x_p_plus = 1150      # P+ 输出端子
        x_precharge = 850    # 预充回路 X
        x_p_merge = x_precharge + 160  # KM1主正输出与R1预充输出汇流点
        x_km4 = 340          # KM4 并联接触器
        x_km5 = 340          # KM5 并联接触器
        x_lv_power = 280     # 低压供电
        x_can = 600          # CAN网桥
        x_insulation = 250   # 绝缘检测模块
        x_connector_j1 = 400 # J1 连接器
        x_connector_j2 = 750 # J2 连接器
        x_connector_j3 = 950 # J3 连接器
        x_km2 = 680          # KM2 主负接触器
        x_bms = 1030         # BMS 主控板

        # ===== 标题栏 =====
        svg += f'  <rect x="50" y="60" width="1200" height="45" rx="3" fill="#f8f8f8" stroke="#333" stroke-width="1"/>\n'
        svg += f'  <text x="650" y="85" class="title">绝缘检测+直流电压电流测量</text>\n'
        svg += f'  <text x="650" y="100" class="subtitle">电压: {voltage}V | 电流: {current}A | 绝缘检测模块: TH-IM-DC-M</text>\n'

        # ===== 主正铜排 =====
        svg += f'  <line x1="{x_start}" y1="{y_pos_bus}" x2="1200" y2="{y_pos_bus}" class="busbar"/>\n'
        svg += f'  <text x="{x_start}" y="{y_pos_bus - 8}" class="label-left" fill="{self.colors["busbar"]}" font-weight="bold">主正铜排 L+</text>\n'

        # ===== 主负铜排 =====
        svg += f'  <line x1="{x_start}" y1="{y_neg_bus}" x2="1200" y2="{y_neg_bus}" class="busbar"/>\n'
        svg += f'  <text x="{x_start}" y="{y_neg_bus + 18}" class="label-left" fill="{self.colors["busbar"]}" font-weight="bold">主负铜排 L-</text>\n'

        # ===== BAT1+ 端子 =====
        svg += self._draw_terminal(x_bat1, y_pos_bus + 30, 'BAT1+', '电池包1接口+', 'pos')
        svg += self._draw_wire(x_bat1, y_pos_bus + 30, x_bat1, y_pos_bus, 'pos')

        # ===== BAT2+ 端子 =====
        svg += self._draw_terminal(x_bat2, y_pos_bus + 30, 'BAT2+', '电池包2接口+', 'pos')
        svg += self._draw_wire(x_bat2, y_pos_bus + 30, x_bat2, y_pos_bus, 'pos')

        # ===== Fuse 熔断器 =====
        svg += self._draw_fuse_symbol(x_fuse, y_fuse, 'Fuse', '主回路熔断器')
        svg += self._draw_wire(x_fuse - 30, y_fuse, x_fuse - 30, y_pos_bus, 'pos')
        svg += self._draw_wire(x_fuse - 30, y_fuse, x_fuse, y_fuse, 'pos')

        # ===== KM1 主正接触器 =====
        svg += self._draw_contactor_symbol(x_km1, y_km1, 'KM1', '主正继电器\n24V+ 驱动')
        svg += self._draw_wire(x_fuse + 30, y_fuse, x_km1 - 45, y_km1, 'pos')

        # ===== P+ 汇流点与输出端子 =====
        svg += self._draw_wire(x_km1 + 45, y_km1, x_p_merge, y_km1, 'pos')
        svg += self._draw_node(x_p_merge, y_km1)
        svg += self._draw_wire_label(x_p_merge - 35, y_km1 - 18, 'P+汇流点', 'signal')
        svg += self._draw_terminal(x_p_plus, y_km1, 'P+', '总正输出', 'pos')
        svg += self._draw_wire(x_p_merge, y_km1, x_p_plus, y_km1, 'pos')

        # ===== 预充回路 =====
        y_pre = y_precharge
        svg += self._draw_contactor_symbol(x_precharge - 100, y_pre, 'KM3', '预充继电器\n24V+ 驱动')
        svg += self._draw_resistor_symbol(x_precharge + 60, y_pre, 'R', f'预充电阻\n{resistance}Ω')
        svg += self._draw_wire(x_fuse - 30, y_pos_bus, x_fuse - 30, y_pre, 'pos')
        svg += self._draw_wire(x_fuse - 30, y_pre, x_precharge - 150, y_pre, 'pos')
        svg += self._draw_wire(x_precharge - 100 + 50, y_pre, x_precharge + 60 - 40, y_pre, 'pos')
        svg += self._draw_wire(x_precharge + 60 + 40, y_pre, x_p_merge, y_pre, 'pos')
        svg += self._draw_wire(x_p_merge, y_pre, x_p_merge, y_km1, 'pos')

        # ===== 并联接触器 KM4/KM5 (如果有2个以上电池包) =====
        if num_branches >= 2:
            # KM4 并联正1接触器
            svg += self._draw_contactor_symbol(x_km4, y_parallel, 'KM4', '并联正1继电器\n24V+ 驱动')
            svg += self._draw_wire(x_bat2, y_pos_bus, x_bat2, y_parallel, 'pos')
            svg += self._draw_wire(x_bat2, y_parallel, x_km4 - 45, y_parallel, 'pos')
            svg += self._draw_wire(x_km4 + 45, y_parallel, x_km4 + 100, y_parallel, 'pos')
            svg += self._draw_wire(x_km4 + 100, y_parallel, x_km4 + 100, y_pos_bus, 'pos')

            if num_branches >= 2:
                # KM5 并联正2接触器
                svg += self._draw_contactor_symbol(x_km4, y_parallel + 80, 'KM5', '并联正2继电器\n24V+ 驱动')
                svg += self._draw_wire(x_km4 + 100, y_parallel + 80, x_km4 + 100, y_pos_bus, 'pos')

        # ===== KM2 主负接触器 =====
        svg += self._draw_contactor_symbol(x_km2, y_neg_bus - 60, 'KM2', '主负继电器\n24V+ 驱动')
        svg += self._draw_wire(x_km2, y_neg_bus - 60, x_km2, y_neg_bus, 'neg')

        # ===== 电流传感器：主负公共回流，覆盖主回路和预充电流 =====
        svg += self._draw_sensor_symbol(x_sensor, y_sensor, 'CT', '电流传感器\n主负公共回流')
        svg += self._draw_wire(x_km2, y_neg_bus, x_sensor - 25, y_sensor, 'neg')
        svg += self._draw_wire_label(x_sensor - 95, y_sensor - 18, 'CT采集主回路/预充电流', 'signal')

        # ===== P- 输出端子 =====
        svg += self._draw_terminal(x_p_plus, y_neg_bus, 'P-', '总负输出', 'neg')
        svg += self._draw_wire(x_sensor + 25, y_sensor, x_p_plus, y_neg_bus, 'neg')

        # ===== BAT- 端子 =====
        svg += self._draw_terminal(x_bat1, y_neg_bus - 30, 'BAT-', '电池包接口-', 'neg')
        svg += self._draw_wire(x_bat1, y_neg_bus - 30, x_bat1, y_neg_bus, 'neg')

        # ===== 110V 低压供电接口 =====
        svg += self._draw_lv_power_block(x_lv_power, y_lv_power, '110V供电接口\n(低压箱供电)', voltage)

        # ===== CAN 网桥 =====
        svg += self._draw_can_bridge_block(x_can, y_can, 'CAN网桥')

        # ===== 绝缘检测模块 =====
        svg += self._draw_insulation_module(x_insulation, y_insulation, 'TH-IM-DC-M\n绝缘检测模块')

        # ===== 外总压检测 =====
        svg += self._draw_terminal(x_insulation + 350, y_insulation, '外总压检测+', '外总压检测正', 'pos')
        svg += self._draw_terminal(x_insulation + 350, y_insulation + 30, '外总压检测-', '外总压检测负', 'neg')

        # ===== 连接器 J1 =====
        svg += self._draw_connector_block(x_connector_j1, y_connector, 'J1', [
            'J1-1', 'J1-2', 'J1-3', 'J1-4', 'J1-5', 'J1-6', 'J1-7', 'J1-8'
        ])

        # ===== 连接器 J2 =====
        svg += self._draw_connector_block(x_connector_j2, y_connector, 'J2', [
            'J2-1', 'J2-2', 'J2-3', 'J2-4', 'J2-5', 'J2-6',
            'J2-17/18', 'J2-25/26'
        ])

        # ===== 连接器 J3 =====
        svg += self._draw_connector_block(x_connector_j3, y_connector, 'J3', [
            'J3-1', 'J3-2', 'J3-7', 'J3-8', 'J3-10', 'J3-11', 'J3-25', 'J3-26'
        ])

        # ===== BMS 主控与低压/CAN/采样连线 =====
        svg += self._draw_bms_symbol(x_bms, y_connector, 'BMS', 'BMU_4.6.0\nJ1/J2/J3')
        svg += self._draw_low_voltage_connections(
            x_bms=x_bms,
            y_bms=y_connector,
            x_j1=x_connector_j1,
            x_j2=x_connector_j2,
            x_j3=x_connector_j3,
            y_connector=y_connector,
            x_can=x_can,
            y_can=y_can,
            x_insulation=x_insulation,
            y_insulation=y_insulation,
            x_sensor=x_sensor,
            y_sensor=y_sensor,
            x_km1=x_km1,
            y_km1=y_km1,
            x_km2=x_km2,
            y_km2=y_neg_bus - 60,
            x_km3=x_precharge - 100,
            y_km3=y_pre,
            x_bat_pos=x_bat1,
            y_bat_pos=y_pos_bus + 30,
            x_bat_neg=x_bat1,
            y_bat_neg=y_neg_bus - 30,
        )

        # ===== 24V 控制电源标注 =====
        svg += f'  <text x="120" y="{y_neg_bus + 35}" class="label-left" fill="{self.colors["wire_signal"]}">24V+ / 24V- 控制电源</text>\n'

        # ===== 整车通讯标注 =====
        svg += f'  <text x="900" y="{y_connector + 120}" class="label-left" fill="{self.colors["wire_signal"]}">整车通讯</text>\n'

        return svg

    def _draw_terminal(self, x: int, y: int, label: str, desc: str = '', polarity: str = 'pos') -> str:
        """绘制端子符号"""
        if label.upper().startswith('P'):
            return '  ' + self.sym.output_terminal(x, y, label, desc, polarity) + '\n'
        return '  ' + self.sym.battery_terminal(x, y, label, polarity) + '\n'

    def _draw_lv_power_block(self, x: int, y: int, label: str, voltage: float) -> str:
        """绘制低压供电接口"""
        svg = f'''  <g transform="translate({x},{y})">
    <rect x="-50" y="-25" width="100" height="50" rx="4" fill="#f0fff0" stroke="#228b22" stroke-width="1.5"/>
    <text x="0" y="-5" class="label" font-size="10" font-weight="bold">110V供电接口</text>
    <text x="0" y="10" class="label-small">(低压箱供电)</text>
    <!-- 端子标注 -->
    <text x="-40" y="35" class="label-small" fill="#c41e3a">110V+</text>
    <text x="10" y="35" class="label-small" fill="#1e5aa8">110V-</text>
    <text x="-40" y="50" class="label-small" fill="#c41e3a">24V+</text>
    <text x="10" y="50" class="label-small" fill="#1e5aa8">24V-</text>
  </g>\n'''
        return svg

    def _draw_can_bridge_block(self, x: int, y: int, label: str) -> str:
        """绘制CAN网桥模块"""
        return '  ' + self.sym.can_bridge(x, y, label, 'CAN网桥') + '\n'

    def _draw_insulation_module(self, x: int, y: int, label: str) -> str:
        """绘制绝缘检测模块"""
        lines = str(label or '').splitlines()
        title = lines[0] if lines else 'IMD'
        desc = lines[1] if len(lines) > 1 else '绝缘检测仪'
        return '  ' + self.sym.insulation_detector(x, y, title, desc) + '\n'

    def _draw_connector_block(self, x: int, y: int, label: str, pins: List[str]) -> str:
        """绘制连接器"""
        return '  ' + self.sym.connector(x, y, label, pins) + '\n'

    def _draw_low_voltage_connections(
        self,
        x_bms: int,
        y_bms: int,
        x_j1: int,
        x_j2: int,
        x_j3: int,
        y_connector: int,
        x_can: int,
        y_can: int,
        x_insulation: int,
        y_insulation: int,
        x_sensor: int,
        y_sensor: int,
        x_km1: int,
        y_km1: int,
        x_km2: int,
        y_km2: int,
        x_km3: int,
        y_km3: int,
        x_bat_pos: int,
        y_bat_pos: int,
        x_bat_neg: int,
        y_bat_neg: int,
    ) -> str:
        """Draw explicit low-voltage, CAN, sampling and PE wiring for complete BMS."""
        svg = ''

        svg += self._draw_pin_annotation_panel(x_bms + 80, y_bms - 74, [
            'J2-Pin6 -> KM1 A1 (24V驱动)',
            'J2-Pin15 -> KM1 A2 (低边回流)',
            'J2-Pin5 -> KM2 A1 (24V驱动)',
            'J2-Pin13 -> KM2 A2 (低边回流)',
            'J2-Pin4 -> KM3 A1 (预充驱动)',
            'J2-Pin24 -> KM3 A2 (预充回流)',
            'J2-Pin2 -> IMD VIN (12V供电)',
            'J2-Pin23 -> CT VCC (5V供电)',
        ], 'BMS J2 引脚互标注')
        svg += self._draw_pin_annotation_panel(x_can + 120, y_can - 54, [
            'J3-Pin7 -> CAN桥 CANIN_H (CAN1)',
            'J3-Pin8 -> CAN桥 CANIN_L (CAN1)',
            'J3-Pin10 -> IMD CANH (CAN2)',
            'J3-Pin11 -> IMD CANL (CAN2)',
            'CT CANH/CANL -> BMS CAN2',
            'LECU CAN -> BMS CAN3',
        ], 'CAN 引脚互标注')

        # High-voltage sampling to BMS and insulation detector.
        sample_y = y_connector - 78
        svg += self._draw_wire(x_bat_pos, y_bat_pos, x_j1 - 70, sample_y, 'signal')
        svg += self._draw_wire(x_j1 - 70, sample_y, x_j1, sample_y, 'signal')
        svg += self._draw_wire_label(x_j1 - 72, sample_y - 8, 'HVB+', 'signal')
        svg += self._draw_wire(x_bat_neg, y_bat_neg, x_j1 - 55, sample_y + 18, 'signal')
        svg += self._draw_wire(x_j1 - 55, sample_y + 18, x_j1, sample_y + 18, 'signal')
        svg += self._draw_wire_label(x_j1 - 55, sample_y + 10, 'HVB-', 'signal')
        svg += self._draw_wire(x_insulation - 80, y_insulation - 20, x_bat_pos, y_bat_pos, 'signal')
        svg += self._draw_wire_label(x_insulation - 150, y_insulation - 28, '绝缘HV+', 'signal')
        svg += self._draw_wire(x_insulation - 80, y_insulation - 8, x_bat_neg, y_bat_neg, 'signal')
        svg += self._draw_wire_label(x_insulation - 150, y_insulation - 2, '绝缘HV-', 'signal')

        # PE reference.
        svg += self._draw_wire(x_insulation + 80, y_insulation - 18, x_insulation + 180, y_insulation - 18, 'signal')
        svg += self._draw_ground_symbol(x_insulation + 200, y_insulation - 18, 'PE')
        return svg

    def _draw_pin_annotation_panel(self, x: int, y: int, lines: List[str], title: str) -> str:
        row_h = 15
        width = min(360, max(190, max((len(line) for line in lines), default=10) * 6 + 28))
        height = 24 + len(lines) * row_h
        svg = f'''  <g transform="translate({x},{y})">
    <rect x="0" y="0" width="{width}" height="{height}" rx="4" fill="#f8fbff" stroke="{self.colors['wire_lv_power']}" stroke-width="1.2"/>
    <text x="8" y="15" class="label-small" fill="{self.colors['wire_lv_power']}" font-weight="bold">{title}</text>
'''
        for idx, line in enumerate(lines):
            svg += f'    <text x="8" y="{32 + idx * row_h}" class="label-small" fill="{self.colors["text"]}">{line}</text>\n'
        svg += '  </g>\n'
        return svg

    def _draw_wire_label(self, x: int, y: int, text: str, wire_type: str = 'normal') -> str:
        color = self.colors['wire_lv_power'] if wire_type == 'lv' else (
            self.colors['wire_can'] if wire_type == 'can' else self.colors['wire_signal']
        )
        return f'  <text x="{x}" y="{y}" class="label-small" fill="{color}">{text}</text>\n'

    def _draw_ground_symbol(self, x: int, y: int, label: str = 'PE') -> str:
        return '  ' + self.sym.ground(x, y, label) + '\n'

    # ========== 符号绘制方法 ==========

    def _draw_wire(self, x1: int, y1: int, x2: int, y2: int, wire_type: str = 'normal') -> str:
        """绘制连线"""
        cls = 'wire'
        if wire_type == 'pos':
            cls = 'wire-pos'
        elif wire_type == 'neg':
            cls = 'wire-neg'
        elif wire_type == 'signal':
            cls = 'wire-signal'
        elif wire_type == 'lv':
            cls = 'wire-lv'
        elif wire_type == 'can':
            cls = 'wire-can'

        if x1 == x2:
            return f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="{cls}"/>\n'
        elif y1 == y2:
            return f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="{cls}"/>\n'
        else:
            return f'  <path d="M {x1} {y1} L {x2} {y1} L {x2} {y2}" class="{cls}"/>\n'

    def _draw_node(self, x: int, y: int) -> str:
        """绘制节点"""
        return '  ' + self.sym.hv_connection_point(x, y) + '\n'

    def _draw_battery_symbol(self, x: int, y: int, label: str, desc: str = '', polarity: str = 'both') -> str:
        """绘制电池符号"""
        if polarity == 'both':
            return (
                '  ' + self.sym.battery_terminal(x, y - 18, f'{label}+', 'pos') + '\n'
                + '  ' + self.sym.battery_terminal(x, y + 18, f'{label}-', 'neg') + '\n'
            )
        return '  ' + self.sym.battery_terminal(x, y, label, polarity) + '\n'

    def _draw_contactor_symbol(self, x: int, y: int, label: str, desc: str = '') -> str:
        """绘制接触器符号"""
        return '  ' + self.sym.contactor(x, y, label, desc) + '\n'

    def _draw_fuse_symbol(self, x: int, y: int, label: str, desc: str = '') -> str:
        """绘制熔断器符号"""
        return '  ' + self.sym.fuse(x, y, label, desc) + '\n'

    def _draw_resistor_symbol(self, x: int, y: int, label: str, desc: str = '') -> str:
        """绘制电阻符号"""
        return '  ' + self.sym.precharge_resistor(x, y, label, desc or '预充电阻') + '\n'

    def _draw_sensor_symbol(self, x: int, y: int, label: str, desc: str = '') -> str:
        """绘制传感器符号"""
        return '  ' + self.sym.current_transformer(x, y, label, desc or '电流传感器') + '\n'

    def _draw_motor_symbol(self, x: int, y: int, label: str, desc: str = '') -> str:
        """绘制电机符号"""
        return '  ' + self.sym.motor(x, y, label, desc or '电机控制器') + '\n'

    def _draw_bms_symbol(self, x: int, y: int, label: str, desc: str = '') -> str:
        """绘制BMS符号"""
        return '  ' + self.sym.bms_controller(x, y, label, desc or '电池管理系统') + '\n'

    def _draw_msd_symbol(self, x: int, y: int, label: str, desc: str = '') -> str:
        """绘制MSD符号"""
        return '  ' + self.sym.disconnect_switch(x, y, label, desc or '手动维修开关') + '\n'

    def _draw_busbar(self, x: int, y: int, label: str) -> str:
        """绘制汇流排"""
        polarity = 'neg' if '-' in label or '负' in label else 'pos'
        return '  ' + self.sym.busbar(x - 60, y, x + 60, y, label, polarity) + '\n'

    def _draw_load_symbol(self, x: int, y: int, label: str, desc: str = '') -> str:
        """绘制负载符号"""
        return '  ' + self.sym.generic_box(x, y, label, desc, width=80, height=60) + '\n'

    def _draw_annotation(self, x: int, y: int, text: str, wire_type: str = 'normal') -> str:
        """绘制标注"""
        color = self.colors['wire_positive'] if wire_type == 'pos' else (
            self.colors['wire_negative'] if wire_type == 'neg' else self.colors['text'])
        return f'  <text x="{x}" y="{y}" class="label-left" fill="{color}">{text}</text>\n'

    def _draw_legend(self) -> str:
        """绘制图例"""
        x = 50
        y = 800

        svg = f'''
  <!-- 图例 -->
  <rect x="{x}" y="{y}" width="400" height="75" rx="5" class="title-bg"/>
  <text x="{x + 10}" y="{y + 18}" class="label" font-weight="bold">图例:</text>

  <!-- 正极 -->
  <line x1="{x + 10}" y1="{y + 35}" x2="{x + 50}" y2="{y + 35}" class="wire-pos"/>
  <text x="{x + 60}" y="{y + 38}" class="label-small">高压正极 L+</text>

  <!-- 负极 -->
  <line x1="{x + 150}" y1="{y + 35}" x2="{x + 190}" y2="{y + 35}" class="wire-neg"/>
  <text x="{x + 200}" y="{y + 38}" class="label-small">高压负极 L-</text>

  <!-- 信号线 -->
  <line x1="{x + 10}" y1="{y + 55}" x2="{x + 50}" y2="{y + 55}" class="wire-signal"/>
  <text x="{x + 60}" y="{y + 58}" class="label-small">信号线</text>

  <!-- 节点 -->
  <circle cx="{x + 175}" cy="{y + 55}" r="4" class="node"/>
  <text x="{x + 190}" y="{y + 58}" class="label-small">连接点</text>

  <!-- 熔断 -->
  <line x1="{x + 280}" y1="{y + 55}" x2="{x + 320}" y2="{y + 55}" class="wire"/>
  <line x1="{x + 290}" y1="{y + 48}" x2="{x + 310}" y2="{y + 62}" stroke="{self.colors['highlight']}" stroke-width="1.5"/>
  <text x="{x + 330}" y="{y + 58}" class="label-small">熔断器</text>
'''
        return svg


# 全局实例
prof_generator = ProfessionalDiagramGenerator()


if __name__ == "__main__":
    # 测试
    gen = ProfessionalDiagramGenerator()

    config = {
        'circuit_type': '高压配电箱主回路',
        'voltage': 320,
        'current': 200,
        'has_msd': True,
        'has_precharge': True,
        'has_fuse': True,
        'has_sensor': True,
        'has_mcu': True,
        'has_bms': True,
    }

    path = gen.generate(config)
    print(f"电气图已生成: {path}")
