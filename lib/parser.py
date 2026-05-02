"""
输入解析器 - 从文本中提取电气参数和元件信息
"""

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
            'raw_text': text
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
