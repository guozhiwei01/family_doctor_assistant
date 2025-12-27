from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ImageData(BaseModel):
    """Image data for multimodal requests."""
    model_config = ConfigDict(extra="ignore")

    data: str = Field(..., description="Base64 encoded image data")
    mime_type: str = Field(default="image/jpeg", description="MIME type of the image")


class ChatOptions(BaseModel):
    model_config = ConfigDict(extra="ignore")

    provider: str | None = Field(default=None, description="LLM provider: google, lmstudio, openai, deepseek")
    model: str | None = Field(default=None, description="Override model name for this request.")
    temperature: float | None = Field(default=0.3, ge=0, le=2, description="Sampling temperature.")
    max_tokens: int | None = Field(default=None, ge=1, description="Max tokens for generation.")
    enable_rag: bool | None = Field(default=None, description="Enable retrieval-augmented generation.")
    enable_tools: bool | None = Field(default=None, description="Allow tool usage during generation.")
    include_history: bool | None = Field(default=None, description="Include session history in this request.")
    history_limit: int | None = Field(default=None, ge=1, description="Max number of prior turns to include.")
    continue_from_last: bool | None = Field(
        default=None,
        description="Continue from the last cancelled response in this session.",
    )


class ChatRequest(BaseModel):
    message: str = Field(..., description="User message content.")
    session_id: str | None = Field(default=None, description="Optional session identifier.")
    user_phone: str | None = Field(default=None, description="Optional user phone for association.")
    images: list[ImageData] = Field(default_factory=list, description="Optional images for multimodal input.")
    options: ChatOptions = Field(default_factory=ChatOptions, description="Optional generation toggles.")


class ChatMeta(BaseModel):
    request_id: str = Field(..., description="Unique request identifier for tracing.")
    model: str | None = Field(default=None, description="Model name used for generation.")
    provider: str = Field(default="lmstudio", description="LLM provider identifier.")
    latency_ms: float | None = Field(default=None, description="End-to-end latency in milliseconds.")


class ChatResponse(BaseModel):
    reply: str = Field(..., description="Assistant response text.")
    session_id: str | None = Field(default=None, description="Session identifier echoed back.")
    meta: ChatMeta = Field(..., description="Metadata for tracing and observability.")


class ChatHistoryItem(BaseModel):
    id: int
    session_id: str | None = None
    user_message: str
    assistant_message: str
    model: str | None = None
    provider: str | None = None
    status: str | None = None
    created_at: str


class ChatHistoryResponse(BaseModel):
    items: list[ChatHistoryItem]
