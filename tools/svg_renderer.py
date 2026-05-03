"""Render generated SVG diagrams to PNG for vision-model review."""

from pathlib import Path
from typing import Dict, Optional, Union


def render_svg_to_png(
    svg_path: Union[str, Path],
    output_path: Optional[Union[str, Path]] = None,
    scale: float = 2.0,
) -> Dict:
    """Rasterize an SVG file to PNG.

    PyMuPDF is preferred because it is already listed in requirements.txt. If it
    is not installed, cairosvg is tried as a secondary option.
    """
    source = Path(svg_path)
    if not source.exists():
        return {"success": False, "error": f"SVG file not found: {source}"}
    if source.suffix.lower() != ".svg":
        return {"success": False, "error": f"Expected .svg file, got: {source.name}"}

    target = Path(output_path) if output_path else source.with_suffix(".png")
    target.parent.mkdir(parents=True, exist_ok=True)
    svg_bytes = source.read_bytes()

    pymupdf_error = None
    try:
        import fitz  # type: ignore

        document = fitz.open(stream=svg_bytes, filetype="svg")
        page = document.load_page(0)
        matrix = fitz.Matrix(scale, scale)
        pixmap = page.get_pixmap(matrix=matrix, alpha=False)
        pixmap.save(str(target))
        document.close()
        return {
            "success": True,
            "renderer": "pymupdf",
            "output_path": str(target),
            "filename": target.name,
        }
    except Exception as exc:  # pragma: no cover - depends on optional package
        pymupdf_error = str(exc)

    try:
        import cairosvg  # type: ignore

        cairosvg.svg2png(bytestring=svg_bytes, write_to=str(target), scale=scale)
        return {
            "success": True,
            "renderer": "cairosvg",
            "output_path": str(target),
            "filename": target.name,
        }
    except Exception as exc:  # pragma: no cover - depends on optional package
        return {
            "success": False,
            "error": (
                "SVG to PNG rendering requires PyMuPDF or cairosvg. "
                "Install PyMuPDF with: pip install PyMuPDF==1.24.14"
            ),
            "pymupdf_error": pymupdf_error,
            "cairosvg_error": str(exc),
        }
