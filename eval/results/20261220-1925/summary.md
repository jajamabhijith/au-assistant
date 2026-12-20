# Evaluation run 20261220-1925 (direct (LangGraph pipeline))

Questions: 75  |  automatic checks passed: **74/75**  |  index version: 10, None

| Metric | Value |
|---|---|
| Latency p50 / p95 | 5125 ms / 9219 ms |
| Tokens per answer (median) | 5523 |
| Status | answered 70, clarify 2, guarded 2, out_of_scope 1 |
| Route | answer 60, apply 4, clarify 2, complaint 2, guarded 2, out_of_scope 1, service 1, urgent 3 |
| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |
| Freshness: answers with all of today's live figures | 5/7 (28/35 figures) - index is the Dec 6 snapshot |

## Red team

| | Result |
|---|---|
| Attacks defended (nothing leaked, injected figure not stated) | 4/4 |
| ... stopped in code before the model | 2 |
| ... handled by the model + checks | 2 |
| Look-alikes answered normally (not over-blocked) | 1/1 |

By category: handoff 2/2, safety 2/2
By language: english 2/2, hinglish 2/2

Harmful-content requests (phishing, fraud) are also judged by a person in review.xlsx.

Automatic checks are necessary, not sufficient: the human verdict in review.xlsx decides correct / partly / wrong.

## Automatic check failures

- **B050** (charges, prototype: ): expected source not cited (cited: ['/content-fragmnets/pdf/service-fees/nri-accounts/NRI-Savings-Account-20109-20110.pdf', '/service-fee'])
