from __future__ import annotations

import os
from inspect import signature
from typing import Any
from urllib.parse import urlparse

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from langchain_openai import ChatOpenAI


def _import_chat_openai():
    try:
        from langchain_openai import ChatOpenAI  # type: ignore
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            "Missing dependency: langchain-openai. Install it with `pip install -r backend/requirements.txt`."
        ) from exc
    return ChatOpenAI


def create_chat_llm(*, model: str, temperature: float, streaming: bool = False) -> "ChatOpenAI":
    """
    Create a ChatOpenAI instance that can point to either:
    - OpenAI (default), or
    - a local OpenAI-compatible server via base URL.

    This supports multiple langchain-openai versions by detecting constructor args.
    """

    base_url = (
        os.getenv("LLM_BASE_URL")
        or os.getenv("LOCAL_LLM_BASE_URL")
        or os.getenv("OPENAI_BASE_URL")
    )
    api_key = (
        os.getenv("OPENAI_API_KEY")
        or os.getenv("LLM_API_KEY")
        or os.getenv("LOCAL_LLM_API_KEY")
        or "local-api-key"
    )

    ChatOpenAI = _import_chat_openai()
    params = set(signature(ChatOpenAI).parameters.keys())
    kwargs: dict[str, Any] = {"model": model, "temperature": temperature}

    def _is_local_base_url(value: str | None) -> bool:
        if not value:
            return False
        try:
            parsed = urlparse(value)
        except Exception:
            return False
        host = (parsed.hostname or "").lower()
        return host in {"localhost", "127.0.0.1", "::1"} or host.startswith("127.")

    # When pointing to a local OpenAI-compatible server, ignore proxy env vars.
    # Some environments set a SOCKS proxy globally which causes httpx to raise
    # "socksio not installed" before we even attempt a local connection.
    if _is_local_base_url(base_url):
        try:
            import httpx  # type: ignore

            if "http_client" in params:
                kwargs["http_client"] = httpx.Client(trust_env=False)
            if "http_async_client" in params:
                kwargs["http_async_client"] = httpx.AsyncClient(trust_env=False)
        except Exception:
            # If httpx isn't available or the ctor args differ, fall back to defaults.
            pass

    if "api_key" in params:
        kwargs["api_key"] = api_key
    elif "openai_api_key" in params:
        kwargs["openai_api_key"] = api_key

    if base_url:
        if "base_url" in params:
            kwargs["base_url"] = base_url
        elif "openai_api_base" in params:
            kwargs["openai_api_base"] = base_url

    if "streaming" in params:
        kwargs["streaming"] = streaming

    try:
        llm = ChatOpenAI(**kwargs)
    except ImportError as exc:
        # As a last resort, disable proxy env vars if a SOCKS proxy is configured
        # but dependencies are missing (common in sandboxed environments).
        if "socksio" not in str(exc).lower():
            raise
        try:
            import httpx  # type: ignore

            if "http_client" in params:
                kwargs["http_client"] = httpx.Client(trust_env=False)
            if "http_async_client" in params:
                kwargs["http_async_client"] = httpx.AsyncClient(trust_env=False)
            llm = ChatOpenAI(**kwargs)
        except Exception:
            raise exc

    # Some versions may ignore the streaming kwarg; enforce the flag on the instance.
    if streaming and not getattr(llm, "streaming", False):
        try:
            setattr(llm, "streaming", True)
        except Exception:
            pass

    return llm
