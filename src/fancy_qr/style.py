from __future__ import annotations

import random

from .config import StyleParameters
from .types import QRGrid, StyledModule, StyledQR


def style_qr(grid: QRGrid, params: StyleParameters, seed: int, attempt: int) -> StyledQR:
    rng = random.Random(seed + attempt * 10_007)
    modules: list[StyledModule] = []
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
            )
            if active and not protected:
                styled.notch_top = rng.random() < params.fracture_density and _neighbor_is_dark(grid, row - 1, col)
                styled.notch_right = rng.random() < params.fracture_density and _neighbor_is_dark(grid, row, col + 1)
                styled.notch_bottom = rng.random() < params.fracture_density and _neighbor_is_dark(grid, row + 1, col)
                styled.notch_left = rng.random() < params.fracture_density and _neighbor_is_dark(grid, row, col - 1)
                styled.connector_right = rng.random() < params.connector_density and _neighbor_is_dark(grid, row, col + 1)
                styled.connector_down = rng.random() < params.connector_density and _neighbor_is_dark(grid, row + 1, col)
                if rng.random() < params.cutout_density:
                    styled.ornament = rng.choice(["diamond", "slot", "corner"])
            modules.append(styled)
    return StyledQR(modules=modules, size=grid.size, border=grid.border, style=params, attempt=attempt)


def _neighbor_is_dark(grid: QRGrid, row: int, col: int) -> bool:
    if row < 0 or col < 0 or row >= grid.size or col >= grid.size:
        return False
    return grid.matrix[row][col]
