from __future__ import annotations

from io import BytesIO

import pdf417gen
from PIL import Image


def render_pdf417_png(payload: str, image_size: int) -> Image.Image:
    codes = _encode_pdf417(payload)
    scale = max(2, min(8, image_size // 220))
    return pdf417gen.render_image(codes, scale=scale, ratio=3, padding=max(12, scale * 8)).convert("L")


def render_pdf417_svg(payload: str, image_size: int) -> str:
    codes = _encode_pdf417(payload)
    scale = max(2, min(8, image_size // 220))
    tree = pdf417gen.render_svg(codes, scale=scale, ratio=3)
    buffer = BytesIO()
    tree.write(buffer, encoding="utf-8", xml_declaration=True)
    return buffer.getvalue().decode("utf-8")


def _encode_pdf417(payload: str):
    preferred_columns = max(1, min(12, len(payload.encode("utf-8")) // 24 + 2))
    last_error: ValueError | None = None
    for columns in range(preferred_columns, 0, -1):
        try:
            return pdf417gen.encode(payload, columns=columns, security_level=2)
        except ValueError as exc:
            last_error = exc
    if last_error is not None:
        raise last_error
    raise ValueError("Unable to encode PDF417 barcode")
