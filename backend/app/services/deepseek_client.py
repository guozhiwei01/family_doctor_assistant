from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx
from openai import AsyncOpenAI
from openai import APIConnectionError, APITimeoutError, RateLimitError, APIStatusError

from backend.app.core.config import Settings
from backend.app.services.llm_client import LLMClientError, LLMCapabilityError


class DeepSeekClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.provider = "deepseek"

        if not settings.deepseek_api_key:
            raise LLMClientError("DEEPSEEK_API_KEY is not configured")

        self._client = AsyncOpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            timeout=settings.llm_timeout,
            max_retries=settings.llm_max_retries,
            http_client=httpx.AsyncClient(trust_env=False),
        )

    def resolve_model(self, override: str | None) -> str:
        return override or self.settings.deepseek_model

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
        if images:
            raise LLMCapabilityError("deepseek does not support image inputs")

        model_name = self.resolve_model(model)

        try:
            response = await self._client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream,
                extra_headers={"X-Request-ID": request_id},
            )

            if stream:
                async def iterator() -> AsyncIterator[str]:
                    async for chunk in response:
                        if chunk.choices and chunk.choices[0].delta.content:
                            yield chunk.choices[0].delta.content
                return iterator()

            return response.choices[0].message.content or ""

        except (APITimeoutError, APIConnectionError) as exc:
            raise LLMClientError(f"DeepSeek API connection issue: {exc}") from exc
        except RateLimitError as exc:
            raise LLMClientError(f"DeepSeek rate limit exceeded: {exc}") from exc
        except APIStatusError as exc:
            raise LLMClientError(
                f"DeepSeek API error (status {exc.status_code}): {exc.message}"
            ) from exc
        except Exception as exc:  # pragma: no cover - safeguard
            raise LLMClientError(f"DeepSeek unexpected error: {exc}") from exc

    async def embed(self, texts: list[str], *, model: str | None = None) -> list[list[float]]:
        model_name = self.resolve_model(model)
        try:
            response = await self._client.embeddings.create(
                model=model_name,
                input=texts,
            )
            return [item.embedding for item in response.data]
        except Exception as exc:  # pragma: no cover - safeguard
            raise LLMClientError(f"DeepSeek embed error: {exc}") from exc

    async def aclose(self) -> None:
        await self._client.aclose()
