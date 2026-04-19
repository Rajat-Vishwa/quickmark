from __future__ import annotations

from .config import StyleParameters, StylePreset


def resolve_style_parameters(preset: StylePreset, attempt: int, effect_strength: float) -> StyleParameters:
    degrade = max(0, attempt)
    strength = max(0.0, min(1.0, effect_strength))
    if preset is StylePreset.CIRCUIT:
        base = StyleParameters(
            corner_radius_ratio=0.2,
            chamfer_ratio=0.22,
            fracture_density=0.3,
            connector_density=0.55,
            bleed_density=0.34,
            cutout_density=0.18,
            merge_density=0.28,
            vein_density=0.36,
            ornament_scale=0.85,
            effect_strength=strength,
            halo=True,
        )
    elif preset is StylePreset.MINIMAL:
        base = StyleParameters(
            corner_radius_ratio=0.08,
            chamfer_ratio=0.06,
            fracture_density=0.12,
            connector_density=0.15,
            bleed_density=0.1,
            cutout_density=0.06,
            merge_density=0.08,
            vein_density=0.1,
            ornament_scale=0.45,
            effect_strength=strength,
            halo=False,
        )
    else:
        base = StyleParameters(
            corner_radius_ratio=0.26,
            chamfer_ratio=0.28,
            fracture_density=0.38,
            connector_density=0.42,
            bleed_density=0.38,
            cutout_density=0.22,
            merge_density=0.26,
            vein_density=0.32,
            ornament_scale=0.95,
            effect_strength=strength,
            halo=True,
        )

    scalar = 0.35 + (strength * 0.95)
    return StyleParameters(
        corner_radius_ratio=max(0.0, (base.corner_radius_ratio * scalar) - (0.06 * degrade)),
        chamfer_ratio=max(0.0, (base.chamfer_ratio * scalar) - (0.05 * degrade)),
        fracture_density=max(0.0, (base.fracture_density * scalar) - (0.1 * degrade)),
        connector_density=max(0.0, (base.connector_density * scalar) - (0.14 * degrade)),
        bleed_density=max(0.0, (base.bleed_density * scalar) - (0.12 * degrade)),
        cutout_density=max(0.0, (base.cutout_density * scalar) - (0.08 * degrade)),
        merge_density=max(0.0, (base.merge_density * scalar) - (0.1 * degrade)),
        vein_density=max(0.0, (base.vein_density * scalar) - (0.09 * degrade)),
        ornament_scale=max(0.2, (base.ornament_scale * scalar) - (0.12 * degrade)),
        effect_strength=strength,
        halo=base.halo and degrade < 2,
        ornament_margin_modules=base.ornament_margin_modules + degrade,
    )
