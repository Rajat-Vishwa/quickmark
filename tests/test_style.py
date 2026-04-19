from fancy_qr.config import StylePreset
from fancy_qr.presets import resolve_style_parameters
from fancy_qr.qr import build_qr_grid
from fancy_qr.style import style_qr


def test_style_is_deterministic_for_seed() -> None:
    grid = build_qr_grid("https://example.com", border=4)
    params = resolve_style_parameters(StylePreset.FUTURISTIC, 0, 0.85)
    first = style_qr(grid, params=params, seed=42, attempt=0)
    second = style_qr(grid, params=params, seed=42, attempt=0)
    assert [
        (m.row, m.col, m.ornament, m.connector_right, m.connector_down, m.span_w, m.span_h, m.chamfer_tl)
        for m in first.modules
    ] == [
        (m.row, m.col, m.ornament, m.connector_right, m.connector_down, m.span_w, m.span_h, m.chamfer_tl)
        for m in second.modules
    ]


def test_protected_modules_stay_unrounded() -> None:
    grid = build_qr_grid("https://example.com", border=4)
    params = resolve_style_parameters(StylePreset.FUTURISTIC, 0, 0.85)
    styled = style_qr(grid, params=params, seed=5, attempt=0)
    protected = [module for module in styled.modules if module.protected]
    assert protected
    assert all(module.radius_ratio == 0.0 for module in protected)


def test_higher_strength_can_create_merged_spans() -> None:
    grid = build_qr_grid("https://example.com", border=4)
    params = resolve_style_parameters(StylePreset.FUTURISTIC, 0, 1.0)
    styled = style_qr(grid, params=params, seed=11, attempt=0)
    assert any(module.span_w > 1 or module.span_h > 1 for module in styled.modules if module.active and not module.protected)
