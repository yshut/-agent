# 电气图生成Agent

根据技术协议/描述自动生成电气原理图的AI Agent，支持BMS高压配电箱等场景。

## 🎯 功能特点

- **智能解析**：从自然语言描述中提取电气参数和元件信息
- **模板匹配**：自动匹配最合适的电路拓扑模板
- **SVG输出**：生成高质量矢量电气图
- **可扩展**：支持自定义模板，逐步完善

## 📁 目录结构

```
electrical-diagram-agent/
├── main.py              # 主程序入口
├── README.md            # 使用说明
├── lib/                 # 核心库
│   ├── __init__.py
│   ├── parser.py        # 输入解析器
│   ├── generator.py     # 电气图生成器
│   └── template_manager.py  # 模板管理器
├── templates/           # 模板目录
│   └── user_templates.json  # 用户自定义模板
└── output/              # 输出目录
```

## 🚀 快速开始

### 1. 基本使用

```bash
# 根据描述生成电气图
python main.py "BMS高压配电箱主回路，电池包320V，主正主负接触器，预充回路"

# 列出可用模板
python main.py --list-templates

# 从JSON配置生成
python main.py --json config.json
```

### 2. Python API

```python
from main import ElectricalDiagramAgent

agent = ElectricalDiagramAgent()

# 从文本生成
result = agent.generate_from_text(
    "BMS高压配电箱主回路，电池包320V/200A，"
    "主正接触器KM1，主负接触器KM2，"
    "预充接触器KM3+预充电阻100Ω，"
    "电流传感器CT，熔断器FU1/FU2"
)

if result['success']:
    print(f"生成成功: {result['output_path']}")
```

### 3. JSON配置

```json
{
    "circuit_type": "主回路",
    "components": [
        "电池包",
        "熔断器",
        "主正接触器",
        "主负接触器",
        "预充接触器",
        "预充电阻",
        "电流传感器",
        "电机控制器"
    ],
    "parameters": {
        "voltage": [320],
        "current": [200],
        "resistance": [100]
    }
}
```

## 📝 输入描述示例

### BMS高压配电箱主回路
```
BMS高压配电箱主回路：
- 电池包总正 -> 熔断器FU1 -> 主正接触器KM1 -> 电机控制器
- 电池包总负 -> 熔断器FU2 -> 主负接触器KM2 -> 电流传感器 -> 电机控制器
- 预充回路：预充电阻R1(100Ω) + 预充接触器KM3
- 电压：320V，电流：200A
```

### 充电回路
```
快充充电回路：
- 充电桩 -> 快充接口 -> 快充接触器KM4 -> 电池包
- 慢充：OBC -> 慢充接触器KM5 -> 电池包
- 快充功率：120kW，慢充功率：7kW
```

## 🔧 自定义模板

### 添加新模板

```python
from main import ElectricalDiagramAgent

agent = ElectricalDiagramAgent()

# 添加自定义模板
agent.add_template({
    'id': 'custom_bms_v2',
    'name': 'BMS V2.0 主回路',
    'description': '第二代BMS高压配电箱主回路',
    'circuit_type': '主回路',
    'keywords': ['BMS', 'V2', '主回路', '高压'],
    'components': ['电池包', '熔断器', '接触器', '预充', '传感器'],
    'parameters': {
        'voltage_range': '400-800V',
        'current_range': '200-600A'
    }
})

# 使用新模板
result = agent.generate_from_text("BMS V2.0 主回路，800V平台")
```

## 🧠 元器件记忆系统

项目已预置 `memory/` 记忆库，用来沉淀规格书参数、拓扑规则和布线规范。

```
memory/
├── MEMORY.md
├── components/
├── circuits/
└── standards/
```

把元器件规格书 PDF、图片、Word 或 Excel 放入 `documents/` 后，可将提取结果录入 `memory/components/*.md`。代码侧可通过 `lib/component_memory.py` 搜索和读取记忆：

```python
from lib.component_memory import ComponentMemory

memory = ComponentMemory()
print(memory.summary())
print(memory.search("CAN"))
```

### 规格书Agent流程

项目新增 `agents/` 和 `tools/`，可以扫描 `documents/` 下的规格书并生成记忆草案：

```bash
# 只解析并输出报告，不写入memory
python -m agents.orchestrator

# 审核报告后，追加写入memory/components/*.md
python -m agents.orchestrator --apply
```

报告会写到 `output/datasheet_parse_report_*.json`。默认 dry-run 是为了避免未审核的自动抽取结果污染记忆库。

### 模板配置格式

```json
{
    "id": "template_id",
    "name": "模板名称",
    "description": "模板描述",
    "circuit_type": "电路类型",
    "keywords": ["关键词1", "关键词2"],
    "components": ["元件1", "元件2"],
    "parameters": {
        "param1": "value1",
        "param2": "value2"
    }
}
```

## 📊 电气符号库

当前支持的电气符号：

| 符号 | 名称 | 说明 |
|------|------|------|
| ⏚ | 接触器 | 主接触器、预充接触器 |
| ⚡ | 熔断器 | 保护熔断器 |
| ⏛ | 电阻 | 预充电阻 |
| ⏜ | 传感器 | 电流传感器 |
| 🔋 | 电池 | 动力电池包 |
| ⚙️ | 电机 | 驱动电机 |
| 🔌 | 充电器 | 充电接口/充电桩 |
| 📟 | BMS | 电池管理系统 |

## 🛠️ 扩展计划

- [ ] 更多电气符号
- [ ] 控制回路模板
- [ ] 采样回路模板
- [ ] 导出为PNG/PDF
- [ ] 集成LLM自动解析
- [ ] Web界面
- [ ] 批量生成

## 📄 许可证

MIT License
