---
name: stitch-ui
description: 网页UI生成技能。直接将自然语言描述转换为高质量HTML/CSS代码。当用户说"做一个登录页面"、"帮我写个界面"、"生成HTML页面"、"做个图表页面"时使用此技能。
metadata:
  short-description: 自然语言直接生成网页UI代码
---

# Stitch-UI 技能

## 什么是 Stitch-UI

Stitch-UI 是一套用自然语言直接生成高质量网页界面的工作流。不需要Figma设计稿，直接用文字描述就能生成专业级UI。

## 核心能力

- 自然语言 → 完整 HTML/CSS/JS 页面
- 支持 React、Vue、纯 HTML
- 自动生成响应式布局
- 内置动画和交互效果
- 可导出为图片/PDF

## 电气图项目中的应用

当前电气图项目的前端 (`index.html`) 就是用此方式生成的简洁UI。

### 已实现的界面

| 文件 | 说明 |
|------|------|
| `index.html` | 主界面：输入框 + 生成按钮 + SVG预览 |
| 极简设计 | 暗色主题，绿色按钮，左输入右预览布局 |

### 界面优化建议

如需优化电气图生成界面，可参考：

1. **添加图表切换**：SVG / draw.io 切换
2. **历史记录**：显示最近生成的图
3. **元件属性面板**：点击元件显示详情
4. **实时预览**：边输边生成草稿图

## 快速生成示例

### 示例1：添加图例面板
```html
<div class="legend-panel">
  <h4>图例</h4>
  <div class="legend-item"><span class="dot red"></span>主正回路 (+)</div>
  <div class="legend-item"><span class="dot blue"></span>主负回路 (-)</div>
  <div class="legend-item"><span class="dot orange"></span>预充回路</div>
</div>
```

### 示例2：添加元件信息卡片
```html
<div class="component-card" id="componentInfo" hidden>
  <h4>元件信息</h4>
  <div class="info-row"><span>名称</span><span id="compName">-</span></div>
  <div class="info-row"><span>类型</span><span id="compType">-</span></div>
  <div class="info-row"><span>参数</span><span id="compParams">-</span></div>
</div>
```

### 示例3：添加加载动画
```css
.loading-spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #30363d;
  border-top-color: #58a6ff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}
```

## 项目文件

- `index.html` - 主界面
- `web.py` - FastAPI 后端服务
- `lib/` - 生成器模块
- `output/` - 生成的文件

## 设计规范参考

### 颜色系统
- 背景：`#0a0e14`（深蓝黑）
- 卡片：`#161b22`（深灰）
- 边框：`#30363d`（中灰）
- 主色：`#58a6ff`（蓝）
- 成功：`#2ea043`（绿）
- 文字：`#e6edf3`（白灰）

### 字体
- 主字体：`Microsoft YaHei, PingFang SC, sans-serif`
- 等宽：`Consolas, monospace`

### 布局
- 最大宽度：1400px
- 间距：30px
- 圆角：10px
- 卡片圆角：10px
