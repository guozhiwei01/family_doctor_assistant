from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from backend.app.core.config import Settings


def _default_capabilities() -> dict[str, Any]:
    return {
        "providers": {
            "gemini": {"supports_images": True},
            "lmstudio": {"supports_images": False},
            "openai": {"supports_images": False},
        },
        "models": {},
    }


def _merge_defaults(data: dict[str, Any]) -> dict[str, Any]:
    defaults = _default_capabilities()
    merged = {
        "providers": defaults["providers"],
        "models": defaults["models"],
    }
    merged["providers"].update(data.get("providers", {}) if isinstance(data.get("providers"), dict) else {})
    merged["models"].update(data.get("models", {}) if isinstance(data.get("models"), dict) else {})
    return merged


def _read_capabilities(path: Path) -> dict[str, Any]:
    if not path.exists():
        return _default_capabilities()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return _default_capabilities()
    if not isinstance(payload, dict):
        return _default_capabilities()
    return _merge_defaults(payload)


@lru_cache(maxsize=1)
def _load_capabilities(path_str: str) -> dict[str, Any]:
    return _read_capabilities(Path(path_str))


def get_capabilities(settings: Settings) -> dict[str, Any]:
    return _load_capabilities(str(settings.model_capabilities_path))


def supports_images(*, provider: str, model: str | None, settings: Settings) -> bool:
    data = _load_capabilities(str(settings.model_capabilities_path))
    provider_key = provider.lower()

    if model:
        model_caps = data.get("models", {}).get(provider_key, {})
        if isinstance(model_caps, dict):
            model_entry = model_caps.get(model)
            if isinstance(model_entry, dict) and "supports_images" in model_entry:
                return bool(model_entry["supports_images"])

    provider_caps = data.get("providers", {}).get(provider_key, {})
    if isinstance(provider_caps, dict) and "supports_images" in provider_caps:
        return bool(provider_caps["supports_images"])

    return provider_key == "gemini"
