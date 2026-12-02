"""Smoke test: run one question through the OpenHarness runtime."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
os.environ.setdefault("OPENHARNESS_CONFIG_DIR", str(ROOT / ".openharness"))

from openharness.engine.stream_events import (  # noqa: E402
    AssistantTextDelta,
    AssistantTurnComplete,
    ErrorEvent,
    ToolExecutionCompleted,
    ToolExecutionStarted,
)
from openharness.ui.runtime import build_runtime, close_runtime  # noqa: E402


async def main() -> None:
    bundle = await build_runtime(
        cwd=str(ROOT),
        model=os.getenv("OPENAI_MODEL", "deepseek-chat"),
        api_format="openai",
        permission_mode="auto",
    )
    try:
        text: list[str] = []
        async for event in bundle.engine.submit_message(
            "2011 年总 GMV 是多少？只回答数字和口径。"
        ):
            if isinstance(event, AssistantTextDelta):
                text.append(event.text)
            elif isinstance(event, ToolExecutionStarted):
                print(f"\n[TOOL START] {event.tool_name} {event.tool_input}")
            elif isinstance(event, ToolExecutionCompleted):
                print(f"[TOOL END] {event.tool_name} error={event.is_error} {event.output[:300]}")
            elif isinstance(event, AssistantTurnComplete):
                print(f"\n[USAGE] {event.usage}")
            elif isinstance(event, ErrorEvent):
                print(f"\n[ERROR] {event.message}")
        print("\n[ANSWER]")
        print("".join(text))
    finally:
        await close_runtime(bundle)


if __name__ == "__main__":
    asyncio.run(main())
