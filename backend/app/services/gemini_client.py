from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from google import genai
from google.genai import types

from backend.app.core.config import Settings


class GeminiClientError(Exception):
    """Raised when the Gemini API cannot serve a request."""


class GeminiClient:
    """
    Wrapper around Google Gemini API.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.provider = "gemini"
        if not settings.gemini_api_key:
            raise GeminiClientError("GEMINI_API_KEY is not configured")
        
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self.model_name = settings.gemini_model

    def resolve_model(self, override: str | None) -> str:
        return override or self.model_name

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
        model_name = self..(model)
        
        # Convert OpenAI-style messages to Gemini format with images
        gemini_contents = self._convert_messages(messages, images)
        
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )
        
        try:
            if stream:
                return self._stream_chat(model_name, gemini_contents, config)
            else:
                return await self._sync_chat(model_name, gemini_contents, config)
        except Exception as exc:
            raise self._convert_error(exc) from exc

    def _convert_messages(
        self, 
        messages: list[dict[str, str]], 
        images: list[dict] | None = None
    ) -> list[types.Content]:
        """Convert OpenAI-style messages to Gemini Content format with image support."""
        contents = []
        
        for i, msg in enumerate(messages):
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            # Gemini uses 'user' and 'model' roles
            gemini_role = "model" if role == "assistant" else "user"
            
            # Build parts list
            parts = []
            
            # Add images to the last user message
            if images and role == "user" and i == len(messages) - 1:
                for img in images:
                    parts.append(
                        types.Part(
                            inline_data=types.Blob(
                                mime_type=img.get("mime_type", "image/jpeg"),
                                data=img.get("data", "")
                            )
                        )
                    )
            
            # Add text content
            if content:
                parts.append(types.Part(text=content))
            
            if parts:
                contents.append(
                    types.Content(
                        role=gemini_role,
                        parts=parts
                    )
                )
        
        return contents

    async def _sync_chat(
        self, 
        model: str, 
        contents: list[types.Content],
        config: types.GenerateContentConfig
    ) -> str:
        """Non-streaming chat completion."""
        response = await self.client.aio.models.generate_content(
            model=model,
            contents=contents,
            config=config,
        )
        return response.text or ""

    async def _stream_chat(
        self, 
        model: str, 
        contents: list[types.Content],
        config: types.GenerateContentConfig
    ) -> AsyncIterator[str]:
        """Streaming chat completion with character-by-character output."""
        try:
            # Need to await the coroutine first to get the async iterator
            stream = await self.client.aio.models.generate_content_stream(
                model=model,
                contents=contents,
                config=config,
            )
            async for chunk in stream:
                if chunk.text:
                    # Yield each character individually for typewriter effect
                    for char in chunk.text:
                        yield char
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "exhausted" in error_msg.lower():
                yield "\n\n⚠️ **Gemini API 额度已耗尽 (429)**: 您已达到免费层级的频率限制。请稍等一分钟再试，或者检查您的 Google AI Studio 配额。"
            else:
                yield f"\n\n⚠️ [流式输出错误: {error_msg}]"

    async def embed(self, texts: list[str], *, model: str | None = None) -> list[list[float]]:
        """Generate embeddings using Gemini."""
        if not texts:
            return []
        
        embed_model = model or "text-embedding-004"
        
        try:
            result = await self.client.aio.models.embed_content(
                model=embed_model,
                contents=texts,
            )
            return [embedding.values for embedding in result.embeddings]
        except Exception as exc:
            raise self._convert_error(exc) from exc

    async def aclose(self) -> None:
        """Close the client (Gemini client doesn't require explicit cleanup)."""
        pass

    def _convert_error(self, exc: Exception) -> GeminiClientError:
        """Convert Gemini exceptions to our custom error type."""
        error_msg = str(exc)
        
        # Check for rate limiting
        if "429" in error_msg or "quota" in error_msg.lower() or "rate" in error_msg.lower():
            return GeminiClientError(
                "Gemini API 速率限制: 请求过于频繁,请稍后再试。"
                "免费额度可能已用完,请查看 https://aistudio.google.com/"
            )
        
        # Check for authentication errors
        if "401" in error_msg or "403" in error_msg or "api_key" in error_msg.lower():
            return GeminiClientError(
                "Gemini API 认证失败: 请检查 GEMINI_API_KEY 是否正确。"
                "获取 API Key: https://aistudio.google.com/apikey"
            )
        
        # Generic error
        return GeminiClientError(f"Gemini API 请求失败: {exc}")

