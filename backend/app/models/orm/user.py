from __future__ import annotations

from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    __tablename__ = "users"

    phone: str = Field(primary_key=True)
    salt_hex: str
    password_hash_hex: str
    created_at: str
