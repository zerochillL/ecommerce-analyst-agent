"""Inspect the real message list produced by one agent question."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
os.environ.setdefault("OPENHARNESS_CONFIG_DIR", str(ROOT / ".openharness"))

from openharness.engine.messages import TextBlock, ToolResultBlock, ToolUseBlock  # noqa: E402
from openharness.ui.runtime import build_runtime, close_runtime  # noqa: E402


async def main() -> None:
    bundle = await build_runtime(
        cwd=str(ROOT),
        model=os.getenv("OPENAI_MODEL", "deepseek-chat"),
        api_format="openai",
        permission_mode="auto",
    )
    try:
        async for _ in bundle.engine.submit_message("2011 年总 GMV 是多少？"):
            pass
        for index, message in enumerate(bundle.engine.messages):
            print(f"[{index}] role={message.role}")
            for block in message.content:
                if isinstance(block, TextBlock):
                    print("  text:", block.text[:120].replace("\n", " "))
                elif isinstance(block, ToolUseBlock):
                    print("  tool_use:", block.name, block.id, block.input)
                elif isinstance(block, ToolResultBlock):
                    print(
                        "  tool_result:",
                        block.tool_use_id,
                        "is_error=",
                        block.is_error,
                        block.content[:120].replace("\n", " "),
                    )
    finally:
        await close_runtime(bundle)


if __name__ == "__main__":
    asyncio.run(main())
