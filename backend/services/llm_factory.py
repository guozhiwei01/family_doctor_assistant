from __future__ import annotations

import os
from inspect import signature
from typing import Any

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

    llm = ChatOpenAI(**kwargs)

    # Some versions may ignore the streaming kwarg; enforce the flag on the instance.
    if streaming and not getattr(llm, "streaming", False):
        try:
            setattr(llm, "streaming", True)
        except Exception:
            pass

    return llm
