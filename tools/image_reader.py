"""图片读取工具。"""

from pathlib import Path
from typing import Dict


def read_image(path: str) -> Dict:
    """读取图片基础信息。OCR留作后续接入。"""
    image_path = Path(path)
    try:
        from PIL import Image  # type: ignore
    except Exception as exc:  # pragma: no cover - optional dependency
        return {
            "path": str(image_path),
            "text": "",
            "metadata": {},
            "error": f"未安装 Pillow，无法读取图片信息: {exc}",
        }

    with Image.open(str(image_path)) as image:
        metadata = {
            "format": image.format,
            "width": image.width,
            "height": image.height,
            "mode": image.mode,
        }

    return {
        "path": str(image_path),
        "text": "",
        "metadata": metadata,
        "error": None,
    }
