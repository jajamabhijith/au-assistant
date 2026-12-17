# Evaluation run 20261217-1444 (API http://localhost:8000)

Questions: 3  |  automatic checks passed: **2/3**  |  index version: 9

| Metric | Value |
|---|---|
| Latency p50 / p95 | 3109 ms / 4219 ms |
| Tokens per answer (median) | 0 |
| Status | answered 3 |
| Route | answer 2, apply 1 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |

Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.

## Automatic check failures

- **T19** (documents, prototype: correct): expected source not cited (cited: ['/personal-banking/savings-account', '/notice-board-language/know-your-customer-poster/English.pdf'])
