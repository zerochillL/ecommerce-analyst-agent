# Evaluation Report

- Run at: 2026-12-02T16:35:05
- Questions: **50**
- Execution accuracy: **43/50 = 86.0%**
- Tool completed without exception: **50/50 = 100.0%**
- Average latency: **5.8s / question**

## By category

| Category | Questions | Correct | Accuracy |
|---|---:|---:|---:|
| aggregation | 10 | 9 | 90.0% |
| customer | 10 | 9 | 90.0% |
| quality | 10 | 8 | 80.0% |
| ranking | 10 | 9 | 90.0% |
| trend | 10 | 8 | 80.0% |

## Failures

| ID | Question | Error | Predicted SQL |
|---|---|---|---|
| q05 | 2011 年一共卖了多少件商品？ | result mismatch | `SELECT max(invoice_date) AS last_date FROM sales` |
| q16 | 2011 年 12 月的 GMV 是多少？ | result mismatch | `SELECT max(invoice_date) AS max_date, count(DISTINCT invoice_no) AS orders, count(DISTINCT invoice_date::DATE) AS days FROM sales WHERE invoice_date >= TIMESTAMP '2011-12-01' AND invoice_date < TIMEST` |
| q17 | 2011 年工作日和周末的 GMV 分别是多少？ | result mismatch | `SELECT CASE WHEN dayofweek(invoice_date) IN (0, 6) THEN 'weekend' ELSE 'workday' END AS day_type, sum(revenue) AS gmv FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-0` |
| q27 | 2011 年退款金额最高的国家是哪个？ | result mismatch | `SELECT abs(sum(revenue)) AS refund_amount FROM transactions WHERE is_cancellation = true AND invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01' AND country = 'United Kingdom'` |
| q36 | 2011 年消费金额最高的 10 个客户的 RFM 是多少？ | result mismatch | `WITH params AS (SELECT (SELECT max(invoice_date) FROM sales) AS as_of), top AS (   SELECT customer_id, sum(revenue) AS gmv   FROM sales   WHERE customer_id IS NOT NULL AND invoice_date >= DATE '2011-0` |
| q46 | 取消单最多的国家是哪个？ | result mismatch | `SELECT country, count(DISTINCT invoice_no) AS cancel_invoices FROM transactions WHERE is_cancellation = true GROUP BY country ORDER BY cancel_invoices DESC, country ASC LIMIT 1` |
| q47 | 2011 年取消订单数占总订单数的比例是多少？ | result mismatch | `SELECT count(DISTINCT invoice_no) FILTER (WHERE is_cancellation) AS cancel_orders, count(DISTINCT invoice_no) AS total_orders FROM transactions WHERE invoice_date >= DATE '2011-01-01' AND invoice_date` |

## Notes

- Gold SQL is executed directly against `data/retail.duckdb`.
- Comparison ignores row order and uses a 1e-5 numeric tolerance.
- `sales` is the positive-sales view (cancellations/returns excluded).
