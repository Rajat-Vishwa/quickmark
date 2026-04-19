from __future__ import annotations
import re

import segno
from segno import DataOverflowError
from segno import consts

from .errors import QRVersionSelectionError
from .types import QRGrid


def build_qr_grid(payload_url: str, border: int, qr_version: int | None = None) -> QRGrid:
    try:
        code = segno.make_qr(payload_url, error="h", boost_error=False, version=qr_version)
    except DataOverflowError as exc:
        if qr_version is None:
            raise
        raise QRVersionSelectionError(qr_version, proposed_version=_extract_proposed_version(str(exc))) from exc
    matrix = [[bool(cell) for cell in row] for row in code.matrix]
    size = len(matrix)
    protected = _build_protected_mask(size=size, version=code.version)
    return QRGrid(matrix=matrix, protected=protected, size=size, version=code.version, border=border)


def _build_protected_mask(size: int, version: int) -> list[list[bool]]:
    protected = [[False for _ in range(size)] for _ in range(size)]

    def mark_square(top: int, left: int, width: int, margin: int = 0) -> None:
        for row in range(max(0, top - margin), min(size, top + width + margin)):
            for col in range(max(0, left - margin), min(size, left + width + margin)):
                protected[row][col] = True

    # Finder patterns with separators.
    mark_square(0, 0, 7, margin=1)
    mark_square(0, size - 7, 7, margin=1)
    mark_square(size - 7, 0, 7, margin=1)

    # Timing patterns.
    for idx in range(size):
        protected[6][idx] = True
        protected[idx][6] = True

    # Format and version information bands.
    for idx in range(9):
        protected[8][idx] = True
        protected[idx][8] = True
        protected[8][size - 1 - idx] = True
        protected[size - 1 - idx][8] = True

    # Dark module.
    protected[size - 8][8] = True

    # Alignment patterns from version >= 2.
    positions = _alignment_centers(version, size)
    for row in positions:
        for col in positions:
            finder_overlap = (
                (row <= 8 and col <= 8)
                or (row <= 8 and col >= size - 9)
                or (row >= size - 9 and col <= 8)
            )
            if finder_overlap:
                continue
            mark_square(row - 2, col - 2, 5, margin=1)

    return protected


def _alignment_centers(version: int, size: int) -> list[int]:
    if version == 1:
        return []
    positions = list(consts.ALIGNMENT_POS[version - 2])
    return [pos for pos in positions if 0 <= pos < size]


def _extract_proposed_version(message: str) -> int | None:
    match = re.search(r"Proposal:\s*version\s+(\d+)", message)
    if not match:
        return None
    return int(match.group(1))
