# E-commerce Analyst Agent

An LLM agent that answers e-commerce questions end-to-end: it loads the business skill, writes DuckDB SQL, runs it, draws a chart, and explains the result.

Built on **OpenHarness** (agent loop, tool registry, permissions, skills) with **DuckDB** and **Streamlit**. Evaluated on a **50-question execution-accuracy benchmark**.

```
Question -> OpenHarness runtime -> ecommerce-analyst skill
         -> duckdb_query / make_chart / profile_data
         -> DuckDB (1,067,371 rows) -> answer + chart
```

## Why this project

Most "text-to-SQL" demos stop at a prompt. This one focuses on the parts that make an agent usable:

- a real **agent harness** (tool loop, permission checks, context compaction, skill loading);
- a **read-only SQL tool** with AST validation, single-statement enforcement, `LIMIT`, and file-function blocking;
- **business semantics encoded once** in a `sales` view and a `SKILL.md`, instead of being re-explained in every prompt;
- a **minimal RBAC layer** that enforces table-level access in the tools, not in the prompt;
- a **reproducible 50-question evaluation** with execution accuracy, not cherry-picked screenshots.

## Demo

**Live app:** [ecommerce-analyst-agent.streamlit.app](https://ecommerce-analyst-agent-xkq8el4yvgydo8d3q7happt.streamlit.app/)

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://ecommerce-analyst-agent-xkq8el4yvgydo8d3q7happt.streamlit.app/)

The free Streamlit instance may sleep; the first request can take a few seconds.

Use the sidebar **Role** selector to try `manager` (all countries) vs `uk_analyst`
(UK-only). A `uk_analyst` query against `sales` is rejected by the tool layer.

Run locally:

```powershell
streamlit run ui/streamlit_app.py
```

Example questions:

- 2011 年总 GMV 是多少？
- 近 12 个月每月 GMV 趋势，画折线图。
- 2011 年销售额 Top 10 的国家，画柱状图。
- 取消单占比和退款率是多少？

## Architecture

```mermaid
flowchart LR
    U[User] --> UI[Streamlit UI]
    UI --> R[OpenHarness Runtime]
    R --> S[Skill: ecommerce-analyst]
    R --> T1[duckdb_query]
    R --> T2[make_chart]
    R --> T3[profile_data]
    T1 --> DB[(DuckDB: transactions + sales)]
    T2 --> DB
    T3 --> DB
    DB --> A[Answer + Plotly chart]
```

The agent is a **plugin** for OpenHarness:

```
.openharness/
├─ plugins/ecommerce-tools/
│  ├─ plugin.json
│  └─ tools/
│     ├─ duckdb_query.py
│     ├─ make_chart.py
│     └─ profile_data.py
└─ skills/ecommerce-analyst/SKILL.md
```

## Data

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) — 1,067,371 transaction lines from a UK online retailer, 2009-12-01 to 2011-12-09.

Data quality:

| Metric | Value |
|---|---:|
| Rows | 1,067,371 |
| Distinct customers | 5,942 |
| Missing `customer_id` | 22.77% |
| Cancellation rows | 1.83% |
| Return rows | 2.15% |
| Positive sales | £20,972,594.57 |
| Net revenue (incl. negative adjustments) | £19,287,250.57 |

## Evaluation

A 50-question benchmark over 2011 data, graded by **executing** the predicted SQL and comparing result sets (order-insensitive, numeric-tolerant). No LLM judge.

| Metric | Direct LLM baseline | Agent (OpenHarness + Skill + tools) |
|---|---:|---:|
| Execution accuracy | **39/50 = 78.0%** | **43/50 = 86.0%** |
| Average latency | 1.2s / question | 5.8s / question |
| Tool calls completed | — | 50/50 = 100% |

The agent is **+8 percentage points** more accurate, at the cost of ~5x latency. That is the tradeoff this project is about: tool execution, business rules, and auditability are not free.

| Category | Questions | Correct | Accuracy |
|---|---:|---:|---:|
| Aggregation | 10 | 9 | 90.0% |
| Customer | 10 | 9 | 90.0% |
| Quality | 10 | 8 | 80.0% |
| Ranking | 10 | 9 | 90.0% |
| Trend | 10 | 8 | 80.0% |

**What changed between the 62% and 86% runs?** The first agent run lost most ranking questions: it omitted `LIMIT 1`, grouped products by `stock_code` instead of `description`, returned percentages where the gold answer was a ratio, and added extra context columns. We added explicit **output-shape rules** to `SKILL.md` and `CLAUDE.md`:

- single-value questions: exactly one column and one row
- "highest/lowest": `ORDER BY ... LIMIT 1`
- "Top N": `ORDER BY ... LIMIT N`
- "商品": group by `description`
- ratios: decimal `0–1`, not `* 100`
- no extra columns in table answers

Ranking went from **30% to 90%**, and overall from **62% to 86%**. This is the project's main story: an eval-driven iteration, not a one-shot prompt.

The direct-LLM baseline gets the schema and the `sales` definition, but no Skill, no tools, and no execution feedback. Its report is in [`eval/baseline_report.md`](eval/baseline_report.md); the agent failures are in [`eval/report.md`](eval/report.md).

The remaining 7 agent failures are mostly refund/date/RFM edge cases, not ranking. The model is a general chat model, not a fine-tuned SQL model; the contribution is the harness, the business semantics, and the reproducible evaluation, not a SOTA score.

