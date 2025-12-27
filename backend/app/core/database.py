from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import event
from sqlmodel import SQLModel, create_engine

from backend.app.core.config import Settings
from backend.app.models.orm.chat import Chat
from backend.app.models.orm.user import User

_ENGINE_BY_PATH: dict[Path, Any] = {}


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _get_engine(path: Path):
    if path in _ENGINE_BY_PATH:
        return _ENGINE_BY_PATH[path]
    _ensure_parent(path)
    engine = create_engine(
        f"sqlite:///{path.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

    _ENGINE_BY_PATH[path] = engine
    return engine


def get_engine(settings: Settings):
    return _get_engine(settings.db_path)


def init_db(settings: Settings) -> None:
    engine = get_engine(settings)
    SQLModel.metadata.create_all(engine)
    _ensure_column(engine, "chats", "status", "TEXT NOT NULL DEFAULT 'completed'")


def _ensure_column(engine, table: str, column: str, column_def: str) -> None:
    with engine.connect() as conn:
        rows = conn.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()
        existing = {row[1] for row in rows}
        if column in existing:
            return
        conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} {column_def}")
        conn.commit()
