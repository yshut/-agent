---
name: browser-use
description: 浏览器自动化技能。使用 browser-use 让AI自动控制浏览器操作网页。当用户说"打开网页"、"自动填写表单"、"点击按钮"、"抓取网页数据"、"帮我操作这个网站"时使用此技能。
metadata:
  short-description: AI自动控制浏览器操作网页
---

# Browser Use 技能

## 什么是 browser-use

`browser-use` 是 Python 库，让 AI Agent 通过自然语言控制浏览器（Chrome/Edge 等）自动完成网页操作。是目前业界最流行的浏览器自动化方案（GitHub 9万多 star）。

## 核心功能

- 自动打开网页并导航
- 点击按钮、填写表单
- 抓取网页数据
- 执行搜索、登录等操作
- 处理弹窗和对话框

## 安装

```bash
pip install browser-use
```

还需要安装 Playwright：
```bash
pip install playwright
playwright install chromium
```

## 基本使用

```python
from browser_use import Agent
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o")
agent = Agent(task="打开百度搜索'电气原理图'并截图", llm=llm)
agent.run()
```

## 电气图场景应用

当用户需要**自动操作网页**时（如打开 draw.io 编辑器、截图、导出等），使用此技能。

### 示例任务

1. **打开 draw.io 并加载电气图**
```python
from browser_use import Agent
from langchain_openai import ChatOpenAI

agent = Agent(
    task="打开 https://app.diagrams.net/ ，然后截图",
    llm=ChatOpenAI(model="gpt-4o")
)
agent.run()
```

2. **自动截图保存**
```python
from browser_use import Agent
agent = Agent(
    task="打开 http://localhost:8000 ，点击'高压配电箱'示例，然后截图保存",
    llm=ChatOpenAI(model="gpt-4o")
)
agent.run()
```

## MCP 工具方式

如果已配置 browser-use MCP 服务器，直接用 MCP 工具：

```json
{"tool": "browser_navigate", "url": "https://app.diagrams.net/"}
{"tool": "browser_snapshot"}
{"tool": "browser_screenshot"}
```

## 文件位置

- 项目目录：`c:\Users\yshut\Desktop\文件\电气agent`
- 电气图服务：http://localhost:8000
- 输出目录：`output/`

## 注意事项

- 需要 Chrome/Edge 等 Chromium 内核浏览器
- 部分网站可能有反爬限制
- 复杂操作建议配合 Playwright 使用
