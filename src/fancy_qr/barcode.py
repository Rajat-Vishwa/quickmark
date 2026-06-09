from __future__ import annotations

from io import BytesIO

import pdf417gen
from barcode import Code128
from barcode.writer import ImageWriter, SVGWriter
from PIL import Image


def render_code128_png(payload: str, image_size: int) -> Image.Image:
    barcode = Code128(payload, writer=ImageWriter())
    module_width = max(0.18, min(0.45, image_size / 2800))
    image = barcode.render(
        {
            "module_width": module_width,
            "module_height": max(12, min(32, image_size // 42)),
            "quiet_zone": 4,
            "write_text": False,
            "background": "white",
            "foreground": "black",
        }
    )
    return image.convert("L")


def render_code128_svg(payload: str, image_size: int) -> str:
    barcode = Code128(payload, writer=SVGWriter())
    module_width = max(0.18, min(0.45, image_size / 2800))
    svg_bytes = barcode.render(
        {
            "module_width": module_width,
            "module_height": max(12, min(32, image_size // 42)),
            "quiet_zone": 4,
            "write_text": False,
            "background": "white",
            "foreground": "black",
        }
    )
    return svg_bytes.decode("utf-8")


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
