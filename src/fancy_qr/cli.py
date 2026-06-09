from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import CodeType, PipelineConfig, ProviderConfig, QRMode, RenderVariant, StylePreset
from .errors import QRVersionSelectionError
from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate scannable QR codes.")
    parser.add_argument("--payload-url", required=True, help="Text to encode. URLs, plain text, and other QR payloads are accepted.")
    parser.add_argument("--code-type", choices=[item.value for item in CodeType], default=CodeType.QR.value)
    parser.add_argument("--qr-mode", choices=[item.value for item in QRMode], default=QRMode.STYLED.value)
    parser.add_argument("--style-preset", choices=[item.value for item in StylePreset], default=StylePreset.FUTURISTIC.value)
    parser.add_argument("--qr-version", type=int, help="Optional fixed QR version between 1 and 40. Omit for automatic sizing.")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--variant", choices=[item.value for item in RenderVariant], default=RenderVariant.BOTH.value)
    parser.add_argument("--size", type=int, default=1400)
    parser.add_argument("--repair-attempts", type=int, default=4)
    parser.add_argument("--effect-strength", type=float, default=0.68)
    parser.add_argument("--grayscale-preview", action="store_true", help="Enable richer grayscale shading for screen previews.")
    parser.add_argument("--provider-config")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    config = PipelineConfig(
        payload_url=args.payload_url,
        output_dir=args.output_dir,
        code_type=CodeType(args.code_type),
        qr_mode=QRMode(args.qr_mode),
        style_preset=StylePreset(args.style_preset),
        qr_version=args.qr_version,
        seed=args.seed,
        variant=RenderVariant(args.variant),
        image_size=args.size,
        repair_attempts=args.repair_attempts,
        effect_strength=args.effect_strength,
        grayscale_preview=args.grayscale_preview,
        provider=ProviderConfig(enabled=bool(args.provider_config), raw_config=args.provider_config),
    )
    try:
        result = run_pipeline(config)
    except QRVersionSelectionError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2) from exc
    for asset in result.assets:
        print(
            f"{asset.variant.value}: {asset.png_path} {asset.svg_path} "
            f"decoded={asset.decoded_payload == result.payload_url} code_version={result.qr_version or 'n/a'}"
        )


if __name__ == "__main__":
    main()
