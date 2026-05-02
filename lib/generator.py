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
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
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
