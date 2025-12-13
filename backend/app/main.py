from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from .models import ChatRequest, ChatResponse
from services.chat_service import generate_reply
from services.chat_service import stream_reply
from services.env_loader import load_env_file

# Load repo-level .env if present (does not override existing environment vars).
load_env_file()

app = FastAPI(title="Family Doctor Assistant API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    reply, meta = await generate_reply(payload.message, payload.session_id)
    return ChatResponse(reply=reply, session_id=meta.get("session_id"))


@app.post("/api/v1/chat/stream")
async def chat_stream_endpoint(payload: ChatRequest):
    """
    Stream assistant reply token-by-token.
    Returns a plain text streaming response.
    """

    async def streamer():
        stream, meta = await stream_reply(payload.message, payload.session_id)
        async for chunk in stream:
            # yield as plain text chunks; frontend accumulates
            yield chunk

    return StreamingResponse(streamer(), media_type="text/plain; charset=utf-8")
