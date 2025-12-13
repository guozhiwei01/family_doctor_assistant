"""
Simple terminal chat client for the Family Doctor Assistant.

Usage:
    python backend/chat_cli.py            # uses .env at repo root if present
    python backend/chat_cli.py --session my-session
"""

from __future__ import annotations

import argparse
import asyncio
from services.chat_service import stream_reply
from services.env_loader import load_env_file


async def chat_loop(session_id: str) -> None:
    print("开始对话，Ctrl+C 或 Ctrl+D 退出。")
    while True:
        try:
            user_input = input("你> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n再见！")
            return

        if not user_input:
            continue

        stream, _meta = await stream_reply(user_input, session_id)
        print("助手> ", end="", flush=True)
        async for chunk in stream:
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


def main() -> None:
    load_env_file()
    args = parse_args()
    asyncio.run(chat_loop(args.session))


if __name__ == "__main__":
    main()
