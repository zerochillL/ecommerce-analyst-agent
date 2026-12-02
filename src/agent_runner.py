"""Shared agent runner for the Streamlit UI and the evaluation harness."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
os.environ.setdefault("OPENHARNESS_CONFIG_DIR", str(ROOT / ".openharness"))

from openharness.engine.stream_events import (  # noqa: E402
    AssistantTextDelta,
    AssistantTurnComplete,
    ErrorEvent,
    ToolExecutionCompleted,
    ToolExecutionStarted,
)
from openharness.ui.runtime import build_runtime, close_runtime  # noqa: E402

from src.security import normalize_role  # noqa: E402

ROLE_RULES = {
    "manager": "You may query `sales` and `transactions` for all countries.",
    "uk_analyst": (
        "You may only query `sales_uk` and `transactions_uk` (United Kingdom). "
        "Never query `sales` or `transactions`; if the user asks for other countries, "
        "explain that the role does not have access."
    ),
}


async def run_agent(question: str, role: str = "manager") -> dict[str, Any]:
    """Run one question through OpenHarness and collect text, tools, and charts."""
    role = normalize_role(role)
    bundle = await build_runtime(
        cwd=str(ROOT),
        model=os.getenv("OPENAI_MODEL", "deepseek-chat"),
        api_format="openai",
        permission_mode="auto",
    )
    bundle.engine.tool_metadata["role"] = role
    bundle.engine.set_system_prompt(
        bundle.engine.system_prompt
        + f"\n\n## Access control\nCurrent role: {role}. {ROLE_RULES[role]}"
    )
    text: list[str] = []
    tool_events: list[dict[str, Any]] = []
    figures: list[str] = []
    usage = None
    error = None
    try:
        async for event in bundle.engine.submit_message(question):
            if isinstance(event, AssistantTextDelta):
                text.append(event.text)
            elif isinstance(event, ToolExecutionStarted):
                # Text before a tool call is usually preamble/reasoning; keep only
                # the final assistant turn so the answer starts with the conclusion.
                text.clear()
                tool_events.append(
                    {"phase": "start", "tool": event.tool_name, "input": event.tool_input}
                )
            elif isinstance(event, ToolExecutionCompleted):
                tool_events.append(
                    {
                        "phase": "end",
                        "tool": event.tool_name,
                        "output": event.output,
                        "is_error": event.is_error,
                    }
                )
                try:
                    payload = json.loads(event.output)
                    if isinstance(payload, dict) and "figure" in payload:
                        figures.append(json.dumps(payload["figure"]))
                except Exception:
                    pass
            elif isinstance(event, AssistantTurnComplete):
                usage = event.usage
            elif isinstance(event, ErrorEvent):
                error = event.message
    finally:
        await close_runtime(bundle)

    return {
        "answer": "".join(text).strip() or (error or "没有返回内容"),
        "tools": tool_events,
        "figures": figures,
        "usage": str(usage) if usage else "",
        "error": error,
        "role": role,
    }


def extract_sql(tool_events: list[dict[str, Any]]) -> str | None:
    """Return the last SQL string passed to duckdb_query or make_chart."""
    for event in reversed(tool_events):
        if event.get("phase") != "start":
            continue
        if event.get("tool") in {"duckdb_query", "make_chart"}:
            sql = (event.get("input") or {}).get("sql")
            if isinstance(sql, str) and sql.strip():
                return sql.strip()
    return None
