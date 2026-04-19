from __future__ import annotations

from pathlib import Path

from .config import PipelineConfig, RenderVariant
from .presets import resolve_style_parameters
from .providers import load_provider
from .qr import build_qr_grid
from .render import render_png, render_svg, write_png, write_svg
from .style import style_qr
from .types import PipelineResult, RenderedAsset
from .validate import decode_payload


def run_pipeline(config: PipelineConfig) -> PipelineResult:
    config.output_dir.mkdir(parents=True, exist_ok=True)
    grid = build_qr_grid(config.payload_url, border=config.border_modules)
    provider = load_provider(config.provider)

    for attempt in range(config.repair_attempts):
        params = resolve_style_parameters(config.style_preset, attempt)
        styled = style_qr(grid, params=params, seed=config.seed, attempt=attempt)
        assets = _render_variants(config, styled, provider)
        if all(asset.decoded_payload == config.payload_url for asset in assets):
            return PipelineResult(payload_url=config.payload_url, attempt_used=attempt, assets=assets)

    raise RuntimeError("Failed to generate a scannable QR code after all repair attempts")


def _render_variants(config: PipelineConfig, styled, provider) -> list[RenderedAsset]:
    variants = [RenderVariant.PRINT, RenderVariant.SCREEN] if config.variant is RenderVariant.BOTH else [config.variant]
    assets: list[RenderedAsset] = []
    for variant in variants:
        image = render_png(styled, image_size=config.image_size, variant=variant)
        image = provider.transform(image)
        decoded = decode_payload(image)
        base_name = f"qr_{variant.value}"
        png_path = Path(config.output_dir, f"{base_name}.png")
        svg_path = Path(config.output_dir, f"{base_name}.svg")
        write_png(png_path, image)
        write_svg(svg_path, render_svg(styled, image_size=config.image_size, variant=variant))
        assets.append(RenderedAsset(variant=variant, png_path=png_path, svg_path=svg_path, decoded_payload=decoded))
    return assets
