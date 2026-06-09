from fancy_qr.web import app


def test_web_generate_returns_preview_payload() -> None:
    client = app.test_client()
    response = client.post(
        "/api/generate",
        json={
            "payload_url": "https://example.com/ui",
            "style_preset": "futuristic",
            "variant": "both",
            "effect_strength": 0.72,
            "seed": 14,
            "size": 1024,
            "repair_attempts": 4,
            "qr_version": None,
        },
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["qr_version"] >= 1
    assert len(payload["assets"]) == 2
    assert payload["assets"][0]["png_data_url"].startswith("data:image/png;base64,")


def test_web_generate_accepts_plain_text_and_normal_mode() -> None:
    client = app.test_client()
    response = client.post(
        "/api/generate",
        json={
            "payload_text": "wifi:T:WPA;S:Office;P:not-a-url;;",
            "qr_mode": "normal",
            "variant": "screen",
            "size": 768,
        },
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["payload_text"] == "wifi:T:WPA;S:Office;P:not-a-url;;"
    assert len(payload["assets"]) == 1
    assert payload["assets"][0]["decoded"]


def test_web_generate_pdf417_barcode() -> None:
    client = app.test_client()
    response = client.post(
        "/api/generate",
        json={
            "payload_text": "PDF417 2D barcode sample",
            "code_type": "pdf417",
            "variant": "screen",
            "size": 768,
        },
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["code_type"] == "pdf417"
    assert payload["qr_version"] == 0
    assert len(payload["assets"]) == 1
    assert payload["assets"][0]["png_data_url"].startswith("data:image/png;base64,")
    assert payload["assets"][0]["svg_data_url"].startswith("data:image/svg+xml;base64,")


def test_web_generate_code128_barcode() -> None:
    client = app.test_client()
    response = client.post(
        "/api/generate",
        json={
            "payload_text": "INV-10029-A",
            "code_type": "code128",
            "variant": "screen",
            "size": 768,
        },
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["code_type"] == "code128"
    assert payload["qr_version"] == 0
    assert len(payload["assets"]) == 1
    assert payload["assets"][0]["png_data_url"].startswith("data:image/png;base64,")
    assert payload["assets"][0]["svg_data_url"].startswith("data:image/svg+xml;base64,")


def test_web_generate_rejects_too_small_fixed_version() -> None:
    client = app.test_client()
    response = client.post(
        "/api/generate",
        json={
            "payload_url": "https://example.com/really/long/path?utm_source=qr&campaign=future&id=1234567890",
            "qr_version": 1,
        },
    )
    assert response.status_code == 400
    payload = response.get_json()
    assert payload["proposed_version"] is not None
