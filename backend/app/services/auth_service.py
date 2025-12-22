from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime

from app.config import Settings
from app.services import db
from app.services.auth_tokens import create_token


def _hash_password(password: str, *, salt: bytes | None = None) -> tuple[str, str]:
    if salt is None:
        salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return salt.hex(), digest.hex()


@dataclass(frozen=True)
class UserRecord:
    phone: str
    salt_hex: str
    password_hash_hex: str
    created_at: datetime


def register_user(settings: Settings, phone: str, password: str) -> UserRecord:
    if db.get_user(settings, phone=phone) is not None:
        raise ValueError("Phone already registered.")
    salt_hex, hash_hex = _hash_password(password)
    created_at = db.create_user(
        settings,
        phone=phone,
        salt_hex=salt_hex,
        password_hash_hex=hash_hex,
    )
    return UserRecord(
        phone=phone,
        salt_hex=salt_hex,
        password_hash_hex=hash_hex,
        created_at=created_at,
    )


def verify_login(settings: Settings, phone: str, password: str) -> bool:
    record = db.get_user(settings, phone=phone)
    if record is None:
        return False
    salt = bytes.fromhex(record["salt_hex"])
    _, hash_hex = _hash_password(password, salt=salt)
    return hmac.compare_digest(hash_hex, record["password_hash_hex"])


def create_session_token(settings: Settings, phone: str) -> str:
    return create_token(settings, phone=phone)
