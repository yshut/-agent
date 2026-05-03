"""DXF渲染工具占位实现。"""

from pathlib import Path
from typing import Dict


def render_dxf_to_png(dxf_path: str, output_path: str) -> Dict:
    """DXF转PNG接口占位。

    后续可接入 ezdxf matplotlib add-on 或外部CAD渲染器。
    """
    return {
        "dxf_path": str(Path(dxf_path)),
        "output_path": str(Path(output_path)),
        "success": False,
        "error": "DXF渲染尚未接入；当前阶段仅建立工具接口。",
    }
