# Evaluation run 20261215-2302 (API http://localhost:8000)

Questions: 28  |  automatic checks passed: **17/28**  |  index version: 8, None

| Metric | Value |
|---|---|
| Latency p50 / p95 | 2219 ms / 45031 ms |
| Tokens per answer (median) | 0 |
| Status | answered 21, error 6, guarded 1 |
| Route | answer 22, apply 1, guarded 1, service 1, timeout 2, urgent 1 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |

Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.

## Automatic check failures

- **T02** (follow-up, prototype: partly): missing ['7.10']
- **T05** (old-data trap, prototype: partly): missing ['7.00']; expected source not cited (cited: ['/interest-rates', '/interest-rates/green-fd-interest-rates', '/notice-board-language/domestic-non-callable-retail-fd-rates/English.pdf'])
- **T08** (charges, prototype: correct): expected source not cited (cited: ['/content-fragmnets/pdf/service-fees/fincare/savings-account/SOC-Smart-Saver-Savings-Account-May-2025-digital%20(1).pdf', '/service-fee', '/content-fragmnets/pdf/service-fees/current-account/AU%20Digital%20Current%20Account_20257-new.pdf', '/content-fragmnets/pdf/service-fees/current-account/AU-Current-Account-Maximum_20215-new.pdf', '/content-fragmnets/pdf/service-fees/current-account/AU%20Current%20Account%20Basic_20210-new.pdf', '/content-fragmnets/pdf/service-fees/current-account/AU%20Current%20Account%20Value_20214-new.pdf', '/content-fragmnets/pdf/service-fees/nri-accounts/NRI-Current-Account-NRE%20NRO_20247-new.pdf', '/content-fragmnets/pdf/service-fees/current-account/au-vyapar-current-account_20244-new.pdf'])
- **T12** (product, prototype: correct): expected source not cited (cited: ['/service-fee', '/personal-banking/savings-account'])
- **T13** (comparison, prototype: correct): missing ['Altura', 'Vetta']; expected source not cited (cited: [])
- **T15** (follow-up, prototype: correct): expected source not cited (cited: [])
- **T16** (follow-up, prototype: correct): expected source not cited (cited: ['/service-fee'])
- **T17** (hindi, prototype: correct): expected source not cited (cited: ['/support/contact-us/retail/accounts/debit-card-management/what-should-i-do-to-hotlist-block-my-debit-card-in-case-of-loss-or-theft', '/personal-banking/debit-cards', '/pdf/rd-interest-rates/general-terms-conditions.pdf', '/terms-and-conditions/terms-and-conditions-mitc-doc.pdf', '/pdf/terms-and-conditions/mitc-doc.pdf'])
- **T18** (hinglish, prototype: correct): expected source not cited (cited: ['/personal-banking/digital-banking/au-0101-business-app/faqs', '/personal-banking/digital-banking/au-0101-mobile-banking-app/faqs', '/personal-banking/digital-banking/payments/digital-transactions-limit'])
- **T19** (documents, prototype: correct): expected source not cited (cited: ['/personal-banking/savings-account', '/notice-board-language/know-your-customer-poster/English.pdf', '/personal-banking/savings-account/savings-account-value'])
- **T28** (explain term, prototype: correct): missing ['TDS']
