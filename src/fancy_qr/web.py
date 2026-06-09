from __future__ import annotations

import base64
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from .config import CodeType, PipelineConfig, ProviderConfig, QRMode, RenderVariant, StylePreset
from .errors import QRVersionSelectionError
from .pipeline import run_preview


APP_ROOT = Path(__file__).resolve().parent
app = Flask(__name__, template_folder=str(APP_ROOT / "web_templates"), static_folder=str(APP_ROOT / "web_static"))


@app.get("/")
def index():
    return render_template(
        "index.html",
        code_types=[code_type.value for code_type in CodeType],
        presets=[preset.value for preset in StylePreset],
        qr_modes=[mode.value for mode in QRMode],
        variants=[variant.value for variant in RenderVariant],
    )


@app.post("/api/generate")
def generate():
    payload = request.get_json(force=True)
    try:
        payload_text = payload.get("payload_text", payload.get("payload_url", ""))
        config = PipelineConfig(
            payload_url=payload_text,
            output_dir=Path(".ui-preview"),
            code_type=CodeType(payload.get("code_type", CodeType.QR.value)),
            qr_mode=QRMode(payload.get("qr_mode", QRMode.NORMAL.value)),
            style_preset=StylePreset(payload.get("style_preset", StylePreset.FUTURISTIC.value)),
            qr_version=payload.get("qr_version"),
            seed=int(payload.get("seed", 7)),
            variant=RenderVariant(payload.get("variant", RenderVariant.BOTH.value)),
            image_size=int(payload.get("size", 1400)),
            repair_attempts=int(payload.get("repair_attempts", 4)),
            effect_strength=float(payload.get("effect_strength", 0.68)),
            grayscale_preview=bool(payload.get("grayscale_preview", False)),
            provider=ProviderConfig(),
        )
        result = run_preview(config)
    except QRVersionSelectionError as exc:
        return jsonify({"error": str(exc), "proposed_version": exc.proposed_version}), 400
    except (KeyError, TypeError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 422

    assets = []
    for asset in result.assets:
        assets.append(
            {
                "variant": asset.variant.value,
                "decoded": asset.decoded_payload == result.payload_url,
                "png_data_url": "data:image/png;base64," + base64.b64encode(asset.png_bytes).decode("ascii"),
                "svg_data_url": "data:image/svg+xml;base64," + base64.b64encode(asset.svg_text.encode("utf-8")).decode("ascii"),
            }
        )

    return jsonify(
        {
            "payload_text": result.payload_url,
            "payload_url": result.payload_url,
            "code_type": config.code_type.value,
            "qr_version": result.qr_version,
            "attempt_used": result.attempt_used,
            "assets": assets,
        }
    )


def main() -> None:
    app.run(host="127.0.0.1", port=8000, debug=False)
