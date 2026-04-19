from __future__ import annotations

from .config import StyleParameters, StylePreset


def resolve_style_parameters(preset: StylePreset, attempt: int) -> StyleParameters:
    degrade = max(0, attempt)
    if preset is StylePreset.CIRCUIT:
        base = StyleParameters(
            corner_radius_ratio=0.2,
            fracture_density=0.3,
            connector_density=0.55,
            cutout_density=0.18,
            halo=True,
        )
    elif preset is StylePreset.MINIMAL:
        base = StyleParameters(
            corner_radius_ratio=0.08,
            fracture_density=0.12,
            connector_density=0.15,
            cutout_density=0.06,
            halo=False,
        )
    else:
        base = StyleParameters(
            corner_radius_ratio=0.26,
            fracture_density=0.38,
            connector_density=0.42,
            cutout_density=0.22,
            halo=True,
        )

    return StyleParameters(
        corner_radius_ratio=max(0.0, base.corner_radius_ratio - (0.06 * degrade)),
        fracture_density=max(0.0, base.fracture_density - (0.1 * degrade)),
        connector_density=max(0.0, base.connector_density - (0.14 * degrade)),
        cutout_density=max(0.0, base.cutout_density - (0.08 * degrade)),
        halo=base.halo and degrade < 2,
        ornament_margin_modules=base.ornament_margin_modules + degrade,
    )
