#!/usr/bin/env python3
"""
测试脚本 - 验证电气图生成功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from main import ElectricalDiagramAgent


def test_basic_generation():
    """测试基本生成功能"""
    print("=" * 50)
    print("测试1: 基本文本生成")
    print("=" * 50)
    
    agent = ElectricalDiagramAgent()
    
    test_text = """
    BMS高压配电箱主回路：
    - 电池包总正 -> 熔断器FU1 -> 主正接触器KM1 -> 电机控制器
    - 电池包总负 -> 熔断器FU2 -> 主负接触器KM2 -> 电流传感器 -> 电机控制器
    - 预充回路：预充电阻R1(100Ω) + 预充接触器KM3
    - 电压：320V，电流：200A
    """
    
    result = agent.generate_from_text(test_text)
    
    if result['success']:
        print(f"✅ 生成成功!")
        print(f"   文件: {result['output_path']}")
        print(f"   电路类型: {result['circuit_type']}")
        print(f"   元件: {', '.join(result['components'])}")
        print(f"   模板: {result['template_used']}")
    else:
        print(f"❌ 生成失败: {result.get('error')}")
    
    return result


def test_json_generation():
    """测试JSON配置生成"""
    print("\n" + "=" * 50)
    print("测试2: JSON配置生成")
    print("=" * 50)
    
    agent = ElectricalDiagramAgent()
    
    json_path = os.path.join(os.path.dirname(__file__), 'example_config.json')
    
    if not os.path.exists(json_path):
        print("⚠️  示例配置文件不存在，跳过测试")
        return None
    
    result = agent.generate_from_json(json_path)
    
    if result['success']:
        print(f"✅ 生成成功!")
        print(f"   文件: {result['output_path']}")
    else:
        print(f"❌ 生成失败: {result.get('error')}")
    
    return result


def test_template_listing():
    """测试模板列表"""
    print("\n" + "=" * 50)
    print("测试3: 列出可用模板")
    print("=" * 50)
    
    agent = ElectricalDiagramAgent()
    templates = agent.list_templates()
    
    print(f"找到 {len(templates)} 个模板:")
    for t in templates:
        print(f"  - {t['name']}: {t['description']}")
    
    return templates


def test_parser():
    """测试输入解析器"""
    print("\n" + "=" * 50)
    print("测试4: 输入解析器")
    print("=" * 50)
    
    from lib.parser import InputParser
    import json
    
    parser = InputParser()
    
    test_texts = [
        "BMS高压配电箱主回路，电池包320V，主正主负接触器",
        "预充回路，预充电阻100Ω，预充接触器",
        "快充充电回路，充电桩120kW，快充接触器",
    ]
    
    for text in test_texts:
        result = parser.parse(text)
        print(f"\n输入: {text[:30]}...")
        print(f"  电路类型: {result['circuit_type']}")
        print(f"  元件: {', '.join(result['components'])}")
    
    return True


def main():
    """运行所有测试"""
    print("🔋 电气图生成Agent - 测试")
    print("=" * 50)
    
    results = []
    
    try:
        results.append(("基本生成", test_basic_generation()))
    except Exception as e:
        print(f"❌ 测试1失败: {e}")
        results.append(("基本生成", None))
    
    try:
        results.append(("JSON生成", test_json_generation()))
    except Exception as e:
        print(f"❌ 测试2失败: {e}")
        results.append(("JSON生成", None))
    
    try:
        results.append(("模板列表", test_template_listing()))
    except Exception as e:
        print(f"❌ 测试3失败: {e}")
        results.append(("模板列表", None))
    
    try:
        results.append(("解析器", test_parser()))
    except Exception as e:
        print(f"❌ 测试4失败: {e}")
        results.append(("解析器", None))
    
    # 总结
    print("\n" + "=" * 50)
    print("测试总结")
    print("=" * 50)
    
    for name, result in results:
        if result is None:
            status = "❌ 失败"
        elif isinstance(result, dict) and not result.get('success', True):
            status = "❌ 失败"
        else:
            status = "✅ 成功"
        print(f"{name}: {status}")
    
    print("\n✅ 测试完成!")


if __name__ == "__main__":
    main()
