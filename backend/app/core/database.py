from __future__ import annotations

from typing import Any

from pathlib import Path

from sqlalchemy import event, inspect, text
from sqlalchemy.engine.url import make_url
from sqlmodel import SQLModel, create_engine

from backend.app.core.config import Settings
from backend.app.models.orm.chat import Chat
from backend.app.models.orm.user import User

_ENGINE_BY_URL: dict[str, Any] = {}


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _get_engine(database_url: str):
    if database_url in _ENGINE_BY_URL:
        return _ENGINE_BY_URL[database_url]
    url = make_url(database_url)
    engine_kwargs: dict[str, Any] = {}
    if url.drivername.startswith("sqlite"):
        if url.database and url.database != ":memory:":
            _ensure_parent(Path(url.database))
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    else:
        engine_kwargs["pool_pre_ping"] = True
    engine = create_engine(database_url, **engine_kwargs)

    if url.drivername.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.close()

    _ENGINE_BY_URL[database_url] = engine
    return engine


def get_engine(settings: Settings):
    return _get_engine(settings.database_url)


def init_db(settings: Settings) -> None:
    engine = get_engine(settings)
    SQLModel.metadata.create_all(engine)
    _ensure_column(engine, "chats", "status", "TEXT NOT NULL DEFAULT 'completed'")


def _ensure_column(engine, table: str, column: str, column_def: str) -> None:
    inspector = inspect(engine)
    if table not in inspector.get_table_names():
        return
    existing = {row["name"] for row in inspector.get_columns(table)}
    if column in existing:
        return
    ddl = f'ALTER TABLE "{table}" ADD COLUMN "{column}" {column_def}'
    with engine.begin() as conn:
        conn.execute(text(ddl))
