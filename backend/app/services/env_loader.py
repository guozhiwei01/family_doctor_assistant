"""
Lightweight .env loader for the backend.

Reads the repo-level .env (if present) and sets variables that are not already
in the environment. Avoids extra dependencies like python-dotenv.
"""

from __future__ import annotations

import os
from pathlib import Path


def load_env_file(filename: str = ".env") -> None:
    current = Path(__file__).resolve()
    env_path: Path | None = None

    # Walk up the tree to find the first matching .env file (repo root by default).
    for parent in [current.parent, *current.parents]:
        candidate = parent / filename
        if candidate.exists():
            env_path = candidate
            break

    if env_path is None:
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key, value)
