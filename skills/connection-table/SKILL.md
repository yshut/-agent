---
name: connection-table
description: Use when converting electrical natural-language requirements and memory snippets into an auditable Excel connection table before schematic layout. Produces component list, connection table, drawing rules, and validation notes for BMS/PDU high-voltage box circuits.
---

# 连接关系表生成技能

## 目标

把用户自然语言需求和 `memory/` 中的元器件记忆转换成可审查的 Excel 连接关系表。Excel 是图纸生成前的结构化接口，拓扑应在本步骤确定；后续 LLM 只负责布局坐标和渲染 JSON。

## Excel结构

### Sheet1 - 元器件清单

列：位号、产品名称、型号、类型、引脚数、来源、备注

### Sheet2 - 连接关系表

列：序号、源器件、源引脚、目标器件、目标引脚、线类型、信号名、说明

### Sheet3 - 绘图规则

列：规则编号、规则内容

## 关键规则

- `BAT+` 和 `BAT-` 必须作为两个独立符号，不合并成一个电池块。
- `KM1` 为主正接触器，`KM2` 为主负接触器，`KM3` 为预充接触器，`R1` 为预充电阻。
- 主正链路：`BAT+ -> KM1 -> P+汇流点 -> P+`。
- 主负链路（默认电流采样）：`BAT- -> KM2 -> CT1 -> P-`。
- 预充链路：`BAT+ -> KM3 -> R1 -> P+汇流点`，表示预充输出并到主正输出侧。
- CT1 必须位于主回路和预充回路共用的公共电流路径；默认放负极公共回流。若放正极，必须放在 `KM1/R1汇流点 -> CT1 -> P+`，不能只放在 `KM1 -> P+` 单独支路。
- `P+` 和 `P-` 是终端端子，只标注输出对象，不主动生成电机控制器方框，除非用户明确要求。
- memory 中没有具体型号的器件，型号填“待确认”，来源填 `memory` 或 `用户需求`。
- BMS、绝缘仪、电流传感器、LECU 只有用户明确提到时才加入连接表。
- 低压供电、线圈驱动、CAN、采样线必须和高压主回路分开标注。

## 输出校验

- 连接表每一行必须有源器件和目标器件。
- 所有连接表中的器件必须出现在元器件清单中。
- 高压正、负、预充、低压供电、低边驱动、CAN、采样信号要明确区分。
- 若连接表包含CT1和预充，必须检查预充电流路径经过CT1。
- 若引脚来自 memory 且不确定，写“待确认”或“参考memory待核对”，不要编造。
