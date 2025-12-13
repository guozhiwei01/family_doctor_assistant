"""
Lightweight .env loader for the backend.

Reads the repo-level .env (if present) and sets variables that are not already
in the environment. Avoids extra dependencies like python-dotenv.
"""

from __future__ import annotations

import os
from pathlib import Path


def load_env_file(filename: str = ".env") -> None:
    repo_root = Path(__file__).resolve().parents[2]
    env_path = repo_root / filename
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key, value)
