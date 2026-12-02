"""Generate and validate the 50-question evaluation set."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "retail.duckdb"
OUT = ROOT / "eval" / "questions.jsonl"

Y11 = "invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01'"
Y10 = "invoice_date >= DATE '2010-01-01' AND invoice_date < DATE '2011-01-01'"

QUESTIONS: list[dict] = [
    # aggregation
    {"id": "q01", "category": "aggregation", "question": "2011 年总 GMV 是多少？", "sql": f"SELECT round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11}"},
    {"id": "q02", "category": "aggregation", "question": "2011 年有多少张订单？", "sql": f"SELECT count(DISTINCT invoice_no) AS orders FROM sales WHERE {Y11}"},
    {"id": "q03", "category": "aggregation", "question": "2011 年的平均客单价（AOV）是多少？", "sql": f"SELECT round(sum(revenue) / count(DISTINCT invoice_no), 2) AS aov FROM sales WHERE {Y11}"},
    {"id": "q04", "category": "aggregation", "question": "2011 年有多少个活跃客户？", "sql": f"SELECT count(DISTINCT customer_id) AS customers FROM sales WHERE {Y11} AND customer_id IS NOT NULL"},
    {"id": "q05", "category": "aggregation", "question": "2011 年一共卖了多少件商品？", "sql": f"SELECT sum(quantity) AS units FROM sales WHERE {Y11}"},
    {"id": "q06", "category": "aggregation", "question": "2011 年英国市场的 GMV 是多少？", "sql": f"SELECT round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} AND country = 'United Kingdom'"},
    {"id": "q07", "category": "aggregation", "question": "2011 年非英国市场的 GMV 是多少？", "sql": f"SELECT round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} AND country <> 'United Kingdom'"},
    {"id": "q08", "category": "aggregation", "question": "2011 年哪个国家的客单价最高（至少 100 张订单）？", "sql": f"SELECT country, round(sum(revenue) / count(DISTINCT invoice_no), 2) AS aov FROM sales WHERE {Y11} GROUP BY country HAVING count(DISTINCT invoice_no) >= 100 ORDER BY aov DESC LIMIT 1"},
    {"id": "q09", "category": "aggregation", "question": "2011 年有多少条取消单记录？", "sql": f"SELECT count(*) AS rows FROM transactions WHERE is_cancellation AND {Y11}"},
    {"id": "q10", "category": "aggregation", "question": "2011 年的退款率（取消金额 / 正向销售额）是多少？", "sql": f"SELECT round(abs(sum(revenue)) / (SELECT sum(revenue) FROM sales WHERE {Y11}), 4) AS refund_rate FROM transactions WHERE is_cancellation AND {Y11}"},

    # trend
    {"id": "q11", "category": "trend", "question": "2011 年每个月的 GMV 是多少？", "sql": f"SELECT strftime(date_trunc('month', invoice_date), '%Y-%m') AS ym, round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} GROUP BY 1 ORDER BY 1"},
    {"id": "q12", "category": "trend", "question": "2011 年每个月的订单数是多少？", "sql": f"SELECT strftime(date_trunc('month', invoice_date), '%Y-%m') AS ym, count(DISTINCT invoice_no) AS orders FROM sales WHERE {Y11} GROUP BY 1 ORDER BY 1"},
    {"id": "q13", "category": "trend", "question": "2011 年每个月的活跃客户数是多少？", "sql": f"SELECT strftime(date_trunc('month', invoice_date), '%Y-%m') AS ym, count(DISTINCT customer_id) AS customers FROM sales WHERE {Y11} AND customer_id IS NOT NULL GROUP BY 1 ORDER BY 1"},
    {"id": "q14", "category": "trend", "question": "2011 年 Q1 和 Q4 的 GMV 分别是多少？", "sql": f"SELECT CASE WHEN invoice_date < DATE '2011-04-01' THEN 'Q1' ELSE 'Q4' END AS quarter, round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} AND (invoice_date < DATE '2011-04-01' OR invoice_date >= DATE '2011-10-01') GROUP BY 1 ORDER BY 1"},
    {"id": "q15", "category": "trend", "question": "2011 年 11 月的 GMV 是多少？", "sql": f"SELECT round(sum(revenue), 2) AS gmv FROM sales WHERE invoice_date >= DATE '2011-11-01' AND invoice_date < DATE '2011-12-01'"},
    {"id": "q16", "category": "trend", "question": "2011 年 12 月的 GMV 是多少？", "sql": f"SELECT round(sum(revenue), 2) AS gmv FROM sales WHERE invoice_date >= DATE '2011-12-01' AND invoice_date < DATE '2012-01-01'"},
    {"id": "q17", "category": "trend", "question": "2011 年工作日和周末的 GMV 分别是多少？", "sql": f"SELECT CASE WHEN dayofweek(invoice_date) IN (0, 6) THEN 'weekend' ELSE 'weekday' END AS day_type, round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} GROUP BY 1 ORDER BY 1"},
    {"id": "q18", "category": "trend", "question": "2011 年哪个小时的 GMV 最高？", "sql": f"SELECT extract(hour FROM invoice_date) AS hour, round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} GROUP BY 1 ORDER BY gmv DESC LIMIT 1"},
    {"id": "q19", "category": "trend", "question": "2010 年和 2011 年的 GMV 分别是多少？", "sql": "SELECT strftime(invoice_date, '%Y') AS year, round(sum(revenue), 2) AS gmv FROM sales WHERE invoice_date >= DATE '2010-01-01' AND invoice_date < DATE '2012-01-01' GROUP BY 1 ORDER BY 1"},
    {"id": "q20", "category": "trend", "question": "2011 年每个月的退款金额是多少？", "sql": f"SELECT strftime(date_trunc('month', invoice_date), '%Y-%m') AS ym, round(abs(sum(revenue)), 2) AS refund FROM transactions WHERE is_cancellation AND {Y11} GROUP BY 1 ORDER BY 1"},

    # ranking
    {"id": "q21", "category": "ranking", "question": "2011 年 GMV 最高的 10 个商品是什么？", "sql": f"SELECT description, round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} AND description IS NOT NULL GROUP BY 1 ORDER BY gmv DESC LIMIT 10"},
    {"id": "q22", "category": "ranking", "question": "2011 年销量最高的 10 个商品是什么？", "sql": f"SELECT description, sum(quantity) AS units FROM sales WHERE {Y11} AND description IS NOT NULL GROUP BY 1 ORDER BY units DESC LIMIT 10"},
    {"id": "q23", "category": "ranking", "question": "2011 年 GMV 最高的 10 个国家是什么？", "sql": f"SELECT country, round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} GROUP BY 1 ORDER BY gmv DESC LIMIT 10"},
    {"id": "q24", "category": "ranking", "question": "2011 年消费金额最高的 10 个客户是谁？", "sql": f"SELECT customer_id, round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} AND customer_id IS NOT NULL GROUP BY 1 ORDER BY gmv DESC LIMIT 10"},
    {"id": "q25", "category": "ranking", "question": "2011 年 GMV 最高的月份是哪个月？", "sql": f"SELECT strftime(date_trunc('month', invoice_date), '%Y-%m') AS ym, round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} GROUP BY 1 ORDER BY gmv DESC LIMIT 1"},
    {"id": "q26", "category": "ranking", "question": "2011 年订单数最多的国家是哪个？", "sql": f"SELECT country, count(DISTINCT invoice_no) AS orders FROM sales WHERE {Y11} GROUP BY 1 ORDER BY orders DESC LIMIT 1"},
    {"id": "q27", "category": "ranking", "question": "2011 年退款金额最高的国家是哪个？", "sql": f"SELECT country, round(abs(sum(revenue)), 2) AS refund FROM transactions WHERE is_cancellation AND {Y11} GROUP BY 1 ORDER BY refund DESC LIMIT 1"},
    {"id": "q28", "category": "ranking", "question": "2011 年订单数最多的 10 个商品是什么？", "sql": f"SELECT description, count(DISTINCT invoice_no) AS orders FROM sales WHERE {Y11} AND description IS NOT NULL GROUP BY 1 ORDER BY orders DESC LIMIT 10"},
    {"id": "q29", "category": "ranking", "question": "2011 年 GMV 最高的星期几？", "sql": f"SELECT dayname(invoice_date) AS weekday, round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} GROUP BY 1 ORDER BY gmv DESC LIMIT 1"},
    {"id": "q30", "category": "ranking", "question": "2011 年英国以外 GMV 最高的 5 个国家是什么？", "sql": f"SELECT country, round(sum(revenue), 2) AS gmv FROM sales WHERE {Y11} AND country <> 'United Kingdom' GROUP BY 1 ORDER BY gmv DESC LIMIT 5"},

    # customer / RFM
    {"id": "q31", "category": "customer", "question": "2011 年有多少个不同的客户下过单？", "sql": f"SELECT count(DISTINCT customer_id) AS customers FROM sales WHERE {Y11} AND customer_id IS NOT NULL"},
    {"id": "q32", "category": "customer", "question": "2011 年有多少个复购客户（至少 2 张订单）？", "sql": f"SELECT count(*) AS repeat_customers FROM (SELECT customer_id FROM sales WHERE {Y11} AND customer_id IS NOT NULL GROUP BY 1 HAVING count(DISTINCT invoice_no) >= 2)"},
    {"id": "q33", "category": "customer", "question": "2011 年的复购率是多少（复购客户 / 总客户）？", "sql": f"SELECT round(count(*) FILTER (WHERE orders >= 2) * 1.0 / count(*), 4) AS repeat_rate FROM (SELECT customer_id, count(DISTINCT invoice_no) AS orders FROM sales WHERE {Y11} AND customer_id IS NOT NULL GROUP BY 1)"},
    {"id": "q34", "category": "customer", "question": "2011 年有多少个一次性客户？", "sql": f"SELECT count(*) AS one_time FROM (SELECT customer_id FROM sales WHERE {Y11} AND customer_id IS NOT NULL GROUP BY 1 HAVING count(DISTINCT invoice_no) = 1)"},
    {"id": "q35", "category": "customer", "question": "2011 年客户平均下几张订单？", "sql": f"SELECT round(avg(orders), 2) AS avg_orders FROM (SELECT customer_id, count(DISTINCT invoice_no) AS orders FROM sales WHERE {Y11} AND customer_id IS NOT NULL GROUP BY 1)"},
    {"id": "q36", "category": "customer", "question": "2011 年消费金额最高的 10 个客户的 RFM 是多少？", "sql": f"SELECT customer_id, date_diff('day', max(invoice_date), DATE '2011-12-10') AS recency, count(DISTINCT invoice_no) AS frequency, round(sum(revenue), 2) AS monetary FROM sales WHERE {Y11} AND customer_id IS NOT NULL GROUP BY 1 ORDER BY monetary DESC LIMIT 10"},
    {"id": "q37", "category": "customer", "question": "2011 年客户消费金额的中位数是多少？", "sql": f"SELECT round(median(monetary), 2) AS median_monetary FROM (SELECT customer_id, sum(revenue) AS monetary FROM sales WHERE {Y11} AND customer_id IS NOT NULL GROUP BY 1)"},
    {"id": "q38", "category": "customer", "question": "2011 年新增了多少个客户（首次购买在 2011 年）？", "sql": "SELECT count(*) AS new_customers FROM (SELECT customer_id, min(invoice_date) AS first_seen FROM sales WHERE customer_id IS NOT NULL GROUP BY 1) WHERE first_seen >= DATE '2011-01-01' AND first_seen < DATE '2012-01-01'"},
    {"id": "q39", "category": "customer", "question": "2010 年买过、2011 年没买的流失客户有多少？", "sql": "SELECT count(*) AS churned FROM (SELECT DISTINCT customer_id FROM sales WHERE customer_id IS NOT NULL AND invoice_date >= DATE '2010-01-01' AND invoice_date < DATE '2011-01-01') c WHERE NOT EXISTS (SELECT 1 FROM sales s WHERE s.customer_id = c.customer_id AND s.invoice_date >= DATE '2011-01-01' AND s.invoice_date < DATE '2012-01-01')"},
    {"id": "q40", "category": "customer", "question": "2011 年每个月新增多少客户？", "sql": "SELECT strftime(date_trunc('month', first_seen), '%Y-%m') AS ym, count(*) AS new_customers FROM (SELECT customer_id, min(invoice_date) AS first_seen FROM sales WHERE customer_id IS NOT NULL GROUP BY 1) WHERE first_seen >= DATE '2011-01-01' AND first_seen < DATE '2012-01-01' GROUP BY 1 ORDER BY 1"},

    # refunds / data quality / ambiguous
    {"id": "q41", "category": "quality", "question": "取消单记录占总记录的比例是多少？", "sql": "SELECT round(avg(CASE WHEN is_cancellation THEN 1 ELSE 0 END), 4) AS cancellation_share FROM transactions"},
    {"id": "q42", "category": "quality", "question": "2011 年退款总金额是多少？", "sql": f"SELECT round(abs(sum(revenue)), 2) AS refund FROM transactions WHERE is_cancellation AND {Y11}"},
    {"id": "q43", "category": "quality", "question": "customer_id 缺失的比例是多少？", "sql": "SELECT round(avg(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END), 4) AS missing_share FROM transactions"},
    {"id": "q44", "category": "quality", "question": "数量为负的记录有多少条？", "sql": "SELECT count(*) AS rows FROM transactions WHERE is_return"},
    {"id": "q45", "category": "quality", "question": "单价小于等于 0 的记录有多少条？", "sql": "SELECT count(*) AS rows FROM transactions WHERE unit_price <= 0"},
    {"id": "q46", "category": "quality", "question": "取消单最多的国家是哪个？", "sql": "SELECT country, count(*) AS rows FROM transactions WHERE is_cancellation GROUP BY 1 ORDER BY rows DESC LIMIT 1"},
    {"id": "q47", "category": "quality", "question": "2011 年取消订单数占总订单数的比例是多少？", "sql": f"SELECT round(count(DISTINCT CASE WHEN is_cancellation THEN invoice_no END) * 1.0 / count(DISTINCT invoice_no), 4) AS cancellation_order_rate FROM transactions WHERE {Y11}"},
    {"id": "q48", "category": "quality", "question": "2011 年退款订单数占正向销售订单数的比例是多少？", "sql": f"SELECT round((SELECT count(DISTINCT invoice_no) FROM transactions WHERE is_cancellation AND {Y11}) * 1.0 / (SELECT count(DISTINCT invoice_no) FROM sales WHERE {Y11}), 4) AS refund_order_rate"},
    {"id": "q49", "category": "quality", "question": "数据集的日期范围是什么？", "sql": "SELECT min(invoice_date) AS start_ts, max(invoice_date) AS end_ts FROM transactions"},
    {"id": "q50", "category": "quality", "question": "2011 年 GMV 比 2010 年增长了多少百分比？", "sql": "SELECT round((g2011 - g2010) * 100.0 / g2010, 2) AS growth_pct FROM (SELECT sum(revenue) FILTER (WHERE invoice_date >= DATE '2011-01-01' AND invoice_date < DATE '2012-01-01') AS g2011, sum(revenue) FILTER (WHERE invoice_date >= DATE '2010-01-01' AND invoice_date < DATE '2011-01-01') AS g2010 FROM sales)"},
]


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"database not found: {DB}")
    con = duckdb.connect(str(DB), read_only=True)
    errors = []
    for q in QUESTIONS:
        try:
            con.execute(q["sql"]).fetchall()
        except Exception as exc:
            errors.append((q["id"], str(exc)))
    con.close()
    if errors:
        for qid, err in errors:
            print(f"{qid}: {err}")
        raise SystemExit(f"{len(errors)} invalid SQL statements")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for q in QUESTIONS:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    print(f"wrote {len(QUESTIONS)} questions to {OUT}")


if __name__ == "__main__":
    main()
