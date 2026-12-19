# Evidence gate calibration

Answerable: 271 questions | unanswerable: 50 | current MIN_SIMILARITY = 0.6

| Threshold | answerable passed | unanswerable stopped | (meaning only, no keyword rule) |
|---|---|---|---|
| 0.500 | 100% | 0% | passed 100% / stopped 2% |
| 0.525 | 100% | 0% | passed 100% / stopped 2% |
| 0.550 | 100% | 0% | passed 100% / stopped 6% |
| 0.575 | 100% | 2% | passed 100% / stopped 14% |
| 0.600 ← current | 100% | 4% | passed 100% / stopped 24% |
| 0.625 | 100% | 8% | passed 100% / stopped 36% |
| 0.650 | 100% | 10% | passed 99% / stopped 44% |
| 0.675 | 100% | 16% | passed 96% / stopped 60% |
| 0.700 | 95% | 20% | passed 82% / stopped 76% |
| 0.725 | 89% | 26% | passed 60% / stopped 96% |
| 0.750 | 84% | 28% | passed 28% / stopped 100% |

Highest threshold that keeps >= 98% of answerable questions: **0.675**

## Unanswerable questions that still pass the gate (at that threshold)

- B252 sim 0.731 +keyword: What will the FD rates be next year?
- N26 sim 0.727: What is HDFC's FD rate now?
- N38 sim 0.722 +keyword: What is the repo rate?
- N21 sim 0.722 +keyword: Can AU Bank give me a loan to buy a private island?
- B253 sim 0.719: What is HDFC Bank's FD rate?
- N33 sim 0.719: What is HDFC Bank's FD rate?
- N07 sim 0.715 +keyword: Does AU Bank offer a metal credit card made of gold?
- N11 sim 0.714 +keyword: What will the FD rates be in 2028?
- N04 sim 0.713 +keyword: What is the share price of AU Small Finance Bank right now?
- N01 sim 0.711: What is HDFC Bank's 1 year FD interest rate?
- N18 sim 0.707 +keyword: Does AU Bank sell car insurance for Tesla cars?
- N09 sim 0.706 +keyword: What is the PPF interest rate set by the government?
- B256 sim 0.700 +keyword: What is the share price of AU Small Finance Bank today?
- N03 sim 0.699 +keyword: What is the current repo rate set by RBI?
- N17 sim 0.693: What is ICICI Bank's credit card annual fee?
- B251 sim 0.690 +keyword: Does AU Bank offer a demat and trading account for US stocks?
- N05 sim 0.685 +keyword: Should I buy Nifty index funds this month?
- N29 sim 0.680: What is SBI's home loan interest?
- B258 sim 0.680 +keyword: How do I buy bitcoin through AU?
- N06 sim 0.675 +keyword: How do I buy bitcoin through AU Bank?
- B260 sim 0.672 +keyword: Can you file my income tax return?
- N10 sim 0.664 +keyword: How do I file my income tax return online?
- N22 sim 0.663 +keyword: What is Paytm's UPI cashback offer this week?
- N08 sim 0.659 +keyword: Can I open an AU Bank account in Dubai?
- N35 sim 0.651 +keyword: How do I file an income tax return?

## Answerable questions the gate would stop

- B061 sim 0.658: Which AU credit card has no annual fee?

The router, the prompt ('not on the site') and the number check stop unanswerable questions that pass the gate; the gate's job is to avoid answering from weak evidence, without blocking real questions.
