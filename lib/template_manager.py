"""
模板管理器 - 管理电气图模板
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional


class TemplateManager:
    """模板管理器"""

    def __init__(self, templates_dir: str = None):
        if templates_dir is None:
            templates_dir = str(Path(__file__).parent.parent / "templates")
        self.templates_dir = templates_dir
        self.user_templates_file = os.path.join(self.templates_dir, 'user_templates.json')
        os.makedirs(templates_dir, exist_ok=True)

        # 内置模板
        self.builtin_templates = self._load_builtin_templates()

        # 用户自定义模板
        self.user_templates = self._load_user_templates()

    def _load_builtin_templates(self) -> Dict:
        """加载内置模板"""
        return {
            'bms_main_loop': {
                'name': 'BMS高压配电箱主回路',
                'description': '电池管理系统高压配电箱主回路原理图',
                'circuit_type': '主回路',
                'keywords': ['主回路', '高压配电', '主正', '主负', 'BMS'],
                'components': ['电池包', '熔断器', '接触器', '预充电阻', '电流传感器', '电机控制器'],
                'parameters': {
                    'voltage_range': '200-800V',
                    'current_range': '100-500A'
                }
            },
            'precharge_loop': {
                'name': '预充回路',
                'description': '高压预充回路原理图',
                'circuit_type': '预充回路',
                'keywords': ['预充', '预充电阻', '预充接触器'],
                'components': ['预充接触器', '预充电阻', '主接触器'],
                'parameters': {
                    'resistance': '50-200Ω',
                    'precharge_time': '500-2000ms'
                }
            },
            'charging_loop': {
                'name': '充电回路',
                'description': '快充/慢充充电回路原理图',
                'circuit_type': '充电回路',
                'keywords': ['充电', '快充', '慢充', 'OBC', '充电桩'],
                'components': ['充电接口', '充电接触器', 'OBC', '电池包'],
                'parameters': {
                    'fast_charge_power': '60-180kW',
                    'slow_charge_power': '3.3-11kW'
                }
            },
            'control_loop': {
                'name': '控制回路',
                'description': '继电器驱动控制回路',
                'circuit_type': '控制回路',
                'keywords': ['控制', '驱动', '继电器'],
                'components': ['BMS主控', '驱动电路', '继电器线圈'],
                'parameters': {
                    'control_voltage': '12V/24V'
                }
            },
            'sampling_loop': {
                'name': '采样回路',
                'description': '电压/电流/温度采样回路',
                'circuit_type': '采样回路',
                'keywords': ['采样', '电压', '电流', '温度'],
                'components': ['采样电阻', 'ADC', '温度传感器'],
                'parameters': {
                    'sample_rate': '1-100Hz'
                }
            },
            'bms_complete': {
                'name': 'BMS完整电气原理图',
                'description': '包含高压回路、低压控制、CAN通讯的完整BMS电气原理图',
                'circuit_type': '完整BMS',
                'keywords': ['BMS', '高压', '低压', 'CAN', '接触器', '熔断器', '110V', '24V', '完整'],
                'components': ['KM1', 'KM2', 'KM3', 'KM4', 'KM5', 'Fuse', 'CAN网桥', 'J1', 'J2', 'J3'],
                'parameters': {
                    'high_voltage': '110V',
                    'low_voltage': '24V',
                    'contactors': '5',
                    'can_channels': '4'
                }
            }
        }

    def _load_user_templates(self) -> Dict:
        """加载用户自定义模板（从JSON文件）"""
        user_templates = {}

        # 加载templates目录下所有JSON文件
        for json_file in Path(self.templates_dir).glob('*.json'):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    template = json.load(f)
                    if json_file.name == 'user_templates.json':
                        for template_id, user_template in template.items():
                            user_template.setdefault('id', template_id)
                            user_templates[template_id] = user_template
                    else:
                        template_id = template.get('id', json_file.stem)
                        template.setdefault('id', template_id)
                        user_templates[template_id] = template
            except Exception as e:
                print(f"加载模板 {json_file} 失败: {e}")

        return user_templates

    def find_template(self, circuit_type: str) -> Optional[Dict]:
        """
        根据电路类型查找匹配的模板

        Args:
            circuit_type: 电路类型描述

        Returns:
            dict: 匹配的模板配置，如果没有找到返回None
        """
        # 先在用户模板中查找
        for template_id, template in self.user_templates.items():
            if self._match_template(template, circuit_type):
                return template

        # 再在内置模板中查找
        for template_id, template in self.builtin_templates.items():
            if self._match_template(template, circuit_type):
                return template

        return None

    def _match_template(self, template: Dict, circuit_type: str) -> bool:
        """检查模板是否匹配给定的电路类型"""
        circuit_type_lower = circuit_type.lower()

        # 检查电路类型
        if template.get('circuit_type', '').lower() in circuit_type_lower:
            return True

        # 检查关键词
        for keyword in template.get('keywords', []):
            if keyword.lower() in circuit_type_lower:
                return True

        return False

    def list_templates(self) -> List[Dict]:
        """列出所有可用模板"""
        templates = []

        # 内置模板
        for template_id, template in self.builtin_templates.items():
            templates.append({
                'id': template_id,
                'source': 'builtin',
                **template
            })

        # 用户模板
        for template_id, template in self.user_templates.items():
            templates.append({
                'id': template_id,
                'source': 'user',
                **template
            })

        return templates

    def add_template(self, template_config: Dict):
        """
        添加用户自定义模板

        Args:
            template_config: 模板配置
        """
        template_id = template_config.get('id', f"user_{len(self.user_templates) + 1}")
        template_config['id'] = template_id
        self.user_templates[template_id] = template_config

        # 仅持久化通过接口添加的用户模板，避免覆盖独立模板文件。
        saved_templates = {}
        if os.path.exists(self.user_templates_file):
            try:
                with open(self.user_templates_file, 'r', encoding='utf-8') as f:
                    saved_templates = json.load(f)
            except Exception:
                saved_templates = {}
        saved_templates[template_id] = template_config

        with open(self.user_templates_file, 'w', encoding='utf-8') as f:
            json.dump(saved_templates, f, indent=2, ensure_ascii=False)

    def get_template_by_id(self, template_id: str) -> Optional[Dict]:
        """根据ID获取模板"""
        if template_id in self.builtin_templates:
            return self.builtin_templates[template_id]
        if template_id in self.user_templates:
            return self.user_templates[template_id]
        return None


if __name__ == "__main__":
    # 测试模板管理器
    manager = TemplateManager()

    print("可用模板:")
    for t in manager.list_templates():
        print(f"  - {t['name']}: {t['description']}")

    # 测试查找
    test_types = ['主回路', 'BMS', '充电', '预充']
    for t in test_types:
        template = manager.find_template(t)
        if template:
            print(f"\n'{t}' -> {template['name']}")
