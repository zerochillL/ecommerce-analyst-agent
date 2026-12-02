"""Minimal MCP server exposing the e-commerce DuckDB query tool."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import duckdb
import sqlglot
from fastmcp import FastMCP
from sqlglot import exp

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "retail.duckdb"

mcp = FastMCP("ecommerce-tools")


def _validate(sql: str) -> str:
    sql = sql.strip().rstrip(";").strip()
    if not sql:
        raise ValueError("SQL 不能为空")
    statements = sqlglot.parse(sql, read="duckdb")
    if len(statements) != 1:
        raise ValueError("只允许一条 SQL")
    if not isinstance(statements[0], (exp.Select, exp.Union)):
        raise ValueError("只允许 SELECT / UNION")
    forbidden = re.compile(
        r"\b(read_csv|read_csv_auto|read_parquet|read_json|read_json_auto|"
        r"read_text|read_blob|glob|sqlite_scan|postgres_scan|mysql_scan)\b",
        re.IGNORECASE,
    )
    if forbidden.search(sql):
        raise ValueError("禁止读取数据库之外的文件")
    return sql


@mcp.tool
def duckdb_query(sql: str, limit: int = 200) -> dict:
    """Run one read-only DuckDB SELECT against the e-commerce transactions database."""
    if not 1 <= limit <= 1000:
        raise ValueError("limit must be between 1 and 1000")
    sql = _validate(sql)
    if not DB.exists():
        raise FileNotFoundError(f"database not found: {DB}")

    con = duckdb.connect(str(DB), read_only=True)
    try:
        df = con.execute(f"SELECT * FROM ({sql}) AS _limited LIMIT {limit}").fetchdf()
    finally:
        con.close()

    return {
        "columns": [str(c) for c in df.columns],
        "rows": json.loads(df.to_json(orient="records", date_format="iso")),
        "row_count": len(df),
    }


if __name__ == "__main__":
    if "--http" in sys.argv:
        mcp.run(transport="http", host="127.0.0.1", port=8000)
    else:
        mcp.run()
