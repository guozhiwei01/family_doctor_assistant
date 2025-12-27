from __future__ import annotations

from typing import Protocol, Union
from collections.abc import AsyncIterator

from backend.app.core.config import Settings


class LLMClientError(Exception):
    """Raised when the LLM provider cannot serve a request."""


class LLMCapabilityError(ValueError):
    """Raised when a request requires unsupported model capabilities."""


class LLMClientProtocol(Protocol):
    
    """Protocol that all LLM clients must implement."""
    
    provider: str
    settings: Settings
    
    def resolve_model(self, override: str | None) -> str:
        """Resolve the model name to use."""
        ...
    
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
        """Generate a chat completion."""
        ...
    
    async def embed(self, texts: list[str], *, model: str | None = None) -> list[list[float]]:
        """Generate embeddings."""
        ...
    
    async def aclose(self) -> None:
        """Close the client and cleanup resources."""
        ...


# Type alias for any LLM client
LLMClient = Union[
    "OpenAIClient",
    "LMStudioClient", 
    "GeminiClient",
    "DeepSeekClient",
]


def create_llm_client(settings: Settings) -> LLMClient:
    """
    Factory function to create the appropriate LLM client based on settings.
    
    Supported providers:
    - openai: Official OpenAI API
    - lmstudio: Local LM Studio or OpenAI-compatible server
    - gemini: Google Gemini API
    - deepseek: DeepSeek OpenAI-compatible API
    """
    provider = settings.llm_provider.lower()
    
    if provider == "gemini":
        from backend.app.services.gemini_client import GeminiClient
        return GeminiClient(settings)
    elif provider == "openai":
        from backend.app.services.openai_client import OpenAIClient
        return OpenAIClient(settings)
    elif provider == "lmstudio":
        from backend.app.services.lmstudio_client import LMStudioClient
        return LMStudioClient(settings)
    elif provider == "deepseek":
        from backend.app.services.deepseek_client import DeepSeekClient
        return DeepSeekClient(settings)
    else:
        raise LLMClientError(
            f"Unknown LLM provider: {provider}. "
            f"Supported providers: openai, lmstudio, gemini, deepseek"
        )
