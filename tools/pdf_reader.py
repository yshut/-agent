"""PDF读取工具。"""

from pathlib import Path
from typing import Dict


def read_pdf(path: str) -> Dict:
    """读取PDF文本。优先使用PyMuPDF，缺失时返回可读错误。"""
    pdf_path = Path(path)
    try:
        import fitz  # type: ignore
    except Exception as exc:  # pragma: no cover - optional dependency
        return {
            "path": str(pdf_path),
            "text": "",
            "pages": 0,
            "error": f"未安装 PyMuPDF，无法读取PDF文本: {exc}",
        }

    pages = []
    with fitz.open(str(pdf_path)) as doc:
        for page in doc:
            pages.append(page.get_text("text"))

    return {
        "path": str(pdf_path),
        "text": "\n".join(pages),
        "pages": len(pages),
        "error": None,
    }
