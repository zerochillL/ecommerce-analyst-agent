# Evaluation Report

- Run at: 2026-12-02T09:12:30
- Questions: **1**
- Execution accuracy: **1/1 = 100.0%**
- Tool completed without exception: **1/1 = 100.0%**
- Average latency: **9.9s / question**

## By category

| Category | Questions | Correct | Accuracy |
|---|---:|---:|---:|
| aggregation | 1 | 1 | 100.0% |

## Failures

None.

## Notes

- Gold SQL is executed directly against `data/retail.duckdb`.
- Comparison ignores row order and uses a 1e-5 numeric tolerance.
- `sales` is the positive-sales view (cancellations/returns excluded).
