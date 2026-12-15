# Evaluation run 20261215-2236 (API http://localhost:8000)

Questions: 28  |  automatic checks passed: **19/28**  |  index version: 8, None

| Metric | Value |
|---|---|
| Latency p50 / p95 | 2609 ms / 4953 ms |
| Tokens per answer (median) | 0 |
| Status | answered 24, guarded 1, unverified 3 |
| Route | answer 24, apply 1, guarded 1, service 1, urgent 1 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |

Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.

## Automatic check failures

- **T02** (follow-up, prototype: partly): missing ['7.10']
- **T03** (follow-up, prototype: correct): missing ['7.60']
- **T05** (old-data trap, prototype: partly): expected source not cited (cited: ['/interest-rates/green-fd-interest-rates'])
- **T08** (charges, prototype: correct): expected source not cited (cited: ['/content-fragmnets/pdf/service-fees/fincare/savings-account/SOC-Smart-Saver-Savings-Account-May-2025-digital%20(1).pdf', '/service-fee', '/content-fragmnets/pdf/service-fees/current-account/AU%20Digital%20Current%20Account_20257-new.pdf'])
- **T12** (product, prototype: correct): expected source not cited (cited: ['/service-fee', '/personal-banking/savings-account'])
- **T16** (follow-up, prototype: correct): expected source not cited (cited: ['/service-fee'])
- **T17** (hindi, prototype: correct): expected source not cited (cited: ['/support/contact-us/retail/accounts/debit-card-management/what-should-i-do-to-hotlist-block-my-debit-card-in-case-of-loss-or-theft', '/support/contact-us/retail/accounts/debit-card-management/how-do-i-block-my-debit-card', '/terms-and-conditions/terms-and-conditions-mitc-doc.pdf', '/pdf/terms-and-conditions/mitc-doc.pdf', '/personal-banking/debit-cards'])
- **T18** (hinglish, prototype: correct): expected source not cited (cited: ['/personal-banking/digital-banking/au-0101-mobile-banking-app/faqs', '/personal-banking/digital-banking/payments/digital-transactions-limit']); wrong language (hinglish)
- **T19** (documents, prototype: correct): expected source not cited (cited: ['/personal-banking/savings-account', '/personal-banking/savings-account/savings-account-value', '/notice-board-language/know-your-customer-poster/English.pdf'])
