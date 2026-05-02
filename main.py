#!/usr/bin/env python3
"""
电气图生成Agent - 根据技术协议/描述自动生成电气原理图
支持BMS高压配电箱、电机控制回路等场景
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime

# 添加lib目录到路径
sys.path.insert(0, str(Path(__file__).parent / "lib"))

from parser import InputParser
from generator import DiagramGenerator
from template_manager import TemplateManager


class ElectricalDiagramAgent:
    """电气图生成Agent主类"""
    
    def __init__(self):
        self.parser = InputParser()
        self.generator = DiagramGenerator()
        self.template_manager = TemplateManager()
        
    def generate_from_text(self, text: str, output_format: str = "svg") -> dict:
        """
        根据文本描述生成电气图
        
        Args:
            text: 技术协议/描述文本
            output_format: 输出格式 (svg/png)
            
        Returns:
            dict: 包含生成结果的字典
        """
        print("🔍 正在解析输入...")
        
        # 1. 解析输入，提取结构化信息
        parsed_data = self.parser.parse(text)
        print(f"✅ 识别到: {parsed_data['circuit_type']}")
        print(f"   元件: {', '.join(parsed_data['components'])}")
        
        # 2. 匹配模板
        template = self.template_manager.find_template(parsed_data['circuit_type'])
        if not template:
            return {
                "success": False,
                "error": f"未找到匹配的模板: {parsed_data['circuit_type']}"
            }
        print(f"📄 使用模板: {template['name']}")
        
        # 3. 生成电气图
        output_path = self.generator.generate(
            template=template,
            parameters=parsed_data,
            output_format=output_format
        )
        
        print(f"✅ 生成完成: {output_path}")
        
        return {
            "success": True,
            "output_path": output_path,
            "circuit_type": parsed_data['circuit_type'],
            "components": parsed_data['components'],
            "template_used": template['name']
        }
    
    def generate_from_json(self, json_path: str, output_format: str = "svg") -> dict:
        """
        根据JSON配置文件生成电气图
        
        Args:
            json_path: JSON配置文件路径
            output_format: 输出格式
            
        Returns:
            dict: 生成结果
        """
        with open(json_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        return self.generate_from_config(config, output_format)
    
    def generate_from_config(self, config: dict, output_format: str = "svg") -> dict:
        """
        根据配置字典生成电气图
        
        Args:
            config: 配置字典
            output_format: 输出格式
            
        Returns:
            dict: 生成结果
        """
        template = self.template_manager.find_template(config.get('circuit_type', ''))
        if not template:
            return {
                "success": False,
                "error": f"未找到匹配的模板: {config.get('circuit_type', '')}"
            }
        
        output_path = self.generator.generate(
            template=template,
            parameters=config,
            output_format=output_format
        )
        
        return {
            "success": True,
            "output_path": output_path,
            "circuit_type": config.get('circuit_type'),
            "template_used": template['name']
        }
    
    def list_templates(self) -> list:
        """列出所有可用模板"""
        return self.template_manager.list_templates()
    
    def add_template(self, template_config: dict):
        """添加新模板"""
        self.template_manager.add_template(template_config)


def main():
    """命令行入口"""
    if len(sys.argv) < 2:
        print("电气图生成Agent")
        print("用法:")
        print("  python main.py '描述文本'")
        print("  python main.py --json config.json")
        print("  python main.py --list-templates")
        return
    
    agent = ElectricalDiagramAgent()
    
    if sys.argv[1] == "--list-templates":
        templates = agent.list_templates()
        print("可用模板:")
        for t in templates:
            print(f"  - {t['name']}: {t['description']}")
        return
    
    if sys.argv[1] == "--json":
        if len(sys.argv) < 3:
            print("请指定JSON文件路径")
            return
        result = agent.generate_from_json(sys.argv[2])
    else:
        text = sys.argv[1]
        result = agent.generate_from_text(text)
    
    if result['success']:
        print(f"\n🎉 生成成功!")
        print(f"   文件: {result['output_path']}")
    else:
        print(f"\n❌ 生成失败: {result.get('error', '未知错误')}")


if __name__ == "__main__":
    main()
