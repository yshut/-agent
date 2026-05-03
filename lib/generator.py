"""
电气图生成器 - 根据模板和参数生成SVG电气图
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class DiagramGenerator:
    """电气图生成器"""
    
    def __init__(self, output_dir: str = None):
        if output_dir is None:
            output_dir = str(Path(__file__).parent.parent / "output")
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # SVG 基础配置
        self.svg_config = {
            'width': 1200,
            'height': 800,
            'margin': 50,
            'grid_size': 20,
            'font_family': 'SimSun, Arial, sans-serif',
            'font_size': 12,
            'line_width': 2,
            'component_width': 80,
            'component_height': 40,
        }
        
        # 电气符号定义
        self.symbols = {
            'contactor': self._draw_contactor,
            'fuse': self._draw_fuse,
            'resistor': self._draw_resistor,
            'sensor': self._draw_sensor,
            'battery': self._draw_battery,
            'motor': self._draw_motor,
            'charger': self._draw_charger,
            'bms': self._draw_bms,
            'node': self._draw_node,
            'wire': self._draw_wire,
        }
    
    def generate(self, template: Dict, parameters: Dict, output_format: str = "svg") -> str:
        """
        根据模板和参数生成电气图
        
        Args:
            template: 模板配置
            parameters: 参数配置
            output_format: 输出格式
            
        Returns:
            str: 输出文件路径
        """
        # 生成SVG内容
        svg_content = self._generate_svg(template, parameters)
        
        # 保存文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"electrical_diagram_{timestamp}.{output_format}"
        output_path = os.path.join(self.output_dir, filename)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(svg_content)
        
        return output_path
    
    def _generate_svg(self, template: Dict, parameters: Dict) -> str:
        """生成SVG内容"""
        config = self.svg_config
        width = config['width']
        height = config['height']
        
        # SVG头部
        svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" 
     viewBox="0 0 {width} {height}"
     width="{width}" height="{height}">
  <defs>
    <style>
      .wire {{ stroke: #000; stroke-width: {config['line_width']}; fill: none; }}
      .component {{ stroke: #000; stroke-width: {config['line_width']}; fill: #fff; }}
      .label {{ font-family: {config['font_family']}; font-size: {config['font_size']}px; text-anchor: middle; }}
      .title {{ font-family: {config['font_family']}; font-size: 18px; font-weight: bold; text-anchor: middle; }}
      .subtitle {{ font-family: {config['font_family']}; font-size: 14px; text-anchor: middle; }}
    </style>
  </defs>
  
  <!-- 背景 -->
  <rect width="{width}" height="{height}" fill="#fff"/>
  
  <!-- 标题栏 -->
  <rect x="0" y="0" width="{width}" height="60" fill="#f0f0f0" stroke="#000"/>
  <text x="{width//2}" y="30" class="title">{template.get('name', '电气原理图')}</text>
  <text x="{width//2}" y="50" class="subtitle">{template.get('description', '')}</text>
  
  <!-- 图纸信息 -->
  <text x="10" y="{height-10}" class="label" text-anchor="start">
    日期: {datetime.now().strftime("%Y-%m-%d")}
  </text>
  <text x="{width-10}" y="{height-10}" class="label" text-anchor="end">
    版本: V1.0
  </text>
'''
        
        # 根据模板绘制电路
        circuit_type = parameters.get('circuit_type', template.get('circuit_type', ''))
        
        if '主回路' in circuit_type or '高压配电' in circuit_type:
            svg += self._draw_bms_main_loop(parameters)
        elif '预充' in circuit_type:
            svg += self._draw_precharge_loop(parameters)
        elif '充电' in circuit_type:
            svg += self._draw_charging_loop(parameters)
        elif '多支路' in circuit_type or '电池模组' in circuit_type:
            svg += self._draw_multi_branch_battery(parameters)
        else:
            svg += self._draw_generic_circuit(parameters)
        
        # 结束标签
        svg += '\n</svg>'
        
        return svg
    
    def _draw_bms_main_loop(self, params: Dict) -> str:
        """绘制BMS高压配电箱主回路"""
        svg = ''
        x_start = 100
        y_start = 150
        
        # 电池包
        svg += self._draw_battery(x_start, y_start, '电池包\nBATT')
        
        # 主正回路
        y_pos = y_start - 80
        svg += self._draw_wire(x_start + 40, y_start - 20, x_start + 40, y_pos)
        svg += self._draw_fuse(x_start + 100, y_pos, 'FU1')
        svg += self._draw_wire(x_start + 40, y_pos, x_start + 80, y_pos)
        svg += self._draw_wire(x_start + 120, y_pos, x_start + 200, y_pos)
        svg += self._draw_contactor(x_start + 200, y_pos, 'KM1\n主正')
        svg += self._draw_wire(x_start + 240, y_pos, x_start + 400, y_pos)
        
        # 预充回路
        y_precharge = y_start
        svg += self._draw_wire(x_start + 40, y_start, x_start + 100, y_precharge)
        svg += self._draw_contactor(x_start + 100, y_precharge, 'KM3\n预充')
        svg += self._draw_resistor(x_start + 180, y_precharge, 'R1\n100Ω')
        svg += self._draw_wire(x_start + 220, y_precharge, x_start + 400, y_precharge)
        
        # 主负回路
        y_neg = y_start + 80
        svg += self._draw_wire(x_start + 40, y_start + 20, x_start + 40, y_neg)
        svg += self._draw_fuse(x_start + 100, y_neg, 'FU2')
        svg += self._draw_wire(x_start + 40, y_neg, x_start + 80, y_neg)
        svg += self._draw_wire(x_start + 120, y_neg, x_start + 200, y_neg)
        svg += self._draw_contactor(x_start + 200, y_neg, 'KM2\n主负')
        svg += self._draw_sensor(x_start + 300, y_neg, 'CT\n电流')
        svg += self._draw_wire(x_start + 240, y_neg, x_start + 280, y_neg)
        svg += self._draw_wire(x_start + 320, y_neg, x_start + 400, y_neg)
        
        # 电机控制器
        svg += self._draw_motor(x_start + 450, y_start, 'MCU\n电机控制器')
        svg += self._draw_wire(x_start + 400, y_pos, x_start + 430, y_start - 20)
        svg += self._draw_wire(x_start + 400, y_neg, x_start + 430, y_start + 20)
        
        # BMS主控
        svg += self._draw_bms(x_start + 300, y_start - 150, 'BMS\n主控')
        
        # 标注
        svg += f'<text x="{x_start + 200}" y="{y_start - 120}" class="label">主回路</text>'
        
        return svg
    
    def _draw_multi_branch_battery(self, params: Dict) -> str:
        """绘制多支路电池模组主回路"""
        svg = ''
        
        # 获取配置参数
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
        
        # 布局参数
        margin = self.svg_config['margin']
        branch_spacing = 120  # 支路间距
        row_spacing = 100     # 行间距
        start_x = margin + 150
        start_y = margin + 80
        
        # 绘制电池总包
        svg += self._draw_battery(start_x - 60, start_y, '动力电池包\nBATT')
        
        # 电池输出总线 - 正极
        bus_y_pos = start_y - 60
        svg += self._draw_wire(start_x - 20, start_y - 20, start_x - 20, bus_y_pos)
        svg += self._draw_wire(start_x + 20, start_y - 20, start_x + 20, bus_y_pos)
        
        # 主正主负汇流排
        svg += self._draw_wire(start_x - 20, bus_y_pos, start_x + 100 + num_branches * branch_spacing, bus_y_pos)
        
        # 绘制MSD (如果启用)
        msd_x = start_x + 80
        if has_msd:
            svg += self._draw_msd(msd_x, bus_y_pos, 'MSD')
            svg += self._draw_wire(start_x + 20, bus_y_pos, msd_x - 30, bus_y_pos)
        
        # 主正继电器
        main_pos_x = msd_x + (80 if has_msd else 0) + 40
        svg += self._draw_wire(msd_x + (40 if has_msd else 20), bus_y_pos, main_pos_x - 40, bus_y_pos)
        svg += self._draw_contactor(main_pos_x, bus_y_pos, 'KM1\n主正')
        
        # 主负继电器
        bus_y_neg = start_y + 60
        svg += self._draw_wire(start_x - 20, start_y + 20, start_x - 20, bus_y_neg)
        svg += self._draw_wire(start_x + 20, start_y + 20, start_x + 20, bus_y_neg)
        svg += self._draw_wire(start_x - 20, bus_y_neg, start_x + 100 + num_branches * branch_spacing, bus_y_neg)
        
        main_neg_x = main_pos_x
        svg += self._draw_wire(msd_x + (40 if has_msd else 20), bus_y_neg, main_neg_x - 40, bus_y_neg)
        svg += self._draw_contactor(main_neg_x, bus_y_neg, 'KM2\n主负')
        
        # 绘制各电池支路
        branch_start_x = main_pos_x + 80
        for i in range(num_branches):
            bx = branch_start_x + i * branch_spacing
            
            # 支路连接点 - 正极
            svg += self._draw_wire(main_pos_x + 40, bus_y_pos, bx - 10, bus_y_pos)
            svg += self._draw_wire(bx - 10, bus_y_pos, bx - 10, bus_y_pos - 30)
            
            # 支路熔断器
            fuse_y = bus_y_pos - 30
            if has_fuse:
                svg += self._draw_fuse(bx + 20, fuse_y, f'FU{i+1}')
                svg += self._draw_wire(bx - 10, fuse_y, bx - 20, fuse_y)
                svg += self._draw_wire(bx + 40, fuse_y, bx + 50, fuse_y)
            else:
                svg += self._draw_wire(bx - 10, fuse_y, bx + 50, fuse_y)
            
            # 支路继电器 (如果是继电器串并联模式)
            relay_y = fuse_y - 40
            if connection_mode == 'relay_series_parallel':
                svg += self._draw_wire(bx + 20 + (20 if has_fuse else 30), fuse_y, bx + 20 + (20 if has_fuse else 30), relay_y)
                svg += self._draw_contactor(bx + 20 + (20 if has_fuse else 30), relay_y, f'K{i+1}')
                svg += self._draw_wire(bx + 20 + (20 if has_fuse else 30), relay_y - 20, bx + 20 + (20 if has_fuse else 30), relay_y - 40)
            
            # 电池串联组
            battery_y = relay_y - 60 if connection_mode == 'relay_series_parallel' else fuse_y - 40
            svg += self._draw_wire(bx + 20 + (20 if has_fuse else 30), fuse_y, bx + 20 + (20 if has_fuse else 30), battery_y)
            
            if branch_series > 1:
                # 串联多节电池
                for s in range(branch_series):
                    cell_x = bx + s * 30
                    svg += self._draw_battery_cell(cell_x, battery_y, f'B{s+1}')
                    if s < branch_series - 1:
                        svg += self._draw_wire(cell_x + 25, battery_y, cell_x + 35, battery_y)
                svg += self._draw_wire(bx - 20 + (20 if has_fuse else 30), battery_y, bx + (20 if has_fuse else 30), battery_y)
            else:
                # 单节电池
                svg += self._draw_battery_cell(bx + 20 + (20 if has_fuse else 30), battery_y, 'BAT')
                svg += self._draw_wire(bx - 20 + (20 if has_fuse else 30), battery_y, bx + (20 if has_fuse else 30), battery_y)
            
            # 支路负极
            neg_y = bus_y_neg + 30
            svg += self._draw_wire(bx + 20 + (20 if has_fuse else 30), battery_y, bx + 20 + (20 if has_fuse else 30), neg_y)
            svg += self._draw_wire(bx - 20 + (20 if has_fuse else 30), battery_y, bx - 20 + (20 if has_fuse else 30), neg_y)
            svg += self._draw_wire(bx - 20 + (20 if has_fuse else 30), neg_y, bx + 20 + (20 if has_fuse else 30), neg_y)
            svg += self._draw_wire(bx + 20 + (20 if has_fuse else 30), neg_y, bx + 20 + (20 if has_fuse else 30), bus_y_neg)
            
            # 支路汇总到主负汇流排
            svg += self._draw_wire(bx + 20 + (20 if has_fuse else 30), bus_y_neg, main_neg_x + 40 + i * branch_spacing, bus_y_neg)
        
        # 预充回路
        if has_precharge:
            precharge_x = branch_start_x + num_branches * branch_spacing + 60
            svg += self._draw_wire(main_pos_x + 40, bus_y_pos, precharge_x - 60, bus_y_pos)
            svg += self._draw_wire(main_pos_x + 40, bus_y_pos, precharge_x - 60, bus_y_pos)
            
            svg += self._draw_wire(precharge_x - 60, bus_y_pos, precharge_x - 60, bus_y_neg + 100)
            
            # 预充继电器
            svg += self._draw_contactor(precharge_x - 30, bus_y_neg + 100, 'KM3\n预充')
            
            # 预充电阻
            svg += self._draw_wire(precharge_x + 10, bus_y_neg + 100, precharge_x + 40, bus_y_neg + 100)
            svg += self._draw_resistor(precharge_x + 70, bus_y_neg + 100, 'R1\n100Ω')
            
            # 连接预充输出到主负
            svg += self._draw_wire(precharge_x + 100, bus_y_neg + 100, precharge_x + 120, bus_y_neg + 100)
            svg += self._draw_wire(precharge_x + 120, bus_y_neg + 100, precharge_x + 120, bus_y_neg + 20)
            svg += self._draw_wire(precharge_x + 120, bus_y_neg + 20, main_neg_x + 40, bus_y_neg)
        
        # 电流传感器
        sensor_x = main_neg_x + 40 + num_branches * branch_spacing + 20
        if has_sensor:
            svg += self._draw_wire(main_neg_x + 40, bus_y_neg, sensor_x - 30, bus_y_neg)
            svg += self._draw_sensor(sensor_x, bus_y_neg, 'CT\n电流')
            svg += self._draw_wire(sensor_x + 30, bus_y_neg, sensor_x + 60, bus_y_neg)
        
        # MCU电机控制器
        mcu_x = sensor_x + 80 if has_sensor else main_neg_x + 60 + num_branches * branch_spacing
        svg += self._draw_wire(main_pos_x + 40, bus_y_pos, mcu_x - 40, bus_y_pos)
        svg += self._draw_wire(mcu_x - 40, bus_y_pos, mcu_x - 40, start_y)
        
        neg_conn_y = bus_y_neg if has_sensor else bus_y_neg
        svg += self._draw_wire(sensor_x + 30 if has_sensor else main_neg_x + 40, bus_y_neg, mcu_x - 40, bus_y_neg)
        svg += self._draw_wire(mcu_x - 40, bus_y_neg, mcu_x - 40, start_y + 20)
        
        svg += self._draw_motor(mcu_x, start_y, 'MCU\n电机控制器')
        svg += self._draw_wire(mcu_x - 40, start_y, mcu_x - 25, start_y)
        svg += self._draw_wire(mcu_x - 40, start_y + 20, mcu_x - 25, start_y + 20)
        
        # BMS主控
        svg += self._draw_bms(start_x + 50, start_y - 120, 'BMS\n主控')
        
        # 配置标注
        config_label = f"支路数:{num_branches}"
        if branch_series > 1:
            config_label += f" | 串联:{branch_series}S"
        if has_msd:
            config_label += " | MSD"
        if connection_mode == 'relay_series_parallel':
            config_label += " | 继电器串并联"
        
        svg += f'<text x="{start_x + 200}" y="{start_y - 130}" class="label">{config_label}</text>'
        
        return svg
    
    def _draw_msd(self, x: int, y: int, label: str = '') -> str:
        """绘制MSD (手动服务断开) 符号"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-25" y="-12" width="50" height="24" class="component"/>
    <line x1="-35" y1="0" x2="-25" y2="0" class="wire"/>
    <line x1="25" y1="0" x2="35" y2="0" class="wire"/>
    <line x1="-15" y1="-12" x2="-15" y2="12" class="wire"/>
    <line x1="15" y1="-12" x2="15" y2="12" class="wire"/>
    <line x1="-15" y1="0" x2="15" y2="0" class="wire"/>
    <text x="0" y="28" class="label">{label}</text>
  </g>'''
    
    def _draw_battery_cell(self, x: int, y: int, label: str = '') -> str:
        """绘制单节电池单体"""
        return f'''
  <g transform="translate({x},{y})">
    <line x1="-12" y1="-15" x2="-12" y2="15" class="wire" stroke-width="3"/>
    <line x1="-4" y1="-8" x2="-4" y2="8" class="wire"/>
    <line x1="4" y1="-15" x2="4" y2="15" class="wire" stroke-width="3"/>
    <line x1="12" y1="-8" x2="12" y2="8" class="wire"/>
    <text x="0" y="30" class="label" font-size="10">{label}</text>
    <text x="-8" y="-5" class="label" font-size="8">+</text>
    <text x="8" y="-5" class="label" font-size="8">-</text>
  </g>'''
    
    def _draw_precharge_loop(self, params: Dict) -> str:
        """绘制预充回路"""
        return self._draw_generic_circuit(params)
    
    def _draw_charging_loop(self, params: Dict) -> str:
        """绘制充电回路"""
        return self._draw_generic_circuit(params)
    
    def _draw_generic_circuit(self, params: Dict) -> str:
        """绘制通用电路"""
        svg = ''
        x_start = 100
        y_start = 300
        
        components = params.get('components', [])
        
        # 根据元件列表绘制
        for i, comp in enumerate(components):
            x = x_start + i * 150
            y = y_start
            
            if '接触器' in comp or '继电器' in comp:
                svg += self._draw_contactor(x, y, comp)
            elif '熔断器' in comp:
                svg += self._draw_fuse(x, y, comp)
            elif '电阻' in comp:
                svg += self._draw_resistor(x, y, comp)
            elif '传感器' in comp:
                svg += self._draw_sensor(x, y, comp)
            elif '电池' in comp:
                svg += self._draw_battery(x, y, comp)
            elif '电机' in comp:
                svg += self._draw_motor(x, y, comp)
            elif '充电' in comp:
                svg += self._draw_charger(x, y, comp)
            elif 'BMS' in comp:
                svg += self._draw_bms(x, y, comp)
            else:
                svg += self._draw_node(x, y, comp)
            
            # 连接线
            if i < len(components) - 1:
                svg += self._draw_wire(x + 40, y, x + 110, y)
        
        return svg
    
    # ============ 电气符号绘制函数 ============
    
    def _draw_contactor(self, x: int, y: int, label: str = '') -> str:
        """绘制接触器符号"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-30" y="-15" width="60" height="30" class="component"/>
    <line x1="-20" y1="-15" x2="-20" y2="15" class="wire"/>
    <line x1="20" y1="-15" x2="20" y2="15" class="wire"/>
    <circle cx="0" cy="-20" r="5" class="component"/>
    <line x1="0" y1="-25" x2="0" y2="-15" class="wire"/>
    <text x="0" y="35" class="label">{label}</text>
  </g>'''
    
    def _draw_fuse(self, x: int, y: int, label: str = '') -> str:
        """绘制熔断器符号"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-20" y="-8" width="40" height="16" class="component"/>
    <line x1="-30" y1="0" x2="-20" y2="0" class="wire"/>
    <line x1="20" y1="0" x2="30" y2="0" class="wire"/>
    <text x="0" y="25" class="label">{label}</text>
  </g>'''
    
    def _draw_resistor(self, x: int, y: int, label: str = '') -> str:
        """绘制电阻符号"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-25" y="-10" width="50" height="20" class="component"/>
    <line x1="-35" y1="0" x2="-25" y2="0" class="wire"/>
    <line x1="25" y1="0" x2="35" y2="0" class="wire"/>
    <text x="0" y="30" class="label">{label}</text>
  </g>'''
    
    def _draw_sensor(self, x: int, y: int, label: str = '') -> str:
        """绘制传感器符号"""
        return f'''
  <g transform="translate({x},{y})">
    <circle cx="0" cy="0" r="20" class="component"/>
    <text x="0" y="5" class="label" font-size="10">A</text>
    <line x1="-30" y1="0" x2="-20" y2="0" class="wire"/>
    <line x1="20" y1="0" x2="30" y2="0" class="wire"/>
    <text x="0" y="35" class="label">{label}</text>
  </g>'''
    
    def _draw_battery(self, x: int, y: int, label: str = '') -> str:
        """绘制电池符号"""
        return f'''
  <g transform="translate({x},{y})">
    <line x1="-15" y1="-20" x2="-15" y2="20" class="wire" stroke-width="4"/>
    <line x1="-5" y1="-12" x2="-5" y2="12" class="wire"/>
    <line x1="5" y1="-20" x2="5" y2="20" class="wire" stroke-width="4"/>
    <line x1="15" y1="-12" x2="15" y2="12" class="wire"/>
    <line x1="-30" y1="0" x2="-15" y2="0" class="wire"/>
    <line x1="15" y1="0" x2="30" y2="0" class="wire"/>
    <text x="0" y="35" class="label">{label}</text>
    <text x="-20" y="-5" class="label" font-size="10">+</text>
    <text x="10" y="-5" class="label" font-size="10">-</text>
  </g>'''
    
    def _draw_motor(self, x: int, y: int, label: str = '') -> str:
        """绘制电机符号"""
        return f'''
  <g transform="translate({x},{y})">
    <circle cx="0" cy="0" r="25" class="component"/>
    <text x="0" y="5" class="label" font-size="14">M</text>
    <line x1="-35" y1="0" x2="-25" y2="0" class="wire"/>
    <line x1="25" y1="0" x2="35" y2="0" class="wire"/>
    <text x="0" y="40" class="label">{label}</text>
  </g>'''
    
    def _draw_charger(self, x: int, y: int, label: str = '') -> str:
        """绘制充电器符号"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-30" y="-20" width="60" height="40" class="component"/>
    <text x="0" y="5" class="label" font-size="12">⚡</text>
    <line x1="-40" y1="0" x2="-30" y2="0" class="wire"/>
    <line x1="30" y1="0" x2="40" y2="0" class="wire"/>
    <text x="0" y="35" class="label">{label}</text>
  </g>'''
    
    def _draw_bms(self, x: int, y: int, label: str = '') -> str:
        """绘制BMS符号"""
        return f'''
  <g transform="translate({x},{y})">
    <rect x="-40" y="-25" width="80" height="50" class="component"/>
    <text x="0" y="5" class="label" font-size="12">BMS</text>
    <line x1="-50" y1="0" x2="-40" y2="0" class="wire"/>
    <line x1="40" y1="0" x2="50" y2="0" class="wire"/>
    <text x="0" y="40" class="label">{label}</text>
  </g>'''
    
    def _draw_node(self, x: int, y: int, label: str = '') -> str:
        """绘制节点符号"""
        return f'''
  <g transform="translate({x},{y})">
    <circle cx="0" cy="0" r="5" fill="#000"/>
    <text x="0" y="20" class="label">{label}</text>
  </g>'''
    
    def _draw_wire(self, x1: int, y1: int, x2: int, y2: int) -> str:
        """绘制连接线"""
        return f'\n  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="wire"/>'


if __name__ == "__main__":
    # 测试生成器
    generator = DiagramGenerator()
    
    template = {
        'name': 'BMS高压配电箱主回路',
        'description': '电池管理系统高压配电箱电气原理图',
        'circuit_type': '主回路'
    }
    
    params = {
        'circuit_type': '主回路',
        'components': ['电池包', '熔断器', '接触器', '电流传感器', '电机控制器'],
        'parameters': {
            'voltage': [320],
            'current': [200]
        }
    }
    
    output_path = generator.generate(template, params)
    print(f"生成完成: {output_path}")
