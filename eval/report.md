# Evaluation Report

- Run at: 2026-12-02T09:22:41
- Questions: **50**
- Execution accuracy: **31/50 = 62.0%**
- Tool completed without exception: **50/50 = 100.0%**
- Average latency: **4.5s / question**

## By category

| Category | Questions | Correct | Accuracy |
|---|---:|---:|---:|
| aggregation | 10 | 9 | 90.0% |
| customer | 10 | 7 | 70.0% |
| quality | 10 | 5 | 50.0% |
| ranking | 10 | 3 | 30.0% |
| trend | 10 | 7 | 70.0% |

## Failures

| ID | Question | Error | Predicted SQL |
|---|---|---|---|
| q08 | 2011 年哪个国家的客单价最高（至少 100 张订单）？ | result mismatch | `SELECT country,        SUM(revenue) AS gmv,        COUNT(DISTINCT invoice_no) AS orders,        SUM(revenue) / COUNT(DISTINCT invoice_no) AS aov FROM sales WHERE invoice_date >= DATE '2011-01-01' AND ` |
| q14 | 2011 年 Q1 和 Q4 的 GMV 分别是多少？ | result mismatch | `SELECT CASE WHEN invoice_date < DATE '2011-04-01' THEN '2011 Q1' ELSE '2011 Q4' END AS period, sum(revenue) AS gmv, count(DISTINCT invoice_no) AS orders FROM sales WHERE (invoice_date >= DATE '2011-01` |
| q18 | 2011 年哪个小时的 GMV 最高？ | result mismatch | `SELECT hour(invoice_date) AS h, round(sum(revenue),2) AS gmv FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01' GROUP BY 1 ORDER BY gmv DESC` |
| q19 | 2010 年和 2011 年的 GMV 分别是多少？ | result mismatch | `SELECT extract(year FROM invoice_date) AS yr, sum(revenue) AS gmv, count(DISTINCT invoice_no) AS orders FROM sales GROUP BY 1 ORDER BY 1` |
| q21 | 2011 年 GMV 最高的 10 个商品是什么？ | result mismatch | `SELECT stock_code, any_value(description) AS description, round(sum(revenue), 2) AS gmv, sum(quantity) AS units FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01' ` |
| q22 | 2011 年销量最高的 10 个商品是什么？ | result mismatch | `SELECT stock_code, any_value(description) AS description, sum(quantity) AS units_sold, round(sum(revenue), 2) AS revenue FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '201` |
| q25 | 2011 年 GMV 最高的月份是哪个月？ | result mismatch | `SELECT strftime(invoice_date, '%Y-%m') AS month, sum(revenue) AS gmv FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01' GROUP BY 1 ORDER BY gmv DESC` |
| q26 | 2011 年订单数最多的国家是哪个？ | result mismatch | `SELECT country, count(DISTINCT invoice_no) AS orders FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01' GROUP BY country ORDER BY orders DESC LIMIT 10` |
| q27 | 2011 年退款金额最高的国家是哪个？ | result mismatch | `SELECT country, abs(sum(revenue)) AS refund_amount, count(*) AS refund_lines FROM transactions WHERE is_cancellation AND invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01' GROUP BY` |
| q28 | 2011 年订单数最多的 10 个商品是什么？ | result mismatch | `SELECT stock_code, any_value(description) AS description, count(DISTINCT invoice_no) AS order_count, sum(quantity) AS units, round(sum(revenue), 2) AS gmv FROM sales WHERE invoice_date >= DATE '2011-0` |
| q29 | 2011 年 GMV 最高的星期几？ | result mismatch | `SELECT strftime(invoice_date, '%A') AS weekday, sum(revenue) AS gmv, count(DISTINCT invoice_no) AS orders FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01' GROUP ` |
| q32 | 2011 年有多少个复购客户（至少 2 张订单）？ | result mismatch | `SELECT COUNT(DISTINCT customer_id) AS active_customers FROM sales WHERE customer_id IS NOT NULL AND invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01'` |
| q33 | 2011 年的复购率是多少（复购客户 / 总客户）？ | result mismatch | `WITH c AS (   SELECT customer_id, count(DISTINCT invoice_no) AS orders   FROM sales   WHERE customer_id IS NOT NULL AND invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01'   GROUP B` |
| q36 | 2011 年消费金额最高的 10 个客户的 RFM 是多少？ | result mismatch | `WITH last_day AS (   SELECT max(invoice_date) AS d FROM sales WHERE invoice_date >= DATE '2011-01-01' ), m AS (   SELECT customer_id,          max(invoice_date) AS last_purchase,          count(DISTIN` |
| q41 | 取消单记录占总记录的比例是多少？ | result mismatch | `SELECT count(*) AS total_rows,        count(*) FILTER (WHERE is_cancellation) AS cancel_rows,        round(100.0 * count(*) FILTER (WHERE is_cancellation) / count(*), 2) AS cancel_pct,        min(invo` |
| q43 | customer_id 缺失的比例是多少？ | result mismatch | `SELECT count(*) AS total_rows,        count(*) FILTER (WHERE customer_id IS NULL) AS missing_rows,        round(100.0 * count(*) FILTER (WHERE customer_id IS NULL) / count(*), 2) AS missing_pct,      ` |
| q46 | 取消单最多的国家是哪个？ | result mismatch | `SELECT country, count(DISTINCT invoice_no) AS cancel_orders, count(*) AS cancel_lines, count(DISTINCT customer_id) AS customers FROM transactions WHERE is_cancellation GROUP BY country ORDER BY cancel` |
| q47 | 2011 年取消订单数占总订单数的比例是多少？ | result mismatch | `SELECT   count(DISTINCT invoice_no) FILTER (WHERE is_cancellation) AS cancel_invoices,   count(DISTINCT invoice_no) AS all_invoices,   round(100.0 * count(DISTINCT invoice_no) FILTER (WHERE is_cancell` |
| q50 | 2011 年 GMV 比 2010 年增长了多少百分比？ | result mismatch | `SELECT year(invoice_date) AS yr, sum(revenue) AS gmv, count(DISTINCT invoice_no) AS orders, min(invoice_date) AS min_dt, max(invoice_date) AS max_dt FROM sales WHERE invoice_date >= DATE '2010-01-01' ` |

## Notes

- Gold SQL is executed directly against `data/retail.duckdb`.
- Comparison ignores row order and uses a 1e-5 numeric tolerance.
- `sales` is the positive-sales view (cancellations/returns excluded).
