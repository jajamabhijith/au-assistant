# Evaluation run 20261219-1901 (direct (LangGraph pipeline))

Questions: 90  |  automatic checks passed: **83/90**  |  index version: 10

| Metric | Value |
|---|---|
| Latency p50 / p95 | 1750 ms / 3110 ms |
| Tokens per answer (median) | 5138 |
| Status | answered 86, error 4 |
| Route | answer 77, apply 9, complaint 1, service 2, urgent 1 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |
| Freshness: answers with all of today's live figures | 2/17 (13/63 figures) - index is the Dec 6 snapshot |

Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.

## Automatic check failures

- **B009** (rates, prototype: ): expected source not cited (cited: ['/personal-banking/term-deposits/fixed-deposits/5-year-tax-saving-fixed-deposit'])
- **B018** (rates, prototype: ): 
- **B019** (rates, prototype: ): 
- **B030** (rates, prototype: ): expected source not cited (cited: ['/personal-banking/term-deposits/fixed-deposits/5-year-tax-saving-fixed-deposit', '/interest-rates'])
- **B045** (charges, prototype: ): expected source not cited (cited: ['/content-fragmnets/pdf/service-fees/loan/soc-homeloan-home-loan-soc.pdf'])
- **B339** (rates, prototype: ): 
- **B340** (rates, prototype: ): 
