"""Smoke test for the MCP server using FastMCP's client."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from fastmcp import Client

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "mcp_server" / "server.py"
HTTP_URL = "http://127.0.0.1:8000/mcp"


async def main() -> None:
    target = HTTP_URL if "--http" in sys.argv else SERVER
    async with Client(target) as client:
        tools = await client.list_tools()
        print("tools:", [tool.name for tool in tools])
        result = await client.call_tool(
            "duckdb_query",
            {"sql": "SELECT count(*) AS rows FROM transactions", "limit": 5},
        )
        print(json.dumps(result, ensure_ascii=False, default=str)[:800])


if __name__ == "__main__":
    asyncio.run(main())
