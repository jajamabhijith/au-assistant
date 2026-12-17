# Evaluation run 20261217-1036 (API http://localhost:8000)

Questions: 2  |  automatic checks passed: **1/2**  |  index version: 8

| Metric | Value |
|---|---|
| Latency p50 / p95 | 2093 ms / 3937 ms |
| Tokens per answer (median) | 0 |
| Status | answered 2 |
| Route | answer 1, service 1 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |

Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.

## Automatic check failures

- **T08** (charges, prototype: correct): expected source not cited (cited: ['/service-fee'])
