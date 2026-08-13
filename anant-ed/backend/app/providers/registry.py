"""One registry, one config line. Nothing outside this file constructs a
provider, and nothing anywhere imports gemini/local/mock directly."""

from __future__ import annotations

from app.core.config import get_settings
from app.providers.base import Provider

_instance: Provider | None = None
_instance_name: str | None = None


def get_provider() -> Provider:
    global _instance, _instance_name
    name = get_settings().MODEL_PROVIDER.lower()
    if _instance is not None and _instance_name == name:
        return _instance

    if name == "gemini":
        from app.providers.gemini import GeminiProvider
        _instance = GeminiProvider()
    elif name == "local":
        from app.providers.local import LocalProvider
        _instance = LocalProvider()
    else:
        from app.providers.mock import MockProvider
        _instance = MockProvider()
    _instance_name = name
    return _instance


def reset_provider() -> None:
    global _instance, _instance_name
    _instance = None
    _instance_name = None
