---
name: skills-index
description: 电气原理图生成项目的技能索引。提供所有可用技能的概览和快速导航。
---

# 电气原理图 Agent - 技能集

本项目包含完整的电气原理图生成能力，以及配套的浏览器自动化和UI生成技能。

## 可用技能

| 技能 | 位置 | 说明 |
|------|------|------|
| **electrical-diagram** | `skills/electrical-diagram/` 或 `~/.cursor/skills/electrical-diagram/` | 核心：自然语言生成电气原理图 |
| **browser-use** | `skills/browser-use/` | 浏览器自动化：AI控制浏览器操作 |
| **stitch-ui** | `skills/stitch-ui/` | UI生成：自然语言生成网页界面 |
| **playwright** | `skills/playwright/` | 测试自动化：浏览器测试和截图 |

## 快速开始

### 1. 启动服务
```bash
cd "c:\Users\yshut\Desktop\文件\电气agent"
python web.py
```
访问 http://localhost:8000

### 2. 自然语言生成
```
帮我生成一个高压配电箱电气图
```
或
```
画一个BMS主回路，包含预充和MSD，电压600V电流400A
```

### 3. 选择格式
- **SVG**：直接预览图片
- **draw.io**：下载可编辑文件

## 技能组合使用

### 生成 + 截图
1. 用 `electrical-diagram` 生成图
2. 用 `browser-use` 或 `playwright` 自动截图保存

### 生成 + 优化界面
1. 用 `electrical-diagram` 生成基础图
2. 用 `stitch-ui` 优化界面UI

### 生成 + 测试
1. 用 `electrical-diagram` 生成
2. 用 `playwright` 做UI自动化测试

## draw.io 使用流程

1. 选择 "draw.io 可编辑" 格式
2. 点击 "生成电气图"
3. 预览区显示SVG图片
4. 点击 "下载 draw.io" 保存
5. 双击 .drawio 用 draw.io 打开编辑
6. 在 draw.io 中自由修改，导出各种格式

## 项目结构

```
电气agent/
├── index.html
├── web.py                      # FastAPI 服务
├── lib/
│   ├── nlp_parser.py          # 自然语言解析
│   ├── drawio_generator.py    # draw.io XML生成
│   └── professional_generator.py # SVG生成
├── output/                     # 生成的文件
├── templates/                  # 模板
└── skills/                    # 技能目录
    ├── README.md              # 本文件
    ├── electrical-diagram/    # 电气图生成
    ├── browser-use/           # 浏览器自动化
    ├── stitch-ui/             # UI生成
    └── playwright/            # 测试自动化
```

## API

POST http://localhost:8000/api/generate/nlp

```python
import requests

response = requests.post(
    "http://localhost:8000/api/generate/nlp",
    json={
        "text": "高压配电箱，电池包320V200A，主正接FU1再接KM1，预充电阻100Ω",
        "output_format": "drawio"
    }
)
data = response.json()
print(data['download_url'])
```
