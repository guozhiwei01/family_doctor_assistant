from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime

from backend.app.core.config import Settings
from backend.app.repositories import UserRepositoryProtocol, user_repository
from backend.app.services.auth_tokens import create_token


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


class UserService:
    def __init__(self, repo: UserRepositoryProtocol, settings: Settings) -> None:
        self._repo = repo
        self._settings = settings

    def register_user(self, phone: str, password: str) -> UserRecord:
        if self._repo.get_user(phone=phone) is not None:
            raise ValueError("Phone already registered.")
        salt_hex, hash_hex = _hash_password(password)
        created_at = self._repo.create_user(phone=phone, salt_hex=salt_hex, password_hash_hex=hash_hex)
        return UserRecord(
            phone=phone,
            salt_hex=salt_hex,
            password_hash_hex=hash_hex,
            created_at=created_at,
        )

    def verify_login(self, phone: str, password: str) -> bool:
        record = self._repo.get_user(phone=phone)
        if record is None:
            return False
        salt = bytes.fromhex(record["salt_hex"])
        _, hash_hex = _hash_password(password, salt=salt)
        return hmac.compare_digest(hash_hex, record["password_hash_hex"])

    def create_session_token(self, phone: str) -> str:
        return create_token(self._settings, phone=phone)


def _service(settings: Settings) -> UserService:
    return UserService(user_repository(settings), settings)


def register_user(settings: Settings, phone: str, password: str) -> UserRecord:
    return _service(settings).register_user(phone, password)


def verify_login(settings: Settings, phone: str, password: str) -> bool:
    return _service(settings).verify_login(phone, password)


def create_session_token(settings: Settings, phone: str) -> str:
    return _service(settings).create_session_token(phone)
