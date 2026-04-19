from fancy_qr.config import StylePreset
from fancy_qr.presets import resolve_style_parameters


def test_preset_degrades_on_retry() -> None:
    first = resolve_style_parameters(StylePreset.FUTURISTIC, 0, 0.8)
    retry = resolve_style_parameters(StylePreset.FUTURISTIC, 2, 0.8)
    assert retry.connector_density < first.connector_density
    assert retry.cutout_density < first.cutout_density
    assert retry.corner_radius_ratio < first.corner_radius_ratio


def test_minimal_preset_stays_in_bounds() -> None:
    params = resolve_style_parameters(StylePreset.MINIMAL, 5, 0.9)
    assert params.corner_radius_ratio >= 0.0
    assert params.chamfer_ratio >= 0.0
    assert params.fracture_density >= 0.0
    assert params.connector_density >= 0.0
    assert params.bleed_density >= 0.0
    assert params.cutout_density >= 0.0


def test_effect_strength_scales_visual_complexity() -> None:
    subtle = resolve_style_parameters(StylePreset.FUTURISTIC, 0, 0.2)
    intense = resolve_style_parameters(StylePreset.FUTURISTIC, 0, 0.95)
    assert intense.chamfer_ratio > subtle.chamfer_ratio
    assert intense.merge_density > subtle.merge_density
    assert intense.bleed_density > subtle.bleed_density
