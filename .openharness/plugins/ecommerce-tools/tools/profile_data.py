"""Column-level data profiling for the e-commerce DuckDB."""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

import duckdb
from pydantic import BaseModel, Field
from openharness.tools.base import BaseTool, ToolExecutionContext, ToolResult

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.security import check_table_role  # noqa: E402


class ProfileDataInput(BaseModel):
    table: str = Field(default="transactions", description="要画像的表名，默认 transactions")


class ProfileDataTool(BaseTool):
    name = "profile_data"
    description = (
        "对交易表做列级画像：类型、最小值、最大值、唯一值、空值率。"
        "在不确定字段含义或数据质量时先用它。"
    )
    input_model = ProfileDataInput

    def is_read_only(self, arguments: BaseModel) -> bool:
        return True

    async def execute(self, arguments: BaseModel, context: ToolExecutionContext) -> ToolResult:
        assert isinstance(arguments, ProfileDataInput)
        db_path = Path(context.cwd) / "data" / "retail.duckdb"
        role = str(context.metadata.get("role", "manager"))
        return await asyncio.to_thread(self._run, arguments, db_path, role, Path(context.cwd))

    def _run(self, arguments: ProfileDataInput, db_path: Path, role: str, cwd: Path) -> ToolResult:
        try:
            table = arguments.table.strip()
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table):
                raise ValueError("非法表名")
            check_table_role(table, role, "profile_data", cwd)
            if not db_path.exists():
                return ToolResult(output=f"数据库不存在：{db_path}", is_error=True)

            con = duckdb.connect(str(db_path), read_only=True)
            try:
                df = con.sql(f"SUMMARIZE {table}").fetchdf()
            finally:
                con.close()

            df = df.where(df.notna(), None)
            payload = {
                "table": table,
                "columns": df.to_dict(orient="records"),
            }
            return ToolResult(
                output=json.dumps(payload, ensure_ascii=False, default=str),
                metadata={"columns": len(df)},
            )
        except PermissionError as exc:
            return ToolResult(output=str(exc), is_error=True)
        except Exception as exc:  # noqa: BLE001
            return ToolResult(output=f"PROFILE_ERROR: {exc}", is_error=True)
