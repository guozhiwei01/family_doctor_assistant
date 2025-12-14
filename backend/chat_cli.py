"""
Simple terminal chat client for the Family Doctor Assistant.

Usage:
    python backend/chat_cli.py            # uses .env at repo root if present
    python backend/chat_cli.py --session my-session
"""

from __future__ import annotations

import argparse
import asyncio
import uuid

from app.config import get_settings
from app.schemas import ChatRequest
from app.services.chat_service import stream_reply
from app.services.env_loader import load_env_file
from app.services.llm_client import LLMClient, LLMClientError


async def chat_loop(session_id: str, settings, llm_client: LLMClient) -> None:
    print("开始对话，Ctrl+C 或 Ctrl+D 退出。")
    while True:
        try:
            user_input = input("你> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n再见！")
            return

        if not user_input:
            continue

        payload = ChatRequest(message=user_input, session_id=session_id)
        try:
            stream, _meta = await stream_reply(
                payload,
                request_id=str(uuid.uuid4()),
                settings=settings,
                llm_client=llm_client,
            )
        except LLMClientError as exc:
            print(f"[LLM 错误] {exc}")
            continue

        print("助手> ", end="", flush=True)
        async for chunk in stream:
            if not chunk:
                continue
            for ch in chunk:
                print(ch, end="", flush=True)
        print()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Terminal chat client for the Family Doctor Assistant.")
    parser.add_argument(
        "--session",
        default="cli-session",
        help="Optional session_id to keep context across turns.",
    )
    return parser.parse_args()


async def async_main() -> None:
    load_env_file()
    args = parse_args()
    settings = get_settings()
    llm_client = LLMClient(settings)
    try:
        await chat_loop(args.session, settings, llm_client)
    finally:
        await llm_client.aclose()


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
