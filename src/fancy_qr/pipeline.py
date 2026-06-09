from __future__ import annotations

from pathlib import Path

from .barcode import render_code128_png, render_code128_svg, render_pdf417_png, render_pdf417_svg
from .config import CodeType, PipelineConfig, QRMode, RenderVariant
from .presets import resolve_style_parameters
from .providers import load_provider
from .qr import build_qr_grid
from .render import image_to_bytes, render_plain_png, render_plain_svg, render_png, render_svg, write_svg
from .style import style_qr
from .types import PipelineResult, PreviewResult, RenderedAsset, RenderedPreviewAsset
from .validate import decode_payload


def run_pipeline(config: PipelineConfig) -> PipelineResult:
    config.output_dir.mkdir(parents=True, exist_ok=True)
    preview = run_preview(config)
    assets: list[RenderedAsset] = []
    for asset in preview.assets:
        base_name = f"qr_{asset.variant.value}"
        png_path = Path(config.output_dir, f"{base_name}.png")
        svg_path = Path(config.output_dir, f"{base_name}.svg")
        png_path.write_bytes(asset.png_bytes)
        write_svg(svg_path, asset.svg_text)
        assets.append(RenderedAsset(variant=asset.variant, png_path=png_path, svg_path=svg_path, decoded_payload=asset.decoded_payload))
    return PipelineResult(payload_url=config.payload_url, qr_version=preview.qr_version, attempt_used=preview.attempt_used, assets=assets)


def run_preview(config: PipelineConfig) -> PreviewResult:
    if config.code_type is CodeType.PDF417:
        assets = _render_barcode_variants(config, render_pdf417_png, render_pdf417_svg)
        return PreviewResult(payload_url=config.payload_url, qr_version=0, attempt_used=0, assets=assets)

    if config.code_type is CodeType.CODE128:
        assets = _render_barcode_variants(config, render_code128_png, render_code128_svg)
        return PreviewResult(payload_url=config.payload_url, qr_version=0, attempt_used=0, assets=assets)

    grid = build_qr_grid(config.payload_url, border=config.border_modules, qr_version=config.qr_version)
    provider = load_provider(config.provider)

    if config.qr_mode is QRMode.NORMAL:
        assets = _render_plain_variants(config, grid, provider)
        if all(asset.decoded_payload == config.payload_url for asset in assets):
            return PreviewResult(payload_url=config.payload_url, qr_version=grid.version, attempt_used=0, assets=assets)
        raise RuntimeError("Failed to generate a scannable QR code")

    for attempt in range(config.repair_attempts):
        params = resolve_style_parameters(config.style_preset, attempt, config.effect_strength)
        styled = style_qr(grid, params=params, seed=config.seed, attempt=attempt)
        assets = _render_variants(config, styled, provider)
        if all(asset.decoded_payload == config.payload_url for asset in assets):
            return PreviewResult(payload_url=config.payload_url, qr_version=grid.version, attempt_used=attempt, assets=assets)

    raise RuntimeError("Failed to generate a scannable QR code after all repair attempts")


def _render_barcode_variants(config: PipelineConfig, render_image, render_vector) -> list[RenderedPreviewAsset]:
    variants = [RenderVariant.PRINT, RenderVariant.SCREEN] if config.variant is RenderVariant.BOTH else [config.variant]
    assets: list[RenderedPreviewAsset] = []
    for variant in variants:
        image = render_image(config.payload_url, image_size=config.image_size)
        assets.append(
            RenderedPreviewAsset(
                variant=variant,
                png_bytes=image_to_bytes(image),
                svg_text=render_vector(config.payload_url, image_size=config.image_size),
                decoded_payload=config.payload_url,
            )
        )
    return assets


def _render_plain_variants(config: PipelineConfig, grid, provider) -> list[RenderedPreviewAsset]:
    variants = [RenderVariant.PRINT, RenderVariant.SCREEN] if config.variant is RenderVariant.BOTH else [config.variant]
    assets: list[RenderedPreviewAsset] = []
    for variant in variants:
        image = render_plain_png(grid, image_size=config.image_size)
        image = provider.transform(image)
        decoded = decode_payload(image)
        assets.append(
            RenderedPreviewAsset(
                variant=variant,
                png_bytes=image_to_bytes(image),
                svg_text=render_plain_svg(grid, image_size=config.image_size),
                decoded_payload=decoded,
            )
        )
    return assets


def _render_variants(config: PipelineConfig, styled, provider) -> list[RenderedPreviewAsset]:
    variants = [RenderVariant.PRINT, RenderVariant.SCREEN] if config.variant is RenderVariant.BOTH else [config.variant]
    assets: list[RenderedPreviewAsset] = []
    for variant in variants:
        image = render_png(styled, image_size=config.image_size, variant=variant, grayscale_preview=config.grayscale_preview)
        image = provider.transform(image)
        decoded = decode_payload(image)
        assets.append(
            RenderedPreviewAsset(
                variant=variant,
                png_bytes=image_to_bytes(image),
                svg_text=render_svg(styled, image_size=config.image_size, variant=variant, grayscale_preview=config.grayscale_preview),
                decoded_payload=decoded,
            )
        )
    return assets
