"""Minimal table-level RBAC for the demo tools."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import sqlglot
from sqlglot import exp

ROLE_TABLES: dict[str, set[str]] = {
    "manager": {"sales", "transactions"},
    "uk_analyst": {"sales_uk", "transactions_uk"},
}


def normalize_role(role: str | None) -> str:
    return role if role in ROLE_TABLES else "manager"


def allowed_tables(role: str | None) -> set[str]:
    return set(ROLE_TABLES[normalize_role(role)])


def audit(
    cwd: str | Path,
    *,
    role: str,
    tool: str,
    sql: str | None,
    allowed: bool,
    reason: str = "",
) -> None:
    """Append one JSON line; audit failures must not break the tool."""
    try:
        path = Path(cwd) / "logs" / "audit.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        record: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "role": normalize_role(role),
            "tool": tool,
            "sql": (sql or "")[:1000],
            "allowed": allowed,
            "reason": reason,
        }
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        pass


def check_sql_role(sql: str, role: str | None, tool: str, cwd: str | Path) -> str:
    """Raise PermissionError if the SQL references a table outside the role."""
    role = normalize_role(role)
    allowed = allowed_tables(role)
    expression = sqlglot.parse_one(sql, read="duckdb")
    cte_names = {
        cte.alias_or_name.lower()
        for cte in expression.find_all(exp.CTE)
        if cte.alias_or_name
    }
    table_names = {
        table.name.lower()
        for table in expression.find_all(exp.Table)
        if table.name
    }
    denied = sorted(table_names - allowed - cte_names)
    if denied:
        reason = f"role={role} cannot access {', '.join(denied)}; allowed: {', '.join(sorted(allowed))}"
        audit(cwd, role=role, tool=tool, sql=sql, allowed=False, reason=reason)
        raise PermissionError(f"PERMISSION_DENIED: {reason}")

    audit(cwd, role=role, tool=tool, sql=sql, allowed=True)
    return role


def check_table_role(table: str, role: str | None, tool: str, cwd: str | Path) -> str:
    role = normalize_role(role)
    allowed = allowed_tables(role)
    if table.lower() not in allowed:
        reason = f"role={role} cannot access {table}; allowed: {', '.join(sorted(allowed))}"
        audit(cwd, role=role, tool=tool, sql=f"PROFILE {table}", allowed=False, reason=reason)
        raise PermissionError(f"PERMISSION_DENIED: {reason}")

    audit(cwd, role=role, tool=tool, sql=f"PROFILE {table}", allowed=True)
    return role
