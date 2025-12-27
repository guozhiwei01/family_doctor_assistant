from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlmodel import Session, select

from backend.app.core.config import Settings
from backend.app.core.database import get_engine
from backend.app.models.orm.chat import Chat


class ChatRepository:
    def __init__(self, settings: Settings):
        self._settings = settings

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
    ) -> None:
        created_at = datetime.now(timezone.utc).isoformat()
        chat = Chat(
            phone=phone,
            session_id=session_id,
            user_message=user_message,
            assistant_message=assistant_message,
            model=model,
            provider=provider,
            status=status,
            created_at=created_at,
        )
        with Session(get_engine(self._settings)) as session:
            session.add(chat)
            session.commit()

    def list_chats(
        self,
        *,
        phone: str,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        with Session(get_engine(self._settings)) as session:
            statement = (
                select(Chat)
                .where(Chat.phone == phone)
                .order_by(Chat.id.desc())
                .limit(limit)
                .offset(offset)
            )
            rows = session.exec(statement).all()
            return [row.model_dump() for row in rows]

    def list_session_chats(
        self,
        *,
        phone: str,
        session_id: str,
        limit: int = 20,
        include_cancelled: bool = False,
    ) -> list[dict[str, Any]]:
        with Session(get_engine(self._settings)) as session:
            statement = select(Chat).where(Chat.phone == phone, Chat.session_id == session_id)
            if not include_cancelled:
                statement = statement.where(Chat.status == "completed")
            statement = statement.order_by(Chat.id.desc()).limit(limit)
            rows = session.exec(statement).all()
            items = [row.model_dump() for row in rows]
            items.reverse()
            return items
