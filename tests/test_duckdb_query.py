from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path

from openharness.tools.base import ToolExecutionContext

ROOT = Path(__file__).resolve().parents[1]
TOOL_PATH = ROOT / ".openharness" / "plugins" / "ecommerce-tools" / "tools" / "duckdb_query.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("duckdb_query_test", TOOL_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def ask(module, sql: str, limit: int = 5):
    tool = module.DuckDBQueryTool()
    context = ToolExecutionContext(cwd=ROOT)
    return asyncio.run(tool.execute(module.DuckDBQueryInput(sql=sql, limit=limit), context))


def test_count_rows():
    module = load_tool()
    result = ask(module, "SELECT count(*) AS rows FROM transactions")
    assert result.is_error is False
    assert "1067371" in result.output


def test_rejects_ddl():
    module = load_tool()
    result = ask(module, "DROP TABLE transactions")
    assert result.is_error is True


def test_rejects_multiple_statements():
    module = load_tool()
    result = ask(module, "SELECT 1; DROP TABLE transactions")
    assert result.is_error is True


def test_rejects_external_file_functions():
    module = load_tool()
    result = ask(module, "SELECT * FROM read_csv_auto('C:/Windows/win.ini')")
    assert result.is_error is True


def test_applies_limit():
    module = load_tool()
    result = ask(module, "SELECT * FROM transactions", limit=3)
    assert result.is_error is False
    assert '"row_count": 3' in result.output
