# Evaluation run 20261217-1032 (API http://localhost:8000)

Questions: 6  |  automatic checks passed: **3/6**  |  index version: 8

| Metric | Value |
|---|---|
| Latency p50 / p95 | 1421 ms / 2078 ms |
| Tokens per answer (median) | 0 |
| Status | answered 6 |
| Route | answer 4, apply 1, service 1 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |

Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.

## Automatic check failures

- **T08** (charges, prototype: correct): expected source not cited (cited: ['/service-fee', '/content-fragmnets/pdf/service-fees/current-account/AU%20Digital%20Current%20Account_20257-new.pdf', '/content-fragmnets/pdf/service-fees/current-account/au-vyapar-current-account_20244-new.pdf'])
- **T13** (comparison, prototype: correct): expected source not cited (cited: ['/personal-banking/credit-cards/altura-plus-credit-card', '/personal-banking/credit-cards/vetta-credit-card'])
- **T19** (documents, prototype: correct): expected source not cited (cited: ['/personal-banking/savings-account', '/notice-board-language/know-your-customer-poster/English.pdf', '/personal-banking/savings-account/savings-account-value'])
