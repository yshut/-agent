"""
增强型自然语言解析器 - 将中文描述转换为电气电路配置
支持更灵活的自然语言输入
"""

import re
import json
from typing import Dict, List, Optional, Tuple


class NaturalLanguageParser:
    """自然语言解析器"""

    def __init__(self):
        self.component_aliases = self._build_component_aliases()
        self.action_keywords = self._build_action_keywords()
        self.electrical_symbols = self._build_electrical_symbols()

    def _build_component_aliases(self) -> Dict:
        """构建元件别名映射"""
        return {
            # 电池相关
            'battery': ['电池', '电池包', '动力电池', '动力电池包', '锂电池', 'PACK', 'Battery', 'battery pack', '电池模组', '模组'],
            # 接触器/继电器
            'contactor': ['接触器', '继电器', 'KM', 'contactor', 'relay', '主接触器', '主继电器', '正极接触器', '负极接触器', '充电接触器', '预充接触器'],
            # 熔断器
            'fuse': ['熔断器', '保险丝', '保险', 'FU', 'Fuse', 'fuse', '熔丝', '过流保护'],
            # 电阻
            'resistor': ['电阻', 'R', 'resistor', '预充电阻', '预充电阻', 'R_pre', 'R1', 'R2', '充电电阻', '放电电阻', '采样电阻'],
            # 传感器
            'sensor': ['传感器', 'CT', '电流传感器', '电流互感器', '分流器', 'shunt', 'sensor', '电流检测', '电压采样', '温度传感器', '温度检测'],
            # 电机控制器
            'mcu': ['电机控制器', 'MCU', 'inverter', '逆变器', '电机', 'motor', '驱动电机', '牵引电机', '牵引逆变器'],
            # 充电
            'charger': ['充电', 'OBC', '车载充电机', '充电桩', 'charger', 'charge', '快充', '慢充', '充电机'],
            # BMS
            'bms': ['BMS', '电池管理系统', 'BMU', 'bms', 'battery management', '主控', '控制板'],
            # MSD
            'msd': ['MSD', '服务断开', '手动服务断开', 'msd', 'service disconnect', '急停', '急停开关'],
            # 正负端子
            'positive': ['正极', '总正', 'P+', '正', '主正', '+'],
            'negative': ['负极', '总负', 'N-', '负', '主负', '-'],
            # 铜排/汇流排
            'busbar': ['铜排', '汇流排', 'busbar', '母排', '正极铜排', '负极铜排', '主铜排'],
            # 绝缘体
            'insulator': ['绝缘', '绝缘子', '绝缘体', '支架'],
            # 开关
            'switch': ['开关', 'SW', 'switch', '闸刀', '隔离开关'],
            # 二极管
            'diode': ['二极管', 'diode', '整流', '续流'],
            # 线圈
            'coil': ['线圈', 'coil', '电磁阀', '电磁铁'],
            # 连接器
            'connector': ['连接器', '接插件', '插头', '插座', 'connector', 'J1', 'J2', 'J3', 'X1', 'X2', '端子'],
            # 绝缘检测模块
            'insulation_detector': ['绝缘检测', '绝缘监测', '绝缘检测模块', '绝缘监测模块', 'IM', 'insulation', '绝缘检测+直流电压电流测量'],
            # CAN网桥/通讯模块
            'can_bridge': ['CAN网桥', 'CAN桥', 'CAN转接', '通讯模块', 'CAN模块', 'can bridge'],
            # 外总压检测
            'voltage_detector': ['外总压检测', '总压检测', '电压检测', '电压采样', '外总压'],
            # 低压供电
            'lv_power': ['低压供电', '低压箱供电', '110V供电', '24V供电', '低压电源'],
            # 并联接触器
            'parallel_contactor': ['并联接触器', '并联继电器', '并联正', '并联负'],
        }

    def _build_action_keywords(self) -> Dict:
        """构建动作关键词"""
        return {
            'connect': ['连接', '接到', '连接到', '接入', '接在', '串联', '并联', '接到', '接入', '连接'],
            'protect': ['保护', '过流保护', '过压保护', '短路保护', '保护'],
            'measure': ['测量', '检测', '采样', '监测', '监控'],
            'control': ['控制', '切换', '通断', '闭合', '断开'],
            'charge': ['充电', '快充', '慢充', '预充'],
            'discharge': ['放电', '输出'],
        }

    def _build_electrical_symbols(self) -> Dict:
        """构建电气符号定义"""
        return {
            'battery': {'type': 'source', 'terminals': ['+', '-'], 'symbol': 'battery'},
            'contactor': {'type': 'switch', 'terminals': ['1', '2', 'A1', 'A2'], 'symbol': 'contactor'},
            'fuse': {'type': 'protection', 'terminals': ['in', 'out'], 'symbol': 'fuse'},
            'resistor': {'type': 'passive', 'terminals': ['1', '2'], 'symbol': 'resistor'},
            'sensor': {'type': 'measurement', 'terminals': ['in', 'out'], 'symbol': 'sensor'},
            'mcu': {'type': 'load', 'terminals': ['+', '-', 'U', 'V', 'W'], 'symbol': 'motor'},
            'charger': {'type': 'source', 'terminals': ['+', '-', 'CP', 'CP1'], 'symbol': 'charger'},
            'bms': {'type': 'control', 'terminals': ['CAN', 'IO'], 'symbol': 'bms'},
            'msd': {'type': 'protection', 'terminals': ['in', 'out'], 'symbol': 'msd'},
            'busbar': {'type': 'conductor', 'terminals': [], 'symbol': 'busbar'},
        }

    def parse(self, text: str) -> Dict:
        """解析自然语言输入"""
        text_clean = self._clean_text(text)

        result = {
            'raw_text': text,
            'circuit_type': self._detect_circuit_type(text_clean),
            'components': self._extract_components(text_clean),
            'parameters': self._extract_parameters(text_clean),
            'connections': self._parse_connections(text_clean),
            'layout': self._infer_layout(text_clean),
            'voltage_level': self._extract_voltage(text_clean),
            'current_rating': self._extract_current(text_clean),
            'raw_config': self._extract_raw_config(text_clean),
        }

        # 根据解析结果生成完整配置
        result['full_config'] = self._generate_full_config(result)

        return result

    def _clean_text(self, text: str) -> str:
        """清理文本"""
        # 移除多余空白
        text = re.sub(r'\s+', ' ', text)
        # 移除特殊符号
        text = text.replace('：', ':').replace('，', ',').replace('。', '.').replace('；', ';')
        return text.strip()

    def _detect_circuit_type(self, text: str) -> str:
        """检测电路类型"""
        text_lower = text.lower()

        # 完整BMS高压配电箱（包含绝缘检测、CAN网桥、连接器等完整系统）
        if any(k in text_lower for k in ['完整bms', '完整高压箱', '完整系统', 'complete bms', 'bms系统图', '高压箱原理图', 'bms原理图']):
            return '完整BMS高压配电箱'

        # 高压配电箱
        if any(k in text_lower for k in ['高压配电', '高压箱', 'power box', '配电箱']):
            return '高压配电箱主回路'

        # 主回路
        if any(k in text_lower for k in ['主回路', '主正', '主负', '总正', '总负', 'power loop']):
            if '预充' in text or '预放' in text:
                return '主回路+预充'
            return '主回路'

        # 预充回路
        if '预充' in text:
            return '预充回路'

        # 充电回路
        if any(k in text_lower for k in ['充电', 'o bc', 'charger', '快充', '慢充']):
            return '充电回路'

        # 多支路电池
        if any(k in text_lower for k in ['支路', '多并', '多串', '串并联', 'battery pack', '模组']):
            if '串联' in text or '串' in text:
                return '多支路串联电池'
            return '多支路并联电池'

        # 控制回路
        if any(k in text_lower for k in ['控制', '驱动', '继电器', '信号']):
            return '控制回路'

        # 默认
        return '通用电路'

    def _extract_components(self, text: str) -> List[Dict]:
        """提取元件列表"""
        components = []
        text_lower = text.lower()
        found = set()

        for comp_type, aliases in self.component_aliases.items():
            if comp_type in ['positive', 'negative']:
                continue

            for alias in aliases:
                if alias.lower() in text_lower and comp_type not in found:
                    # 提取数量
                    count = self._extract_count(text, alias)

                    # 提取编号
                    label = self._extract_label(text, alias, comp_type)

                    # 检查是否被否定（无、没有、不含）
                    is_negated = self._check_negation(text, alias)

                    if not is_negated:
                        components.append({
                            'type': comp_type,
                            'alias': alias,
                            'label': label,
                            'count': count,
                            'raw_match': alias
                        })
                        found.add(comp_type)
                    break

        # 特殊检测：MSD
        if 'msd' in text_lower or '服务断开' in text_lower:
            if 'msd' not in found:
                components.append({
                    'type': 'msd',
                    'alias': 'MSD',
                    'label': 'MSD',
                    'count': 1,
                    'raw_match': 'MSD'
                })
                found.add('msd')

        # 检测铜排
        if any(k in text_lower for k in ['铜排', '汇流排', '母排']):
            if 'busbar' not in found:
                components.append({
                    'type': 'busbar',
                    'alias': '汇流排',
                    'label': 'BUS+',
                    'count': 1,
                    'raw_match': '铜排'
                })

        return components

    def _extract_count(self, text: str, alias: str) -> int:
        """提取元件数量"""
        patterns = [
            rf'(\d+)\s*个?\s*{re.escape(alias)}',
            rf'{re.escape(alias)}.*?(\d+)\s*个?',
            rf'(\d+)\s*[条个只]\s*{re.escape(alias)}',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))

        return 1

    def _extract_label(self, text: str, alias: str, comp_type: str) -> str:
        """提取元件标签"""
        patterns = [
            rf'{re.escape(alias)}[(\[]([^)\]]+)[)\]]',
            rf'{re.escape(alias)}([A-Z]\d+)',
            rf'([A-Z]{re.escape(alias)}[A-Z]?\d+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)

        # 默认标签
        labels = {
            'battery': 'BATT',
            'contactor': 'KM',
            'fuse': 'FU',
            'resistor': 'R',
            'sensor': 'CT',
            'mcu': 'MCU',
            'charger': 'OBC',
            'bms': 'BMS',
            'msd': 'MSD',
            'busbar': 'BUS',
        }

        return labels.get(comp_type, comp_type.upper())

    def _check_negation(self, text: str, alias: str) -> bool:
        """检查是否被否定"""
        negation_words = ['无', '不含', '没有', '不包含', '不包括', '去掉', '移除', '不设']
        pattern = '|'.join(negation_words)

        # 查找否定词和别名之间的位置
        matches = list(re.finditer(f'({pattern}).*?{re.escape(alias)}', text, re.IGNORECASE))
        if matches:
            return True

        matches = list(re.finditer(f'{re.escape(alias)}.*?({pattern})', text, re.IGNORECASE))
        if matches:
            return True

        return False

    def _extract_parameters(self, text: str) -> Dict:
        """提取电气参数"""
        params = {}

        # 电压
        voltage = self._extract_voltage(text)
        if voltage:
            params['voltage'] = voltage

        # 电流
        current = self._extract_current(text)
        if current:
            params['current'] = current

        # 功率
        power_match = re.search(r'(\d+\.?\d*)\s*[kK]?[Ww]', text)
        if power_match:
            params['power'] = float(power_match.group(1))

        # 电阻值
        resistance_match = re.search(r'(\d+\.?\d*)\s*(?:Ω|欧姆?|ohm)(?![A-Za-z0-9_])', text, re.IGNORECASE)
        if resistance_match:
            params['resistance'] = float(resistance_match.group(1))

        # 容量
        capacity_match = re.search(r'(\d+\.?\d*)\s*[Aa]?[Hh]', text)
        if capacity_match:
            params['capacity'] = float(capacity_match.group(1))

        # 频率
        freq_match = re.search(r'(\d+\.?\d*)\s*[Hh][Zz]', text)
        if freq_match:
            params['frequency'] = float(freq_match.group(1))

        return params

    def _extract_voltage(self, text: str) -> Optional[float]:
        """提取电压值"""
        patterns = [
            r'(\d+\.?\d*)\s*[Vv](?:olt)?',
            r'(\d+\.?\d*)\s*伏',
            r'(\d+\.?\d*)\s*千伏',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = float(match.group(1))
                if '千' in pattern or 'kV' in pattern.lower():
                    value *= 1000
                return value

        return None

    def _extract_current(self, text: str) -> Optional[float]:
        """提取电流值"""
        patterns = [
            r'(\d+\.?\d*)\s*[Aa](?:mp)?',
            r'(\d+\.?\d*)\s*安',
            r'(\d+\.?\d*)\s*[kK]?[Aa]',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = float(match.group(1))
                if 'k' in pattern.lower():
                    value *= 1000
                return value

        return None

    def _parse_connections(self, text: str) -> List[Dict]:
        """解析连接关系"""
        connections = []

        # 模式1: A -> B -> C 或 A - B - C
        arrow_pattern = r'([^\s\-]+(?:\s*[^\s\-]+)?)\s*(?:->|→|-|->|=>)\s*([^\s\-]+(?:\s*[^\s\-]+)?)'
        matches = re.findall(arrow_pattern, text)
        for match in matches:
            connections.append({
                'from': match[0].strip(),
                'to': match[1].strip(),
                'type': 'direct'
            })

        # 模式2: 从A到B
        from_to_pattern = r'从\s*([^\s,，]+)\s*(?:到|接入|接在)\s*([^\s,，]+)'
        matches = re.findall(from_to_pattern, text)
        for match in matches:
            connections.append({
                'from': match[0].strip(),
                'to': match[1].strip(),
                'type': 'from_to'
            })

        # 模式3: A并联B, A串联B
        parallel_pattern = r'([^\s,，]+)\s*(?:并联|串联)\s*([^\s,，]+)'
        matches = re.findall(parallel_pattern, text)
        for match in matches:
            connections.append({
                'from': match[0].strip(),
                'to': match[1].strip(),
                'type': 'series_parallel'
            })

        return connections

    def _infer_layout(self, text: str) -> Dict:
        """推断电路布局"""
        text_lower = text.lower()

        layout = {
            'orientation': 'horizontal',  # horizontal or vertical
            'positive_top': True,  # 主正回路在上方
            'negative_bottom': True,  # 主负回路在下方
            'precharge_position': 'middle',  # precharge in the middle
            'components_order': []
        }

        # 判断方向
        if any(k in text_lower for k in ['纵向', '竖向', '竖直', 'vertical']):
            layout['orientation'] = 'vertical'

        # 判断主正位置
        if '主负' in text and '主正' not in text:
            layout['positive_top'] = False

        return layout

    def _extract_raw_config(self, text: str) -> Dict:
        """提取原始配置信息"""
        config = {
            'num_branches': 1,
            'has_msd': False,
            'has_precharge': False,
            'has_fuse': True,
            'has_sensor': False,
            'has_contactor_pos': True,  # 主正接触器
            'has_contactor_neg': True,   # 主负接触器
            'has_contactor_precharge': False,  # 预充接触器
            'has_battery': True,
            'has_mcu': False,
            'has_bms': False,
            'has_charger': False,
            'connection_mode': 'direct',
            'branch_series': 1,
        }

        text_lower = text.lower()

        # 支路数量
        branch_patterns = [
            r'(\d+)\s*[条个]?\s*支路',
            r'(\d+)\s*[组个]\s*电池',
            r'电池.*?(\d+)\s*[组个]',
            r'(\d+)\s*[组个]\s*pack',
            r'(\d+)\s*[Pp]',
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
                    val1, val2 = int(groups[0]), int(groups[1])
                    if 's' in pattern and 'p' in pattern:
                        if 's' in text_lower[match.start():match.end()].replace(str(val1), '').replace(str(val2), ''):
                            config['branch_series'] = val1
                            config['num_branches'] = val2
                        else:
                            config['num_branches'] = val1
                            config['branch_series'] = val2
                    else:
                        config['num_branches'] = val1
                break

        # 检测各元件
        config['has_msd'] = any(k in text_lower for k in ['msd', '服务断开'])
        config['has_precharge'] = any(k in text for k in ['预充', '预充电阻', '预放'])
        config['has_fuse'] = not any(k in text for k in ['无熔断', '不含熔断', '不设熔断', '不加熔断'])
        config['has_sensor'] = any(k in text_lower for k in ['传感器', 'ct', '分流器', '霍尔', '电流检测'])
        config['has_contactor_precharge'] = '预充接触器' in text or 'km3' in text_lower

        # 负极接触器
        if any(k in text for k in ['无主负', '不含主负', '不设主负']):
            config['has_contactor_neg'] = False

        # 主正接触器
        if any(k in text for k in ['无主正', '不含主正', '不设主正']):
            config['has_contactor_pos'] = False

        # 电池
        config['has_battery'] = any(k in text_lower for k in ['电池', 'battery', 'pack', '模组'])

        # MCU
        config['has_mcu'] = any(k in text_lower for k in ['电机', 'mcu', 'motor', 'inverter', '逆变器'])

        # BMS
        config['has_bms'] = any(k in text_lower for k in ['bms', '管理系统', '主控', 'bmu'])

        # 充电
        config['has_charger'] = any(k in text_lower for k in ['充电', 'o bc', 'charger'])

        # 完整BMS系统附加组件
        config['has_insulation_detector'] = any(k in text for k in ['绝缘检测', '绝缘监测', 'IM'])
        config['has_can_bridge'] = any(k in text_lower for k in ['can网桥', 'can桥', '通讯模块'])
        config['has_voltage_detector'] = any(k in text for k in ['外总压检测', '总压检测', '电压检测'])
        config['has_lv_power'] = any(k in text for k in ['低压供电', '110V供电', '24V供电', '低压箱供电'])
        config['has_parallel_contactor'] = any(k in text for k in ['并联接触器', '并联继电器', '并联正'])
        config['has_connectors'] = any(k in text for k in ['连接器', '接插件', 'J1', 'J2', 'J3', '端子'])

        # 并联接触器数量
        parallel_count = len(re.findall(r'并联[正负]?[接触继电]{2}[器]?', text))
        if parallel_count > 0:
            config['num_parallel_contactors'] = parallel_count

        return config

    def _generate_full_config(self, parsed: Dict) -> Dict:
        """生成完整配置"""
        raw = parsed.get('raw_config', {})
        params = parsed.get('parameters', {})

        config = {
            # 基本信息
            'circuit_type': parsed.get('circuit_type', '通用电路'),
            'voltage': params.get('voltage', raw.get('voltage', 320)),
            'current': params.get('current', raw.get('current', 200)),
            'power': params.get('power', 0),
            'resistance': params.get('resistance', 100),

            # 元件配置
            'num_branches': raw.get('num_branches', 1),
            'branch_series': raw.get('branch_series', 1),
            'has_msd': raw.get('has_msd', False),
            'has_precharge': raw.get('has_precharge', False),
            'has_fuse': raw.get('has_fuse', True),
            'has_sensor': raw.get('has_sensor', False),
            'has_contactor_pos': raw.get('has_contactor_pos', True),
            'has_contactor_neg': raw.get('has_contactor_neg', True),
            'has_contactor_precharge': raw.get('has_contactor_precharge', False),
            'has_battery': raw.get('has_battery', True),
            'has_mcu': raw.get('has_mcu', False),
            'has_bms': raw.get('has_bms', False),
            'has_charger': raw.get('has_charger', False),

            # 完整BMS系统附加组件
            'has_insulation_detector': raw.get('has_insulation_detector', False),
            'has_can_bridge': raw.get('has_can_bridge', False),
            'has_voltage_detector': raw.get('has_voltage_detector', False),
            'has_lv_power': raw.get('has_lv_power', False),
            'has_parallel_contactor': raw.get('has_parallel_contactor', False),
            'has_connectors': raw.get('has_connectors', False),
            'num_parallel_contactors': raw.get('num_parallel_contactors', 0),

            # 布局
            'layout': parsed.get('layout', {}),
            'connections': parsed.get('connections', []),
        }

        return config


# 全局实例
nlp_parser = NaturalLanguageParser()


if __name__ == "__main__":
    parser = NaturalLanguageParser()

    # 测试各种自然语言描述
    test_cases = [
        "高压配电箱主回路：电池包320V/200A，主正接熔断器FU1再接主正接触器KM1，主负接熔断器FU2再接主负接触器KM2，预充电阻R1(100Ω)和预充接触器KM3",
        "BMS系统：4条支路并联，每条支路串联3个电池模组，包含MSD和预充回路，电压400V电流300A",
        "简单的电动车电路：电池包，KM1主正，KM2主负，预充R1，没有传感器",
        "2P3S电池包，含MSD，预充回路，主正KM1主负KM2，充电接KM4",
        "帮我生成一个高压箱原理图，需要主回路、预充、MSD保护，电压600V电流400A",
    ]

    for i, text in enumerate(test_cases):
        print(f"\n{'='*60}")
        print(f"测试 {i+1}: {text}")
        print('='*60)
        result = parser.parse(text)
        print(f"电路类型: {result['circuit_type']}")
        print(f"元件: {[c['type'] for c in result['components']]}")
        print(f"参数: {result['parameters']}")
        print(f"电压: {result['voltage_level']}V")
        print(f"电流: {result['current_rating']}A")
        print(f"配置: {json.dumps(result['full_config'], indent=2, ensure_ascii=False)}")
