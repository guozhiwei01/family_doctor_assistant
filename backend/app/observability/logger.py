from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

_logger = logging.getLogger("kidney-care-assistant")
if not _logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(handler)
_logger.setLevel(logging.INFO)
_logger.propagate = False


def log_event(
    msg: str,
    *,
    level: str = "info",
    request_id: str | None = None,
    path: str | None = None,
    latency_ms: float | None = None,
    **extra: Any,
) -> None:
    level_name = level.upper()
    log_level = getattr(logging, level_name, logging.INFO)
    payload: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": level_name.lower(),
        "request_id": request_id,
        "path": path,
        "latency_ms": round(latency_ms, 2) if latency_ms is not None else None,
        "msg": msg,
    }
    if extra:
        payload["extra"] = extra

    _logger.log(log_level, json.dumps(payload, ensure_ascii=False))
