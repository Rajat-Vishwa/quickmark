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
