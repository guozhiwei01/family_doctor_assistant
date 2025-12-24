from __future__ import annotations

import json
import time
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.observability.logger import log_event
from app.schemas import ChatHistoryResponse, ChatMeta, ChatRequest, ChatResponse
from app.services import chat_service
from app.services.llm_client import LLMCapabilityError, LLMClient, LLMClientError
from app.services.db import insert_chat, list_chats, list_session_chats
from app.routers.deps import require_auth_phone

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


def _coalesce_reply(chunks: list[str]) -> str:
    return "".join(chunks)


def _history_limit(payload: ChatRequest) -> int:
    limit = payload.options.history_limit if payload.options else None
    if limit is None:
        return 6
    return max(1, limit)


def _build_history_messages(
    *,
    settings,
    auth_phone: str,
    payload: ChatRequest,
) -> list[dict[str, str]]:
    if not auth_phone or not payload.session_id:
        return []

    include_history = payload.options.include_history
    if include_history is None:
        include_history = True
    if not include_history:
        return []

    include_cancelled = bool(payload.options.continue_from_last)
    history_items = list_session_chats(
        settings,
        phone=auth_phone,
        session_id=payload.session_id,
        limit=_history_limit(payload),
        include_cancelled=include_cancelled,
    )
    messages: list[dict[str, str]] = []
    for item in history_items:
        if item.get("user_message"):
            messages.append({"role": "user", "content": item["user_message"]})
        if item.get("assistant_message"):
            messages.append({"role": "assistant", "content": item["assistant_message"]})
    return messages


def _resolve_user_message(payload: ChatRequest, history_messages: list[dict[str, str]]) -> str:
    if payload.options.continue_from_last and history_messages:
        return "请从上次助手回答的末尾继续，保持原本语言和格式，不要重复已输出内容，不要寒暄。"
    return payload.message


@router.post("", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    request: Request,
    auth_phone: str = Depends(require_auth_phone),
) -> ChatResponse:
    settings = _require_settings(request)
    llm_client = _require_llm_client(request)
    request_id = _get_request_id(request)
    start = time.perf_counter()

    try:
        history_messages = _build_history_messages(
            settings=settings,
            auth_phone=auth_phone,
            payload=payload,
        )
        user_message = _resolve_user_message(payload, history_messages)
        messages = history_messages + [{"role": "user", "content": user_message}]
        reply, meta = await chat_service.generate_reply(
            payload,
            request_id=request_id,
            settings=settings,
            llm_client=llm_client,
            messages=messages,
        )
    except LLMCapabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LLMClientError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    latency_ms = (time.perf_counter() - start) * 1000
    response_meta = ChatMeta(
        request_id=request_id,
        model=meta.get("model"),
        provider=meta.get("provider", "lmstudio"),
        latency_ms=round(latency_ms, 2),
    )
    insert_chat(
        settings,
        phone=auth_phone,
        session_id=payload.session_id,
        user_message=payload.message,
        assistant_message=reply,
        model=meta.get("model"),
        provider=meta.get("provider", "lmstudio"),
        status="completed",
    )
    log_event(
        "chat.completed",
        request_id=request_id,
        path=str(request.url.path),
        latency_ms=latency_ms,
    )
    return ChatResponse(reply=reply, session_id=payload.session_id, meta=response_meta)


@router.post("/stream")
async def chat_stream(
    payload: ChatRequest,
    request: Request,
    auth_phone: str = Depends(require_auth_phone),
):
    settings = _require_settings(request)
    llm_client = _require_llm_client(request)
    request_id = _get_request_id(request)
    start = time.perf_counter()

    print(f"[DEBUG] Stream request received: {payload.message[:50]}...")

    try:
        history_messages = _build_history_messages(
            settings=settings,
            auth_phone=auth_phone,
            payload=payload,
        )
        user_message = _resolve_user_message(payload, history_messages)
        messages = history_messages + [{"role": "user", "content": user_message}]
        stream, meta = await chat_service.stream_reply(
            payload,
            request_id=request_id,
            settings=settings,
            llm_client=llm_client,
            messages=messages,
        )
        print(f"[DEBUG] Got stream object: {type(stream)}")
    except LLMCapabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LLMClientError as exc:
        print(f"[DEBUG] LLMClientError: {exc}")
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    meta_event = {
        "request_id": request_id,
        "model": meta.get("model"),
        "provider": meta.get("provider", "lmstudio"),
    }

    async def event_stream():
        print("[DEBUG] Starting event_stream generator")
        yield _sse("meta", meta_event)
        print("[DEBUG] Sent meta event")
        
        collected: list[str] = []
        chunk_count = 0
        cancelled = False
        try:
            async for chunk in stream:
                if await request.is_disconnected():
                    cancelled = True
                    print("[DEBUG] Client disconnected; stopping stream")
                    break
                if chunk:
                    chunk_count += 1
                    collected.append(chunk)
                    print(f"[DEBUG] Chunk {chunk_count}: {chunk[:30] if len(chunk) > 30 else chunk}")
                    yield _sse("delta", {"content": chunk})
        except Exception as e:
            print(f"[DEBUG] Error in stream: {e}")
            yield _sse("delta", {"content": f"\n\n[Error: {e}]"})
        finally:
            if hasattr(stream, "aclose"):
                try:
                    await stream.aclose()
                except Exception:
                    pass
        
        latency_ms = (time.perf_counter() - start) * 1000
        print(f"[DEBUG] Stream complete. Total chunks: {chunk_count}, Latency: {latency_ms:.2f}ms")
        if cancelled:
            insert_chat(
                settings,
                phone=auth_phone,
                session_id=payload.session_id,
                user_message=payload.message,
                assistant_message=_coalesce_reply(collected),
                model=meta.get("model"),
                provider=meta.get("provider", "lmstudio"),
                status="cancelled",
            )
            log_event(
                "chat.stream.cancelled",
                request_id=request_id,
                path=str(request.url.path),
                latency_ms=latency_ms,
            )
            return
        insert_chat(
            settings,
            phone=auth_phone,
            session_id=payload.session_id,
            user_message=payload.message,
            assistant_message=_coalesce_reply(collected),
            model=meta.get("model"),
            provider=meta.get("provider", "lmstudio"),
            status="completed",
        )
        yield _sse("done", {"latency_ms": round(latency_ms, 2)})
        log_event(
            "chat.stream.completed",
            request_id=request_id,
            path=str(request.url.path),
            latency_ms=latency_ms,
        )

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/history", response_model=ChatHistoryResponse)
async def chat_history(
    request: Request,
    limit: int = 50,
    offset: int = 0,
    auth_phone: str = Depends(require_auth_phone),
) -> ChatHistoryResponse:
    settings = _require_settings(request)
    items = list_chats(settings, phone=auth_phone, limit=min(limit, 200), offset=max(offset, 0))
    return ChatHistoryResponse(items=items)
