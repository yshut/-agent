"""
电气图生成器 - 深色主题专业BMS电气原理图
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class DiagramGenerator:
    """电气图生成器 - 深色主题"""
    
    def __init__(self, output_dir: str = None):
        if output_dir is None:
            output_dir = str(Path(__file__).parent.parent / "output")
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # 深色主题配置
        self.theme = {
            'bg_color': '#1a1a2e',
            'grid_color': '#2d2d44',
            'text_color': '#e0e0e0',
            'wire_positive': '#ff4444',  # 红色 - 高压正极
            'wire_negative': '#4488ff',  # 蓝色 - 高压负极
            'wire_signal': '#ffffff',    # 白色 - 信号线
            'wire_can': '#44ff88',       # 绿色 - CAN总线
            'wire_24v': '#ffaa44',       # 橙色 - 24V低压
            'component_fill': '#2a2a4a',
            'component_stroke': '#6666aa',
            'highlight': '#ffcc00',
        }
        
        self.svg_config = {
            'width': 1400,
            'height': 900,
            'margin': 40,
            'font_size': 11,
            'font_family': 'Consolas, Monaco, monospace',
        }
    
    def generate(self, template: Dict, parameters: Dict, output_format: str = "svg") -> str:
        """生成电气图"""
        svg_content = self._generate_svg(template, parameters)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"electrical_diagram_{timestamp}.{output_format}"
        output_path = os.path.join(self.output_dir, filename)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(svg_content)
        
        return output_path
    
    def _generate_svg(self, template: Dict, parameters: Dict) -> str:
        """生成深色主题SVG"""
        cfg = self.svg_config
        th = self.theme
        
        # 标题
        title = template.get('name', 'BMS电气原理图')
        subtitle = template.get('description', '')
        
        svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" 
     viewBox="0 0 {cfg['width']} {cfg['height']}"
     width="{cfg['width']}" height="{cfg['height']}">
  <defs>
    <style>
      .wire-positive {{ stroke: {th['wire_positive']}; stroke-width: 3; fill: none; }}
      .wire-negative {{ stroke: {th['wire_negative']}; stroke-width: 3; fill: none; }}
      .wire-signal {{ stroke: {th['wire_signal']}; stroke-width: 1.5; fill: none; }}
      .wire-can {{ stroke: {th['wire_can']}; stroke-width: 1.5; fill: none; stroke-dasharray: 5,3; }}
      .wire-24v {{ stroke: {th['wire_24v']}; stroke-width: 2; fill: none; }}
      .component {{ stroke: {th['component_stroke']}; stroke-width: 2; fill: {th['component_fill']}; }}
      .component-highlight {{ stroke: {th['highlight']}; stroke-width: 2; fill: {th['component_fill']}; }}
      .text {{ fill: {th['text_color']}; font-family: {cfg['font_family']}; font-size: {cfg['font_size']}px; }}
      .text-label {{ fill: {th['text_color']}; font-family: {cfg['font_family']}; font-size: 10px; }}
      .text-title {{ fill: {th['highlight']}; font-family: {cfg['font_family']}; font-size: 18px; font-weight: bold; }}
      .text-subtitle {{ fill: {th['text_color']}; font-family: {cfg['font_family']}; font-size: 12px; }}
      .terminal {{ fill: {th['highlight']}; stroke: none; }}
      .grid {{ stroke: {th['grid_color']}; stroke-width: 0.5; }}
    </style>
    
    <!-- 箭头标记 -->
    <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="10" refY="3.5" orient="auto">
      <polygon points="0 0, 10 3.5, 0 7" fill="{th['text_color']}" />
    </marker>
  </defs>
  
  <!-- 背景 -->
  <rect width="{cfg['width']}" height="{cfg['height']}" fill="{th['bg_color']}"/>
  
  <!-- 网格 -->
  <g class="grid">
'''
        
        # 绘制网格
        for x in range(0, cfg['width'], 20):
            svg += f'    <line x1="{x}" y1="0" x2="{x}" y2="{cfg["height"]}" class="grid"/>\n'
        for y in range(0, cfg['height'], 20):
            svg += f'    <line x1="0" y1="{y}" x2="{cfg["width"]}" y2="{y}" class="grid"/>\n'
        
        svg += '  </g>\n\n'
        
        # 标题栏
        svg += f'''
  <!-- 标题栏 -->
  <rect x="0" y="0" width="{cfg['width']}" height="50" fill="{th['component_fill']}" stroke="{th['component_stroke']}"/>
  <text x="{cfg['width']//2}" y="25" class="text-title" text-anchor="middle">{title}</text>
  <text x="{cfg['width']//2}" y="42" class="text-subtitle" text-anchor="middle">{subtitle}</text>
  <text x="10" y="30" class="text-label">日期: {datetime.now().strftime("%Y-%m-%d")}</text>
  <text x="{cfg['width']-10}" y="30" class="text-label" text-anchor="end">版本: V1.0</text>
'''

        # 电路类型检测
        circuit_type = parameters.get('circuit_type', template.get('circuit_type', ''))

        if '多支路' in circuit_type or '电池模组' in circuit_type:
            svg += self._draw_multi_branch_battery(parameters)
        elif '主回路' in circuit_type or '高压配电' in circuit_type:
            svg += self._draw_bms_main_loop(parameters)
        else:
            svg += self._draw_bms_main_loop(parameters)
        
        # 图例
        svg += self._draw_legend()
        
        svg += '\n</svg>'
        return svg
    
    def _draw_bms_main_loop(self, params: Dict) -> str:
        """绘制BMS主回路 - 三层布局"""
        svg = ''
        th = self.theme
        
        # 布局参数
        left_x = 100
        right_x = 1200
        top_y = 100      # 高压正极层
        mid_y = 400      # 控制层
        bot_y = 700      # 高压负极层
        
        # ============ 上层：高压正极回路 ============
        svg += '\n  <!-- 高压正极回路（上层） -->\n'
        
        # 电池包接口
        svg += self._draw_battery_interface(left_x, top_y, "电池包1接口+", "+")
        svg += self._draw_battery_interface(left_x, top_y + 60, "电池包2接口+", "+")
        
        # 熔断器
        fuse_x = left_x + 200
        svg += self._draw_fuse(fuse_x, top_y, "FU1")
        svg += self._draw_fuse(fuse_x, top_y + 60, "FU2")
        
        # 主正接触器
        km1_x = fuse_x + 150
        svg += self._draw_contactor(km1_x, top_y, "KM1", "主正")
        
        # 预充接触器和电阻
        km3_x = km1_x + 150
        svg += self._draw_contactor(km3_x, top_y, "KM3", "预充")
        svg += self._draw_resistor(km3_x + 100, top_y, "R1", "100Ω")
        
        # 连接线 - 正极（红色）
        svg += f'  <line x1="{left_x + 40}" y1="{top_y}" x2="{fuse_x - 20}" y2="{top_y}" class="wire-positive"/>\n'
        svg += f'  <line x1="{left_x + 40}" y1="{top_y + 60}" x2="{fuse_x - 20}" y2="{top_y + 60}" class="wire-positive"/>\n'
        svg += f'  <line x1="{fuse_x + 20}" y1="{top_y}" x2="{km1_x - 30}" y2="{top_y}" class="wire-positive"/>\n'
        svg += f'  <line x1="{km1_x + 30}" y1="{top_y}" x2="{right_x - 100}" y2="{top_y}" class="wire-positive"/>\n'
        
        # ============ 中层：控制回路 ============
        svg += '\n  <!-- 控制回路（中层） -->\n'
        
        # BMS主控
        bms_x = 400
        bms_y = mid_y
        svg += self._draw_bms_controller(bms_x, bms_y)
        
        # CAN网桥
        can_x = 700
        svg += self._draw_can_bridge(can_x, mid_y - 50)
        
        # 110V供电模块
        dc_x = 950
        svg += self._draw_power_module(dc_x, mid_y - 50, "110V供电", "低压箱供电")
        
        # 24V供电
        svg += self._draw_power_module(dc_x, mid_y + 50, "24V供电", "控制电源")
        
        # CAN总线连接（绿色虚线）
        svg += f'  <line x1="{bms_x + 120}" y1="{mid_y - 20}" x2="{can_x - 30}" y2="{mid_y - 50}" class="wire-can"/>\n'
        svg += f'  <line x1="{can_x + 30}" y1="{mid_y - 50}" x2="{dc_x - 30}" y2="{mid_y - 50}" class="wire-can"/>\n'
        
        # ============ 下层：高压负极回路 ============
        svg += '\n  <!-- 高压负极回路（下层） -->\n'
        
        # 电池包接口（负极）
        svg += self._draw_battery_interface(left_x, bot_y, "电池包1接口-", "-")
        svg += self._draw_battery_interface(left_x, bot_y + 60, "电池包2接口-", "-")
        
        # 熔断器
        svg += self._draw_fuse(fuse_x, bot_y, "FU3")
        svg += self._draw_fuse(fuse_x, bot_y + 60, "FU4")
        
        # 主负接触器
        svg += self._draw_contactor(km1_x, bot_y, "KM2", "主负")
        
        # 电流传感器
        ct_x = km1_x + 150
        svg += self._draw_current_sensor(ct_x, bot_y, "CT")
        
        # 连接线 - 负极（蓝色）
        svg += f'  <line x1="{left_x + 40}" y1="{bot_y}" x2="{fuse_x - 20}" y2="{bot_y}" class="wire-negative"/>\n'
        svg += f'  <line x1="{left_x + 40}" y1="{bot_y + 60}" x2="{fuse_x - 20}" y2="{bot_y + 60}" class="wire-negative"/>\n'
        svg += f'  <line x1="{fuse_x + 20}" y1="{bot_y}" x2="{km1_x - 30}" y2="{bot_y}" class="wire-negative"/>\n'
        svg += f'  <line x1="{km1_x + 30}" y1="{bot_y}" x2="{ct_x - 20}" y2="{bot_y}" class="wire-negative"/>\n'
        svg += f'  <line x1="{ct_x + 20}" y1="{bot_y}" x2="{right_x - 100}" y2="{bot_y}" class="wire-negative"/>\n'
        
        # 输出端标注
        svg += f'  <text x="{right_x - 80}" y="{top_y - 10}" class="text-label">→ 电机控制器</text>\n'
        svg += f'  <text x="{right_x - 80}" y="{bot_y - 10}" class="text-label">→ 电机控制器</text>\n'

        return svg

    def _draw_multi_branch_battery(self, params: Dict) -> str:
        """绘制多支路电池模组主回路 - 深色主题"""
        svg = ''
        th = self.theme

        battery_config = params.get('battery_config', {})
        num_branches = battery_config.get('num_branches',
            params.get('parameters', {}).get('num_branches', 2))
        has_msd = battery_config.get('has_msd',
            params.get('parameters', {}).get('has_msd', True))
        has_precharge = battery_config.get('has_precharge',
            params.get('parameters', {}).get('has_precharge', True))
        connection_mode = battery_config.get('connection_mode', 'direct')
        branch_series = battery_config.get('branch_series', 1)
        has_fuse = battery_config.get('has_fuse', True)
        has_sensor = battery_config.get('has_sensor', True)
        voltage = params.get('parameters', {}).get('voltage', [320])[0]
        current = params.get('parameters', {}).get('current', [200])[0]

        # 布局参数
        margin = self.svg_config['margin']
        branch_spacing = 120
        start_x = margin + 150
        start_y = margin + 100
        top_y = start_y - 50
        bot_y = start_y + 80

        svg += '\n  <!-- 多支路电池模组 -->\n'

        # 电池总包
        svg += self._draw_battery_large(start_x - 60, start_y, "动力电池包", f"{voltage}V")

        # 主正汇流排
        svg += f'  <line x1="{start_x - 20}" y1="{start_y - 20}" x2="{start_x - 20}" y2="{top_y}" class="wire-positive"/>\n'
        svg += f'  <line x1="{start_x + 20}" y1="{start_y - 20}" x2="{start_x + 20}" y2="{top_y}" class="wire-positive"/>\n'
        svg += f'  <line x1="{start_x - 20}" y1="{top_y}" x2="{start_x + 100 + num_branches * branch_spacing + 200}" y2="{top_y}" class="wire-positive"/>\n'

        # 主负汇流排
        svg += f'  <line x1="{start_x - 20}" y1="{start_y + 20}" x2="{start_x - 20}" y2="{bot_y}" class="wire-negative"/>\n'
        svg += f'  <line x1="{start_x + 20}" y1="{start_y + 20}" x2="{start_x + 20}" y2="{bot_y}" class="wire-negative"/>\n'
        svg += f'  <line x1="{start_x - 20}" y1="{bot_y}" x2="{start_x + 100 + num_branches * branch_spacing + 200}" y2="{bot_y}" class="wire-negative"/>\n'

        # MSD
        msd_x = start_x + 80
        if has_msd:
            svg += f'  <line x1="{start_x + 20}" y1="{top_y}" x2="{msd_x - 30}" y2="{top_y}" class="wire-positive"/>\n'
            svg += self._draw_msd(msd_x, top_y, "MSD")
            svg += f'  <line x1="{msd_x + 30}" y1="{top_y}" x2="{msd_x + 50}" y2="{top_y}" class="wire-positive"/>\n'

        # 主正继电器
        main_pos_x = msd_x + (80 if has_msd else 0) + 40
        svg += f'  <line x1="{msd_x + (40 if has_msd else 20)}" y1="{top_y}" x2="{main_pos_x - 40}" y2="{top_y}" class="wire-positive"/>\n'
        svg += self._draw_contactor(main_pos_x, top_y, "KM1", "主正")

        # 主负继电器
        main_neg_x = main_pos_x
        svg += f'  <line x1="{msd_x + (40 if has_msd else 20)}" y1="{bot_y}" x2="{main_neg_x - 40}" y2="{bot_y}" class="wire-negative"/>\n'
        svg += self._draw_contactor(main_neg_x, bot_y, "KM2", "主负")

        # 绘制电池支路
        branch_start_x = main_pos_x + 80
        for i in range(num_branches):
            bx = branch_start_x + i * branch_spacing

            # 支路正极连接
            svg += f'  <line x1="{main_pos_x + 30}" y1="{top_y}" x2="{bx - 20}" y2="{top_y}" class="wire-positive"/>\n'
            svg += f'  <line x1="{bx - 20}" y1="{top_y}" x2="{bx - 20}" y2="{top_y - 30}" class="wire-positive"/>\n'

            # 熔断器
            fuse_y = top_y - 30
            if has_fuse:
                svg += f'  <line x1="{bx - 20}" y1="{fuse_y}" x2="{bx - 20}" y2="{fuse_y}" class="wire-positive"/>\n'
                svg += self._draw_fuse(bx + 20, fuse_y, f"FU{i+1}")
                svg += f'  <line x1="{bx + 40}" y1="{fuse_y}" x2="{bx + 50}" y2="{fuse_y}" class="wire-positive"/>\n'

            # 支路继电器 (继电器串并联模式)
            relay_y = fuse_y - 50
            if connection_mode == 'relay_series_parallel':
                svg += f'  <line x1="{bx + 20 + (20 if has_fuse else 0)}" y1="{fuse_y}" x2="{bx + 20 + (20 if has_fuse else 0)}" y2="{relay_y + 20}" class="wire-positive"/>\n'
                svg += self._draw_contactor(bx + 20 + (20 if has_fuse else 0), relay_y + 20, f"K{i+1}", "")
                svg += f'  <line x1="{bx + 20 + (20 if has_fuse else 0)}" y1="{relay_y}" x2="{bx + 20 + (20 if has_fuse else 0)}" y2="{relay_y - 20}" class="wire-positive"/>\n'

            # 电池单体
            batt_y = relay_y - 40 if connection_mode == 'relay_series_parallel' else fuse_y - 30
            svg += f'  <line x1="{bx + 20 + (20 if has_fuse else 0)}" y1="{fuse_y}" x2="{bx + 20 + (20 if has_fuse else 0)}" y2="{batt_y}" class="wire-positive"/>\n'

            if branch_series > 1:
                for s in range(branch_series):
                    cell_x = bx + s * 30
                    svg += self._draw_battery_cell_dark(cell_x, batt_y, f"B{s+1}")
                    if s < branch_series - 1:
                        svg += f'  <line x1="{cell_x + 20}" y1="{batt_y}" x2="{cell_x + 30}" y2="{batt_y}" class="wire-positive"/>\n'
                svg += f'  <line x1="{bx - 20 + (20 if has_fuse else 0)}" y1="{batt_y}" x2="{bx + (20 if has_fuse else 0)}" y2="{batt_y}" class="wire-positive"/>\n'
            else:
                svg += self._draw_battery_cell_dark(bx + 20 + (20 if has_fuse else 0), batt_y, "BAT")

            # 支路负极
            neg_y = bot_y + 30
            svg += f'  <line x1="{bx + 20 + (20 if has_fuse else 0)}" y1="{batt_y}" x2="{bx + 20 + (20 if has_fuse else 0)}" y2="{neg_y}" class="wire-negative"/>\n'
            svg += f'  <line x1="{bx - 20 + (20 if has_fuse else 0)}" y1="{batt_y}" x2="{bx - 20 + (20 if has_fuse else 0)}" y2="{neg_y}" class="wire-negative"/>\n'
            svg += f'  <line x1="{bx - 20 + (20 if has_fuse else 0)}" y1="{neg_y}" x2="{bx + 20 + (20 if has_fuse else 0)}" y2="{neg_y}" class="wire-negative"/>\n'
            svg += f'  <line x1="{bx + 20 + (20 if has_fuse else 0)}" y1="{neg_y}" x2="{bx + 20 + (20 if has_fuse else 0)}" y2="{bot_y}" class="wire-negative"/>\n'

            # 支路汇总到主负
            svg += f'  <line x1="{bx + 20 + (20 if has_fuse else 0)}" y1="{bot_y}" x2="{main_neg_x + 30 + i * branch_spacing}" y2="{bot_y}" class="wire-negative"/>\n'

        # 预充回路
        if has_precharge:
            pre_x = branch_start_x + num_branches * branch_spacing + 60
            svg += f'  <line x1="{main_pos_x + 30}" y1="{top_y}" x2="{pre_x - 60}" y2="{top_y}" class="wire-positive"/>\n'
            svg += f'  <line x1="{pre_x - 60}" y1="{top_y}" x2="{pre_x - 60}" y2="{bot_y + 100}" class="wire-positive"/>\n'
            svg += self._draw_contactor(pre_x - 30, bot_y + 100, "KM3", "预充")
            svg += f'  <line x1="{pre_x + 10}" y1="{bot_y + 100}" x2="{pre_x + 40}" y2="{bot_y + 100}" class="wire-positive"/>\n'
            svg += self._draw_resistor(pre_x + 70, bot_y + 100, "R1", "100Ω")
            svg += f'  <line x1="{pre_x + 100}" y1="{bot_y + 100}" x2="{pre_x + 120}" y2="{bot_y + 100}" class="wire-positive"/>\n'
            svg += f'  <line x1="{pre_x + 120}" y1="{bot_y + 100}" x2="{pre_x + 120}" y2="{bot_y + 20}" class="wire-positive"/>\n'
            svg += f'  <line x1="{pre_x + 120}" y1="{bot_y + 20}" x2="{main_neg_x + 30}" y2="{bot_y}" class="wire-positive"/>\n'

        # 电流传感器
        sensor_x = main_neg_x + 40 + num_branches * branch_spacing + 20
        if has_sensor:
            svg += f'  <line x1="{main_neg_x + 30}" y1="{bot_y}" x2="{sensor_x - 30}" y2="{bot_y}" class="wire-negative"/>\n'
            svg += self._draw_current_sensor(sensor_x, bot_y, "CT")
            svg += f'  <line x1="{sensor_x + 30}" y1="{bot_y}" x2="{sensor_x + 60}" y2="{bot_y}" class="wire-negative"/>\n'

        # MCU电机控制器
        mcu_x = sensor_x + 80 if has_sensor else main_neg_x + 60 + num_branches * branch_spacing
        svg += f'  <line x1="{main_pos_x + 30}" y1="{top_y}" x2="{mcu_x - 40}" y2="{top_y}" class="wire-positive"/>\n'
        svg += f'  <line x1="{mcu_x - 40}" y1="{top_y}" x2="{mcu_x - 40}" y2="{start_y}" class="wire-positive"/>\n'
        svg += f'  <line x1="{sensor_x + 30 if has_sensor else main_neg_x + 30}" y1="{bot_y}" x2="{mcu_x - 40}" y2="{bot_y}" class="wire-negative"/>\n'
        svg += f'  <line x1="{mcu_x - 40}" y1="{bot_y}" x2="{mcu_x - 40}" y2="{start_y + 20}" class="wire-negative"/>\n'
        svg += self._draw_motor_dark(mcu_x, start_y, "MCU", "电机控制器")
        svg += f'  <line x1="{mcu_x - 40}" y1="{start_y}" x2="{mcu_x - 25}" y2="{start_y}" class="wire-positive"/>\n'
        svg += f'  <line x1="{mcu_x - 40}" y1="{start_y + 20}" x2="{mcu_x - 25}" y2="{start_y + 20}" class="wire-negative"/>\n'

        # BMS主控
        svg += self._draw_bms_controller(start_x + 50, start_y - 130, "BMS主控")

        # 配置标注
        mode_names = {'direct': '直接并联', 'relay_series_parallel': '继电器串并联', 'parallel_only': '纯并联'}
        config_text = f"支路数:{num_branches}"
        if branch_series > 1:
            config_text += f" | 串联:{branch_series}S"
        if has_msd:
            config_text += " | MSD"
        config_text += f" | {mode_names.get(connection_mode, '直接并联')}"
        config_text += f" | {voltage}V/{current}A"

        svg += f'  <text x="{start_x + 200}" y="{start_y - 140}" class="text-label">{config_text}</text>\n'

        return svg

    def _draw_battery_large(self, x: int, y: int, name: str, spec: str) -> str:
        """绘制大型电池符号"""
        th = self.theme
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-40" y="-30" width="80" height="60" rx="8" class="component"/>
    <line x1="-30" y1="-20" x2="-30" y2="20" stroke="{th['wire_positive']}" stroke-width="4"/>
    <line x1="-15" y1="-12" x2="-15" y2="12" stroke="{th['wire_positive']}" stroke-width="2"/>
    <line x1="0" y1="-20" x2="0" y2="20" stroke="{th['wire_negative']}" stroke-width="4"/>
    <line x1="15" y1="-12" x2="15" y2="12" stroke="{th['wire_negative']}" stroke-width="2"/>
    <text x="35" y="-5" class="text-label" fill="{th['wire_positive']}">+</text>
    <text x="20" y="-5" class="text-label" fill="{th['wire_negative']}">-</text>
    <text x="0" y="45" class="text-label" text-anchor="middle">{name}</text>
    <text x="0" y="60" class="text-label" text-anchor="middle">{spec}</text>
  </g>'''

    def _draw_battery_cell_dark(self, x: int, y: int, label: str) -> str:
        """绘制单节电池单体 - 深色主题"""
        th = self.theme
        return f'''
  <g transform="translate({x},{y})">
    <line x1="-12" y1="-15" x2="-12" y2="15" stroke="{th['wire_positive']}" stroke-width="3"/>
    <line x1="-4" y1="-8" x2="-4" y2="8" stroke="{th['wire_positive']}" stroke-width="1"/>
    <line x1="4" y1="-15" x2="4" y2="15" stroke="{th['wire_negative']}" stroke-width="3"/>
    <line x1="12" y1="-8" x2="12" y2="8" stroke="{th['wire_negative']}" stroke-width="1"/>
    <text x="-8" y="-5" class="text-label" fill="{th['wire_positive']}" font-size="8">+</text>
    <text x="8" y="-5" class="text-label" fill="{th['wire_negative']}" font-size="8">-</text>
    <text x="0" y="30" class="text-label" text-anchor="middle" font-size="9">{label}</text>
  </g>'''

    def _draw_msd(self, x: int, y: int, label: str) -> str:
        """绘制MSD符号"""
        th = self.theme
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-25" y="-12" width="50" height="24" rx="4" class="component"/>
    <line x1="-35" y1="0" x2="-25" y2="0" stroke="{th['wire_positive']}" stroke-width="3"/>
    <line x1="25" y1="0" x2="35" y2="0" stroke="{th['wire_positive']}" stroke-width="3"/>
    <line x1="-15" y1="-12" x2="-15" y2="12" stroke="{th['component_stroke']}" stroke-width="2"/>
    <line x1="15" y1="-12" x2="15" y2="12" stroke="{th['component_stroke']}" stroke-width="2"/>
    <line x1="-15" y1="0" x2="15" y2="0" stroke="{th['component_stroke']}" stroke-width="2"/>
    <text x="0" y="28" class="text-label" text-anchor="middle">{label}</text>
  </g>'''

    def _draw_motor_dark(self, x: int, y: int, name: str, label: str) -> str:
        """绘制电机符号"""
        th = self.theme
        return f'''
  <g transform="translate({x},{y})">
    <circle cx="0" cy="0" r="25" class="component"/>
    <text x="0" y="5" class="text" text-anchor="middle" font-size="14" font-weight="bold">M</text>
    <text x="0" y="40" class="text-label" text-anchor="middle">{name}</text>
    <text x="0" y="55" class="text-label" text-anchor="middle">{label}</text>
  </g>'''

    def _draw_battery_interface(self, x: int, y: int, label: str, polarity: str) -> str:
        """绘制电池接口"""
        color = self.theme['wire_positive'] if polarity == '+' else self.theme['wire_negative']
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-30" y="-15" width="60" height="30" rx="5" class="component"/>
    <circle cx="0" cy="0" r="8" fill="{color}" stroke="none"/>
    <text x="0" y="35" class="text-label" text-anchor="middle">{label}</text>
  </g>'''
    
    def _draw_contactor(self, x: int, y: int, name: str, label: str) -> str:
        """绘制接触器"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-30" y="-20" width="60" height="40" rx="5" class="component"/>
    <line x1="-15" y1="-20" x2="-15" y2="20" stroke="{self.theme['component_stroke']}" stroke-width="2"/>
    <line x1="15" y1="-20" x2="15" y2="20" stroke="{self.theme['component_stroke']}" stroke-width="2"/>
    <circle cx="0" cy="-25" r="6" class="component"/>
    <line x1="0" y1="-31" x2="0" y2="-20" class="wire-signal"/>
    <text x="0" y="5" class="text-label" text-anchor="middle">{name}</text>
    <text x="0" y="35" class="text-label" text-anchor="middle">{label}</text>
  </g>'''
    
    def _draw_fuse(self, x: int, y: int, name: str) -> str:
        """绘制熔断器"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-20" y="-8" width="40" height="16" rx="3" class="component"/>
    <line x1="-10" y1="-8" x2="10" y2="8" stroke="{self.theme['highlight']}" stroke-width="2"/>
    <line x1="-10" y1="8" x2="10" y2="-8" stroke="{self.theme['highlight']}" stroke-width="2"/>
    <text x="0" y="25" class="text-label" text-anchor="middle">{name}</text>
  </g>'''
    
    def _draw_resistor(self, x: int, y: int, name: str, value: str) -> str:
        """绘制电阻"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-25" y="-10" width="50" height="20" rx="3" class="component"/>
    <text x="0" y="5" class="text-label" text-anchor="middle">{value}</text>
    <text x="0" y="25" class="text-label" text-anchor="middle">{name}</text>
  </g>'''
    
    def _draw_current_sensor(self, x: int, y: int, name: str) -> str:
        """绘制电流传感器"""
        return f'''
  <g transform="translate({x},{y})">
    <circle cx="0" cy="0" r="20" class="component"/>
    <text x="0" y="5" class="text-label" text-anchor="middle">A</text>
    <text x="0" y="35" class="text-label" text-anchor="middle">{name}</text>
  </g>'''
    
    def _draw_bms_controller(self, x: int, y: int, label: str = '') -> str:
        """绘制BMS控制器"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-80" y="-60" width="160" height="120" rx="10" class="component-highlight"/>
    <text x="0" y="-30" class="text" text-anchor="middle" font-weight="bold">BMS</text>
    <text x="0" y="-10" class="text-label" text-anchor="middle">主控单元</text>
    <text x="0" y="10" class="text-label" text-anchor="middle">BMU</text>
    <!-- 端子 -->
    <circle cx="-80" cy="-20" r="4" class="terminal"/>
    <circle cx="-80" cy="0" r="4" class="terminal"/>
    <circle cx="-80" cy="20" r="4" class="terminal"/>
    <circle cx="80" cy="-20" r="4" class="terminal"/>
    <circle cx="80" cy="0" r="4" class="terminal"/>
    <circle cx="80" cy="20" r="4" class="terminal"/>
  </g>'''
    
    def _draw_can_bridge(self, x: int, y: int) -> str:
        """绘制CAN网桥"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-40" y="-25" width="80" height="50" rx="8" class="component"/>
    <text x="0" y="-5" class="text-label" text-anchor="middle">CAN</text>
    <text x="0" y="10" class="text-label" text-anchor="middle">网桥</text>
  </g>'''
    
    def _draw_power_module(self, x: int, y: int, name: str, desc: str) -> str:
        """绘制电源模块"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-50" y="-25" width="100" height="50" rx="8" class="component"/>
    <text x="0" y="-5" class="text-label" text-anchor="middle">{name}</text>
    <text x="0" y="10" class="text-label" text-anchor="middle">{desc}</text>
  </g>'''
    
    def _draw_legend(self) -> str:
        """绘制图例"""
        th = self.theme
        x = 50
        y = 820
        
        legend = f'''
  <!-- 图例 -->
  <rect x="{x}" y="{y}" width="300" height="70" rx="8" fill="{th['component_fill']}" stroke="{th['component_stroke']}"/>
  <text x="{x + 10}" y="{y + 20}" class="text-label" font-weight="bold">图例：</text>
  <line x1="{x + 10}" y1="{y + 35}" x2="{x + 40}" y2="{y + 35}" class="wire-positive"/>
  <text x="{x + 50}" y="{y + 38}" class="text-label">高压正极</text>
  <line x1="{x + 120}" y1="{y + 35}" x2="{x + 150}" y2="{y + 35}" class="wire-negative"/>
  <text x="{x + 160}" y="{y + 38}" class="text-label">高压负极</text>
  <line x1="{x + 10}" y1="{y + 55}" x2="{x + 40}" y2="{y + 55}" class="wire-can"/>
  <text x="{x + 50}" y="{y + 58}" class="text-label">CAN总线</text>
  <line x1="{x + 120}" y1="{y + 55}" x2="{x + 150}" y2="{y + 55}" class="wire-24v"/>
  <text x="{x + 160}" y="{y + 58}" class="text-label">24V供电</text>
'''
        return legend


if __name__ == "__main__":
    # 测试
    generator = DiagramGenerator()
    
    template = {
        'name': 'BMS高压配电箱电气原理图',
        'description': '机车电源系统 - 深色主题',
        'circuit_type': '主回路'
    }
    
    params = {
        'circuit_type': '主回路',
        'components': ['电池包', '熔断器', '接触器', '预充电阻', '电流传感器', 'BMS主控', 'CAN网桥']
    }
    
    output_path = generator.generate(template, params)
    print(f"生成完成: {output_path}")
