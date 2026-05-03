---
name: bom-to-memory
description: Run the project BOM-to-memory workflow. Use when asked to execute bom-to-memory, scan the bom/ directory, parse all available BMU/LECU/insulation/current-sensor BOM documents, and populate memory/components/*.md without writing a separate Python pipeline.
---

# BOM To Memory

Use this skill to convert the current `bom/` folder into reusable component memory by reading source files directly and updating Markdown memory files.

## Workflow

1. Inspect `bom/` and list available source files.
2. Parse sources by folder/category:
   - `bom/BMU主控板接口定义.xlsx` -> `memory/components/bms_controller.md` and relevant connector notes.
   - `bom/LECU电池采样/` -> `memory/components/lecu.md`.
   - `bom/斯坦博利绝缘仪/` -> `memory/components/insulation_detector.md`.
   - `bom/电流传感器/` -> `memory/components/current_sensor.md`.
3. Use the `component-parser` workflow for each source or folder.
4. Update `memory/MEMORY.md` statuses for files that received real BOM data.
5. Report:
   - parsed files,
   - memory files changed,
   - fields populated,
   - unresolved `待确认` items.

## Source Handling

- For Excel files, use spreadsheet-aware reading. Do not manually infer tables from raw XML.
- For PDFs, extract text first. If a PDF is scanned and text is unavailable, record it under `待确认问题` and do not invent values.
- For drawings/CAD files such as `.dwg`, `.stp`, `.step`, record existence and filename evidence; only extract geometry/parameters if a readable companion file provides them.
- For zip folders already extracted in `bom/`, prefer the extracted PDFs over the archive.

## Required Memory Targets

Create missing target memory files with the same style as existing `memory/components/*.md`.

Required targets for the current BOM set:

- `memory/components/bms_controller.md`
- `memory/components/lecu.md`
- `memory/components/insulation_detector.md`
- `memory/components/current_sensor.md`
- `memory/components/connectors.md` when BMU connector pin definitions are useful to routing.

## BMU Interface Expectations

When parsing `BMU主控板接口定义.xlsx`, preserve the connector/pin structure:

- J1: high-voltage sampling, especially `HVB+/-`, `HVP+/-`.
- J2: 32-pin interface including power outputs, relay drive outputs, CAN1/CAN2, HVIL, 24V supply.
- J3: 32-pin interface including wake keys, CAN1/CAN2/CAN3, AD sampling, GB charge interface `CP/CC/CC1/CC2`, PWM output.

Write the BMU memory so future LLM diagram generation can connect relay coils, CAN, HVIL, 24V supply, GB charge pins, and high-voltage sampling pins correctly.

## Quality Bar

- Every non-`待确认` value must cite a source file.
- Do not overwrite unrelated user edits.
- Keep sections concise and searchable.
- Use Markdown tables for pins and parameters.
- Add drawing-specific notes such as signal layer, connector grouping, and expected module placement.

## Completion Checklist

- `memory/components/*.md` updated for all successfully parsed BOM categories.
- `memory/MEMORY.md` status updated from `待录入` to a source-backed status where applicable.
- Final response includes changed file paths and remaining questions.
