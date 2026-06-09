from pathlib import Path
import shutil
import uuid

from PIL import Image

from fancy_qr.config import CodeType, PipelineConfig, ProviderConfig, RenderVariant
from fancy_qr.pipeline import run_pipeline
from fancy_qr.providers import DisabledProvider, StylizationProvider, load_provider


def scratch_dir(name: str) -> Path:
    root = Path(".test-artifacts")
    root.mkdir(exist_ok=True)
    path = root / f"{name}_{uuid.uuid4().hex[:8]}"
    path.mkdir()
    return path


def used_gray_values(image_path: Path) -> set[int]:
    histogram = Image.open(image_path).convert("L").histogram()
    return {value for value, count in enumerate(histogram) if count}


def test_pipeline_exports_both_variants() -> None:
    tmp_path = scratch_dir("exports")
    result = run_pipeline(
        PipelineConfig(
            payload_url="https://example.com",
            output_dir=tmp_path,
            variant=RenderVariant.BOTH,
            seed=21,
        )
    )
    assert len(result.assets) == 2
    assert result.qr_version >= 1
    assert all(asset.png_path.exists() for asset in result.assets)
    assert all(asset.svg_path.exists() for asset in result.assets)
    shutil.rmtree(tmp_path)


def test_pipeline_validates_multiple_payload_lengths() -> None:
    tmp_path = scratch_dir("lengths")
    for idx, payload in enumerate(
        [
            "https://a.co/x",
            "https://example.com/really/long/path?utm_source=qr&campaign=future&id=1234567890",
        ]
    ):
        result = run_pipeline(
            PipelineConfig(
                payload_url=payload,
                output_dir=tmp_path / f"case_{idx}",
                variant=RenderVariant.PRINT,
                seed=idx + 3,
            )
        )
        assert result.assets[0].decoded_payload == payload
        assert result.qr_version >= 1
    shutil.rmtree(tmp_path)


def test_pipeline_exports_pdf417_barcode() -> None:
    tmp_path = scratch_dir("pdf417")
    result = run_pipeline(
        PipelineConfig(
            payload_url="Driver license sample text",
            output_dir=tmp_path,
            code_type=CodeType.PDF417,
            variant=RenderVariant.SCREEN,
            image_size=768,
        )
    )
    assert result.qr_version == 0
    assert len(result.assets) == 1
    assert result.assets[0].decoded_payload == "Driver license sample text"
    assert result.assets[0].png_path.exists()
    assert result.assets[0].svg_path.exists()
    shutil.rmtree(tmp_path)


def test_pipeline_exports_code128_barcode() -> None:
    tmp_path = scratch_dir("code128")
    result = run_pipeline(
        PipelineConfig(
            payload_url="INV-10029-A",
            output_dir=tmp_path,
            code_type=CodeType.CODE128,
            variant=RenderVariant.SCREEN,
            image_size=768,
        )
    )
    assert result.qr_version == 0
    assert len(result.assets) == 1
    assert result.assets[0].decoded_payload == "INV-10029-A"
    assert result.assets[0].png_path.exists()
    assert result.assets[0].svg_path.exists()
    shutil.rmtree(tmp_path)


def test_screen_variant_has_extra_tones_while_print_stays_binary() -> None:
    tmp_path = scratch_dir("tones")
    result = run_pipeline(
        PipelineConfig(
            payload_url="https://example.com",
            output_dir=tmp_path,
            variant=RenderVariant.BOTH,
        )
    )
    assets = {asset.variant.value: asset for asset in result.assets}
    print_pixels = used_gray_values(assets["print"].png_path)
    screen_pixels = used_gray_values(assets["screen"].png_path)
    assert print_pixels <= {0, 255}
    assert len(screen_pixels) > 2
    shutil.rmtree(tmp_path)


def test_retry_path_falls_back_when_first_decode_fails(monkeypatch) -> None:
    import fancy_qr.pipeline as pipeline_module

    calls = {"count": 0}
    real_decode = pipeline_module.decode_payload

    def flaky_decode(image):
        calls["count"] += 1
        if calls["count"] == 1:
            return None
        return real_decode(image)

    monkeypatch.setattr(pipeline_module, "decode_payload", flaky_decode)
    tmp_path = scratch_dir("retry")
    result = run_pipeline(
        PipelineConfig(
            payload_url="https://example.com",
            output_dir=tmp_path,
            variant=RenderVariant.PRINT,
            repair_attempts=3,
        )
    )
    assert result.attempt_used >= 1
    shutil.rmtree(tmp_path)


def test_provider_loader_defaults_to_disabled() -> None:
    provider = load_provider(ProviderConfig())
    assert isinstance(provider, DisabledProvider)


def test_provider_loader_accepts_plugin(monkeypatch) -> None:
    tmp_path = scratch_dir("provider")
    module_path = tmp_path / "plugin_provider.py"
    module_path.write_text(
        "from fancy_qr.providers import StylizationProvider\n"
        "class DemoProvider(StylizationProvider):\n"
        "    def transform(self, image):\n"
        "        return image\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    provider = load_provider(ProviderConfig(enabled=True, raw_config="plugin_provider:DemoProvider"))
    assert isinstance(provider, StylizationProvider)
    shutil.rmtree(tmp_path)
