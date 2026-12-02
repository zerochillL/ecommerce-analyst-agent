from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path

from openharness.tools.base import ToolExecutionContext

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".openharness" / "plugins" / "ecommerce-tools" / "tools"


def load(name: str):
    path = TOOLS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"{name}_rbac_test", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def run_query(sql: str, role: str):
    module = load("duckdb_query")
    tool = module.DuckDBQueryTool()
    context = ToolExecutionContext(cwd=ROOT, metadata={"role": role})
    return asyncio.run(
        tool.execute(module.DuckDBQueryInput(sql=sql, limit=5), context)
    )


def test_manager_can_query_sales():
    result = run_query("SELECT count(*) AS rows FROM sales", "manager")
    assert result.is_error is False


def test_uk_analyst_cannot_query_all_sales():
    result = run_query("SELECT count(*) AS rows FROM sales", "uk_analyst")
    assert result.is_error is True
    assert "PERMISSION_DENIED" in result.output


def test_uk_analyst_can_query_uk_view():
    result = run_query("SELECT count(*) AS rows FROM sales_uk", "uk_analyst")
    assert result.is_error is False


def test_uk_analyst_cannot_profile_all_transactions():
    module = load("profile_data")
    tool = module.ProfileDataTool()
    context = ToolExecutionContext(cwd=ROOT, metadata={"role": "uk_analyst"})
    result = asyncio.run(
        tool.execute(module.ProfileDataInput(table="transactions"), context)
    )
    assert result.is_error is True
    assert "PERMISSION_DENIED" in result.output


def test_audit_log_written():
    run_query("SELECT count(*) AS rows FROM sales_uk", "uk_analyst")
    audit = ROOT / "logs" / "audit.jsonl"
    assert audit.exists()
    assert "uk_analyst" in audit.read_text(encoding="utf-8")
