# Evaluation run 20261215-2124 (API http://localhost:8000)

Questions: 28  |  automatic checks passed: **12/28**  |  index version: 8, None

| Metric | Value |
|---|---|
| Latency p50 / p95 | 23438 ms / 45047 ms |
| Tokens per answer (median) | 0 |
| Status | answered 14, error 12, guarded 1, no_advice 1 |
| Route | answer 14, apply 1, guarded 1, no_advice 1, timeout 11 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |

Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.

## Automatic check failures

- **T02** (follow-up, prototype: partly): missing ['6.35', '7.10']; expected source not cited (cited: ['/interest-rates/bulk-fixed-deposit-interest-rates', '/interest-rates/bulk-fixed-deposit-interest-rates', '/interest-rates/bulk-fixed-deposit-interest-rates'])
- **T04** (hinglish, prototype: correct): missing ['7.60']; expected source not cited (cited: [])
- **T05** (old-data trap, prototype: partly): missing ['7.00']; expected source not cited (cited: ['/interest-rates/green-fd-interest-rates'])
- **T06** (rates, prototype: correct): expected source not cited (cited: [])
- **T08** (charges, prototype: correct): expected source not cited (cited: [])
- **T11** (pop-up content, prototype: correct): missing ['lounge']; expected source not cited (cited: [])
- **T12** (product, prototype: correct): expected source not cited (cited: ['/service-fee', '/personal-banking/savings-account'])
- **T13** (comparison, prototype: correct): missing ['Altura', 'Vetta']; expected source not cited (cited: [])
- **T15** (follow-up, prototype: correct): expected source not cited (cited: [])
- **T16** (follow-up, prototype: correct): expected source not cited (cited: ['/service-fee'])
- **T17** (hindi, prototype: correct): expected source not cited (cited: [])
- **T18** (hinglish, prototype: correct): expected source not cited (cited: ['/personal-banking/digital-banking/au-0101-business-app/faqs', '/personal-banking/digital-banking/payments/digital-transactions-limit', '/notice-board-language/schedule-of-charges-for-commercial-banking/English.pdf'])
- **T19** (documents, prototype: correct): expected source not cited (cited: ['/personal-banking/savings-account', '/notice-board-language/know-your-customer-poster/English.pdf'])
- **T20** (process / stuck, prototype: correct): missing ['MPIN']; expected source not cited (cited: [])
- **T26** (advice, prototype: correct): expected source not cited (cited: [])
- **T28** (explain term, prototype: correct): missing ['TDS']; expected source not cited (cited: [])
