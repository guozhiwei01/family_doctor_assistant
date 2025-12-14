from __future__ import annotations

import json
import time
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.observability.logger import log_event
from app.schemas import ChatMeta, ChatRequest, ChatResponse
from app.services import chat_service
from app.services.llm_client import LLMClient, LLMClientError

router = APIRouter(prefix="/chat", tags=["chat"])


def _require_settings(request: Request):
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        raise HTTPException(status_code=500, detail="Settings not initialized")
    return settings


def _require_llm_client(request: Request) -> LLMClient:
    client = getattr(request.app.state, "llm_client", None)
    if client is None:
        raise HTTPException(status_code=500, detail="LLM client is not ready")
    return client


def _get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", None) or str(uuid.uuid4())


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("", response_model=ChatResponse)
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    settings = _require_settings(request)
    llm_client = _require_llm_client(request)
    request_id = _get_request_id(request)
    start = time.perf_counter()

    try:
        reply, meta = await chat_service.generate_reply(
            payload,
            request_id=request_id,
            settings=settings,
            llm_client=llm_client,
        )
    except LLMClientError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    latency_ms = (time.perf_counter() - start) * 1000
    response_meta = ChatMeta(
        request_id=request_id,
        model=meta.get("model"),
        provider=meta.get("provider", "lmstudio"),
        latency_ms=round(latency_ms, 2),
    )
    log_event(
        "chat.completed",
        request_id=request_id,
        path=str(request.url.path),
        latency_ms=latency_ms,
    )
    return ChatResponse(reply=reply, session_id=payload.session_id, meta=response_meta)


@router.post("/stream")
async def chat_stream(payload: ChatRequest, request: Request):
    settings = _require_settings(request)
    llm_client = _require_llm_client(request)
    request_id = _get_request_id(request)
    start = time.perf_counter()

    try:
        stream, meta = await chat_service.stream_reply(
            payload,
            request_id=request_id,
            settings=settings,
            llm_client=llm_client,
        )
    except LLMClientError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    meta_event = {
        "request_id": request_id,
        "model": meta.get("model"),
        "provider": meta.get("provider", "lmstudio"),
    }

    async def event_stream():
        yield _sse("meta", meta_event)
        async for chunk in stream:
            if chunk:
                yield _sse("delta", {"content": chunk})
        latency_ms = (time.perf_counter() - start) * 1000
        yield _sse("done", {"latency_ms": round(latency_ms, 2)})
        log_event(
            "chat.stream.completed",
            request_id=request_id,
            path=str(request.url.path),
            latency_ms=latency_ms,
        )

    return StreamingResponse(event_stream(), media_type="text/event-stream")
