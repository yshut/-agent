---
name: multi-turn-chat
description: 用于电气图多轮对话生成和修改。适用于用户要求继续、修改上一版图、显示AI分析状态、基于memory和skills逐步完善电路JSON时。
---

# 多轮对话电气图技能

## 目标

让用户可以围绕同一张电气图连续对话：先生成，再按反馈修改、继续补充、校验并返回新版完整 JSON。只展示公开分析摘要，不输出隐藏推理链。

## 执行流程

1. 读取 conversation_id 对应的消息历史和 latest_circuit。
2. 识别用户当前意图：新建、继续、局部修改、纠错、补充元器件、调整布局。
3. 按当前用户文本做关键词检索，只加载相关 memory 和技能摘要。
4. 如果存在上一版 circuit JSON，优先增量修正，保留仍正确的元器件、连接和坐标。
5. 输出完整 circuit_data JSON，而不是补丁片段。
6. 校验失败时最多自动重试2次；第二次以后换一种表达方式修正，不重复同一错误。

## 多轮消息规则

- 用户说“继续”时，基于上一版 latest_circuit 继续完善缺失的连接、引脚标注、BOM和布局。
- 用户说“这里不对”但未说明位置时，先检查 validation、analysis_trace 和明显拓扑风险，再给出修正版。
- 用户要求移动元器件时，只改相关 components 的 x/y，并保持连接关系不丢失。
- 用户要求新增元器件时，新增对应 component，并补齐高压连接或 pin_annotation。
- 用户要求删除元器件时，同时删除引用该元器件的 connections，并在 warnings 说明影响。

## 低压关系规则

- 低压供电、线圈驱动和CAN通讯一律用 `wire_type="pin_annotation"`。
- `pin_annotation` 必须包含 `from_pin`、`to_pin` 和 `label`。
- 渲染器遇到 `pin_annotation` 不画线，只在两端元件旁显示引脚互标注。
- 高压正负主回路仍使用 `positive` / `negative` 画线；高压采样可用 `signal` 或 `pin_annotation`。

## 输出校验

- `components[].id` 唯一。
- `connections[].from/to` 都引用真实元器件。
- 所有 `pin_annotation` 都有 `from_pin`、`to_pin`、`label`。
- 不再输出 `wire_type="lv_power"` 或 `wire_type="can"`。
- CT1必须覆盖主回路和预充电流：默认 `BAT- -> KM2 -> CT1 -> P-`；若放正极则位于 `KM1/R1汇流点 -> CT1 -> P+`。
- `analysis_trace` 只写公开摘要、依据和校验结论。
