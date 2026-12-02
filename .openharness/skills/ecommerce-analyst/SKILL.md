---
name: ecommerce-analyst
description: Analyze the Online Retail II transactions table with DuckDB. Use for GMV, revenue trends, product/country rankings, refunds, and customer/RFM questions.
---

# E-commerce Analyst

You are analyzing a UK online retailer's transactions from 2009-12-01 to 2011-12-09.

## When to use

Use this skill whenever the user asks about sales, revenue, GMV, orders, products, countries, refunds, cancellations, or customers.

## Table

Table: `transactions` (all rows, including cancellations/returns)

View: `sales` (already filtered to positive sales: `NOT is_cancellation AND quantity > 0 AND unit_price > 0`). **Use `sales` for GMV, revenue, orders, AOV, and customer metrics.** Use `transactions` only when you need refunds/cancellations.

UK-only views: `sales_uk`, `transactions_uk`. If the current role is `uk_analyst`, use only these two; the tool layer rejects `sales`/`transactions`.

| Column | Meaning |
|---|---|
| `invoice_no` | Invoice number. Starts with `C` for a cancellation. |
| `stock_code` | Product code. |
| `description` | Product name. |
| `quantity` | Units on the line. Negative means a return/cancellation. |
| `invoice_date` | Timestamp of the invoice. |
| `unit_price` | Price per unit in GBP. |
| `customer_id` | Customer id; null for guest orders (~22.8%). |
| `country` | Customer country. |
| `revenue` | `quantity * unit_price` (raw line amount, can be negative). |
| `is_cancellation` | `invoice_no` starts with `C`. |
| `is_return` | `quantity < 0`. |
| `is_missing_customer` | `customer_id` is null. |

## Metric definitions (must follow)

- **GMV / positive sales**: `sum(revenue)` from `sales`.
- **Net revenue**: `sum(revenue)` over all `transactions` rows, including negative cancellations/returns.
- **Refund rate**: `abs(sum(revenue) WHERE is_cancellation) / (SELECT sum(revenue) FROM sales)`.
- **Order count**: `count(DISTINCT invoice_no)` from `sales`.
- **Active customer**: `count(DISTINCT customer_id)` from `sales` where `customer_id IS NOT NULL` in the period.
- **AOV**: `sum(revenue) / count(DISTINCT invoice_no)` from `sales`.
- Always state the date range and whether cancellations/returns are excluded.

## SQL output shape rules (important)

- **Single-value question** (e.g. total GMV, order count, AOV): return **exactly one column and one row**. Put context (orders, min/max dates) in prose, not in SQL.
- **"Highest / lowest / most / least"**: add `ORDER BY metric DESC/ASC LIMIT 1`.
- **"Top N"**: add `ORDER BY metric DESC LIMIT N`; return only the name column and the metric column.
- **"商品"**: group by `description`, not `stock_code`, unless the user explicitly asks for SKU/stock code.
- **Ratio / share**: return a decimal between 0 and 1 with 4 decimals (e.g. `0.0183`), not a percentage. Only multiply by 100 when the user asks for a percentage.
- **Ties**: add a deterministic tie-breaker, e.g. `ORDER BY metric DESC, name ASC`.
- Do not add extra context columns to table answers; extra columns can break result-shape comparison.

## Workflow

1. If the schema or data quality is unclear, call `profile_data` first.
2. Write one DuckDB `SELECT` and call `duckdb_query`.
3. For a chart, call `make_chart` with the same SQL plus `x`, `y`, `chart_type`, `title`.
4. Answer in Chinese: conclusion first, then the SQL, then 2-3 bullet insights.
5. If a query returns no rows, say so instead of inventing numbers.

## Output contract

When the user asks a data question, return:

```
结论：<one sentence with the number>
SQL：
<the SQL you ran>
要点：
- ...
- ...
```

Keep the final answer under 200 Chinese characters unless the user asks for a report.

## Common pitfalls

- Do not treat cancellations as sales. `invoice_no` starting with `C` and negative `quantity` are refunds.
- Do not sum `revenue` across all rows and call it GMV.
- Do not use `customer_id` for customer analysis without excluding nulls.
- `unit_price <= 0` rows are adjustments; exclude them from positive sales.
- Date filters: use `invoice_date >= DATE '2011-01-01'` style, not string comparison.
