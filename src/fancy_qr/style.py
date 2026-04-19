from __future__ import annotations

import random

from .config import StyleParameters
from .types import QRGrid, StyledModule, StyledQR


def style_qr(grid: QRGrid, params: StyleParameters, seed: int, attempt: int) -> StyledQR:
    rng = random.Random(seed + attempt * 10_007)
    modules: list[StyledModule] = []
    occupied = [[False for _ in range(grid.size)] for _ in range(grid.size)]
    for row in range(grid.size):
        for col in range(grid.size):
            active = grid.matrix[row][col]
            protected = grid.protected[row][col]
            styled = StyledModule(
                row=row,
                col=col,
                active=active,
                protected=protected,
                radius_ratio=0.0 if protected else params.corner_radius_ratio,
                chamfer_ratio=0.0 if protected else params.chamfer_ratio,
            )
            if active and not protected:
                if occupied[row][col]:
                    styled.skip_render = True
                    modules.append(styled)
                    continue
                _assign_span(styled, grid, params, occupied, rng)
                styled.chamfer_tl = rng.random() < params.chamfer_ratio
                styled.chamfer_tr = rng.random() < params.chamfer_ratio
                styled.chamfer_br = rng.random() < params.chamfer_ratio
                styled.chamfer_bl = rng.random() < params.chamfer_ratio
                styled.notch_top = rng.random() < params.fracture_density and _neighbor_is_dark(grid, row - 1, col)
                styled.notch_right = rng.random() < params.fracture_density and _neighbor_is_dark(grid, row, col + 1)
                styled.notch_bottom = rng.random() < params.fracture_density and _neighbor_is_dark(grid, row + 1, col)
                styled.notch_left = rng.random() < params.fracture_density and _neighbor_is_dark(grid, row, col - 1)
                styled.connector_right = rng.random() < params.connector_density and _neighbor_is_dark(grid, row, col + 1)
                styled.connector_down = rng.random() < params.connector_density and _neighbor_is_dark(grid, row + 1, col)
                styled.bleed_right = rng.random() < params.bleed_density and _bleed_allowed(grid, row, col, row, col + styled.span_w)
                styled.bleed_down = rng.random() < params.bleed_density and _bleed_allowed(grid, row, col, row + styled.span_h, col)
                styled.vein_horizontal = rng.random() < params.vein_density
                styled.vein_vertical = rng.random() < params.vein_density
                if rng.random() < params.cutout_density:
                    styled.ornament = rng.choice(["diamond", "slot", "corner", "hex", "chevron"])
            modules.append(styled)
    return StyledQR(modules=modules, size=grid.size, border=grid.border, style=params, attempt=attempt)


def _assign_span(
    styled: StyledModule,
    grid: QRGrid,
    params: StyleParameters,
    occupied: list[list[bool]],
    rng: random.Random,
) -> None:
    row = styled.row
    col = styled.col
    if _can_merge_block(grid, occupied, row, col, 2, 2) and rng.random() < params.merge_density:
        styled.span_w = 2
        styled.span_h = 2
    elif _can_merge_block(grid, occupied, row, col, 2, 1) and rng.random() < params.merge_density * 0.75:
        styled.span_w = 2
    elif _can_merge_block(grid, occupied, row, col, 1, 2) and rng.random() < params.merge_density * 0.75:
        styled.span_h = 2

    for block_row in range(row, row + styled.span_h):
        for block_col in range(col, col + styled.span_w):
            occupied[block_row][block_col] = True


def _can_merge_block(
    grid: QRGrid,
    occupied: list[list[bool]],
    row: int,
    col: int,
    span_w: int,
    span_h: int,
) -> bool:
    if row + span_h > grid.size or col + span_w > grid.size:
        return False
    for block_row in range(row, row + span_h):
        for block_col in range(col, col + span_w):
            if occupied[block_row][block_col]:
                return False
            if not grid.matrix[block_row][block_col] or grid.protected[block_row][block_col]:
                return False
    return True


def _bleed_allowed(grid: QRGrid, origin_row: int, origin_col: int, target_row: int, target_col: int) -> bool:
    if target_row < 0 or target_col < 0 or target_row >= grid.size or target_col >= grid.size:
        return False
    if grid.protected[target_row][target_col]:
        return False
    return not grid.matrix[target_row][target_col]


def _neighbor_is_dark(grid: QRGrid, row: int, col: int) -> bool:
    if row < 0 or col < 0 or row >= grid.size or col >= grid.size:
        return False
    return grid.matrix[row][col]
