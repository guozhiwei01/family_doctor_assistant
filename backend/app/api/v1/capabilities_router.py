from __future__ import annotations

import json

from fastapi import APIRouter, Request

from backend.app.core.exceptions import SettingsNotInitializedError
from backend.app.core.telemetry import add_span_event, set_span_attributes
from backend.app.services.model_capabilities import get_capabilities

router = APIRouter(prefix="/capabilities", tags=["capabilities"])


def _require_settings(request: Request):
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        raise SettingsNotInitializedError("Settings not initialized")
    return settings


@router.get("")
async def capabilities(request: Request) -> dict:
    settings = _require_settings(request)
    result = get_capabilities(settings)

    # 记录响应内容
    providers = list(result.get("providers", {}).keys())
    models_count = sum(len(m) for m in result.get("models", {}).values())

    set_span_attributes({
        "app.capabilities.providers": ", ".join(providers),
        "app.capabilities.models_count": models_count,
    })
    add_span_event("capabilities.response", {
        "providers": providers,
        "models_count": models_count,
        "response_body": json.dumps(result, ensure_ascii=False),
    })

    return result
