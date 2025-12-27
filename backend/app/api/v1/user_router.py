from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from backend.app.core.exceptions import SettingsNotInitializedError
from backend.app.models.schema.user import LoginRequest, LoginResponse, RegisterRequest, RegisterResponse
from backend.app.services.user_service import create_session_token, register_user, verify_login


def _require_settings(request: Request):
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        raise SettingsNotInitializedError("Settings not initialized")
    return settings


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=RegisterResponse)
async def register(payload: RegisterRequest, request: Request) -> RegisterResponse:
    settings = _require_settings(request)
    try:
        record = register_user(settings, payload.phone, payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RegisterResponse(phone=record.phone, created_at=record.created_at)


@router.post("/login", response_model=LoginResponse)
async def login(payload: LoginRequest, request: Request) -> LoginResponse:
    settings = _require_settings(request)
    if not verify_login(settings, payload.phone, payload.password):
        raise HTTPException(status_code=401, detail="Invalid phone or password.")
    return LoginResponse(
        phone=payload.phone,
        access_token=create_session_token(settings, payload.phone),
        expires_in=settings.auth_token_ttl_seconds,
    )
