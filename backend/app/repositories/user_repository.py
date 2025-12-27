from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlmodel import Session, select

from backend.app.core.config import Settings
from backend.app.core.database import get_engine
from backend.app.models.orm.user import User


class UserRepository:
    def __init__(self, settings: Settings):
        self._settings = settings

    def create_user(self, *, phone: str, salt_hex: str, password_hash_hex: str) -> datetime:
        created_at = datetime.now(timezone.utc)
        user = User(
            phone=phone,
            salt_hex=salt_hex,
            password_hash_hex=password_hash_hex,
            created_at=created_at.isoformat(),
        )
        with Session(get_engine(self._settings)) as session:
            session.add(user)
            session.commit()
        return created_at

    def get_user(self, *, phone: str) -> dict[str, Any] | None:
        with Session(get_engine(self._settings)) as session:
            statement = select(User).where(User.phone == phone)
            user = session.exec(statement).first()
            if user is None:
                return None
            return user.model_dump()
