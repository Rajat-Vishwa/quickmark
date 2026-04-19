from fancy_qr.config import StylePreset
from fancy_qr.presets import resolve_style_parameters
from fancy_qr.qr import build_qr_grid
from fancy_qr.style import style_qr


def test_style_is_deterministic_for_seed() -> None:
    grid = build_qr_grid("https://example.com", border=4)
    params = resolve_style_parameters(StylePreset.FUTURISTIC, 0)
    first = style_qr(grid, params=params, seed=42, attempt=0)
    second = style_qr(grid, params=params, seed=42, attempt=0)
    assert [(m.row, m.col, m.ornament, m.connector_right, m.connector_down) for m in first.modules] == [
        (m.row, m.col, m.ornament, m.connector_right, m.connector_down) for m in second.modules
    ]


def test_protected_modules_stay_unrounded() -> None:
    grid = build_qr_grid("https://example.com", border=4)
    params = resolve_style_parameters(StylePreset.FUTURISTIC, 0)
    styled = style_qr(grid, params=params, seed=5, attempt=0)
    protected = [module for module in styled.modules if module.protected]
    assert protected
    assert all(module.radius_ratio == 0.0 for module in protected)
