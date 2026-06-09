# QR Generator

`fancy-qr` generates QR codes, PDF417 2D barcodes, and Code 128 1D barcodes for URLs, plain text, Wi-Fi strings, contact cards, and other payloads.

## Features

- Standard QR generation
- PDF417 2D barcode generation
- Code 128 1D barcode generation
- Optional deterministic QR styling with seeded effects
- Protected QR masking to preserve critical scan structures
- Print-safe and screen-preview render variants
- Automated decode validation with a repair ladder
- PNG and SVG exports
- Optional plugin hook for future AI stylization providers

## Quick start

```bash
uv sync
uv run fancy-qr --payload-url "Hello from QR Generator" --qr-mode normal --output-dir out --variant screen
```

For a PDF417 2D barcode:

```bash
uv run fancy-qr --payload-url "PDF417 sample text" --code-type pdf417 --output-dir out --variant screen
```

For a Code 128 1D barcode:

```bash
uv run fancy-qr --payload-url "INV-10029-A" --code-type code128 --output-dir out --variant screen
```

## Example

```bash
uv run fancy-qr ^
  --payload-url https://example.com ^
  --qr-mode styled ^
  --style-preset futuristic ^
  --qr-version 5 ^
  --effect-strength 0.82 ^
  --grayscale-preview ^
  --seed 42 ^
  --output-dir out ^
  --variant both
```

Leave `--qr-version` out for automatic sizing, or set it to `1..40` to force a less dense or more dense QR. If the selected version is too small for the text, the pipeline stops with a warning and suggests the minimum larger version.
Use `--grayscale-preview` if you want the screen render to add richer monochrome/isometric shading while keeping the print render laser-safe.

## UI Lab

```bash
uv run fancy-qr-ui
```

Then open `http://127.0.0.1:8000` to tune parameters and see live validated previews.
