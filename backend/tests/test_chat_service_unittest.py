import asyncio
import sys
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.schemas import ChatRequest  # noqa: E402
from app.services import chat_service  # noqa: E402


class _FakeLLMClient:
    provider = "lmstudio"

    def resolve_model(self, override: str | None) -> str:
        return override or "fake-model"

    async def chat(self, messages, *, stream, model, temperature, max_tokens, request_id, images=None):
        if stream:
            async def generator():
                yield "hello "
                yield "world"

            return generator()
        return "pong"


async def _collect(gen):
    return [chunk async for chunk in gen]


class ChatServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = Settings(llm_model="fake-model", llm_base_url="http://127.0.0.1:1234/v1")

    def test_generate_reply_uses_llm_client(self) -> None:
        payload = ChatRequest(message="ping", session_id="s1")
        reply, meta = asyncio.run(
            chat_service.generate_reply(
                payload,
                request_id="req-1",
                settings=self.settings,
                llm_client=_FakeLLMClient(),
            )
        )
        self.assertEqual(reply, "pong")
        self.assertEqual(meta["model"], "fake-model")
        self.assertEqual(meta["provider"], "lmstudio")

    def test_stream_reply_yields_chunks(self) -> None:
        payload = ChatRequest(message="stream", session_id=None)
        stream, meta = asyncio.run(
            chat_service.stream_reply(
                payload,
                request_id="req-2",
                settings=self.settings,
                llm_client=_FakeLLMClient(),
            )
        )
        chunks = asyncio.run(_collect(stream))
        self.assertEqual("".join(chunks), "hello world")
        self.assertEqual(meta["model"], "fake-model")
