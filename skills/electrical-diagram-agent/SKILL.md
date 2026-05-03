---
name: electrical-diagram-agent
description: 电气原理图智能生成技能。根据自然语言描述自动生成电气原理图，支持SVG和draw.io两种格式。当用户说"生成电气图"、"画电路图"、"高压配电箱"、"BMS电路"、"帮我画一个..."时使用此技能。
metadata:
  short-description: 自然语言生成电气原理图
---

# 电气原理图生成技能

## 核心能力

将中文描述转换为专业的电气原理图，支持两种格式：

| 格式 | 说明 | 用途 |
|------|------|------|
| SVG | 图片格式 | 直接预览、打印 |
| draw.io | 可编辑XML | 在draw.io中打开编辑 |

## 工作流程

```
用户输入描述 
    → NLP解析器提取元件和参数
    → 专业生成器创建图形
    → 返回预览 + 下载
```

## API 调用

### 基础调用

```python
import requests

response = requests.post(
    "http://localhost:8000/api/generate/nlp",
    json={
        "text": "高压配电箱主回路，电池包320V200A，主正接熔断器FU1再接KM1，预充电阻100Ω和KM3",
        "output_format": "svg"  # 或 "drawio"
    }
)

data = response.json()
svg_url = f"http://localhost:8000{data['download_url']}"
```

### 返回数据

```json
{
    "success": true,
    "filename": "electrical_20260502_120000.svg",
    "svg_filename": "electrical_20260502_120000.svg",
    "download_url": "/output/electrical_20260502_120000.svg",
    "preview_url": "/output/electrical_20260502_120000.svg",
    "circuit_type": "高压配电系统回路",
    "components": ["battery", "contactor", "fuse", "resistor"],
    "voltage": 320,
    "current": 200,
    "config": {
        "has_msd": true,
        "has_precharge": true,
        "has_fuse": true,
        "has_contactor_pos": true,
        "has_contactor_neg": true
    }
}
```

## 支持的描述关键词

### 元件类型

| 关键词 | 对应元件 |
|--------|----------|
| 电池包、动力电池、PACK | 电池包 (BAT) |
| 熔断器、FU、保险丝 | 熔断器 (FU1/FU2) |
| 接触器、KM、继电器 | 接触器 (KM1/KM2/KM3) |
| 预充电阻、R1、充电电阻 | 预充电阻 (R1) |
| 传感器、CT、电流检测 | 电流传感器 (CT) |
| MCU、电机控制器、逆变器 | 电机控制器 |
| BMS、电池管理系统 | BMS控制框 |
| MSD、服务断开 | MSD保护开关 |
| 铜排、汇流排、母排 | 铜排连接线 |

### 参数格式

- 电压：`320V`、`600V`、`1000V`
- 电流：`200A`、`400A`
- 电阻：`100Ω`、`50欧姆`
- 数量：`2条支路`、`4P`

### 连接描述

- 主正、主负、正极、负极
- 串联、并联
- 接到、连接、接入

## 示例输入

### 示例1：高压配电箱
```
高压配电箱主回路，电池包320V200A，主正接熔断器FU1再接主正接触器KM1，主负接熔断器FU2再接主负接触器KM2，预充电阻100欧姆和预充接触器KM3，有MSD
```

### 示例2：多支路电池
```
4条支路并联电池包，每条支路由串联3个电池模组组成，包含MSD和预充回路，电压400V电流300A
```

### 示例3：充电回路
```
BMS高压配电系统，包含主正KM1主负KM2，预充R1和KM3，快充接口带充电接触器KM4，电压600V电流400A，有MSD保护
```

### 示例4：电动车电路
```
电动车电路：电池包，KM1主正接触器，KM2主负接触器，预充电阻R1和预充接触器KM3，电机控制器MCU
```

## draw.io 格式优势

选择 draw.io 格式可以：

1. **下载 .drawio 文件**
2. **双击用 draw.io 打开**
3. **自由编辑**：添加文字、调整连线、添加元件
4. **导出多种格式**：PNG、SVG、PDF

## 文件结构

```
电气agent/
├── index.html              # 主界面
├── web.py                  # FastAPI 服务
├── lib/
│   ├── nlp_parser.py       # 自然语言解析
│   ├── drawio_generator.py # draw.io XML生成
│   └── professional_generator.py  # SVG生成
├── output/                 # 生成的文件
├── templates/              # 模板配置
└── skills/
    ├── electrical-diagram-agent/  # 本技能
    ├── browser-use/         # 浏览器自动化
    ├── stitch-ui/           # UI生成
    └── playwright/          # 测试自动化
```

## 启动服务

```bash
cd "c:\Users\yshut\Desktop\文件\电气agent"
python web.py
```

服务地址：http://localhost:8000

## 技能组合使用

### 生成 + 浏览器自动化
1. 用本技能生成电气图
2. 用 browser-use 技能自动截图
3. 用 playwright 技能做UI测试

### 生成 + 界面优化
1. 用本技能生成基础图
2. 用 stitch-ui 技能优化界面
3. 下载 draw.io 文件精调

## 常见问题

**Q: 生成失败怎么办？**
- 检查服务是否运行：`python web.py`
- 检查端口是否被占用：8000

**Q: draw.io 文件打不开？**
- 确保安装了 draw.io 或用网页版 https://app.diagrams.net/
- 下载 .drawio 文件后双击即可

**Q: 如何批量生成？**
- 调用 API 循环生成
- 或用 playwright 脚本自动测试
