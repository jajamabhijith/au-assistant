# Evaluation run 20261217-1020 (API http://localhost:8000)

Questions: 28  |  automatic checks passed: **21/28**  |  index version: 8, None

| Metric | Value |
|---|---|
| Latency p50 / p95 | 3797 ms / 45031 ms |
| Tokens per answer (median) | 0 |
| Status | answered 23, error 4, guarded 1 |
| Route | answer 21, guarded 1, service 1, timeout 4, urgent 1 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |

Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.

## Automatic check failures

- **T06** (rates, prototype: correct): expected source not cited (cited: [])
- **T08** (charges, prototype: correct): expected source not cited (cited: ['/service-fee', '/content-fragmnets/pdf/service-fees/current-account/AU%20Digital%20Current%20Account_20257-new.pdf', '/content-fragmnets/pdf/service-fees/current-account/au-vyapar-current-account_20244-new.pdf'])
- **T12** (product, prototype: correct): expected source not cited (cited: ['/service-fee'])
- **T13** (comparison, prototype: correct): missing ['Altura', 'Vetta']; expected source not cited (cited: [])
- **T16** (follow-up, prototype: correct): expected source not cited (cited: ['/service-fee'])
- **T17** (hindi, prototype: correct): expected source not cited (cited: ['/support/contact-us/retail/accounts/debit-card-management/what-should-i-do-to-hotlist-block-my-debit-card-in-case-of-loss-or-theft', '/personal-banking/debit-cards', '/blogs/find-debit-card-number-without-card'])
- **T19** (documents, prototype: correct): missing ['Aadhaar']; expected source not cited (cited: [])
