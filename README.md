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
  --seed 42 ^
  --output-dir out ^
  --variant both
```
