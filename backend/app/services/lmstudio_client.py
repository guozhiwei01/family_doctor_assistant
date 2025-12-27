from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx
from openai import APIConnectionError, APITimeoutError, AsyncOpenAI, OpenAIError

from backend.app.core.config import Settings


class LLMClientError(Exception):
    """Raised when the LLM provider cannot serve a request."""


class LMStudioClient:
    """
    Wrapper around LM Studio or any OpenAI-compatible local server.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.provider = "lmstudio"
        self._client = AsyncOpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            timeout=settings.llm_timeout,
            max_retries=settings.llm_max_retries,
            http_client=httpx.AsyncClient(trust_env=False),
        )

    def resolve_model(self, override: str | None) -> str:
        model_name = override or self.settings.llm_model
        if not model_name:
            raise LLMClientError("LLM_MODEL is not configured. Set LLM_MODEL or pass a model in request options.")
        return model_name

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        stream: bool,
        model: str | None,
        temperature: float = 0.3,
        max_tokens: int | None = None,
        request_id: str,
        images: list[dict] | None = None,
    ) -> str | AsyncIterator[str]:
        model_name = self.resolve_model(model)
        params: dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "stream": stream,
            "extra_headers": {"X-Request-ID": request_id},
        }
        if max_tokens is not None:
            params["max_tokens"] = max_tokens
        try:
            if stream:
                stream_resp = await self._client.chat.completions.create(**params)

                async def generator() -> AsyncIterator[str]:
                    async for chunk in stream_resp:
                        for choice in chunk.choices:
                            delta = getattr(choice.delta, "content", None)
                            if isinstance(delta, list):
                                text_parts = [getattr(part, "text", "") for part in delta]
                                delta = "".join(text_parts)
                            if delta:
                                yield delta

                return generator()

            completion = await self._client.chat.completions.create(**params)
            choice = completion.choices[0]
            return choice.message.content or ""
        except Exception as exc:
            raise self._convert_error(exc) from exc

    async def embed(self, texts: list[str], *, model: str | None = None) -> list[list[float]]:
        if not texts:
            return []
        model_name = self.resolve_model(model)
        try:
            embeddings = await self._client.embeddings.create(
                model=model_name,
                input=texts,
            )
        except Exception as exc:
            raise self._convert_error(exc) from exc
        return [item.embedding for item in embeddings.data]

    async def aclose(self) -> None:
        try:
            await self._client.aclose()
        except Exception:
            # The client may already be closed or not support close; ignore.
            pass

    def _convert_error(self, exc: Exception) -> LLMClientError:
        if isinstance(exc, APIConnectionError):
            message = (
                f"无法连接到 LLM 服务（base_url={self.settings.llm_base_url or 'OpenAI default'}）。"
                "请确认 LM Studio 或 OpenAI 端点可达。"
            )
        elif isinstance(exc, APITimeoutError):
            message = f"LLM 请求超时（>{self.settings.llm_timeout}s）。请稍后再试。"
        elif isinstance(exc, OpenAIError):
            message = f"LLM 请求失败：{exc}"
        else:
            message = str(exc)
        return LLMClientError(message)
