"""
输入解析器 - 从文本中提取电气参数和元件信息
"""

import json
import re
from typing import Dict, List, Optional


class InputParser:
    """输入解析器"""

    # BMS/高压配电箱关键词
    BMS_KEYWORDS = {
        'circuit_types': {
            '主回路': ['主回路', '主正', '主负', '高压配电', 'power loop'],
            '预充回路': ['预充', '预充电阻', 'precharge'],
            '充电回路': ['充电', '快充', '慢充', 'OBC', 'charger'],
            '控制回路': ['控制', '驱动', '继电器驱动', 'control'],
            '采样回路': ['采样', '电压采样', '电流采样', '温度采样', 'sampling'],
        },
        'components': {
            '接触器': ['接触器', 'KM', 'contactor', '继电器'],
            '熔断器': ['熔断器', '保险丝', 'FU', 'fuse'],
            '预充电阻': ['预充电阻', 'R_pre', 'precharge resistor'],
            '电流传感器': ['电流传感器', '霍尔', '分流器', 'CT', 'shunt'],
            'BMS主控': ['BMS', '电池管理系统', '主控', 'BMU'],
            '电机控制器': ['电机控制器', 'MCU', 'inverter', '逆变器'],
            '电池包': ['电池包', '动力电池', 'battery pack'],
            '充电桩': ['充电桩', '充电机', 'charger', 'EVSE'],
        },
        'parameters': {
            'voltage': r'(\d+\.?\d*)\s*[Vv](?:olt)?',
            'current': r'(\d+\.?\d*)\s*[Aa](?:mp)?',
            'power': r'(\d+\.?\d*)\s*[kK]?[Ww]',
            'resistance': r'(\d+\.?\d*)\s*[ΩΩohm欧姆]',
            'capacity': r'(\d+\.?\d*)\s*[Aa]?[Hh]',
        },
        # 多电池支路相关关键词
        'battery_branch_keywords': {
            '支路数': [r'(\d+)\s*[条个]?支路', r'(\d+)p', r'(\d+)组'],
            '串联': ['串联', 'series', '串'],
            '并联': ['并联', 'parallel', '并'],
            'MSD': ['MSD', '手动服务断开', '服务断开'],
            '预充电阻': ['预充电阻', 'R_pre', 'precharge'],
            '继电器': ['继电器', '接触器', 'KM', 'contactor', 'relay'],
            '熔断器': ['熔断器', '保险丝', 'FU', 'fuse'],
        }
    }

    def parse(self, text: str) -> Dict:
        """
        解析输入文本

        Args:
            text: 输入文本

        Returns:
            dict: 解析结果
        """
        result = {
            'circuit_type': self._detect_circuit_type(text),
            'components': self._extract_components(text),
            'parameters': self._extract_parameters(text),
            'connections': self._extract_connections(text),
            'raw_text': text,
            'battery_config': self._extract_battery_config(text),
        }

        return result

    def _detect_circuit_type(self, text: str) -> str:
        """检测电路类型"""
        text_lower = text.lower()

        for circuit_type, keywords in self.BMS_KEYWORDS['circuit_types'].items():
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    return circuit_type

        return '通用电路'

    def _extract_components(self, text: str) -> List[str]:
        """提取元件列表"""
        found_components = []
        text_lower = text.lower()

        for component, keywords in self.BMS_KEYWORDS['components'].items():
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    if component not in found_components:
                        found_components.append(component)
                    break

        return found_components

    def _extract_parameters(self, text: str) -> Dict:
        """提取电气参数"""
        parameters = {}

        for param_name, pattern in self.BMS_KEYWORDS['parameters'].items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                parameters[param_name] = [float(m) for m in matches]

        return parameters

    def _extract_connections(self, text: str) -> List[Dict]:
        """提取连接关系（简化版本）"""
        connections = []

        # 匹配 "A连接到B" 或 "A -> B" 模式
        patterns = [
            r'(\w+)\s*(?:连接到|接到|->|→)\s*(\w+)',
            r'从\s*(\w+)\s*到\s*(\w+)',
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                connections.append({
                    'from': match[0],
                    'to': match[1]
                })

        return connections

    def _extract_battery_config(self, text: str) -> Dict:
        """提取多电池支路配置"""
        config = {
            'num_branches': 1,  # 默认1条支路
            'has_msd': False,    # 默认无MSD
            'has_precharge': False,  # 默认无预充
            'connection_mode': 'direct',  # direct=直接并联, relay_series_parallel=继电器串并联
            'has_fuse': True,    # 默认有熔断器
            'has_sensor': False, # 默认无电流传感器
            'branch_series': 1, # 每条支路串联数
        }

        text_lower = text.lower()
        kw = self.BMS_KEYWORDS['battery_branch_keywords']

        # 提取支路数量
        branch_patterns = [
            r'(\d+)\s*[条个]?支路',
            r'(\d+)\s*[Pp]',
            r'(\d+)\s*[Ss]?\s*[Pp]',
            r'(\d+)s\s*(\d+)p',
            r'(\d+)p\s*(\d+)s',
        ]
        for pattern in branch_patterns:
            match = re.search(pattern, text_lower)
            if match:
                groups = match.groups()
                if len(groups) == 1:
                    config['num_branches'] = int(groups[0])
                elif len(groups) == 2:
                    # 可能是 2P3S 或 3S2P 格式
                    val1, val2 = int(groups[0]), int(groups[1])
                    if 's' in pattern.lower() and 'p' in pattern.lower():
                        if pattern.lower().index('s') < pattern.lower().index('p'):
                            config['num_branches'] = val2  # 并联数
                            config['branch_series'] = val1  # 串联数
                        else:
                            config['num_branches'] = val1
                            config['branch_series'] = val2
                    else:
                        # 判断是串还是并
                        if 's' in text_lower[match.start():match.end()]:
                            config['branch_series'] = val1
                            config['num_branches'] = val2
                        else:
                            config['num_branches'] = val1
                            config['branch_series'] = val2
                break

        # 检测MSD
        for keyword in kw['MSD']:
            if keyword.lower() in text_lower:
                config['has_msd'] = True
                break

        # 检测预充
        for keyword in kw['预充电阻']:
            if keyword.lower() in text_lower:
                config['has_precharge'] = True
                break

        # 检测继电器串并联
        if ('继电器' in text or ('串' in text and '并' in text)):
            if any(k.lower() in text_lower for k in kw['继电器']):
                config['connection_mode'] = 'relay_series_parallel'

        # 检测熔断器
        if any(k.lower() in text_lower for k in kw['熔断器']):
            config['has_fuse'] = True

        # 检测电流传感器
        if any(k.lower() in text_lower for k in ['传感器', 'ct', 'shunt', 'hall', '霍尔']):
            config['has_sensor'] = True

        # 额外检测: 串联后再并联
        if '串' in text and '并' in text and '继电器' in text:
            config['connection_mode'] = 'relay_series_parallel'
            # 检测串联数
            series_match = re.search(r'(\d+)\s*[串S]', text)
            if series_match:
                config['branch_series'] = int(series_match.group(1))
            # 检测并联数
            parallel_match = re.search(r'(\d+)\s*[并P]', text)
            if parallel_match:
                config['num_branches'] = int(parallel_match.group(1))

        return config


if __name__ == "__main__":
    # 测试解析器
    parser = InputParser()

    test_text = """
    BMS高压配电箱主回路：
    - 电池包总正 -> 熔断器FU1 -> 主正接触器KM1 -> 电机控制器
    - 电池包总负 -> 熔断器FU2 -> 主负接触器KM2 -> 电流传感器 -> 电机控制器
    - 预充回路：预充电阻R1(100Ω) + 预充接触器KM3
    - 电压：320V，电流：200A
    """

    result = parser.parse(test_text)
    print(json.dumps(result, indent=2, ensure_ascii=False))
