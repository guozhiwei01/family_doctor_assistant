from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., description="User's prompt or question.")
    session_id: str | None = Field(
        default=None,
        description="Optional session identifier to maintain context.",
    )


class ChatResponse(BaseModel):
    reply: str = Field(..., description="Assistant response text.")
    session_id: str | None = Field(
        default=None,
        description="Echoed session identifier for client tracking.",
    )
