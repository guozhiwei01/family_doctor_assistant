import asyncio
import os
import sys
import unittest
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from services import chat_service  # noqa: E402


class _FakeChain:
    async def ainvoke(self, _inputs):
        return "pong"


class ChatServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self._old_env = os.environ.copy()

    def tearDown(self) -> None:
        os.environ.clear()
        os.environ.update(self._old_env)

    def test_fallback_when_no_key_and_no_base_url(self) -> None:
        os.environ.pop("OPENAI_API_KEY", None)
        os.environ.pop("LLM_BASE_URL", None)
        os.environ.pop("LOCAL_LLM_BASE_URL", None)
        os.environ.pop("OPENAI_BASE_URL", None)

        reply, meta = asyncio.run(chat_service.generate_reply("hi", "s1"))
        self.assertIn("Missing model configuration", reply)
        self.assertEqual(meta["source"], "missing_api_key")

    def test_uses_local_base_url_without_openai_key(self) -> None:
        os.environ.pop("OPENAI_API_KEY", None)
        os.environ["LLM_BASE_URL"] = "http://127.0.0.1:1234/v1"
        os.environ["LLM_MODEL"] = "local-model"

        old_get_chain = chat_service.get_chat_chain
        try:
            chat_service.get_chat_chain = lambda: _FakeChain()  # type: ignore[assignment]
            reply, meta = asyncio.run(chat_service.generate_reply("ping", "s2"))
        finally:
            chat_service.get_chat_chain = old_get_chain  # type: ignore[assignment]

        self.assertEqual(reply, "pong")
        self.assertEqual(meta["source"], "langchain")
        self.assertEqual(meta["base_url"], "http://127.0.0.1:1234/v1")

