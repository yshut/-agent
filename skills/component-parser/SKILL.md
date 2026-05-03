---
name: component-parser
description: Parse electrical component BOM files, datasheets, interface Excel sheets, PDFs, drawings, or user-provided component specs into structured project memory. Use when asked to read BOM/specification files, extract component parameters, parse BMU/LECU/insulation/current-sensor data, populate memory/components/*.md, or turn bom/ documents into reusable memory.
---

# Component Parser

Use this skill to read one component document or one component folder and write verified, source-backed memory.

## Inputs

- Primary source folders:
  - `bom/`
  - `documents/`
- Memory targets:
  - `memory/components/bms_controller.md`
  - `memory/components/insulation_detector.md`
  - `memory/components/current_sensor.md`
  - `memory/components/connectors.md`
  - `memory/components/can_bridge.md`
  - create `memory/components/lecu.md` when parsing LECU/CMU battery sampling data.

## Rules

- Do not invent missing parameters. Write `待确认` when the source does not state a value.
- Preserve source paths in every appended section.
- Prefer structured extraction from files directly. Use spreadsheet tools for `.xlsx`; use PDF text extraction for `.pdf`; for `.dwg/.stp/.step/.zip`, record file presence and extract only filename-level evidence unless a readable text/PDF exists.
- Keep existing user memory; append or replace only the target section you are intentionally updating.
- If a source conflicts with existing memory, keep both values and add a `待确认问题` entry.
- Avoid long verbatim excerpts; use short evidence snippets only.

## Extraction Schema

For every parsed component, collect:

- `source`: relative file path
- `category`: bms_controller, lecu, insulation_detector, current_sensor, connector, can_bridge, battery_pack, other
- `model`: model or `待确认`
- `summary`: one short paragraph
- `parameters`: key-value table of rated voltage/current, supply voltage, channels, accuracy, communication, insulation, sampling count, output signal, package/interface notes
- `pins`: terminal/pin table when present
- `drawing_memory`: how this component should appear in generated electrical diagrams
- `selection_notes`: constraints for component selection
- `open_questions`: missing or conflicting fields

## Memory Format

Append sections like this to the target memory file:

```markdown
## BOM录入 - <component/model> - <YYYY-MM-DD HH:mm>

来源：
- `<relative/source/path>`

### 摘要
...

### 参数表
| 项目 | 内容 | 来源 |
| --- | --- | --- |
| 型号 | ... | `<source>` |

### 接口/端子
| 端子/引脚 | 信号 | 类型 | 连接对象 | 来源 |
| --- | --- | --- | --- | --- |

### 绘图记忆
- ...

### 选型注意事项
- ...

### 待确认问题
- ...
```

## BMU Excel Guidance

For `bom/BMU主控板接口定义.xlsx`:

- Parse all sheets and rows.
- Extract J1/J2/J3 pin definitions.
- Write BMU controller memory to `memory/components/bms_controller.md`.
- Also update connector-related pin memory in `memory/components/connectors.md` when useful.
- Preserve connector names, pin numbers, signal names, signal types, and notes.
- Known groups to look for:
  - J1 high-voltage sampling: `HVB+`, `HVB-`, `HVP+`, `HVP-`
  - J2 power outputs, relay drives, CAN1/CAN2, HVIL, 24V supply
  - J3 wake keys, CAN1/CAN2/CAN3, AD sampling, GB charge interface `CP/CC/CC1/CC2`, PWM outputs

## PDF Folder Guidance

- LECU/CMU battery sampling PDFs go to `memory/components/lecu.md`.
- Insulation detector PDFs and drawings go to `memory/components/insulation_detector.md`.
- Current sensor PDFs go to `memory/components/current_sensor.md`.
- Extract product family/model names, supply requirements, channels, measurement ranges, accuracy, CAN protocol, terminals, and mounting/drawing notes.

## Validation

Before finishing:

- Confirm every populated value has a source path.
- Confirm memory files remain valid Markdown.
- Summarize changed files and unresolved questions.
