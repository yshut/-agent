"""Excel读写工具。"""

from pathlib import Path
from typing import Dict, List


def read_excel(path: str) -> Dict:
    """读取Excel工作簿为行数据。"""
    excel_path = Path(path)
    try:
        import openpyxl  # type: ignore
    except Exception as exc:  # pragma: no cover - optional dependency
        return {
            "path": str(excel_path),
            "sheets": [],
            "error": f"未安装 openpyxl，无法读取Excel: {exc}",
        }

    workbook = openpyxl.load_workbook(str(excel_path), data_only=True)
    sheets = []
    for sheet in workbook.worksheets:
        rows: List[List[str]] = []
        for row in sheet.iter_rows(values_only=True):
            rows.append(["" if cell is None else str(cell) for cell in row])
        sheets.append({"name": sheet.title, "rows": rows})
    return {"path": str(excel_path), "sheets": sheets, "error": None}


def write_component_report(path: str, rows: List[Dict]) -> str:
    """写出元器件解析报告Excel。"""
    try:
        import openpyxl  # type: ignore
    except Exception as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(f"未安装 openpyxl，无法写Excel: {exc}") from exc

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "components"
    headers = ["category", "source", "model", "confidence", "fields"]
    sheet.append(headers)
    for row in rows:
        sheet.append([
            row.get("category", ""),
            row.get("source", ""),
            row.get("model", ""),
            row.get("confidence", ""),
            str(row.get("fields", {})),
        ])
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(str(output_path))
    return str(output_path)
