from __future__ import annotations

import time
import uuid

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.observability.logger import log_event


class RequestIdMiddleware(BaseHTTPMiddleware):
    header_name = "X-Request-ID"

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get(self.header_name) or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception as exc:  # pragma: no cover - defensive path
            latency_ms = (time.perf_counter() - start) * 1000
            log_event(
                "Request failed",
                level="error",
                request_id=request_id,
                path=str(request.url.path),
                latency_ms=latency_ms,
                error=repr(exc),
            )
            response = JSONResponse({"detail": "Internal Server Error"}, status_code=500)
            response.headers[self.header_name] = request_id
            return response

        latency_ms = (time.perf_counter() - start) * 1000
        response.headers[self.header_name] = request_id
        log_event(
            "Request completed",
            level="info",
            request_id=request_id,
            path=str(request.url.path),
            latency_ms=latency_ms,
        )
        return response
