from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from typing import Any

from opentelemetry import trace
from sqlmodel import Session

from backend.app.core.config import Settings
from backend.app.repositories import chat_repository
from backend.app.models.schema.chat import ChatOptions, ChatRequest
from backend.app.services.llm_client import LLMCapabilityError, LLMClient, create_llm_client
from backend.app.services.model_capabilities import supports_images
from backend.app.services.rag_service import RAGService
from backend.app.services.rag.prompts import build_rag_prompt

logger = logging.getLogger(__name__)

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


def _retrieve_rag_context(
    settings: Settings,
    session: Session,
    tenant_id: int,
    question: str,
) -> tuple[list[str], int, list]:
    """
    Retrieve RAG context for a question.
    
    Args:
        settings: Application settings
        session: Database session
        tenant_id: Tenant ID for multi-tenancy
        question: User's question
        
    Returns:
        Tuple of (context_list, retrieved_count, retrieved_chunks)
    """
    try:
        rag_service = RAGService(settings, session)
        retrieved = rag_service.retrieve(
            tenant_id=tenant_id,
            query=question,
            top_k=settings.TOP_K,
            min_score=settings.MIN_SCORE,
        )
        
        contexts = [chunk.content for chunk, score in retrieved]
        logger.info(f"Retrieved {len(contexts)} chunks for question: {question[:50]}...")
        return contexts, len(retrieved), retrieved
    except Exception as e:
        logger.warning(f"RAG retrieval failed: {e}. Continuing without RAG context.")
        return [], 0, []


def _augment_message_with_rag(
    message: str,
    contexts: list[str],
    prompt_version: str,
) -> str:
    """
    Augment user message with RAG contexts.
    
    Args:
        message: Original user message
        contexts: Retrieved context chunks
        prompt_version: Prompt template version
        
    Returns:
        Augmented message with RAG context
    """
    if not contexts:
        return message
    
    return build_rag_prompt(
        question=message,
        contexts=contexts,
        prompt_version=prompt_version,
    )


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
    session: Session | None = None,
    tenant_id: int | None = None,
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

    # Augment with RAG if enabled and available
    final_messages = messages or _build_messages(payload.message)
    rag_retrieved_count = 0
    retrieved_chunks = []
    user_message_for_log = None
    
    if settings.enable_rag and session and tenant_id and not images:
        # Only use RAG for text-only queries
        user_message = final_messages[-1]["content"] if final_messages else payload.message
        user_message_for_log = user_message
        contexts, rag_retrieved_count, retrieved_chunks = _retrieve_rag_context(
            settings=settings,
            session=session,
            tenant_id=tenant_id,
            question=user_message,
        )
        
        if contexts:
            # Replace last user message with RAG-augmented version
            augmented_message = _augment_message_with_rag(
                message=user_message,
                contexts=contexts,
                prompt_version=settings.PROMPT_VERSION,
            )
            final_messages = final_messages[:-1] + [{"role": "user", "content": augmented_message}]
            logger.info(f"Augmented message with {len(contexts)} RAG contexts")

    reply = await client.chat(
        final_messages,
        stream=False,
        model=options.model,
        temperature=_resolve_temperature(options),
        max_tokens=options.max_tokens,
        request_id=request_id,
        images=images,
    )
    
    # Log RAG query if used
    if settings.enable_rag and session and retrieved_chunks and user_message_for_log:
        try:
            rag_service = RAGService(settings, session)
            rag_service.log_query(
                tenant_id=tenant_id,
                user_phone=payload.user_phone,
                question=user_message_for_log,
                retrieved_chunks=retrieved_chunks,
                model=model_name,
                prompt_version=settings.PROMPT_VERSION,
            )
        except Exception as e:
            logger.warning(f"Failed to log RAG query: {e}")
    
    metadata = {
        "model": model_name,
        "provider": client.provider,
        "rag_retrieved_count": rag_retrieved_count,
    }
    return str(reply), metadata


async def stream_reply(
    payload: ChatRequest,
    *,
    request_id: str,
    settings: Settings,
    llm_client: LLMClient,
    messages: list[dict[str, str]] | None = None,
    session: Session | None = None,
    tenant_id: int | None = None,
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

    # Augment with RAG if enabled and available
    final_messages = messages or _build_messages(payload.message)
    rag_retrieved_count = 0
    retrieved_chunks = []
    user_message_for_log = None
    
    if settings.enable_rag and session and tenant_id and not images:
        # Only use RAG for text-only queries
        user_message = final_messages[-1]["content"] if final_messages else payload.message
        user_message_for_log = user_message
        contexts, rag_retrieved_count, retrieved_chunks = _retrieve_rag_context(
            settings=settings,
            session=session,
            tenant_id=tenant_id,
            question=user_message,
        )
        
        if contexts:
            # Replace last user message with RAG-augmented version
            augmented_message = _augment_message_with_rag(
                message=user_message,
                contexts=contexts,
                prompt_version=settings.PROMPT_VERSION,
            )
            final_messages = final_messages[:-1] + [{"role": "user", "content": augmented_message}]
            logger.info(f"Augmented message with {len(contexts)} RAG contexts")

    stream = await client.chat(
        final_messages,
        stream=True,
        model=options.model,
        temperature=_resolve_temperature(options),
        max_tokens=options.max_tokens,
        request_id=request_id,
        images=images,
    )
    # Log RAG query if used (for streaming, log before streaming starts)
    if settings.enable_rag and session and retrieved_chunks and user_message_for_log:
        try:
            rag_service = RAGService(settings, session)
            rag_service.log_query(
                tenant_id=tenant_id,
                user_phone=payload.user_phone,
                question=user_message_for_log,
                retrieved_chunks=retrieved_chunks,
                model=model_name,
                prompt_version=settings.PROMPT_VERSION,
            )
        except Exception as e:
            logger.warning(f"Failed to log RAG query: {e}")
    
    metadata = {
        "model": model_name,
        "provider": client.provider,
        "rag_retrieved_count": rag_retrieved_count,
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
