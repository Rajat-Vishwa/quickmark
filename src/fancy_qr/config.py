from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class RenderVariant(str, Enum):
    PRINT = "print"
    SCREEN = "screen"
    BOTH = "both"


class StylePreset(str, Enum):
    FUTURISTIC = "futuristic"
    CIRCUIT = "circuit"
    MINIMAL = "minimal"


@dataclass(slots=True)
class StyleParameters:
    corner_radius_ratio: float
    fracture_density: float
    connector_density: float
    cutout_density: float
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
    style_preset: StylePreset = StylePreset.FUTURISTIC
    seed: int = 7
    variant: RenderVariant = RenderVariant.BOTH
    image_size: int = 1400
    repair_attempts: int = 4
    border_modules: int = 4
    module_pitch: int = 20
    provider: ProviderConfig = field(default_factory=ProviderConfig)

    def __post_init__(self) -> None:
        if not self.payload_url.startswith(("http://", "https://")):
            raise ValueError("payload_url must start with http:// or https://")
        if self.image_size < 256:
            raise ValueError("image_size must be at least 256")
        if self.repair_attempts < 1:
            raise ValueError("repair_attempts must be at least 1")
