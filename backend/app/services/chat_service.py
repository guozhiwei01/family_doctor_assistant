from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from opentelemetry import trace

from backend.app.core.config import Settings
from backend.app.repositories import chat_repository
from backend.app.models.schema.chat import ChatOptions, ChatRequest
from backend.app.services.llm_client import LLMCapabilityError, LLMClient, create_llm_client
from backend.app.services.model_capabilities import supports_images

DEFAULT_TEMPERATURE = 0.3


def _normalize_options(options: ChatOptions | None) -> ChatOptions:
    return options if options is not None else ChatOptions()


def _build_messages(message: str, history: list[dict[str, str]] | None = None) -> list[dict[str, str]]:
    messages = list(history or [])
    messages.append({"role": "user", "content": message})
    return messages


def _resolve_temperature(options: ChatOptions) -> float:
    return options.temperature if options.temperature is not None else DEFAULT_TEMPERATURE


def _get_client_for_provider(
    options: ChatOptions,
    settings: Settings,
    default_client: LLMClient
) -> LLMClient:
    """Get appropriate LLM client based on provider in options."""
    if options.provider:
        # Map frontend provider names to backend provider enum
        provider_map = {
            "google": "gemini",
            "lmstudio": "lmstudio",
            "openai": "openai",
            "deepseek": "deepseek",
        }
        backend_provider = provider_map.get(options.provider.lower(), options.provider)
        
        # Only create new client if different from current
        if backend_provider != default_client.provider:
            # Temporarily override settings
            settings_copy = settings.model_copy()
            settings_copy.llm_provider = backend_provider
            return create_llm_client(settings_copy)
    return default_client


def _convert_images(payload: ChatRequest) -> list[dict] | None:
    """Convert ImageData objects to dict format for LLM client."""
    if not payload.images:
        return None
    return [{"data": img.data, "mime_type": img.mime_type} for img in payload.images]


def _annotate_llm_span(
    *,
    provider: str,
    model: str,
    stream: bool,
    temperature: float,
    max_tokens: int | None,
    images: list[dict] | None,
) -> None:
    span = trace.get_current_span()
    if not span or not span.is_recording():
        return
    span.set_attribute("app.llm.provider.resolved", provider)
    span.set_attribute("app.llm.model.resolved", model)
    span.set_attribute("app.llm.stream", stream)
    span.set_attribute("app.llm.temperature", temperature)
    if max_tokens is not None:
        span.set_attribute("app.llm.max_tokens", max_tokens)
    if images is not None:
        span.set_attribute("app.llm.images_count", len(images))


async def generate_reply(
    payload: ChatRequest,
    *,
    request_id: str,
    settings: Settings,
    llm_client: LLMClient,
    messages: list[dict[str, str]] | None = None,
) -> tuple[str, dict[str, Any]]:
    options = _normalize_options(payload.options)
    client = _get_client_for_provider(options, settings, llm_client)
    images = _convert_images(payload)
    model_name = client.resolve_model(options.model)
    if images and not supports_images(provider=client.provider, model=model_name, settings=settings):
        raise LLMCapabilityError(
            f"Images are not supported for provider={client.provider} model={model_name}."
        )

    _annotate_llm_span(
        provider=client.provider,
        model=model_name,
        stream=False,
        temperature=_resolve_temperature(options),
        max_tokens=options.max_tokens,
        images=images,
    )

    reply = await client.chat(
        messages or _build_messages(payload.message),
        stream=False,
        model=options.model,
        temperature=_resolve_temperature(options),
        max_tokens=options.max_tokens,
        request_id=request_id,
        images=images,
    )
    metadata = {
        "model": model_name,
        "provider": client.provider,
    }
    return str(reply), metadata


async def stream_reply(
    payload: ChatRequest,
    *,
    request_id: str,
    settings: Settings,
    llm_client: LLMClient,
    messages: list[dict[str, str]] | None = None,
) -> tuple[AsyncIterator[str], dict[str, Any]]:
    options = _normalize_options(payload.options)
    client = _get_client_for_provider(options, settings, llm_client)
    images = _convert_images(payload)
    model_name = client.resolve_model(options.model)
    if images and not supports_images(provider=client.provider, model=model_name, settings=settings):
        raise LLMCapabilityError(
            f"Images are not supported for provider={client.provider} model={model_name}."
        )

    _annotate_llm_span(
        provider=client.provider,
        model=model_name,
        stream=True,
        temperature=_resolve_temperature(options),
        max_tokens=options.max_tokens,
        images=images,
    )

    stream = await client.chat(
        messages or _build_messages(payload.message),
        stream=True,
        model=options.model,
        temperature=_resolve_temperature(options),
        max_tokens=options.max_tokens,
        request_id=request_id,
        images=images,
    )
    metadata = {
        "model": model_name,
        "provider": client.provider,
    }
    return stream, metadata


def record_chat(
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
    chat_repository(settings).insert_chat(
        phone=phone,
        session_id=session_id,
        user_message=user_message,
        assistant_message=assistant_message,
        model=model,
        provider=provider,
        status=status,
    )


def list_chats(
    settings: Settings,
    *,
    phone: str,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:
    return chat_repository(settings).list_chats(phone=phone, limit=limit, offset=offset)


def list_session_chats(
    settings: Settings,
    *,
    phone: str,
    session_id: str,
    limit: int = 20,
    include_cancelled: bool = False,
) -> list[dict[str, Any]]:
    return chat_repository(settings).list_session_chats(
        phone=phone,
        session_id=session_id,
        limit=limit,
        include_cancelled=include_cancelled,
    )
