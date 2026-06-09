import pytest

from fancy_qr.errors import QRVersionSelectionError
from fancy_qr.qr import build_qr_grid


def test_protected_mask_covers_finder_and_timing() -> None:
    grid = build_qr_grid("https://example.com", border=4)
    assert grid.protected[0][0]
    assert grid.protected[6][10]
    assert grid.protected[10][6]
    assert grid.protected[8][0]
    assert grid.protected[grid.size - 8][8]


def test_protected_mask_leaves_stylable_center_area() -> None:
    grid = build_qr_grid("https://example.com", border=4)
    stylable = sum(1 for row in range(grid.size) for col in range(grid.size) if not grid.protected[row][col])
    assert stylable > 0


def test_fixed_qr_version_is_respected() -> None:
    grid = build_qr_grid("https://example.com", border=4, qr_version=4)
    assert grid.version == 4


def test_too_small_fixed_qr_version_raises_helpful_error() -> None:
    with pytest.raises(QRVersionSelectionError) as exc:
        build_qr_grid(
            "https://example.com/really/long/path?utm_source=qr&campaign=future&id=1234567890",
            border=4,
            qr_version=1,
        )
    assert exc.value.proposed_version is not None
    assert "Choose a bigger QR version or shorten the text." in str(exc.value)
