# Futuristic QR Pipeline

`fancy-qr` generates futuristic-looking QR codes that remain scannable and laser-marker-safe.

## Features

- Deterministic QR generation with seeded styling
- Protected QR masking to preserve critical scan structures
- Print-safe and screen-preview render variants
- Automated decode validation with a repair ladder
- PNG and SVG exports
- Optional plugin hook for future AI stylization providers

## Quick start

```bash
uv sync
uv run fancy-qr --payload-url https://example.com --output-dir out --variant both
```

## Example

```bash
uv run fancy-qr ^
  --payload-url https://example.com ^
  --style-preset futuristic ^
  --qr-version 5 ^
  --effect-strength 0.82 ^
  --grayscale-preview ^
  --seed 42 ^
  --output-dir out ^
  --variant both
```

Leave `--qr-version` out for automatic sizing, or set it to `1..40` to force a less dense or more dense QR. If the selected version is too small for the URL, the pipeline stops with a warning and suggests the minimum larger version.
Use `--grayscale-preview` if you want the screen render to add richer monochrome/isometric shading while keeping the print render laser-safe.

## UI Lab

```bash
uv run fancy-qr-ui
```

Then open `http://127.0.0.1:8000` to tune parameters and see live validated previews.
