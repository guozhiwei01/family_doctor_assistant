from __future__ import annotations

from datetime import datetime
from typing import Any
from typing import Protocol


class UserRepositoryProtocol(Protocol):
    def create_user(self, *, phone: str, salt_hex: str, password_hash_hex: str) -> datetime: ...

    def get_user(self, *, phone: str) -> dict[str, Any] | None: ...


class ChatRepositoryProtocol(Protocol):
    def insert_chat(
        self,
        *,
        phone: str | None,
        session_id: str | None,
        user_message: str,
        assistant_message: str,
        model: str | None,
        provider: str | None,
        status: str = "completed",
    ) -> None: ...

    def list_chats(
        self,
        *,
        phone: str,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]: ...

    def list_session_chats(
        self,
        *,
        phone: str,
        session_id: str,
        limit: int = 20,
        include_cancelled: bool = False,
    ) -> list[dict[str, Any]]: ...
