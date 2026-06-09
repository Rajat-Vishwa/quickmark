from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class RenderVariant(str, Enum):
    PRINT = "print"
    SCREEN = "screen"
    BOTH = "both"


class CodeType(str, Enum):
    QR = "qr"
    PDF417 = "pdf417"
    CODE128 = "code128"


class QRMode(str, Enum):
    NORMAL = "normal"
    STYLED = "styled"


class StylePreset(str, Enum):
    FUTURISTIC = "futuristic"
    CIRCUIT = "circuit"
    MINIMAL = "minimal"


@dataclass(slots=True)
class StyleParameters:
    corner_radius_ratio: float
    chamfer_ratio: float
    fracture_density: float
    connector_density: float
    bleed_density: float
    cutout_density: float
    merge_density: float
    vein_density: float
    ornament_scale: float
    effect_strength: float
    halo: bool
    ornament_margin_modules: int = 2


@dataclass(slots=True)
class ProviderConfig:
    enabled: bool = False
    provider_name: str | None = None
    raw_config: str | None = None


@dataclass(slots=True)
class PipelineConfig:
    payload_url: str
    output_dir: Path
    code_type: CodeType = CodeType.QR
    qr_mode: QRMode = QRMode.STYLED
    style_preset: StylePreset = StylePreset.FUTURISTIC
    qr_version: int | None = None
    seed: int = 7
    variant: RenderVariant = RenderVariant.BOTH
    image_size: int = 1400
    repair_attempts: int = 4
    effect_strength: float = 0.68
    grayscale_preview: bool = False
    border_modules: int = 4
    module_pitch: int = 20
    provider: ProviderConfig = field(default_factory=ProviderConfig)

    def __post_init__(self) -> None:
        if not self.payload_url.strip():
            raise ValueError("payload text is required")
        if self.image_size < 256:
            raise ValueError("image_size must be at least 256")
        if self.repair_attempts < 1:
            raise ValueError("repair_attempts must be at least 1")
        if not 0.0 <= self.effect_strength <= 1.0:
            raise ValueError("effect_strength must be between 0.0 and 1.0")
        if self.qr_version is not None and not 1 <= self.qr_version <= 40:
            raise ValueError("qr_version must be between 1 and 40")