## Quickstart

Requires Python 3.12+ and an OpenAI-compatible model endpoint (DeepSeek is used in development).

```powershell
git clone https://github.com/zerochillL/ecommerce-analyst-agent.git
cd ecommerce-analyst-agent

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

copy .env.example .env
# edit .env: OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL

python scripts/download_data.py
python scripts/build_db.py

$env:OPENHARNESS_CONFIG_DIR = "$PWD\.openharness"
streamlit run ui/streamlit_app.py
```

CLI:

```powershell
$env:OPENHARNESS_CONFIG_DIR = "$PWD\.openharness"
.\.venv\Scripts\openh.exe -p "2011 年总 GMV 是多少？" -m deepseek-chat --api-format openai --permission-mode auto
```

Run the evaluation:

```powershell
.\.venv\Scripts\python.exe eval\run_eval.py --sleep 1
```

Run the direct-LLM baseline:

```powershell
.\.venv\Scripts\python.exe eval\run_baseline.py
```

## Deploy

**Streamlit Community Cloud:** push the repo, create an app with main file
`ui/streamlit_app.py`, add `OPENAI_API_KEY` / `OPENAI_BASE_URL` /
`OPENAI_MODEL` as secrets, then deploy. A 24 MB `data/retail.duckdb` is
committed for the demo, so the app starts without rebuilding from Excel.

**Docker:**

```powershell
docker build -t ecommerce-agent .
docker run --rm -p 8501:8501 --env-file .env ecommerce-agent
```

Full instructions: [`docs/DEPLOY.md`](docs/DEPLOY.md).

## RBAC demo

![RBAC demo: uk_analyst role uses sales_uk and returns UK-only GMV](docs/rbac-demo.png)

The Streamlit sidebar has a role selector:

| Role | Allowed tables | Scope |
|---|---|---|
| `manager` | `sales`, `transactions` | all countries |
| `uk_analyst` | `sales_uk`, `transactions_uk` | United Kingdom only |

Enforcement is **in the tool layer**, not in the prompt:

- `duckdb_query`, `make_chart`, and `profile_data` parse table references and reject tables outside the role.
- A denied query returns `PERMISSION_DENIED` to the model; the model can explain it, but cannot bypass it.
- Every allowed/denied call is appended to `logs/audit.jsonl` (gitignored).

Tests cover manager access, UK-only access, denied cross-country access, and audit logging:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```

This is a demo, not a production IAM system: there is no SSO, no row-level policy engine, and the allowlist is table-level. It is meant to show where enforcement belongs.

## Design decisions

**Why a `sales` view?** GMV must exclude cancellations, returns, and zero/negative prices. Encoding this once in the database removes a class of prompt-level mistakes; the 50-question eval showed the model follows the view reliably.

**Why AST validation on a read-only connection?** Read-only protects the file; AST validation protects the agent from multi-statement tricks and external file functions. It is defense in depth, not redundancy.

**Why a Skill?** The schema, metric definitions, and output contract are long. A skill is loaded on demand, so the system prompt stays small and the rules stay versioned in the repo.

**Why output-shape rules in the Skill?** The first agent run lost ranking questions because it added context columns and omitted `LIMIT 1`. Making the output shape explicit moved ranking from 30% to 90%, and overall accuracy from 62% to 86%. The model still writes the SQL; the contract just removes ambiguity.

**Why execution accuracy?** Comparing SQL strings is brittle. The runner executes both gold and predicted SQL and compares result sets with order-insensitive, numeric-tolerant matching.

## Project layout

```
ecommerce-agent/
├─ .openharness/            # agent plugin + skill + project config
├─ data/                    # committed demo DuckDB + gitignored raw data
├─ eval/                    # 50 questions, runner, report
├─ mcp_server/              # MCP server exposing duckdb_query
├─ scripts/                 # download, build, smoke tests
├─ src/agent_runner.py      # shared OpenHarness runner
├─ tests/                   # tool security tests
├─ ui/streamlit_app.py      # demo UI
├─ CLAUDE.md                # project instructions for the agent
└─ README.md
```

## Limitations

- The Streamlit demo is single-turn; each question starts a fresh runtime.
- The MCP server is included as an integration point; the CLI/Streamlit path is the primary interface.
- Results depend on the model; the eval report records the exact run.
- The dataset is historical (2009–2011) and UK-centric.

## Roadmap

- Multi-turn conversation with session persistence.
- Deploy the Streamlit demo (Community Cloud / Hugging Face Spaces).
- Add a text-to-SQL baseline to quantify the harness/skill contribution.
- Add more domains (finance, operations) behind the same tool interface.

## Credits and scope

This is **not** a reproduction of an existing agent repository. It builds on [OpenHarness](https://github.com/HKUDS/OpenHarness) (MIT) as the agent runtime; the plugin tools, business skill, 50-question eval, Streamlit UI, and README are original to this repo.

The dataset is [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) by Daqing Chen (2012), licensed CC BY 4.0, DOI [10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D). The raw 43 MB Excel is not committed; a 24 MB derived DuckDB is included for the public demo.

See [CREDITS.md](CREDITS.md) for the full attribution and dependency licenses.

## License

MIT. Dataset: CC BY 4.0 (UCI).
