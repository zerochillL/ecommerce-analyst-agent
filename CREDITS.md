# Credits and attribution

This repository is **not** a reproduction of an existing agent project. It builds on an open-source agent runtime and adds original domain code, evaluation data, and UI.

## OpenHarness

- Project: **OpenHarness** — https://github.com/HKUDS/OpenHarness
- License: MIT
- Role: agent loop, tool registry, permission checks, skill loading, context compaction.
- This repo does **not** vendor OpenHarness source. It is installed as the `openharness-ai` Python dependency. The plugin tools, `SKILL.md`, the 50 evaluation questions, the Streamlit UI, and the README are original to this repository.

## Dataset

- Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository.
- DOI: https://doi.org/10.24432/C5CG6D
- License: CC BY 4.0
- The raw 43 MB Excel file is downloaded by `scripts/download_data.py` and is not committed.
- A 24 MB derived `data/retail.duckdb` is committed for the public Streamlit demo.

## Other open-source dependencies

| Dependency | License | Use |
|---|---|---|
| DuckDB | MIT | analytical database |
| Streamlit | Apache-2.0 | demo UI |
| Plotly | MIT | charts |
| FastMCP | Apache-2.0 | MCP server |
| pandas | BSD-3-Clause | data preparation |
| sqlglot | MIT | SQL AST validation |
| pytest | MIT | tests |

See `requirements.txt` for the full dependency list. Each dependency retains its own copyright and license.

## Evaluation scope

The 50 questions in `eval/questions.jsonl` and their gold SQL were authored for this repository. They are **not** copied from τ-bench, Spider, BIRD, or another benchmark. The evaluation runner executes both gold and predicted SQL against the same DuckDB file and compares result sets.
