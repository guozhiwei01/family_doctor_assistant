from __future__ import annotations

from fastapi import HTTPException, Request

from backend.app.core.exceptions import SettingsNotInitializedError
from backend.app.services.auth_tokens import verify_token


def require_auth_phone(request: Request) -> str:
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        raise SettingsNotInitializedError("Settings not initialized")

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token.")

    token = auth_header[len("Bearer ") :].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Missing bearer token.")

    try:
        return verify_token(settings, token=token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
