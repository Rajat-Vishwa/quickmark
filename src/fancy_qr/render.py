from __future__ import annotations

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw

from .config import RenderVariant
from .types import QRGrid, StyledModule, StyledQR


WHITE = 255
BLACK = 0


def render_plain_png(grid: QRGrid, image_size: int) -> Image.Image:
    pitch = max(8, image_size // (grid.size + grid.border * 2))
    canvas_size = pitch * (grid.size + grid.border * 2)
    image = Image.new("L", (canvas_size, canvas_size), WHITE)
    draw = ImageDraw.Draw(image)

    for row in range(grid.size):
        for col in range(grid.size):
            if not grid.matrix[row][col]:
                continue
            x0 = (col + grid.border) * pitch
            y0 = (row + grid.border) * pitch
            draw.rectangle((x0, y0, x0 + pitch - 1, y0 + pitch - 1), fill=BLACK)

    return image


def render_plain_svg(grid: QRGrid, image_size: int) -> str:
    pitch = max(8, image_size // (grid.size + grid.border * 2))
    canvas_size = pitch * (grid.size + grid.border * 2)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {canvas_size} {canvas_size}" '
        f'width="{canvas_size}" height="{canvas_size}">',
        f'<rect width="{canvas_size}" height="{canvas_size}" fill="white" />',
    ]

    for row in range(grid.size):
        for col in range(grid.size):
            if not grid.matrix[row][col]:
                continue
            x0 = (col + grid.border) * pitch
            y0 = (row + grid.border) * pitch
            parts.append(f'<rect x="{x0}" y="{y0}" width="{pitch}" height="{pitch}" fill="black" />')

    parts.append("</svg>")
    return "\n".join(parts)


def render_png(styled: StyledQR, image_size: int, variant: RenderVariant, grayscale_preview: bool = False) -> Image.Image:
    pitch = max(8, image_size // (styled.size + styled.border * 2))
    canvas_size = pitch * (styled.size + styled.border * 2)
    image = Image.new("L", (canvas_size, canvas_size), WHITE)
    draw = ImageDraw.Draw(image)

    if variant is RenderVariant.SCREEN:
        _draw_screen_background(draw, styled, canvas_size, pitch, grayscale_preview)

    for module in styled.modules:
        if not module.active or module.skip_render:
            continue
        if _is_in_finder_area(module.row, module.col, styled.size):
            continue
        x0 = (module.col + styled.border) * pitch
        y0 = (module.row + styled.border) * pitch
        _draw_module(draw, styled, module, pitch, x0, y0, variant, grayscale_preview)

    _draw_finder_patterns(draw, styled, pitch, variant, grayscale_preview)

    if variant is RenderVariant.SCREEN and styled.style.halo:
        _draw_halo(draw, canvas_size, pitch)

    return image


def render_svg(styled: StyledQR, image_size: int, variant: RenderVariant, grayscale_preview: bool = False) -> str:
    pitch = max(8, image_size // (styled.size + styled.border * 2))
    canvas_size = pitch * (styled.size + styled.border * 2)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {canvas_size} {canvas_size}" '
        f'width="{canvas_size}" height="{canvas_size}">',
        f'<rect width="{canvas_size}" height="{canvas_size}" fill="white" />',
    ]
    if variant is RenderVariant.SCREEN:
        parts.extend(_screen_background_svg(styled, canvas_size, pitch, grayscale_preview))

    for module in styled.modules:
        if not module.active or module.skip_render:
            continue
        if _is_in_finder_area(module.row, module.col, styled.size):
            continue
        x0 = (module.col + styled.border) * pitch
        y0 = (module.row + styled.border) * pitch
        parts.append(_module_svg(styled, module, pitch, x0, y0, grayscale_preview))

    parts.extend(_finder_svg_parts(styled, pitch, variant, grayscale_preview))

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


def _draw_screen_background(draw: ImageDraw.ImageDraw, styled: StyledQR, canvas_size: int, pitch: int, grayscale_preview: bool) -> None:
    visual_strength = _visual_strength(styled, grayscale_preview)
    for idx in range(0, canvas_size, pitch * 2):
        shade = 242 if (idx // pitch) % 2 == 0 else 248
        draw.line((idx, 0, idx, canvas_size), fill=shade, width=1)
        draw.line((0, idx, canvas_size, idx), fill=shade, width=1)
    if visual_strength < 0.48:
        return
    band_count = 5
    for band in range(band_count):
        top = int(canvas_size * (0.08 + band * 0.18))
        height = max(12, pitch + band * 2)
        shade = max(208, 232 - band * 5)
        draw.rounded_rectangle(
            (-canvas_size * 0.08 + band * pitch, top, canvas_size * 0.94, top + height),
            radius=max(16, pitch),
            outline=shade,
            width=max(2, pitch // 8),
        )
    if visual_strength >= 0.68:
        for idx in range(4):
            center_x = int(canvas_size * (0.18 + idx * 0.22))
            center_y = int(canvas_size * (0.14 + idx * 0.2))
            radius = max(22, pitch * (2 + idx))
            draw.ellipse((center_x - radius, center_y - radius, center_x + radius, center_y + radius), outline=236, width=max(3, pitch // 6))


def _draw_halo(draw: ImageDraw.ImageDraw, canvas_size: int, pitch: int) -> None:
    inset = pitch
    draw.rounded_rectangle(
        (inset, inset, canvas_size - inset, canvas_size - inset),
        radius=max(12, pitch // 2),
        outline=220,
        width=max(2, pitch // 8),
    )


def _draw_module(
    draw: ImageDraw.ImageDraw,
    styled: StyledQR,
    module: StyledModule,
    pitch: int,
    x0: int,
    y0: int,
    variant: RenderVariant,
    grayscale_preview: bool,
) -> None:
    visual_strength = _visual_strength(styled, grayscale_preview)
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
    if grayscale_preview and variant is RenderVariant.SCREEN and visual_strength >= 0.54 and styled.style.halo:
        _draw_isometric_shadow(draw, box, pitch, visual_strength)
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


def _draw_isometric_shadow(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    pitch: int,
    strength: float,
) -> None:
    left, top, right, bottom = box
    depth = max(1, int(pitch * (0.08 + strength * 0.12)))
    right_face = [(right, top), (right + depth, top - depth), (right + depth, bottom - depth), (right, bottom)]
    bottom_face = [(left, bottom), (right, bottom), (right + depth, bottom - depth), (left + depth, bottom - depth)]
    draw.polygon(right_face, fill=96)
    draw.polygon(bottom_face, fill=138)
    highlight = max(1, depth // 2)
    draw.line((left + highlight, top + highlight, right - highlight, top + highlight), fill=184, width=max(1, pitch // 12))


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


def _module_svg(styled: StyledQR, module: StyledModule, pitch: int, x0: int, y0: int, grayscale_preview: bool) -> str:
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
    visual_strength = _visual_strength(styled, grayscale_preview)
    if grayscale_preview and visual_strength >= 0.54 and styled.style.halo:
        ornaments.extend(_isometric_shadow_svg((x, y, x + width, y + height), pitch, visual_strength))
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


def _finder_origins(size: int) -> list[tuple[int, int]]:
    return [(0, 0), (0, size - 7), (size - 7, 0)]


def _is_in_finder_area(row: int, col: int, size: int) -> bool:
    for top, left in _finder_origins(size):
        if top <= row < top + 7 and left <= col < left + 7:
            return True
    return False


def _draw_finder_patterns(draw: ImageDraw.ImageDraw, styled: StyledQR, pitch: int, variant: RenderVariant, grayscale_preview: bool) -> None:
    for top, left in _finder_origins(styled.size):
        x0 = (left + styled.border) * pitch
        y0 = (top + styled.border) * pitch
        _draw_finder_pattern(draw, styled, x0, y0, pitch, variant, grayscale_preview)


def _draw_finder_pattern(
    draw: ImageDraw.ImageDraw,
    styled: StyledQR,
    x0: int,
    y0: int,
    pitch: int,
    variant: RenderVariant,
    grayscale_preview: bool,
) -> None:
    visual_strength = _visual_strength(styled, grayscale_preview)
    size_px = 7 * pitch
    if grayscale_preview and variant is RenderVariant.SCREEN and visual_strength >= 0.54 and styled.style.halo:
        _draw_isometric_shadow(draw, (x0, y0, x0 + size_px, y0 + size_px), pitch, min(1.0, visual_strength + 0.05))
    outer = (x0, y0, x0 + size_px, y0 + size_px)
    inner_white = (x0 + pitch, y0 + pitch, x0 + size_px - pitch, y0 + size_px - pitch)
    core = (x0 + 2 * pitch, y0 + 2 * pitch, x0 + size_px - 2 * pitch, y0 + size_px - 2 * pitch)
    _draw_chamfered_rect(draw, outer, BLACK, max(2, pitch // 3))
    _draw_chamfered_rect(draw, inner_white, WHITE, max(2, pitch // 4))
    _draw_chamfered_rect(draw, core, BLACK, max(2, pitch // 5))
    if grayscale_preview and variant is RenderVariant.SCREEN and visual_strength >= 0.48:
        inset = max(2, pitch // 5)
        draw.rounded_rectangle(
            (x0 + inset, y0 + inset, x0 + size_px - inset, y0 + size_px - inset),
            radius=max(8, pitch // 2),
            outline=172 if visual_strength >= 0.68 else 202,
            width=max(1, pitch // 8),
        )
        draw.line((x0 + pitch, y0 + size_px - pitch, x0 + size_px - pitch, y0 + pitch), fill=212, width=max(1, pitch // 10))


def _draw_chamfered_rect(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], fill: int, chamfer: int) -> None:
    left, top, right, bottom = box
    chamfer = min(chamfer, max(1, (right - left) // 4), max(1, (bottom - top) // 4))
    points = [
        (left + chamfer, top),
        (right - chamfer, top),
        (right, top + chamfer),
        (right, bottom - chamfer),
        (right - chamfer, bottom),
        (left + chamfer, bottom),
        (left, bottom - chamfer),
        (left, top + chamfer),
    ]
    draw.polygon(points, fill=fill)


def _finder_svg_parts(styled: StyledQR, pitch: int, variant: RenderVariant, grayscale_preview: bool) -> list[str]:
    parts: list[str] = []
    visual_strength = _visual_strength(styled, grayscale_preview)
    for top, left in _finder_origins(styled.size):
        x0 = (left + styled.border) * pitch
        y0 = (top + styled.border) * pitch
        parts.extend(_finder_svg(x0, y0, pitch, variant, visual_strength, styled.style.halo, grayscale_preview))
    return parts


def _finder_svg(x0: int, y0: int, pitch: int, variant: RenderVariant, strength: float, halo: bool, grayscale_preview: bool) -> list[str]:
    visual_strength = strength
    size_px = 7 * pitch
    parts: list[str] = []
    if grayscale_preview and variant is RenderVariant.SCREEN and visual_strength >= 0.54 and halo:
        parts.extend(_isometric_shadow_svg((x0, y0, x0 + size_px, y0 + size_px), pitch, min(1.0, visual_strength + 0.05)))
    parts.append(_chamfered_rect_svg((x0, y0, x0 + size_px, y0 + size_px), "black", max(2, pitch // 3)))
    parts.append(_chamfered_rect_svg((x0 + pitch, y0 + pitch, x0 + size_px - pitch, y0 + size_px - pitch), "white", max(2, pitch // 4)))
    parts.append(_chamfered_rect_svg((x0 + 2 * pitch, y0 + 2 * pitch, x0 + size_px - 2 * pitch, y0 + size_px - 2 * pitch), "black", max(2, pitch // 5)))
    if grayscale_preview and variant is RenderVariant.SCREEN and visual_strength >= 0.48:
        inset = max(2, pitch // 5)
        parts.append(
            f'<rect x="{x0 + inset}" y="{y0 + inset}" width="{size_px - inset * 2}" height="{size_px - inset * 2}" '
            f'rx="{max(8, pitch // 2)}" ry="{max(8, pitch // 2)}" fill="none" stroke="{_gray(172 if visual_strength >= 0.68 else 202)}" stroke-width="{max(1, pitch // 8)}" />'
        )
        parts.append(
            f'<line x1="{x0 + pitch}" y1="{y0 + size_px - pitch}" x2="{x0 + size_px - pitch}" y2="{y0 + pitch}" stroke="{_gray(212)}" stroke-width="{max(1, pitch // 10)}" />'
        )
    return parts


def _chamfered_rect_svg(box: tuple[int, int, int, int], fill: str, chamfer: int) -> str:
    left, top, right, bottom = box
    chamfer = min(chamfer, max(1, (right - left) // 4), max(1, (bottom - top) // 4))
    points = [
        f"{left + chamfer},{top}",
        f"{right - chamfer},{top}",
        f"{right},{top + chamfer}",
        f"{right},{bottom - chamfer}",
        f"{right - chamfer},{bottom}",
        f"{left + chamfer},{bottom}",
        f"{left},{bottom - chamfer}",
        f"{left},{top + chamfer}",
    ]
    return f'<polygon points="{" ".join(points)}" fill="{fill}" />'


def _screen_background_svg(styled: StyledQR, canvas_size: int, pitch: int, grayscale_preview: bool) -> list[str]:
    visual_strength = _visual_strength(styled, grayscale_preview)
    parts = []
    for idx in range(0, canvas_size, pitch * 2):
        opacity = 0.04 if (idx // pitch) % 2 == 0 else 0.02
        parts.append(f'<line x1="{idx}" y1="0" x2="{idx}" y2="{canvas_size}" stroke="black" stroke-opacity="{opacity}" />')
        parts.append(f'<line x1="0" y1="{idx}" x2="{canvas_size}" y2="{idx}" stroke="black" stroke-opacity="{opacity}" />')
    if visual_strength < 0.48:
        return parts
    for band in range(5):
        top = int(canvas_size * (0.08 + band * 0.18))
        height = max(12, pitch + band * 2)
        shade = max(208, 232 - band * 5)
        parts.append(
            f'<rect x="{-canvas_size * 0.08 + band * pitch}" y="{top}" width="{canvas_size * 1.02}" height="{height}" '
            f'rx="{max(16, pitch)}" ry="{max(16, pitch)}" fill="none" stroke="{_gray(shade)}" stroke-width="{max(2, pitch // 8)}" />'
        )
    if visual_strength >= 0.68:
        for idx in range(4):
            center_x = int(canvas_size * (0.18 + idx * 0.22))
            center_y = int(canvas_size * (0.14 + idx * 0.2))
            radius = max(22, pitch * (2 + idx))
            parts.append(
                f'<ellipse cx="{center_x}" cy="{center_y}" rx="{radius}" ry="{radius}" fill="none" stroke="{_gray(236)}" stroke-width="{max(3, pitch // 6)}" />'
            )
    return parts


def _isometric_shadow_svg(box: tuple[int, int, int, int], pitch: int, strength: float) -> list[str]:
    left, top, right, bottom = box
    depth = max(1, int(pitch * (0.08 + strength * 0.12)))
    right_face = f"{right},{top} {right + depth},{top - depth} {right + depth},{bottom - depth} {right},{bottom}"
    bottom_face = f"{left},{bottom} {right},{bottom} {right + depth},{bottom - depth} {left + depth},{bottom - depth}"
    return [
        f'<polygon points="{right_face}" fill="{_gray(96)}" />',
        f'<polygon points="{bottom_face}" fill="{_gray(138)}" />',
        f'<line x1="{left + max(1, depth // 2)}" y1="{top + max(1, depth // 2)}" x2="{right - max(1, depth // 2)}" y2="{top + max(1, depth // 2)}" stroke="{_gray(184)}" stroke-width="{max(1, pitch // 12)}" />',
    ]


def _gray(value: int) -> str:
    value = max(0, min(255, value))
    return f"#{value:02x}{value:02x}{value:02x}"


def _visual_strength(styled: StyledQR, grayscale_preview: bool) -> float:
    if not grayscale_preview:
        return 0.0
    return max(0.0, styled.style.effect_strength * (1.0 - styled.attempt * 0.26))
