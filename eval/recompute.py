"""Recompute correctness from saved predictions (no model calls)."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

from run_eval import DB, RESULTS, frames_equal, load_questions, load_results, run_sql, write_report


def main() -> None:
    questions = {q["id"]: q for q in load_questions()}
    con = duckdb.connect(str(DB), read_only=True)
    updated = []
    for row in load_results():
        item = questions[row["id"]]
        row["error"] = None
        row["correct"] = False
        try:
            if not row.get("pred_sql"):
                row["error"] = "no SQL captured"
            else:
                expected = run_sql(con, item["sql"])
                actual = run_sql(con, row["pred_sql"])
                row["correct"] = frames_equal(expected, actual)
        except Exception as exc:  # noqa: BLE001
            row["error"] = str(exc)
        updated.append(row)
    con.close()

    RESULTS.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in updated) + "\n",
        encoding="utf-8",
    )
    write_report(updated)
    correct = sum(row["correct"] for row in updated)
    print(f"recomputed {len(updated)} rows: {correct}/{len(updated)} = {correct / len(updated):.1%}")


if __name__ == "__main__":
    main()
