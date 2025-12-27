from __future__ import annotations

from sqlmodel import Field, SQLModel


class Chat(SQLModel, table=True):
    __tablename__ = "chats"

    id: int | None = Field(default=None, primary_key=True)
    phone: str | None = Field(default=None, foreign_key="users.phone")
    session_id: str | None = None
    user_message: str
    assistant_message: str
    model: str | None = None
    provider: str | None = None
    status: str = "completed"
    created_at: str
