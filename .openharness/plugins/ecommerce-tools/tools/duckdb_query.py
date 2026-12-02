"""Read-only DuckDB query tool for the e-commerce analyst agent."""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

import duckdb
import sqlglot
from pydantic import BaseModel, Field
from sqlglot import exp
from openharness.tools.base import BaseTool, ToolExecutionContext, ToolResult

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.security import check_sql_role  # noqa: E402


class DuckDBQueryInput(BaseModel):
    sql: str = Field(
        description="一条只读 SELECT 查询；主要表是 transactions，正向销售用 sales 视图；字段包括 invoice_no、invoice_date、quantity、unit_price、revenue、customer_id、country 等。",
    )
    limit: int = Field(default=200, ge=1, le=1000, description="最多返回多少行")


class DuckDBQueryTool(BaseTool):
    name = "duckdb_query"
    description = (
        "对电商交易库执行一条只读 SQL（DuckDB 语法），返回列名和行数据。"
        "可查询 transactions 表和 sales 视图；禁止 INSERT/UPDATE/DELETE/DROP 等写操作和多语句。"
    )
    input_model = DuckDBQueryInput

    def is_read_only(self, arguments: BaseModel) -> bool:
        return True

    async def execute(self, arguments: BaseModel, context: ToolExecutionContext) -> ToolResult:
        assert isinstance(arguments, DuckDBQueryInput)
        db_path = Path(context.cwd) / "data" / "retail.duckdb"
        role = str(context.metadata.get("role", "manager"))
        return await asyncio.to_thread(self._run, arguments, db_path, role, Path(context.cwd))

    def _run(self, arguments: DuckDBQueryInput, db_path: Path, role: str, cwd: Path) -> ToolResult:
        try:
            sql = self._validate(arguments.sql)
            check_sql_role(sql, role, "duckdb_query", cwd)
            limited_sql = f"SELECT * FROM ({sql}) AS _limited LIMIT {arguments.limit}"

            if not db_path.exists():
                return ToolResult(
                    output=f"数据库不存在：{db_path}。请先在项目根目录运行 scripts/build_db.py。",
                    is_error=True,
                )

            con = duckdb.connect(str(db_path), read_only=True)
            try:
                df = con.execute(limited_sql).fetchdf()
            finally:
                con.close()

            payload = {
                "columns": [str(c) for c in df.columns],
                "rows": df.to_dict(orient="records"),
                "row_count": len(df),
                "truncated": len(df) >= arguments.limit,
            }
            return ToolResult(
                output=json.dumps(payload, ensure_ascii=False, default=str),
                metadata={"row_count": len(df), "truncated": len(df) >= arguments.limit},
            )
        except PermissionError as exc:
            return ToolResult(output=str(exc), is_error=True)
        except Exception as exc:  # noqa: BLE001 - tool errors must not crash the agent loop
            return ToolResult(output=f"SQL_ERROR: {exc}", is_error=True)

    @staticmethod
    def _validate(sql: str) -> str:
        sql = sql.strip().rstrip(";").strip()
        if not sql:
            raise ValueError("SQL 不能为空")

        statements = sqlglot.parse(sql, read="duckdb")
        if len(statements) != 1:
            raise ValueError("只允许一条 SQL 语句")
        expression = statements[0]
        if not isinstance(expression, (exp.Select, exp.Union)):
            raise ValueError("只允许 SELECT / UNION 查询，禁止写操作")

        # Block DuckDB file-reading table functions; the DB should be the only source.
        forbidden = re.compile(
            r"\b(read_csv|read_csv_auto|read_parquet|read_json|read_json_auto|"
            r"read_text|read_blob|glob|sqlite_scan|postgres_scan|mysql_scan)\b",
            re.IGNORECASE,
        )
        if forbidden.search(sql):
            raise ValueError("禁止读取数据库之外的文件或外部数据源")

        return sql
