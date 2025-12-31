from __future__ import annotations

import json
import time
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select

from backend.app.core.database import get_engine
from backend.app.core.exceptions import SettingsNotInitializedError
from backend.app.core.telemetry import add_span_event, set_span_attributes
from backend.app.models.orm.rag import RagUserTenant
from backend.app.models.schema.chat import ChatHistoryResponse, ChatMeta, ChatRequest, ChatResponse
from backend.app.services import chat_service
from backend.app.services.llm_client import LLMCapabilityError, LLMClient, LLMClientError
from backend.app.api.v1.deps import require_auth_phone

router = APIRouter(prefix="/chat", tags=["chat"])


def _require_settings(request: Request):
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        raise SettingsNotInitializedError("Settings not initialized")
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
    history_items = chat_service.list_session_chats(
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
        return (
            "Continue from the last assistant reply in this session. "
            "Keep the same language and format, and do not repeat previous content."
        )
    return payload.message


def _get_user_tenant_id(auth_phone: str, session: Session) -> int | None:
    """
    Get the default tenant_id for a user.
    Returns the first tenant the user has access to, or None if no access.
    """
    stmt = select(RagUserTenant).where(RagUserTenant.phone == auth_phone).limit(1)
    user_tenant = session.exec(stmt).first()
    return user_tenant.tenant_id if user_tenant else None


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

        # 记录 LLM 调用开始
        add_span_event("llm.call.start", {
            "user_message": user_message[:500],
            "history_count": len(history_messages),
            "session_id": str(payload.session_id) if payload.session_id else None,
        })

        # Get database session and tenant_id for RAG
        session = None
        tenant_id = None
        if settings.enable_rag:
            engine = get_engine(settings)
            session = Session(engine)
            tenant_id = _get_user_tenant_id(auth_phone, session)
        
        try:
            reply, meta = await chat_service.generate_reply(
                payload,
                request_id=request_id,
                settings=settings,
                llm_client=llm_client,
                messages=messages,
                session=session,
                tenant_id=tenant_id,
            )
        finally:
            if session:
                session.close()

        # 记录 LLM 响应
        add_span_event("llm.call.complete", {
            "reply_preview": reply[:500] if reply else "",
            "reply_length": len(reply) if reply else 0,
            "model": meta.get("model"),
            "provider": meta.get("provider"),
        })

    except LLMCapabilityError as exc:
        add_span_event("llm.call.error", {"error": str(exc), "type": "capability"})
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LLMClientError as exc:
        add_span_event("llm.call.error", {"error": str(exc), "type": "client"})
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    latency_ms = (time.perf_counter() - start) * 1000

    # 设置响应相关的 span 属性
    set_span_attributes({
        "app.response.reply_length": len(reply) if reply else 0,
        "app.llm.model": meta.get("model"),
        "app.llm.provider": meta.get("provider", "lmstudio"),
        "app.llm.latency_ms": round(latency_ms, 2),
    })

    response_meta = ChatMeta(
        request_id=request_id,
        model=meta.get("model"),
        provider=meta.get("provider", "lmstudio"),
        latency_ms=round(latency_ms, 2),
    )
    chat_service.record_chat(
        settings,
        phone=auth_phone,
        session_id=payload.session_id,
        user_message=payload.message,
        assistant_message=reply,
        model=meta.get("model"),
        provider=meta.get("provider", "lmstudio"),
        status="completed",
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

    try:
        history_messages = _build_history_messages(
            settings=settings,
            auth_phone=auth_phone,
            payload=payload,
        )
        user_message = _resolve_user_message(payload, history_messages)
        messages = history_messages + [{"role": "user", "content": user_message}]
        
        # Get database session and tenant_id for RAG
        session = None
        tenant_id = None
        if settings.enable_rag:
            engine = get_engine(settings)
            session = Session(engine)
            tenant_id = _get_user_tenant_id(auth_phone, session)
        
        stream, meta = await chat_service.stream_reply(
            payload,
            request_id=request_id,
            settings=settings,
            llm_client=llm_client,
            messages=messages,
            session=session,
            tenant_id=tenant_id,
        )
    except LLMCapabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LLMClientError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    meta_event = {
        "request_id": request_id,
        "model": meta.get("model"),
        "provider": meta.get("provider", "lmstudio"),
    }

    async def event_stream():
        yield _sse("meta", meta_event)

        collected: list[str] = []
        cancelled = False
        try:
            async for chunk in stream:
                if await request.is_disconnected():
                    cancelled = True
                    break
                if chunk:
                    collected.append(chunk)
                    yield _sse("delta", {"content": chunk})
        except Exception as exc:
            yield _sse("delta", {"content": f"\n\n[Error: {exc}]"})
        finally:
            if hasattr(stream, "aclose"):
                try:
                    await stream.aclose()
                except Exception:
                    pass
            if session:
                session.close()

        latency_ms = (time.perf_counter() - start) * 1000
        if cancelled:
            chat_service.record_chat(
                settings,
                phone=auth_phone,
                session_id=payload.session_id,
                user_message=payload.message,
                assistant_message=_coalesce_reply(collected),
                model=meta.get("model"),
                provider=meta.get("provider", "lmstudio"),
                status="cancelled",
            )
            return
        chat_service.record_chat(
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

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/history", response_model=ChatHistoryResponse)
async def chat_history(
    request: Request,
    limit: int = 50,
    offset: int = 0,
    auth_phone: str = Depends(require_auth_phone),
) -> ChatHistoryResponse:
    settings = _require_settings(request)
    items = chat_service.list_chats(settings, phone=auth_phone, limit=min(limit, 200), offset=max(offset, 0))

    # 记录查询结果
    set_span_attributes({
        "app.history.count": len(items),
        "app.history.limit": limit,
        "app.history.offset": offset,
    })
    add_span_event("chat.history.loaded", {
        "count": len(items),
        "limit": limit,
        "offset": offset,
    })

    return ChatHistoryResponse(items=items)
