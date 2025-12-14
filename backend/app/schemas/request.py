from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ChatOptions(BaseModel):
    model_config = ConfigDict(extra="ignore")

    model: str | None = Field(default=None, description="Override model name for this request.")
    temperature: float | None = Field(default=0.3, ge=0, le=2, description="Sampling temperature.")
    max_tokens: int | None = Field(default=None, ge=1, description="Max tokens for generation.")
    enable_rag: bool | None = Field(default=None, description="Enable retrieval-augmented generation.")
    enable_tools: bool | None = Field(default=None, description="Allow tool usage during generation.")


class ChatRequest(BaseModel):
    message: str = Field(..., description="User message content.")
    session_id: str | None = Field(default=None, description="Optional session identifier.")
    options: ChatOptions = Field(default_factory=ChatOptions, description="Optional generation toggles.")
