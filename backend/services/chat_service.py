from __future__ import annotations

import os
from typing import Any, AsyncIterator

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable

from services.llm_factory import create_chat_llm

_chat_chains: dict[bool, Runnable] = {}
_default_model_name = "gpt-4o-mini"


def _get_model_name() -> str:
    return os.getenv("LLM_MODEL") or _default_model_name


def _get_base_url() -> str | None:
    return os.getenv("LLM_BASE_URL") or os.getenv("LOCAL_LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL")


def _has_model_config() -> tuple[bool, bool]:
    has_remote_key = bool(os.getenv("OPENAI_API_KEY"))
    has_local_base_url = bool(_get_base_url())
    return has_remote_key, has_local_base_url


def build_chat_chain(*, streaming: bool = False) -> Runnable:
    """
    Create a LangChain pipeline with a doctor-specific system prompt.

    - System: family doctor assistant, no specific medication dosages.
    - Human: user-provided message.
    """

    system_prompt = (
        "You are a family doctor assistant. Offer safe, general guidance and always "
        "encourage consulting a licensed clinician for prescriptions. Do NOT provide "
        "specific medication dosages or detailed prescriptions."
    )
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("human", "{user_message}"),
        ]
    )
    model_name = _get_model_name()
    llm = create_chat_llm(model=model_name, temperature=0.3, streaming=streaming)
    # Streaming pipeline should not include StrOutputParser, otherwise chunks are buffered.
    if streaming:
        return prompt | llm
    return prompt | llm | StrOutputParser()


def get_chat_chain(*, streaming: bool = False) -> Runnable:
    chain = _chat_chains.get(streaming)
    if chain is None:
        chain = build_chat_chain(streaming=streaming)
        _chat_chains[streaming] = chain
    return chain


async def generate_reply(message: str, session_id: str | None = None) -> tuple[str, dict[str, Any]]:
    """
    Call the LangChain chat pipeline and return (reply, metadata).

    Example:
        reply, meta = await generate_reply("头痛怎么办？", "demo-session")
    """

    has_remote_key, has_local_base_url = _has_model_config()

    if not has_remote_key and not has_local_base_url:
        fallback = (
            "Missing model configuration. Set either OPENAI_API_KEY (OpenAI) "
            "or LLM_BASE_URL (local OpenAI-compatible server) to receive live responses."
        )
        metadata = {"session_id": session_id, "source": "missing_api_key"}
        return fallback, metadata

    try:
        chain = get_chat_chain(streaming=False)
        output = await chain.ainvoke({"user_message": message})
    except Exception as exc:
        fallback = (
            "后端调用模型失败：请检查本地模型服务是否在运行（例如 `LLM_BASE_URL` 指向的地址），"
            "以及环境中是否设置了 SOCKS 代理但缺少依赖。错误信息："
            f"{type(exc).__name__}: {exc}"
        )
        metadata = {"session_id": session_id, "source": "llm_error"}
        return fallback, metadata
    model_name = _get_model_name()
    metadata = {
        "session_id": session_id,
        "model": model_name,
        "source": "langchain",
        "base_url": _get_base_url(),
    }
    return output, metadata


async def stream_reply(
    message: str, session_id: str | None = None
) -> tuple[AsyncIterator[str], dict[str, Any]]:
    """
    Stream tokens from the LangChain chat pipeline.
    """

    has_remote_key, has_local_base_url = _has_model_config()

    if not has_remote_key and not has_local_base_url:
        async def generator() -> AsyncIterator[str]:
            yield (
                "Missing model configuration. Set either OPENAI_API_KEY (OpenAI) "
                "or LLM_BASE_URL (local OpenAI-compatible server) to receive live responses."
            )

        metadata = {"session_id": session_id, "source": "missing_api_key"}
        return generator(), metadata

    async def generator() -> AsyncIterator[str]:
        try:
            chain = get_chat_chain(streaming=True)
            async for chunk in chain.astream({"user_message": message}):
                text = getattr(chunk, "content", None)
                yield text if text is not None else str(chunk)
        except Exception as exc:
            yield (
                "后端调用模型失败：请检查本地模型服务是否在运行（例如 `LLM_BASE_URL` 指向的地址），"
                "以及环境中是否设置了 SOCKS 代理但缺少依赖。错误信息："
                f"{type(exc).__name__}: {exc}"
            )

    model_name = _get_model_name()
    metadata = {
        "session_id": session_id,
        "model": model_name,
        "source": "langchain",
        "base_url": _get_base_url(),
    }
    return generator(), metadata
