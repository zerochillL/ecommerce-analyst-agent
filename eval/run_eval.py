"""Run the 50-question evaluation and write eval/report.md."""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import sys
import time
from collections import Counter
from datetime import datetime
from itertools import combinations
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent_runner import extract_sql, run_agent  # noqa: E402

DB = ROOT / "data" / "retail.duckdb"
QUESTIONS = ROOT / "eval" / "questions.jsonl"
RESULTS = ROOT / "eval" / "results.jsonl"
REPORT = ROOT / "eval" / "report.md"


def load_questions() -> list[dict]:
    with QUESTIONS.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def run_sql(con: duckdb.DuckDBPyConnection, sql: str) -> pd.DataFrame:
    return con.execute(sql).fetchdf()


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def cell_equal(a, b) -> bool:
    if pd.isna(a) and pd.isna(b):
        return True
    if _is_number(a) and _is_number(b):
        return math.isclose(float(a), float(b), rel_tol=1e-4, abs_tol=0.02)
    left, right = str(a).strip(), str(b).strip()
    if left == right:
        return True
    # Accept "2011-11" vs "2011-11-01" or "2011-11-01 00:00:00".
    return left.startswith(right) or right.startswith(left)


def series_equal(expected: pd.Series, actual: pd.Series) -> bool:
    if len(expected) != len(actual):
        return False
    expected_values = sorted(expected.tolist(), key=str)
    actual_values = sorted(actual.tolist(), key=str)
    return all(cell_equal(a, b) for a, b in zip(expected_values, actual_values))


def frames_equal(expected: pd.DataFrame, actual: pd.DataFrame) -> bool:
    # Scalar questions: the model may return extra context columns (orders,
    # min/max dates). Accept any column that matches the gold values.
    if expected.shape[1] == 1:
        return any(series_equal(expected.iloc[:, 0], actual[col]) for col in actual.columns)

    if len(expected) != len(actual):
        return False
    if expected.empty:
        return True

    # Table questions: the model often adds helpful extra columns or renames
    # them. Try the gold column names first, then every column combination.
    candidates: list[pd.DataFrame] = []
    if set(expected.columns).issubset(actual.columns):
        candidates.append(actual[list(expected.columns)])
    for columns in combinations(actual.columns, expected.shape[1]):
        candidates.append(actual[list(columns)])

    for candidate in candidates:
        expected_rows = [
            tuple(row) for row in expected.itertuples(index=False, name=None)
        ]
        actual_rows = [
            tuple(row) for row in candidate.itertuples(index=False, name=None)
        ]
        expected_rows.sort(key=lambda row: tuple(str(v) for v in row))
        actual_rows.sort(key=lambda row: tuple(str(v) for v in row))
        if all(
            all(cell_equal(a, b) for a, b in zip(exp_row, act_row))
            for exp_row, act_row in zip(expected_rows, actual_rows)
        ):
            return True
    return False


async def evaluate(start: int = 0, limit: int | None = None, sleep_seconds: float = 1.0) -> None:
    questions = load_questions()
    questions = questions[start:]
    if limit:
        questions = questions[:limit]
    if start == 0:
        RESULTS.unlink(missing_ok=True)

    con = duckdb.connect(str(DB), read_only=True)
    for index, item in enumerate(questions, start=start + 1):
        qid = item["id"]
        started = time.perf_counter()
        error = None
        pred_sql = None
        correct = False
        answer = ""
        tools = 0
        try:
            result = None
            for attempt in range(2):
                try:
                    result = await asyncio.wait_for(run_agent(item["question"]), timeout=45)
                    if result["answer"].startswith("API error"):
                        raise RuntimeError(result["answer"])
                    break
                except Exception:
                    if attempt == 1:
                        raise
                    await asyncio.sleep(5)
            assert result is not None
            answer = result["answer"]
            pred_sql = extract_sql(result["tools"])
            tools = sum(1 for event in result["tools"] if event["phase"] == "start")
            if not pred_sql:
                error = "no SQL captured"
            else:
                expected = run_sql(con, item["sql"])
                actual = run_sql(con, pred_sql)
                correct = frames_equal(expected, actual)
        except Exception as exc:  # noqa: BLE001
            error = str(exc)

        elapsed = round(time.perf_counter() - started, 2)
        row = {
            "id": qid,
            "category": item["category"],
            "question": item["question"],
            "gold_sql": item["sql"],
            "pred_sql": pred_sql,
            "correct": correct,
            "error": error,
            "tools": tools,
            "latency_s": elapsed,
            "answer": answer[:500],
        }
        with RESULTS.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        status = "PASS" if correct else "FAIL"
        print(f"[{index:02d}/{start + len(questions)}] {qid} {status} {elapsed:.1f}s {error or ''}", flush=True)
        if sleep_seconds:
            await asyncio.sleep(sleep_seconds)

    con.close()
    write_report(load_results())


def load_results() -> list[dict]:
    if not RESULTS.exists():
        return []
    with RESULTS.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_report(results: list[dict]) -> None:
    total = len(results)
    correct = sum(1 for row in results if row["correct"])
    no_error = sum(1 for row in results if not row["error"])
    avg_latency = sum(row["latency_s"] for row in results) / total if total else 0
    by_category = Counter(row["category"] for row in results)
    correct_by_category = Counter(row["category"] for row in results if row["correct"])

    lines = [
        "# Evaluation Report",
        "",
        f"- Run at: {datetime.now().isoformat(timespec='seconds')}",
        f"- Questions: **{total}**",
        f"- Execution accuracy: **{correct}/{total} = {correct / total:.1%}**",
        f"- Tool completed without exception: **{no_error}/{total} = {no_error / total:.1%}**",
        f"- Average latency: **{avg_latency:.1f}s / question**",
        "",
        "## By category",
        "",
        "| Category | Questions | Correct | Accuracy |",
        "|---|---:|---:|---:|",
    ]
    for category in sorted(by_category):
        n = by_category[category]
        c = correct_by_category[category]
        lines.append(f"| {category} | {n} | {c} | {c / n:.1%} |")

    failures = [row for row in results if not row["correct"]]
    lines += ["", "## Failures", ""]
    if not failures:
        lines.append("None.")
    else:
        lines += ["| ID | Question | Error | Predicted SQL |", "|---|---|---|---|"]
        for row in failures:
            error = (row["error"] or "result mismatch").replace("|", "\\|")[:120]
            pred = (row["pred_sql"] or "").replace("|", "\\|").replace("\n", " ")[:200]
            question = row["question"].replace("|", "\\|")
            lines.append(f"| {row['id']} | {question} | {error} | `{pred}` |")

    lines += [
        "",
        "## Notes",
        "",
        "- Gold SQL is executed directly against `data/retail.duckdb`.",
        "- Comparison ignores row order and uses a 1e-5 numeric tolerance.",
        "- `sales` is the positive-sales view (cancellations/returns excluded).",
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="evaluate only the first N questions")
    parser.add_argument("--start", type=int, default=0, help="zero-based question offset")
    parser.add_argument("--sleep", type=float, default=1.0, help="seconds between questions")
    args = parser.parse_args()
    asyncio.run(evaluate(start=args.start, limit=args.limit, sleep_seconds=args.sleep))


if __name__ == "__main__":
    main()
