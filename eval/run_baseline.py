"""Direct-LLM baseline for the 50-question benchmark.

Baseline = one model call per question, schema in the prompt, no tools, no
Skill, no execution feedback. The agent path is evaluated by run_eval.py.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

import duckdb
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.run_eval import frames_equal, run_sql  # noqa: E402

load_dotenv(ROOT / ".env")
QUESTIONS = ROOT / "eval" / "questions.jsonl"
RESULTS = ROOT / "eval" / "baseline_results.jsonl"
REPORT = ROOT / "eval" / "baseline_report.md"

SCHEMA = """
Table transactions:
  invoice_no VARCHAR, stock_code VARCHAR, description VARCHAR,
  quantity BIGINT, invoice_date TIMESTAMP, unit_price DOUBLE,
  customer_id BIGINT, country VARCHAR, revenue DOUBLE,
  is_cancellation BOOLEAN, is_return BOOLEAN, is_missing_customer BOOLEAN

View sales (already filtered to positive sales):
  SELECT * FROM transactions
  WHERE NOT is_cancellation AND quantity > 0 AND unit_price > 0

Data range: 2009-12-01 to 2011-12-09. Currency: GBP.
"""

SYSTEM = """You are a senior analytics engineer. Write exactly one DuckDB SQL query that answers the question.
Return only the SQL, no explanation, no markdown fences."""


def load_questions() -> list[dict]:
    with QUESTIONS.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def call_model(question: str) -> tuple[str, dict]:
    base = os.environ["OPENAI_BASE_URL"].rstrip("/")
    key = os.environ["OPENAI_API_KEY"]
    model = os.environ.get("OPENAI_MODEL", "deepseek-chat")
    response = requests.post(
        base + "/chat/completions",
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        json={
            "model": model,
            "temperature": 0,
            "max_tokens": 700,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {
                    "role": "user",
                    "content": f"{SCHEMA}\nQuestion: {question}\nSQL:",
                },
            ],
        },
        timeout=90,
    )
    response.raise_for_status()
    payload = response.json()
    content = payload["choices"][0]["message"]["content"]
    return content, payload.get("usage", {})


def extract_sql(text: str) -> str | None:
    text = text.strip()
    fenced = re.search(r"```(?:sql)?\s*(.*?)```", text, re.IGNORECASE | re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()
    match = re.search(r"(?is)\b(SELECT|WITH)\b.*", text)
    if not match:
        return None
    sql = match.group(0).strip()
    return sql.rstrip(";").strip() or None


def evaluate(limit: int | None = None) -> None:
    questions = load_questions()
    if limit:
        questions = questions[:limit]
    RESULTS.unlink(missing_ok=True)

    con = duckdb.connect(str(ROOT / "data" / "retail.duckdb"), read_only=True)
    rows: list[dict] = []
    for index, item in enumerate(questions, start=1):
        started = time.perf_counter()
        sql = None
        error = None
        correct = False
        usage = {}
        raw = ""
        try:
            for attempt in range(2):
                try:
                    raw, usage = call_model(item["question"])
                    break
                except Exception:
                    if attempt == 1:
                        raise
                    time.sleep(3)
            sql = extract_sql(raw)
            if not sql:
                error = "no SQL in response"
            else:
                expected = run_sql(con, item["sql"])
                actual = run_sql(con, sql)
                correct = frames_equal(expected, actual)
        except Exception as exc:  # noqa: BLE001
            error = str(exc)

        elapsed = round(time.perf_counter() - started, 2)
        row = {
            "id": item["id"],
            "category": item["category"],
            "question": item["question"],
            "gold_sql": item["sql"],
            "pred_sql": sql,
            "correct": correct,
            "error": error,
            "latency_s": elapsed,
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "raw": raw[:500],
        }
        rows.append(row)
        with RESULTS.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(
            f"[{index:02d}/{len(questions)}] {item['id']} "
            f"{'PASS' if correct else 'FAIL'} {elapsed:.1f}s {error or ''}",
            flush=True,
        )

    con.close()
    write_report(rows)


def write_report(rows: list[dict]) -> None:
    total = len(rows)
    correct = sum(row["correct"] for row in rows)
    by_category = Counter(row["category"] for row in rows)
    correct_by_category = Counter(row["category"] for row in rows if row["correct"])
    avg_latency = sum(row["latency_s"] for row in rows) / total if total else 0

    lines = [
        "# Direct-LLM Baseline Report",
        "",
        "One model call per question. Schema in the prompt. No tools, no Skill, no execution feedback.",
        "",
        f"- Questions: **{total}**",
        f"- Execution accuracy: **{correct}/{total} = {correct / total:.1%}**",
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

    failures = [row for row in rows if not row["correct"]]
    lines += ["", "## Failures", ""]
    if not failures:
        lines.append("None.")
    else:
        lines += ["| ID | Question | Error | Predicted SQL |", "|---|---|---|---|"]
        for row in failures:
            error = (row["error"] or "result mismatch").replace("|", "\\|")[:100]
            sql = (row["pred_sql"] or "").replace("|", "\\|").replace("\n", " ")[:160]
            question = row["question"].replace("|", "\\|")
            lines.append(f"| {row['id']} | {question} | {error} | `{sql}` |")

    lines += ["", "## Notes", "", "- Same gold SQL and comparison logic as the agent evaluation.", ""]
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    evaluate(limit=args.limit)


if __name__ == "__main__":
    main()
