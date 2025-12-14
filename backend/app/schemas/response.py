from __future__ import annotations

from pydantic import BaseModel, Field


class ChatMeta(BaseModel):
    request_id: str = Field(..., description="Unique request identifier for tracing.")
    model: str | None = Field(default=None, description="Model name used for generation.")
    provider: str = Field(default="lmstudio", description="LLM provider identifier.")
    latency_ms: float | None = Field(default=None, description="End-to-end latency in milliseconds.")


class ChatResponse(BaseModel):
    reply: str = Field(..., description="Assistant response text.")
    session_id: str | None = Field(default=None, description="Session identifier echoed back.")
    meta: ChatMeta = Field(..., description="Metadata for tracing and observability.")
