"""Smoke test for the chart path (skill + duckdb_query + make_chart)."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent_runner import run_agent  # noqa: E402


async def main() -> None:
    result = await run_agent("近 12 个月每月 GMV 趋势，画折线图。")
    print("ANSWER:\n", result["answer"])
    print("\nTOOLS:")
    for event in result["tools"]:
        if event["phase"] == "start":
            print(" start", event["tool"], event["input"])
        else:
            print(" end  ", event["tool"], "error=", event["is_error"], event["output"][:200])
    print("\nFIGURES:", len(result["figures"]))
    print("USAGE:", result["usage"])


if __name__ == "__main__":
    asyncio.run(main())
