---
name: playwright
description: Playwright 自动化测试技能。让AI自动操作浏览器进行网页测试和数据抓取。当用户说"测试网页"、"自动截图"、"抓取网页"、"做UI测试"时使用此技能。
metadata:
  short-description: AI自动操作浏览器进行测试和抓取
---

# Playwright 技能

## 什么是 Playwright

Playwright 是微软开源的浏览器自动化框架，支持 Python/JavaScript/Go 等语言，可以控制 Chrome、Firefox、Safari 进行网页操作和测试。

## 电气图项目应用

可用于自动测试电气图生成界面、截图保存、导出PDF等功能。

## 安装

```bash
pip install playwright
playwright install chromium
```

## 基本操作

### 1. 打开网页并截图

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto("http://localhost:8000")
    page.screenshot(path="screenshot.png")
    browser.close()
```

### 2. 自动操作界面

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto("http://localhost:8000")

    # 点击示例文本
    page.click("text=高压配电箱")

    # 点击生成按钮
    page.click("text=生成电气图")

    # 等待生成完成
    page.wait_for_selector("svg", timeout=10000)

    # 截图保存
    page.screenshot(path="result.png")

    browser.close()
```

### 3. 填写表单并提交

```python
page.fill("#inputText", "高压配电箱主回路，电池包320V200A")
page.click("#btnGen")
page.wait_for_selector(".preview-body svg", timeout=15000)
```

### 4. 导出为 PDF

```python
page.goto("http://localhost:8000")
# ... 生成图后 ...
page.pdf(path="电气图.pdf", format="A4")
```

## 电气图测试脚本示例

```python
# test_electrical_diagram.py
from playwright.sync_api import sync_playwright
import time

def test_generate_diagram():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})

        # 打开电气图生成器
        page.goto("http://localhost:8000")
        print("页面加载成功")

        # 测试各示例
        examples = ["高压配电箱", "多支路电池", "充电回路", "电动车电路"]
        for i, name in enumerate(examples):
            page.click(f"text={name}")
            page.click("#btnGen")

            # 等待SVG生成
            page.wait_for_selector(".preview-body svg", timeout=20000)
            page.screenshot(path=f"output/test_{i+1}_{name}.png")
            print(f"测试 {name} 成功")

        browser.close()

if __name__ == "__main__":
    test_generate_diagram()
```

## 常用选择器

| 元素 | 选择器 |
|------|--------|
| 输入框 | `#inputText` |
| 生成按钮 | `#btnGen` |
| 预览区 | `.preview-body` |
| 示例链接 | `text=高压配电箱` |
| 状态文本 | `#status` |
| 下载按钮 | `#btnDown` |

## 项目集成

将测试脚本放在项目根目录：

```
电气agent/
├── test_ui.py          # UI自动化测试
├── export_pdf.py       # 批量导出PDF
├── batch_generate.py   # 批量生成测试
└── skills/
    └── playwright/
        └── SKILL.md
```

## MCP 工具方式

当前 Cursor 已配置 browser-use MCP，直接用：

```json
{"tool": "browser_navigate", "url": "http://localhost:8000"}
{"tool": "browser_snapshot"}
{"tool": "browser_click", "selector": "#btnGen"}
{"tool": "browser_screenshot"}
```
