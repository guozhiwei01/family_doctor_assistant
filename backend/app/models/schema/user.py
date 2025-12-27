from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    phone: str = Field(..., min_length=3, description="User phone number.")
    password: str = Field(..., min_length=6, description="User password.")


class RegisterResponse(BaseModel):
    phone: str
    created_at: datetime


class LoginRequest(BaseModel):
    phone: str = Field(..., min_length=3, description="User phone number.")
    password: str = Field(..., min_length=6, description="User password.")


class LoginResponse(BaseModel):
    phone: str
    access_token: str
    token_type: str = "bearer"
    expires_in: int
