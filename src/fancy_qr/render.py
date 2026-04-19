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
        if not module.active or module.skip_render:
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
        if not module.active or module.skip_render:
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
    span_w_px = module.span_w * pitch
    span_h_px = module.span_h * pitch
    box = (x0 + padding, y0 + padding, x0 + span_w_px - padding, y0 + span_h_px - padding)
    _draw_base_shape(draw, module, box, fill, radius)

    if module.protected or variant is RenderVariant.PRINT:
        return

    notch = max(2, pitch // 5)
    mid_x = x0 + span_w_px // 2
    mid_y = y0 + span_h_px // 2
    if module.notch_top:
        draw.polygon([(mid_x, y0 + padding), (mid_x - notch, y0 + notch), (mid_x + notch, y0 + notch)], fill=WHITE)
    if module.notch_right:
        draw.polygon([(x0 + span_w_px - padding, mid_y), (x0 + span_w_px - notch, mid_y - notch), (x0 + span_w_px - notch, mid_y + notch)], fill=WHITE)
    if module.notch_bottom:
        draw.polygon([(mid_x, y0 + span_h_px - padding), (mid_x - notch, y0 + span_h_px - notch), (mid_x + notch, y0 + span_h_px - notch)], fill=WHITE)
    if module.notch_left:
        draw.polygon([(x0 + padding, mid_y), (x0 + notch, mid_y - notch), (x0 + notch, mid_y + notch)], fill=WHITE)

    connector_width = max(2, pitch // 4)
    if module.connector_right:
        draw.rectangle((mid_x, mid_y - connector_width // 2, x0 + span_w_px + padding, mid_y + connector_width // 2), fill=fill)
    if module.connector_down:
        draw.rectangle((mid_x - connector_width // 2, mid_y, mid_x + connector_width // 2, y0 + span_h_px + padding), fill=fill)
    if module.bleed_right:
        bleed = max(2, pitch // 6)
        draw.rectangle((x0 + span_w_px - bleed, y0 + padding, x0 + span_w_px + bleed, y0 + span_h_px - padding), fill=fill)
    if module.bleed_down:
        bleed = max(2, pitch // 6)
        draw.rectangle((x0 + padding, y0 + span_h_px - bleed, x0 + span_w_px - padding, y0 + span_h_px + bleed), fill=fill)
    _draw_veins(draw, module, pitch, x0, y0)

    _draw_ornament(draw, module, pitch, x0, y0)


def _draw_base_shape(
    draw: ImageDraw.ImageDraw,
    module: StyledModule,
    box: tuple[int, int, int, int],
    fill: int,
    radius: int,
) -> None:
    left, top, right, bottom = box
    if module.protected:
        draw.rectangle(box, fill=fill)
        return
    chamfer = int(min(right - left, bottom - top) * module.chamfer_ratio)
    if chamfer > 0 and any((module.chamfer_tl, module.chamfer_tr, module.chamfer_br, module.chamfer_bl)):
        points = [
            (left + (chamfer if module.chamfer_tl else 0), top),
            (right - (chamfer if module.chamfer_tr else 0), top),
            (right, top + (chamfer if module.chamfer_tr else 0)),
            (right, bottom - (chamfer if module.chamfer_br else 0)),
            (right - (chamfer if module.chamfer_br else 0), bottom),
            (left + (chamfer if module.chamfer_bl else 0), bottom),
            (left, bottom - (chamfer if module.chamfer_bl else 0)),
            (left, top + (chamfer if module.chamfer_tl else 0)),
        ]
        draw.polygon(points, fill=fill)
        return
    if radius > 0:
        draw.rounded_rectangle(box, radius=radius, fill=fill)
    else:
        draw.rectangle(box, fill=fill)


def _draw_veins(draw: ImageDraw.ImageDraw, module: StyledModule, pitch: int, x0: int, y0: int) -> None:
    span_w_px = module.span_w * pitch
    span_h_px = module.span_h * pitch
    vein = max(1, pitch // 10)
    if module.vein_horizontal:
        draw.rectangle(
            (x0 + pitch // 4, y0 + span_h_px // 2 - vein // 2, x0 + span_w_px - pitch // 4, y0 + span_h_px // 2 + vein // 2),
            fill=WHITE,
        )
    if module.vein_vertical:
        draw.rectangle(
            (x0 + span_w_px // 2 - vein // 2, y0 + pitch // 4, x0 + span_w_px // 2 + vein // 2, y0 + span_h_px - pitch // 4),
            fill=WHITE,
        )


def _draw_ornament(draw: ImageDraw.ImageDraw, module: StyledModule, pitch: int, x0: int, y0: int) -> None:
    span_w_px = module.span_w * pitch
    span_h_px = module.span_h * pitch
    scale = max(0.3, module.radius_ratio + module.chamfer_ratio + 0.35)
    if module.ornament == "diamond":
        inset = max(3, int(min(span_w_px, span_h_px) * 0.24 * scale))
        draw.polygon(
            [
                (x0 + span_w_px // 2, y0 + inset),
                (x0 + span_w_px - inset, y0 + span_h_px // 2),
                (x0 + span_w_px // 2, y0 + span_h_px - inset),
                (x0 + inset, y0 + span_h_px // 2),
            ],
            fill=WHITE,
        )
    elif module.ornament == "slot":
        inset = max(3, int(min(span_w_px, span_h_px) * 0.24 * scale))
        thickness = max(2, pitch // 7)
        draw.rounded_rectangle((x0 + inset, y0 + span_h_px // 2 - thickness, x0 + span_w_px - inset, y0 + span_h_px // 2 + thickness), radius=thickness, fill=WHITE)
    elif module.ornament == "corner":
        inset = max(3, int(min(span_w_px, span_h_px) * 0.18))
        size = max(3, pitch // 5)
        draw.rectangle((x0 + inset, y0 + inset, x0 + inset + size, y0 + inset + size), fill=WHITE)
    elif module.ornament == "hex":
        inset = max(3, int(min(span_w_px, span_h_px) * 0.2))
        cx = x0 + span_w_px // 2
        cy = y0 + span_h_px // 2
        draw.polygon(
            [
                (cx - inset, cy - inset // 2),
                (cx, cy - inset),
                (cx + inset, cy - inset // 2),
                (cx + inset, cy + inset // 2),
                (cx, cy + inset),
                (cx - inset, cy + inset // 2),
            ],
            fill=WHITE,
        )
    elif module.ornament == "chevron":
        inset = max(3, int(min(span_w_px, span_h_px) * 0.18))
        cy = y0 + span_h_px // 2
        draw.polygon(
            [
                (x0 + inset, cy - inset),
                (x0 + span_w_px // 2, cy),
                (x0 + inset, cy + inset),
                (x0 + inset + max(2, pitch // 7), cy + inset),
                (x0 + span_w_px // 2 + max(2, pitch // 8), cy),
                (x0 + inset + max(2, pitch // 7), cy - inset),
            ],
            fill=WHITE,
        )


def _module_svg(module: StyledModule, pitch: int, x0: int, y0: int) -> str:
    if module.protected:
        return f'<rect x="{x0}" y="{y0}" width="{pitch}" height="{pitch}" fill="black" />'

    padding = max(1, pitch // 10)
    span_w_px = module.span_w * pitch
    span_h_px = module.span_h * pitch
    radius = int(module.radius_ratio * pitch)
    x = x0 + padding
    y = y0 + padding
    width = span_w_px - padding * 2
    height = span_h_px - padding * 2
    base = _base_svg(module, x, y, width, height, radius)
    ornaments = []
    if module.connector_right:
        connector_width = max(2, pitch // 4)
        ornaments.append(
            f'<rect x="{x0 + span_w_px // 2}" y="{y0 + span_h_px // 2 - connector_width // 2}" '
            f'width="{pitch // 2 + padding}" height="{connector_width}" fill="black" />'
        )
    if module.connector_down:
        connector_width = max(2, pitch // 4)
        ornaments.append(
            f'<rect x="{x0 + span_w_px // 2 - connector_width // 2}" y="{y0 + span_h_px // 2}" '
            f'width="{connector_width}" height="{pitch // 2 + padding}" fill="black" />'
        )
    if module.bleed_right:
        bleed = max(2, pitch // 6)
        ornaments.append(
            f'<rect x="{x0 + span_w_px - bleed}" y="{y0 + padding}" width="{bleed * 2}" height="{span_h_px - padding * 2}" fill="black" />'
        )
    if module.bleed_down:
        bleed = max(2, pitch // 6)
        ornaments.append(
            f'<rect x="{x0 + padding}" y="{y0 + span_h_px - bleed}" width="{span_w_px - padding * 2}" height="{bleed * 2}" fill="black" />'
        )
    notch = max(2, pitch // 5)
    if module.notch_top:
        ornaments.append(
            '<polygon points="'
            f'{x0 + span_w_px // 2},{y0 + padding} '
            f'{x0 + span_w_px // 2 - notch},{y0 + notch} '
            f'{x0 + span_w_px // 2 + notch},{y0 + notch}" fill="white" />'
        )
    if module.notch_right:
        ornaments.append(
            '<polygon points="'
            f'{x0 + span_w_px - padding},{y0 + span_h_px // 2} '
            f'{x0 + span_w_px - notch},{y0 + span_h_px // 2 - notch} '
            f'{x0 + span_w_px - notch},{y0 + span_h_px // 2 + notch}" fill="white" />'
        )
    if module.notch_bottom:
        ornaments.append(
            '<polygon points="'
            f'{x0 + span_w_px // 2},{y0 + span_h_px - padding} '
            f'{x0 + span_w_px // 2 - notch},{y0 + span_h_px - notch} '
            f'{x0 + span_w_px // 2 + notch},{y0 + span_h_px - notch}" fill="white" />'
        )
    if module.notch_left:
        ornaments.append(
            '<polygon points="'
            f'{x0 + padding},{y0 + span_h_px // 2} '
            f'{x0 + notch},{y0 + span_h_px // 2 - notch} '
            f'{x0 + notch},{y0 + span_h_px // 2 + notch}" fill="white" />'
        )
    ornaments.extend(_vein_svg(module, pitch, x0, y0, span_w_px, span_h_px))
    if module.ornament == "diamond":
        inset = max(3, int(min(span_w_px, span_h_px) * 0.24))
        ornaments.append(
            '<polygon points="'
            f'{x0 + span_w_px // 2},{y0 + inset} '
            f'{x0 + span_w_px - inset},{y0 + span_h_px // 2} '
            f'{x0 + span_w_px // 2},{y0 + span_h_px - inset} '
            f'{x0 + inset},{y0 + span_h_px // 2}" fill="white" />'
        )
    elif module.ornament == "slot":
        inset = max(3, int(min(span_w_px, span_h_px) * 0.24))
        ornaments.append(
            f'<rect x="{x0 + inset}" y="{y0 + span_h_px // 2 - 2}" width="{span_w_px - inset * 2}" height="4" rx="2" fill="white" />'
        )
    elif module.ornament == "corner":
        inset = max(3, int(min(span_w_px, span_h_px) * 0.18))
        size = max(3, pitch // 5)
        ornaments.append(f'<rect x="{x0 + inset}" y="{y0 + inset}" width="{size}" height="{size}" fill="white" />')
    elif module.ornament == "hex":
        inset = max(3, int(min(span_w_px, span_h_px) * 0.2))
        cx = x0 + span_w_px // 2
        cy = y0 + span_h_px // 2
        ornaments.append(
            '<polygon points="'
            f'{cx - inset},{cy - inset // 2} '
            f'{cx},{cy - inset} '
            f'{cx + inset},{cy - inset // 2} '
            f'{cx + inset},{cy + inset // 2} '
            f'{cx},{cy + inset} '
            f'{cx - inset},{cy + inset // 2}" fill="white" />'
        )
    elif module.ornament == "chevron":
        inset = max(3, int(min(span_w_px, span_h_px) * 0.18))
        cy = y0 + span_h_px // 2
        lip = max(2, pitch // 7)
        ornaments.append(
            '<polygon points="'
            f'{x0 + inset},{cy - inset} '
            f'{x0 + span_w_px // 2},{cy} '
            f'{x0 + inset},{cy + inset} '
            f'{x0 + inset + lip},{cy + inset} '
            f'{x0 + span_w_px // 2 + max(2, pitch // 8)},{cy} '
            f'{x0 + inset + lip},{cy - inset}" fill="white" />'
        )
    return "\n".join([base, *ornaments]).replace("&", escape("&"))


def _base_svg(module: StyledModule, x: int, y: int, width: int, height: int, radius: int) -> str:
    chamfer = int(min(width, height) * module.chamfer_ratio)
    if chamfer > 0 and any((module.chamfer_tl, module.chamfer_tr, module.chamfer_br, module.chamfer_bl)):
        points = [
            f"{x + (chamfer if module.chamfer_tl else 0)},{y}",
            f"{x + width - (chamfer if module.chamfer_tr else 0)},{y}",
            f"{x + width},{y + (chamfer if module.chamfer_tr else 0)}",
            f"{x + width},{y + height - (chamfer if module.chamfer_br else 0)}",
            f"{x + width - (chamfer if module.chamfer_br else 0)},{y + height}",
            f"{x + (chamfer if module.chamfer_bl else 0)},{y + height}",
            f"{x},{y + height - (chamfer if module.chamfer_bl else 0)}",
            f"{x},{y + (chamfer if module.chamfer_tl else 0)}",
        ]
        return f'<polygon points="{" ".join(points)}" fill="black" />'
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" ry="{radius}" fill="black" />'


def _vein_svg(module: StyledModule, pitch: int, x0: int, y0: int, span_w_px: int, span_h_px: int) -> list[str]:
    parts: list[str] = []
    vein = max(1, pitch // 10)
    if module.vein_horizontal:
        parts.append(
            f'<rect x="{x0 + pitch // 4}" y="{y0 + span_h_px // 2 - vein // 2}" width="{span_w_px - pitch // 2}" height="{vein}" fill="white" />'
        )
    if module.vein_vertical:
        parts.append(
            f'<rect x="{x0 + span_w_px // 2 - vein // 2}" y="{y0 + pitch // 4}" width="{vein}" height="{span_h_px - pitch // 2}" fill="white" />'
        )
    return parts
