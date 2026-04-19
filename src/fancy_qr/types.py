from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .config import RenderVariant, StyleParameters


@dataclass(slots=True)
class QRGrid:
    matrix: list[list[bool]]
    protected: list[list[bool]]
    size: int
    border: int


@dataclass(slots=True)
class StyledModule:
    row: int
    col: int
    active: bool
    protected: bool
    radius_ratio: float
    notch_top: bool = False
    notch_right: bool = False
    notch_bottom: bool = False
    notch_left: bool = False
    connector_right: bool = False
    connector_down: bool = False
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
class PipelineResult:
    payload_url: str
    attempt_used: int
    assets: list[RenderedAsset] = field(default_factory=list)
