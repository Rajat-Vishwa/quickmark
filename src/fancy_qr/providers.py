from __future__ import annotations

from abc import ABC, abstractmethod
from importlib import import_module

from PIL import Image

from .config import ProviderConfig


class StylizationProvider(ABC):
    @abstractmethod
    def transform(self, image: Image.Image) -> Image.Image:
        """Return a transformed candidate image."""


class DisabledProvider(StylizationProvider):
    def transform(self, image: Image.Image) -> Image.Image:
        return image


def load_provider(config: ProviderConfig) -> StylizationProvider:
    if not config.enabled or not config.raw_config:
        return DisabledProvider()
    module_name, _, class_name = config.raw_config.partition(":")
    if not module_name or not class_name:
        raise ValueError("provider_config must use the form 'module.path:ClassName'")
    module = import_module(module_name)
    provider_cls = getattr(module, class_name)
    provider = provider_cls()
    if not isinstance(provider, StylizationProvider):
        raise TypeError("provider must inherit from StylizationProvider")
    return provider
