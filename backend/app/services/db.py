from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import Settings


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _connect(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path, check_same_thread=False)


def init_db(settings: Settings) -> None:
    path = settings.db_path
    _ensure_parent(path)
    with _connect(path) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                phone TEXT PRIMARY KEY,
                salt_hex TEXT NOT NULL,
                password_hash_hex TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT,
                session_id TEXT,
                user_message TEXT NOT NULL,
                assistant_message TEXT NOT NULL,
                model TEXT,
                provider TEXT,
                status TEXT NOT NULL DEFAULT 'completed',
                created_at TEXT NOT NULL,
                FOREIGN KEY (phone) REFERENCES users(phone)
            )
            """
        )
        _ensure_column(conn, "chats", "status", "TEXT NOT NULL DEFAULT 'completed'")


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, column_def: str) -> None:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    existing = {row[1] for row in rows}
    if column in existing:
        return
    conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {column_def}")


def create_user(settings: Settings, *, phone: str, salt_hex: str, password_hash_hex: str) -> datetime:
    created_at = datetime.now(timezone.utc)
    with _connect(settings.db_path) as conn:
        conn.execute(
            """
            INSERT INTO users (phone, salt_hex, password_hash_hex, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (phone, salt_hex, password_hash_hex, created_at.isoformat()),
        )
    return created_at


def get_user(settings: Settings, *, phone: str) -> dict[str, Any] | None:
    with _connect(settings.db_path) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
        if row is None:
            return None
        return dict(row)


def insert_chat(
    settings: Settings,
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
    with _connect(settings.db_path) as conn:
        conn.execute(
            """
            INSERT INTO chats (
                phone,
                session_id,
                user_message,
                assistant_message,
                model,
                provider,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (phone, session_id, user_message, assistant_message, model, provider, status, created_at),
        )


def list_chats(
    settings: Settings,
    *,
    phone: str,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:
    with _connect(settings.db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, phone, session_id, user_message, assistant_message, model, provider, status, created_at
            FROM chats
            WHERE phone = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (phone, limit, offset),
        ).fetchall()
        return [dict(row) for row in rows]


def list_session_chats(
    settings: Settings,
    *,
    phone: str,
    session_id: str,
    limit: int = 20,
    include_cancelled: bool = False,
) -> list[dict[str, Any]]:
    with _connect(settings.db_path) as conn:
        conn.row_factory = sqlite3.Row
        status_clause = "" if include_cancelled else "AND status = 'completed'"
        rows = conn.execute(
            f"""
            SELECT id, phone, session_id, user_message, assistant_message, model, provider, status, created_at
            FROM chats
            WHERE phone = ? AND session_id = ? {status_clause}
            ORDER BY id DESC
            LIMIT ?
            """,
            (phone, session_id, limit),
        ).fetchall()
        items = [dict(row) for row in rows]
        items.reverse()
        return items
