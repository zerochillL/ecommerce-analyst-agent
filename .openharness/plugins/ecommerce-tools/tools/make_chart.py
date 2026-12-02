"""Chart tool: run a read-only SQL query and return a Plotly figure spec."""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path
from typing import Literal

import duckdb
import plotly.express as px
import sqlglot
from pydantic import BaseModel, Field
from sqlglot import exp
from openharness.tools.base import BaseTool, ToolExecutionContext, ToolResult

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.security import check_sql_role  # noqa: E402


class MakeChartInput(BaseModel):
    sql: str = Field(description="一条只读 SELECT，返回用于画图的数据")
    x: str = Field(description="x 轴/分类字段名")
    y: str = Field(description="y 轴/数值字段名")
    chart_type: Literal["line", "bar", "scatter", "pie"] = Field(default="line")
    title: str = Field(default="", description="图表标题")


class MakeChartTool(BaseTool):
    name = "make_chart"
    description = (
        "执行一条只读 SELECT 并返回 Plotly 图表 JSON。"
        "适合趋势用 line、对比用 bar、关系用 scatter、占比用 pie。"
    )
    input_model = MakeChartInput

    def is_read_only(self, arguments: BaseModel) -> bool:
        return True

    async def execute(self, arguments: BaseModel, context: ToolExecutionContext) -> ToolResult:
        assert isinstance(arguments, MakeChartInput)
        db_path = Path(context.cwd) / "data" / "retail.duckdb"
        role = str(context.metadata.get("role", "manager"))
        return await asyncio.to_thread(self._run, arguments, db_path, role, Path(context.cwd))

    def _run(self, arguments: MakeChartInput, db_path: Path, role: str, cwd: Path) -> ToolResult:
        try:
            sql = self._validate(arguments.sql)
            check_sql_role(sql, role, "make_chart", cwd)
            if not db_path.exists():
                return ToolResult(output=f"数据库不存在：{db_path}", is_error=True)

            con = duckdb.connect(str(db_path), read_only=True)
            try:
                df = con.execute(f"SELECT * FROM ({sql}) AS _chart LIMIT 5000").fetchdf()
            finally:
                con.close()

            if df.empty:
                return ToolResult(output="CHART_ERROR: 查询没有返回数据", is_error=True)
            missing = [c for c in (arguments.x, arguments.y) if c not in df.columns]
            if missing:
                return ToolResult(
                    output=f"CHART_ERROR: 结果里没有列 {missing}；实际列：{list(df.columns)}",
                    is_error=True,
                )

            if arguments.chart_type == "bar":
                fig = px.bar(df, x=arguments.x, y=arguments.y, title=arguments.title)
            elif arguments.chart_type == "scatter":
                fig = px.scatter(df, x=arguments.x, y=arguments.y, title=arguments.title)
            elif arguments.chart_type == "pie":
                fig = px.pie(df, names=arguments.x, values=arguments.y, title=arguments.title)
            else:
                fig = px.line(df, x=arguments.x, y=arguments.y, title=arguments.title, markers=True)

            fig.update_layout(template="plotly_white", margin=dict(l=40, r=20, t=50, b=40))
            return ToolResult(
                output=json.dumps({"figure": json.loads(fig.to_json()), "row_count": len(df)}, ensure_ascii=False),
                metadata={"row_count": len(df)},
            )
        except PermissionError as exc:
            return ToolResult(output=str(exc), is_error=True)
        except Exception as exc:  # noqa: BLE001
            return ToolResult(output=f"CHART_ERROR: {exc}", is_error=True)

    @staticmethod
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
