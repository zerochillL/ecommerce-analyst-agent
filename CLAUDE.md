# E-commerce Analyst Agent — project instructions

This project answers questions about the UCI Online Retail II dataset stored in `data/retail.duckdb`.

## Mandatory metric rules

- **GMV / revenue / sales**: always query the `sales` view. `sales` already excludes cancellations, returns, and zero/negative prices.
- **Refunds**: query `transactions` where `is_cancellation = true`.
- **Customer metrics**: always exclude `customer_id IS NULL`.
- **Never** compute GMV as `sum(revenue)` over all `transactions`; that includes negative cancellations.
- State the date range and the filter used in every answer.

## Tool workflow

1. For schema/data-quality questions, call `profile_data`.
2. For numbers, call `duckdb_query` with one DuckDB `SELECT`.
3. For charts, call `make_chart` with the same SQL plus `x`, `y`, `chart_type`, `title`.
4. Answer in Chinese: conclusion first, then SQL, then 2–3 bullet insights.

## Output shape

- Single-value questions: exactly one column, one row.
- "Highest/lowest/most/least": `ORDER BY ... LIMIT 1`.
- "Top N": `ORDER BY ... LIMIT N`, only the name and metric columns.
- "商品": group by `description`, not `stock_code`, unless the user asks for SKU.
- Ratios: decimal 0–1 with 4 decimals; no `* 100` unless asked.
- Do not add extra context columns to table answers.

## Access control

- `manager`: may query `sales` and `transactions` for all countries.
- `uk_analyst`: may only query `sales_uk` and `transactions_uk`; never `sales` or `transactions`.
- The tool layer enforces this; do not try to bypass it.

## Skill

Before answering a data question, load the `ecommerce-analyst` skill if it is available. It contains the full schema and metric definitions.
