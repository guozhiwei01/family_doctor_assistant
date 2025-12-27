from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.core.exceptions import SettingsNotInitializedError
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
    return get_capabilities(settings)
