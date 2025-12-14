from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from app.config import Settings
from app.schemas.request import ChatOptions, ChatRequest
from app.services.llm_client import LLMClient

DEFAULT_TEMPERATURE = 0.3


def _normalize_options(options: ChatOptions | None) -> ChatOptions:
    return options if options is not None else ChatOptions()


def _build_messages(message: str) -> list[dict[str, str]]:
    return [{"role": "user", "content": message}]


def _resolve_temperature(options: ChatOptions) -> float:
    return options.temperature if options.temperature is not None else DEFAULT_TEMPERATURE


async def generate_reply(
    payload: ChatRequest,
    *,
    request_id: str,
    settings: Settings,
    llm_client: LLMClient,
) -> tuple[str, dict[str, Any]]:
    options = _normalize_options(payload.options)
    reply = await llm_client.chat(
        _build_messages(payload.message),
        stream=False,
        model=options.model,
        temperature=_resolve_temperature(options),
        max_tokens=options.max_tokens,
        request_id=request_id,
    )
    metadata = {
        "model": llm_client.resolve_model(options.model),
        "provider": llm_client.provider,
    }
    return str(reply), metadata


async def stream_reply(
    payload: ChatRequest,
    *,
    request_id: str,
    settings: Settings,
    llm_client: LLMClient,
) -> tuple[AsyncIterator[str], dict[str, Any]]:
    options = _normalize_options(payload.options)
    stream = await llm_client.chat(
        _build_messages(payload.message),
        stream=True,
        model=options.model,
        temperature=_resolve_temperature(options),
        max_tokens=options.max_tokens,
        request_id=request_id,
    )
    metadata = {
        "model": llm_client.resolve_model(options.model),
        "provider": llm_client.provider,
    }
    return stream, metadata
