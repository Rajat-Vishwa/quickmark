from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .config import RenderVariant, StyleParameters


@dataclass(slots=True)
class QRGrid:
    matrix: list[list[bool]]
    protected: list[list[bool]]
    size: int
    version: int
    border: int


@dataclass(slots=True)
class StyledModule:
    row: int
    col: int
    active: bool
    protected: bool
    radius_ratio: float
    chamfer_ratio: float = 0.0
    span_w: int = 1
    span_h: int = 1
    skip_render: bool = False
    chamfer_tl: bool = False
    chamfer_tr: bool = False
    chamfer_br: bool = False
    chamfer_bl: bool = False
    notch_top: bool = False
    notch_right: bool = False
    notch_bottom: bool = False
    notch_left: bool = False
    connector_right: bool = False
    connector_down: bool = False
    bleed_right: bool = False
    bleed_down: bool = False
    vein_horizontal: bool = False
    vein_vertical: bool = False
    ornament: str | None = None


@dataclass(slots=True)
class StyledQR:
    modules: list[StyledModule]
    size: int
    border: int
    style: StyleParameters
    attempt: int


@dataclass(slots=True)
class RenderedAsset:
    variant: RenderVariant
    png_path: Path
    svg_path: Path
    decoded_payload: str | None


@dataclass(slots=True)
class RenderedPreviewAsset:
    variant: RenderVariant
    png_bytes: bytes
    svg_text: str
    decoded_payload: str | None


@dataclass(slots=True)
class PipelineResult:
    payload_url: str
    qr_version: int
    attempt_used: int
    assets: list[RenderedAsset] = field(default_factory=list)


@dataclass(slots=True)
class PreviewResult:
    payload_url: str
    qr_version: int
    attempt_used: int
    assets: list[RenderedPreviewAsset] = field(default_factory=list)
