# Evaluation run 20261217-1440 (API http://localhost:8000)

Questions: 10  |  automatic checks passed: **5/10**  |  index version: 9

| Metric | Value |
|---|---|
| Latency p50 / p95 | 2469 ms / 4640 ms |
| Tokens per answer (median) | 0 |
| Status | answered 10 |
| Route | answer 8, apply 1, urgent 1 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |

Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.

## Automatic check failures

- **T12** (product, prototype: correct): expected source not cited (cited: ['/service-fee'])
- **T16** (follow-up, prototype: correct): expected source not cited (cited: ['/service-fee'])
- **T17** (hindi, prototype: correct): expected source not cited (cited: ['/report-unauthorised-transactions', '/personal-banking/debit-cards', '/pdf/rd-interest-rates/general-terms-conditions.pdf'])
- **T18** (hinglish, prototype: correct): expected source not cited (cited: ['/personal-banking/digital-banking/payments/digital-transactions-limit', '/personal-banking/digital-banking/au-0101-mobile-banking-app/faqs'])
- **T19** (documents, prototype: correct): expected source not cited (cited: ['/personal-banking/savings-account', '/notice-board-language/know-your-customer-poster/English.pdf'])
