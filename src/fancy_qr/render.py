from __future__ import annotations

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw

from .config import RenderVariant
from .types import StyledModule, StyledQR


WHITE = 255
BLACK = 0


def render_png(styled: StyledQR, image_size: int, variant: RenderVariant) -> Image.Image:
    pitch = max(8, image_size // (styled.size + styled.border * 2))
    canvas_size = pitch * (styled.size + styled.border * 2)
    image = Image.new("L", (canvas_size, canvas_size), WHITE)
    draw = ImageDraw.Draw(image)

    if variant is RenderVariant.SCREEN:
        _draw_screen_background(draw, canvas_size, pitch)

    for module in styled.modules:
        if not module.active:
            continue
        x0 = (module.col + styled.border) * pitch
        y0 = (module.row + styled.border) * pitch
        _draw_module(draw, module, pitch, x0, y0, variant)

    if variant is RenderVariant.SCREEN and styled.style.halo:
        _draw_halo(draw, canvas_size, pitch)

    return image


def render_svg(styled: StyledQR, image_size: int, variant: RenderVariant) -> str:
    pitch = max(8, image_size // (styled.size + styled.border * 2))
    canvas_size = pitch * (styled.size + styled.border * 2)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {canvas_size} {canvas_size}" '
        f'width="{canvas_size}" height="{canvas_size}">',
        f'<rect width="{canvas_size}" height="{canvas_size}" fill="white" />',
    ]
    if variant is RenderVariant.SCREEN:
        for idx in range(0, canvas_size, pitch * 2):
            opacity = 0.04 if (idx // pitch) % 2 == 0 else 0.02
            parts.append(
                f'<line x1="{idx}" y1="0" x2="{idx}" y2="{canvas_size}" stroke="black" stroke-opacity="{opacity}" />'
            )
            parts.append(
                f'<line x1="0" y1="{idx}" x2="{canvas_size}" y2="{idx}" stroke="black" stroke-opacity="{opacity}" />'
            )

    for module in styled.modules:
        if not module.active:
            continue
        x0 = (module.col + styled.border) * pitch
        y0 = (module.row + styled.border) * pitch
        parts.append(_module_svg(module, pitch, x0, y0))

    if variant is RenderVariant.SCREEN and styled.style.halo:
        inset = pitch
        parts.append(
            f'<rect x="{inset}" y="{inset}" width="{canvas_size - inset * 2}" height="{canvas_size - inset * 2}" '
            'fill="none" stroke="black" stroke-opacity="0.12" stroke-width="2" rx="12" />'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def write_svg(path: Path, svg_text: str) -> None:
    path.write_text(svg_text, encoding="utf-8")


def write_png(path: Path, image: Image.Image) -> None:
    image.save(path, format="PNG")


def image_to_bytes(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _draw_screen_background(draw: ImageDraw.ImageDraw, canvas_size: int, pitch: int) -> None:
    for idx in range(0, canvas_size, pitch * 2):
        shade = 242 if (idx // pitch) % 2 == 0 else 248
        draw.line((idx, 0, idx, canvas_size), fill=shade, width=1)
        draw.line((0, idx, canvas_size, idx), fill=shade, width=1)


def _draw_halo(draw: ImageDraw.ImageDraw, canvas_size: int, pitch: int) -> None:
    inset = pitch
    draw.rounded_rectangle(
        (inset, inset, canvas_size - inset, canvas_size - inset),
        radius=max(12, pitch // 2),
        outline=220,
        width=max(2, pitch // 8),
    )


def _draw_module(draw: ImageDraw.ImageDraw, module: StyledModule, pitch: int, x0: int, y0: int, variant: RenderVariant) -> None:
    padding = max(1, pitch // 10)
    if module.protected or variant is RenderVariant.PRINT:
        radius = 0
        padding = 0 if module.protected else padding
    else:
        radius = int(module.radius_ratio * pitch)
    fill = BLACK
    box = (x0 + padding, y0 + padding, x0 + pitch - padding, y0 + pitch - padding)
    if radius > 0:
        draw.rounded_rectangle(box, radius=radius, fill=fill)
    else:
        draw.rectangle(box, fill=fill)

    if module.protected or variant is RenderVariant.PRINT:
        return

    notch = max(2, pitch // 5)
    if module.notch_top:
        draw.polygon([(x0 + pitch // 2, y0 + padding), (x0 + pitch // 2 - notch, y0 + notch), (x0 + pitch // 2 + notch, y0 + notch)], fill=WHITE)
    if module.notch_right:
        draw.polygon([(x0 + pitch - padding, y0 + pitch // 2), (x0 + pitch - notch, y0 + pitch // 2 - notch), (x0 + pitch - notch, y0 + pitch // 2 + notch)], fill=WHITE)
    if module.notch_bottom:
        draw.polygon([(x0 + pitch // 2, y0 + pitch - padding), (x0 + pitch // 2 - notch, y0 + pitch - notch), (x0 + pitch // 2 + notch, y0 + pitch - notch)], fill=WHITE)
    if module.notch_left:
        draw.polygon([(x0 + padding, y0 + pitch // 2), (x0 + notch, y0 + pitch // 2 - notch), (x0 + notch, y0 + pitch // 2 + notch)], fill=WHITE)

    connector_width = max(2, pitch // 4)
    if module.connector_right:
        draw.rectangle((x0 + pitch // 2, y0 + pitch // 2 - connector_width // 2, x0 + pitch + padding, y0 + pitch // 2 + connector_width // 2), fill=fill)
    if module.connector_down:
        draw.rectangle((x0 + pitch // 2 - connector_width // 2, y0 + pitch // 2, x0 + pitch // 2 + connector_width // 2, y0 + pitch + padding), fill=fill)

    _draw_ornament(draw, module, pitch, x0, y0)


def _draw_ornament(draw: ImageDraw.ImageDraw, module: StyledModule, pitch: int, x0: int, y0: int) -> None:
    if module.ornament == "diamond":
        inset = max(3, pitch // 3)
        draw.polygon(
            [(x0 + pitch // 2, y0 + inset), (x0 + pitch - inset, y0 + pitch // 2), (x0 + pitch // 2, y0 + pitch - inset), (x0 + inset, y0 + pitch // 2)],
            fill=WHITE,
        )
    elif module.ornament == "slot":
        inset = max(3, pitch // 3)
        draw.rounded_rectangle((x0 + inset, y0 + pitch // 2 - 2, x0 + pitch - inset, y0 + pitch // 2 + 2), radius=2, fill=WHITE)
    elif module.ornament == "corner":
        inset = max(3, pitch // 4)
        draw.rectangle((x0 + inset, y0 + inset, x0 + inset + 3, y0 + inset + 3), fill=WHITE)


def _module_svg(module: StyledModule, pitch: int, x0: int, y0: int) -> str:
    if module.protected:
        return f'<rect x="{x0}" y="{y0}" width="{pitch}" height="{pitch}" fill="black" />'

    padding = max(1, pitch // 10)
    radius = int(module.radius_ratio * pitch)
    x = x0 + padding
    y = y0 + padding
    width = pitch - padding * 2
    height = pitch - padding * 2
    base = (
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
        f'rx="{radius}" ry="{radius}" fill="black" />'
    )
    ornaments = []
    if module.connector_right:
        connector_width = max(2, pitch // 4)
        ornaments.append(
            f'<rect x="{x0 + pitch // 2}" y="{y0 + pitch // 2 - connector_width // 2}" '
            f'width="{pitch // 2 + padding}" height="{connector_width}" fill="black" />'
        )
    if module.connector_down:
        connector_width = max(2, pitch // 4)
        ornaments.append(
            f'<rect x="{x0 + pitch // 2 - connector_width // 2}" y="{y0 + pitch // 2}" '
            f'width="{connector_width}" height="{pitch // 2 + padding}" fill="black" />'
        )
    notch = max(2, pitch // 5)
    if module.notch_top:
        ornaments.append(
            '<polygon points="'
            f'{x0 + pitch // 2},{y0 + padding} '
            f'{x0 + pitch // 2 - notch},{y0 + notch} '
            f'{x0 + pitch // 2 + notch},{y0 + notch}" fill="white" />'
        )
    if module.notch_right:
        ornaments.append(
            '<polygon points="'
            f'{x0 + pitch - padding},{y0 + pitch // 2} '
            f'{x0 + pitch - notch},{y0 + pitch // 2 - notch} '
            f'{x0 + pitch - notch},{y0 + pitch // 2 + notch}" fill="white" />'
        )
    if module.notch_bottom:
        ornaments.append(
            '<polygon points="'
            f'{x0 + pitch // 2},{y0 + pitch - padding} '
            f'{x0 + pitch // 2 - notch},{y0 + pitch - notch} '
            f'{x0 + pitch // 2 + notch},{y0 + pitch - notch}" fill="white" />'
        )
    if module.notch_left:
        ornaments.append(
            '<polygon points="'
            f'{x0 + padding},{y0 + pitch // 2} '
            f'{x0 + notch},{y0 + pitch // 2 - notch} '
            f'{x0 + notch},{y0 + pitch // 2 + notch}" fill="white" />'
        )
    if module.ornament == "diamond":
        inset = max(3, pitch // 3)
        ornaments.append(
            '<polygon points="'
            f'{x0 + pitch // 2},{y0 + inset} '
            f'{x0 + pitch - inset},{y0 + pitch // 2} '
            f'{x0 + pitch // 2},{y0 + pitch - inset} '
            f'{x0 + inset},{y0 + pitch // 2}" fill="white" />'
        )
    elif module.ornament == "slot":
        inset = max(3, pitch // 3)
        ornaments.append(
            f'<rect x="{x0 + inset}" y="{y0 + pitch // 2 - 2}" width="{pitch - inset * 2}" height="4" rx="2" fill="white" />'
        )
    elif module.ornament == "corner":
        inset = max(3, pitch // 4)
        ornaments.append(f'<rect x="{x0 + inset}" y="{y0 + inset}" width="3" height="3" fill="white" />')
    return "\n".join([base, *ornaments]).replace("&", escape("&"))
