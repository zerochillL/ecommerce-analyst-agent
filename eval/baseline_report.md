# Direct-LLM Baseline Report

One model call per question. Schema in the prompt. No tools, no Skill, no execution feedback.

- Questions: **50**
- Execution accuracy: **39/50 = 78.0%**
- Average latency: **1.2s / question**

## By category

| Category | Questions | Correct | Accuracy |
|---|---:|---:|---:|
| aggregation | 10 | 10 | 100.0% |
| customer | 10 | 9 | 90.0% |
| quality | 10 | 7 | 70.0% |
| ranking | 10 | 5 | 50.0% |
| trend | 10 | 8 | 80.0% |

## Failures

| ID | Question | Error | Predicted SQL |
|---|---|---|---|
| q14 | 2011 年 Q1 和 Q4 的 GMV 分别是多少？ | result mismatch | `SELECT   CASE     WHEN invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2011-04-01' THEN '2011 Q1'     WHEN invoice_date >= DATE '2011-10-01' AND invo` |
| q20 | 2011 年每个月的退款金额是多少？ | result mismatch | `SELECT strftime(invoice_date, '%Y-%m') AS month,        SUM(revenue) AS refund_amount FROM transactions WHERE is_return   AND strftime(invoice_date, '%Y') = '20` |
| q21 | 2011 年 GMV 最高的 10 个商品是什么？ | result mismatch | `SELECT stock_code, any_value(description) AS description, SUM(revenue) AS gmv FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-0` |
| q22 | 2011 年销量最高的 10 个商品是什么？ | result mismatch | `SELECT stock_code, description, SUM(quantity) AS total_quantity FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01' GROUP BY` |
| q26 | 2011 年订单数最多的国家是哪个？ | result mismatch | `SELECT country FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01' GROUP BY country ORDER BY COUNT(DISTINCT invoice_no) DESC` |
| q27 | 2011 年退款金额最高的国家是哪个？ | result mismatch | `SELECT country FROM transactions WHERE is_return AND EXTRACT(year FROM invoice_date) = 2011 GROUP BY country ORDER BY SUM(ABS(revenue)) DESC LIMIT 1` |
| q28 | 2011 年订单数最多的 10 个商品是什么？ | result mismatch | `SELECT stock_code, description, COUNT(DISTINCT invoice_no) AS order_count FROM sales WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01` |
| q36 | 2011 年消费金额最高的 10 个客户的 RFM 是多少？ | result mismatch | `SELECT   customer_id,   MAX(invoice_date) AS last_purchase_date,   DATE_DIFF('day', MAX(invoice_date), DATE '2011-12-09') AS recency_days,   COUNT(DISTINCT invo` |
| q42 | 2011 年退款总金额是多少？ | result mismatch | `SELECT SUM(revenue) AS total_refund_amount FROM transactions WHERE is_return   AND invoice_date >= TIMESTAMP '2011-01-01 00:00:00'   AND invoice_date < TIMESTAM` |
| q46 | 取消单最多的国家是哪个？ | result mismatch | `SELECT country FROM transactions WHERE is_cancellation GROUP BY country ORDER BY COUNT(*) DESC LIMIT 1` |
| q48 | 2011 年退款订单数占正向销售订单数的比例是多少？ | result mismatch | `SELECT   (SELECT COUNT(DISTINCT invoice_no) FROM transactions WHERE is_return AND YEAR(invoice_date) = 2011) * 1.0   / NULLIF((SELECT COUNT(DISTINCT invoice_no)` |

## Notes

- Same gold SQL and comparison logic as the agent evaluation.
