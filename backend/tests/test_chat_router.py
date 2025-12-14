import sys
from pathlib import Path

import httpx
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


class _StubLLMClient:
    provider = "lmstudio"

    def resolve_model(self, override: str | None) -> str:
        return override or "fake-model"

    async def chat(self, messages, *, stream, model, temperature, max_tokens, request_id):
        if stream:
            async def generator():
                yield "foo"
                yield "bar"

            return generator()
        return "ok"

    async def aclose(self) -> None:
        return None


@pytest.mark.anyio
async def test_chat_stream_emits_meta_first() -> None:
    app = create_app()
    app.state.settings = Settings(llm_model="fake-model", llm_base_url="http://127.0.0.1:1234/v1")
    app.state.llm_client = _StubLLMClient()

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resp = await client.post("/api/v1/chat/stream", json={"message": "hi"})

    assert resp.status_code == 200
    assert "X-Request-ID" in resp.headers

    events = [block for block in resp.text.strip().split("\n\n") if block]
    assert events[0].startswith("event: meta")
    assert any(block.startswith("event: delta") for block in events)
    assert events[-1].startswith("event: done")
