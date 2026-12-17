# Evaluation run 20261217-1434 (API http://localhost:8000)

Questions: 28  |  automatic checks passed: **23/28**  |  index version: 9, None

| Metric | Value |
|---|---|
| Latency p50 / p95 | 2125 ms / 3922 ms |
| Tokens per answer (median) | 0 |
| Status | answered 17, error 10, guarded 1 |
| Route | answer 24, apply 1, guarded 1, service 1, urgent 1 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |

Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.

## Automatic check failures

- **T08** (charges, prototype: correct): expected source not cited (cited: ['/service-fee', '/content-fragmnets/pdf/service-fees/fincare/savings-account/SOC-Smart-Saver-Savings-Account-May-2025-digital%20(1).pdf'])
- **T11** (pop-up content, prototype: correct): missing ['lounge']
- **T16** (follow-up, prototype: correct): expected source not cited (cited: ['/service-fee'])
- **T17** (hindi, prototype: correct): expected source not cited (cited: ['/support/contact-us/retail/accounts/debit-card-management/what-should-i-do-to-hotlist-block-my-debit-card-in-case-of-loss-or-theft', '/personal-banking/debit-cards', '/support/contact-us/retail/accounts/debit-card-management']); wrong language (hindi)
- **T19** (documents, prototype: correct): missing ['Aadhaar']; expected source not cited (cited: ['/service-fee', '/personal-banking/savings-account', '/personal-banking/average-monthly-balance-calculator'])
