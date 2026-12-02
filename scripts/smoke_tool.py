"""Standalone smoke test for the DuckDB plugin tool (no LLM needed)."""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path

from openharness.tools.base import ToolExecutionContext

ROOT = Path(__file__).resolve().parents[1]
TOOL_PATH = ROOT / ".openharness" / "plugins" / "ecommerce-tools" / "tools" / "duckdb_query.py"


def load_tool_module():
    spec = importlib.util.spec_from_file_location("duckdb_query_plugin", TOOL_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {TOOL_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def main() -> None:
    module = load_tool_module()
    tool = module.DuckDBQueryTool()
    context = ToolExecutionContext(cwd=ROOT)

    cases = [
        "SELECT count(*) AS rows FROM transactions",
        "SELECT country, round(sum(revenue), 2) AS revenue FROM transactions GROUP BY country ORDER BY revenue DESC LIMIT 5",
        "DROP TABLE transactions",
        "SELECT * FROM transactions; DROP TABLE transactions",
    ]
    for sql in cases:
        result = await tool.execute(module.DuckDBQueryInput(sql=sql, limit=5), context)
        print("-" * 80)
        print("SQL:", sql)
        print("is_error:", result.is_error)
        print("output:", result.output[:500])


if __name__ == "__main__":
    asyncio.run(main())
