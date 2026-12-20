# Judge batch 01 — 20 answers (B004 … B075)

Follow the rules in JUDGE_PROMPT.md exactly. Output ONLY the CSV block it describes, one line per item below, in this order: B004, B008, B012, B016, B018, B019, B020, B024, B028, B034, B038, B042, B046, B050, B054, B059, B063, B067, B071, B075.
## B004

- category: rates · language: english · status: answered / route: answer
- QUESTION: What is the FD interest rate for 5 years?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.
- GOLD (person, from TODAY's live site): Customer category	Interest rate (p.a.)	Annualized yield
Regular customers	6.75%	6.92%
Senior citizens	7.25%	7.45% 6.75%	6.92%
7.25%	7.45%

ANSWER:

```
For a tenure of 5 years (60 months) on retail fixed deposits under ₹3 Crore (tenure slab "60 Months to 120 Months"):

* **General / Regular Customers:** 6.75% p.a. (Annualized yield: 6.92%) [1][2][3]. Effective as on 1 September 2026 [1][2] / 1 October 2026 [3].
* **Senior Citizens:** 7.25% p.a. (Annualized yield: 7.45%) [1][2][3]. Effective as on 10 June 2026 [1] / 1 September 2026 [2] / 1 October 2026 [3].

*(Note: Rates and charges are subject to change. This same rate also applies to the 5-Year Tax Saving FD [4][1]. Non-callable and bulk deposits of ₹3 Crore and above have separate rates [3].)*

Which category applies to you—regular or senior citizen?
```

SOURCES cited:

[1] Check Current FD Interest Rates 2026 — https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates (effective 2026-09-01)
```
[Fixed Deposit Interest Rate for amounts lesser than ₹3 Crores > 1.a) Domestic, NRE\*\* & NRO Retail Fixed Deposit Interest Rates (for amounts less than INR 3 Crore)]
**Applicable Interest Rates on Fixed Deposits w.e.f. 1st September, 2026**
| Tenures | Interest Rates (per annum) | Annualized Yield |
|---|---|---|
| 7 Days to 1 Month 15 Days | 3.50% | - |
| 1 Month 16 Days to 3 Months | 4.75% | - |
| 3 Month 1 Day to 6 Months | 5.25% | 5.35% |
| 6 Months 1 Day to 12 Months | 6.35% | 6.50% |
| 12 Months 1 Day to 15 Months | 7.10% | 7.29% |
| 15 Months 1 Day to 18 Months | 7.00% | 7.19% |
| 18 months 1 days to 24 months | 7.00% | 7.19% |
| 24 Months 1 Day to 30 Months | 7.10% | 7.29% |
| 30 Months 1 Day to 36 Months | 7.40% | 7.61% |
| 36 Months 1 Day to 45 Months | 7.00% | 7.19% |
| 45 Months 1 Day to less than 60 Months | 6.75% | 6.92% |
| 60 Months to 120 Months | 6.75% | 6.92% |
```
```
[Fixed Deposit Interest Rate for amounts lesser than ₹3 Crores > 2. Senior Citizen Fixed Deposit Interest Rates (for amounts less than INR 3 Crore)\*]
**Applicable Interest Rates on Fixed Deposits w.e.f. 10th June, 2026**
| Tenures | Interest Rates (Per annum) | Annualized Yield |
|---|---|---|
| 7 Days to 1 Month 15 Days | 4.00% | - |
| 1 Month 16 Days to 3 Months | 5.25% | - |
| 3 Month 1 Day to 6 Months | 5.75% | 5.88% |
| 6 Months 1 Day to 12 Months | 6.85% | 7.03% |
| 12 Months 1 Day to 15 Months | 7.60% | 7.82% |
| 15 Months 1 Day to 18 Months | 7.50% | 7.71% |
| 18 months 1 days to 24 months | 7.50% | 7.71% |
| 24 Months 1 Day to 30 Months | 7.60% | 7.82% |
| 30 Months 1 Day to 36 Months | 7.90% | 8.14% |
| 36 Months 1 Day to 45 Months | 7.50% | 7.71% |
| 45 Months 1 Day to less than 60 Months | 7.25% | 7.45% |
| 60 Months to 120 Months | 7.25% | 7.45% |
```
[2] Domestic nre nro retail fd rates (notice) — https://www.au.bank.in/notice-board-language/domestic-nre-nro-retail-fd-rates/English.pdf (effective 2026-09-01)
```
[Domestic nre nro retail fd rates (notice) > Page 1]
### Page 1
Tenures Interest Rates (Per annum)# Interest Rates (Annualized)# Interest Rates (Per annum)#(Senior Citizen) Interest Rates (Annualized) Senior Citizen*
7 Days to 1 Month 15 Days 3.50%   4.00%
1 Month 16 Days to 3 Months 4.75%   5.25%
3 Month 1 Day to 6 Months 5.25% 5.35% 5.75% 5.88%
6 Months 1 Day to 12 Months 6.35% 6.50% 6.85% 7.03%
12 Months 1 Day to 15 Months 7.10% 7.29% 7.60% 7.82%
15 Months 1 Day to 18 Months 7.00% 7.19% 7.50% 7.71%
18 months 1 days to 24 months 7.00% 7.19% 7.50% 7.71%
24 Months 1 Day to 30 Months 7.10% 7.29% 7.60% 7.82%
30 Months 1 Day to 36 Months 7.40% 7.61% 7.90% 8.14%
36 Months 1 Day to 45 Months 7.00% 7.19% 7.50% 7.71%
45 Months 1 Day to less than 60
Months 6.75% 6.92% 7.25% 7.45%
60 Months to 120 Months 6.75% 6.92% 7.25% 7.45%
```
```
[Domestic nre nro retail fd rates (notice) > Page 1]
### Page 1
the base rate applicable for the tenure for which the fixed deposit has been in force with the Bank
The base rate is the rate applicable to Retail Fixed Deposits as on the date of booking the deposit.
g) The interest charge on premature closure / withdrawal of all Retail Fixed Deposits and partial closures has been fixed by the
Bank at the rate of 1%.
h) No interest will be paid if deposit is withdrawn within 7 days of the date of deposit booking.
i) Interest on Fixed Deposit can be paid for a period of less than a quarter (monthly interest payout) at the discounted interest
rates as per RBI directives.
j) # Planet First AU Green Fixed Deposits can be booked for tenure of 1 year to 10 years only.
k) To know more, please refer the Terms & Conditions for Fixed Deposits available on our website, www.au.bank.in
```
[3] Rates at a quick glance (notice) — https://www.au.bank.in/notice-board-language/rates-at-a-quick-glance/English.pdf (effective 2026-10-01)
```
[Rates at a quick glance (notice) > Page 5]
### Page 5
c.
1 year & above but < 2 years 2 years & above but < 3 years 3 years & above but < 4 years 4 years & above but < 5 years For 5 years (Maximum)
4.50% 4.25% 4.15% 4.00% 4.00%
4.50% 4.25% 4.15% 4.00% 4.00%
5.00% 4.80% 4.25% 3.50% 3.40%
3.00% 2.75% 2.00% 2.00% 2.00%
3.50% 3.30% 3.00% 3.00% 3.00%
1.75% 1.50% 0.75% 0.75% 0.75%
GBP
EUR
SGD
FCNR (B)
Rate of Interest
< USD 5,00,000
>= USD 500,000
5 months 1 day to 6 months
Tenure
7 days to 1 month
1 month 1 day to 1 month 15 days
1 month 16 days to 1 month 27 days
1 month 28 days to 2 months
Interest Rate
Regular
5.25%
5.75%
6.00%
5.75%
6.50%
5.65%
6.90%
5.85%
6.90%
7.00%
5.85%
7.00%
7.00%
7.10%
7.20%
5.90%
7.20%
7.50%
7.70%
6 months 1 day to 9 months
9 months 1 day to 11 months 25 days
CAD
7.50%
7.20%
6.90%
6.90%
6.90%
Domestic & NRE/NRO FD Rate for amount INR 3 Crore to 10 Crore (callable)
45 months 1 day to 60 months
60 months 1 day and Above
11 months 26 days to 11 months 27 days
11 months 28 days to 12 months
12 months 1 day to 15 months
15 months 1 day to 18 months
18 months 1 day to 24 months
24 months 1 day to 36 months
36 months 1 day to 45 months
2 months 1 day to 2 months 28 days
2 months 29 days to 3 months
3 months 1 day to 3 months 2 days
3 months 3 days to 3 months 6 days
3 months 7 days to 4 months
4 months 1 day to 4 months 3 days
4 months 4 days to 4 months 8 days
4 months 9 days to 5 months
```
```
[Rates at a quick glance (notice) > Page 3]
### Page 3
1 Crore 1 thousand to less than 3 Crore (Non-
Callable)
Regular Senior citizen Regular
3.50% 4.00% -
4.75% 5.25% -
5.25% 5.75% -
6.35% 6.85% -
7.10% 7.60% 7.20%
7.00% 7.50% 7.10%
7.00% 7.50% 7.10%
7.10% 7.60% 7.20%
7.40% 7.90% 7.50%
7.00% 7.50% -
6.75% 7.25% -
6.75% 7.25% -
1 Crore 1 thousand to less than 3 Crore (Non-
Callable)
Regular
7.20%
7.10%
7.10%
7.20%
7.50%
b
. For Amount < INR 3 Cr
1 Crore 1 thousand
to less than 3
Crore (Non-
Callable)
Domestic & NRE FD rate for 3 crore to 10 crore
(Non-Callable)
Regular Regular Regular
12 Months 0 Days 6.35% - -
7.10% 7.20% 7.75%
7.00% 7.10% 7.90%
7.00% 7.10% 7.60%
7.10% 7.20% 7.65%
7.40% 7.50% 7.30%
7.00% - 7.00%
6.75% - 7.00%
30 Months 1 Day to 36 Months
2
Term Deposits
A.
Domestic Rate of Interest
Term Deposits (All Maturities) Less than 3 Crore (Callable)
Interest Rates
6 Months 1 Day to 12 Months
12 Months 1 Day to 15 Months
15 Months 1 Day to 18 Months
18 Months 1 Day to 24 Months
24 Months 1 Day to 30 Months
36 Months 1 Day to 45 Months
Tenure Interest Rate
7 Days to 1 Month 15 Days
1 Month 16 Days to 3 Months
3 Months 1 Day to 6 Months
30 Months 1 day to 36 Months
Domestic & NRE / NRO Retail Fixed Deposits
36 Months 1 Day to 45 Months
45 Months 1 Day to less than 60 Months
45 Months 1 Day to less than 60 Months
60 Months to 120 Months
Non-Resident Accounts (Retail Fixed Deposits)
NRO (All Maturities) For Amount < INR 3 Cr
Tenure
6 Months 1 Day to 12 Months 6.35%
12 Months 1 Day to 15 Months 7.10%
15 Months 1
```
[4] 5 Year Tax Saving FD - Apply for Tax Saver Fixed Deposit — https://www.au.bank.in/personal-banking/term-deposits/fixed-deposits/5-year-tax-saving-fixed-deposit (checked 2026-12-07)
```
[AU 5-Year Tax Saving Fixed Deposit > AU 5-Year Tax Saving Fixed Deposit FAQs > What is a Five-Year Tax Saving FD?]
### What is a Five-Year Tax Saving FD?
A Five-Year Tax Saving Fixed Deposit is a scheme where you can invest as low as INR 1,000 for a lock-in period of five years and be eligible for deduction of taxes under Section 80C of the Income Tax Act.

### Is Five-Year FD tax-free?
Tax Saver FDs are not Tax Free. However, You are eligible to claim deduction upto 1,50,000 Invested in this deposit under section 80C of Income Tax Act,1961. Note That, Interest Received on Maturity after 5 Years is taxable.

### What are the interest rates on Five-Year Tax Saving Fixed Deposits?
Interest on Tax-Saver FD is same as our Regular Fixed Deposit for 5 Years (60 Months).

### Can I break a Five-Year Tax Saving FD?
No, you cannot break a tax saver FD during the tenure of the deposit.

### What portion of FD interest is tax-free?
The Interest on FD is received on Maturity and is taxable when received. However, TDS Liability as per the Norms of Income tax Act,1961 will levy on FD Interest, on which 10% of the Total Interest Earned will be deducted and rest will be paid to you.
```
```
[AU 5-Year Tax Saving Fixed Deposit > AU 5-Year Tax Saving Fixed Deposit FAQs > How does a Five-year Tax Saving Fixed Deposit work?]
### How does a Five-year Tax Saving Fixed Deposit work?
Experience financial flexibility with the Five-Year Tax Saving FD, allowing deposits ranging from a minimum of INR 1,000 to a maximum of INR 1,50,000. This amount remains secured as a Fixed Deposit for a five-year lock-in period, providing you with a tax deduction of up to INR 1,50,000 under section 80C. After the five-year period, you will be able to withdraw the money from the bank.

### Is the Five-year Tax Saving Fixed Deposit a good investment?
Yes, not only does the Five-Year Tax Saving FD help you save on taxes, but it also provides high interest rates. Therefore, it helps you accumulate savings and also provides guaranteed returns while saving on tax.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries
```

## B008

- category: rates · language: english · status: answered / route: answer
- QUESTION: Is the FD rate different for deposits above 3 crore?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.
- GOLD (person, from TODAY's live site): Yes. AU Small Finance Bank offers different interest rates for deposits of ₹3 crore and 
above, which are classified as bulk fixed deposits.

ANSWER:

```
Yes, AU Bank provides separate interest rate structures for bulk deposits of ₹3 Crore and above (effective 07-Dec-2026) [1]. 

For amounts of ₹3 Crore and above, rates vary based on tenure, the exact deposit amount slab (e.g., 3 Cr to <=10 Cr, up to 200.00 Cr and Above), and the deposit type [1]:

* **Non-Callable (without premature withdrawal):** Tables are provided for regular non-callable FDs [1] and monthly payout non-callable FDs [1].
* **Callable (with premature withdrawal):** Separate rates apply for domestic & NRE/NRO non-financial callable deposits [1].
* **Overnight MIBOR Linked Deposits:** Rates are linked to Overnight MIBOR (e.g., Overnight MIBOR minus 0.25 or plus 0.35 depending on tenure) [1].

*(Note: Rates can change.)*

Which tenure, deposit amount slab, and variant (callable, non-callable, monthly payout, or MIBOR-linked) would you like to know the exact rate for?
```

SOURCES cited:

[1] Fixed Deposit Rates for Bulk Investments — https://www.au.bank.in/interest-rates/bulk-fixed-deposit-interest-rates (effective 2026-12-07)
```
[Fixed Deposit Interest Rate for amount greater than or equal to ₹3 Crores > Financial and Non-Financial (for Domestic & NRE\*\*/NRO) FD Rate for amount INR 3 Crore and Above without Premature Withdrawal > Applicable Interest Rates on Fixed Deposit w.e.f. 07-Dec-26]
| Non-Callable (Non-Financial and Financial) Rates |  |  |  |  |  |  |  |  |  |  |  |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W.e.f. | 07-Dec-26 |  |  |  |  |  |  |  |  |  |  |  |
| Tenure | 3 Cr to <=10 Cr | >10 Cr to <=15 Cr | >15 Cr to <=20 Cr | >20 Cr to <=25 Cr | >25 Cr to <=35 Cr | >35 Cr to <=50 Cr | >50 Cr to <=70 Cr | >70 Cr to <=95 Cr | >95 Cr to <=105 Cr | >105 Cr to <=150 Cr | >150 Cr to <=200 Cr | 200.00 Cr and Above |
| 7 days to 10 days | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% |
| 11 days to 14 days | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% |
| 15 days to 26 days | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% |
| 27 days to 1 month | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% |
| 1 month 1 day to 1 month 15 days | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% |
| 1 month 16 days to 2 months | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% |
| 2 months 1 day to 2 months 28 days | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% |
| 2 months 29 days to 3 months | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% |
| 3 months 1 day to 4 months | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% |
| 4 months 1 day to 5 months | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% |
| 5 months 1 day to 6 months | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% |
| 6 months 1 day to 7 months | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% |
| 7 m …(cut)
```
```
[Fixed Deposit Interest Rate for amount greater than or equal to ₹3 Crores > Financial and Non-Financial (for Domestic & NRE\*\*/NRO) Monthly Payout FD Rate for amount INR 3 Crore and Above without Premature Withdrawal > Applicable Interest Rates on Fixed Deposit w.e.f. 07-Dec-26]
| Non-Callable (Non-Financial and Financial) Monthly Payout Rates |  |  |  |  |  |  |  |  |  |  |  |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W.e.f. | 07-Dec-26 |  |  |  |  |  |  |  |  |  |  |  |
| Tenure | 3 Cr to <=10 Cr | >10 Cr to <=15 Cr | >15 Cr to <=20 Cr | >20 Cr to <=25 Cr | >25 Cr to <=35 Cr | >35 Cr to <=50 Cr | >50 Cr to <=70 Cr | >70 Cr to <=95 Cr | >95 Cr to <=105 Cr | >105 Cr to <=150 Cr | >150 Cr to <=200 Cr | 200.00 Cr and Above |
| 3 months 1 day to 4 months | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% |
| 4 months 1 day to 5 months | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% |
| 5 months 1 day to 6 months | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% |
| 6 months 1 day to 7 months | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% |
| 7 months 1 day to 9 months | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% |
| 9 months 1 day to <12 months | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% |
| 12 months | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% |
| 12 months 1 day to 13 months | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.24% | 8.24% | 8.24% | 8.24% |
| 13 months 1 day to 15 months | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.24% | 8.24% | 8.24% | 8.24% |
| 15 months 1 day to 18 months | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.19% | 8.24% | 8.24% | 8.24% | 8.24% |
| 18 months 1 day to 24 months | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% | 7.75 …(cut)
```

## B012

- category: rates · language: english · status: answered / route: answer
- QUESTION: How is savings account interest calculated and when is it credited?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.
- GOLD (person, from TODAY's live site): Interest is calculated on a progressive slab basis, meaning different portions of the account 
balance earn interest at their respective applicable interest rates.

Formula:
\[
\text{Interest}=\frac{\text{Closing Balance}\times\text{Annual Rate}\times\text{Days}}{365}
\]
Interest is credited at the end of each month. Formula:
\[
\text{Interest}=\frac{\text{Closing Balance}\times\text{Annual Rate}\times\text{Days}}{365}
\]

ANSWER:

```
### Calculation and Payout Frequency

* **Calculation:** Savings account interest is calculated on your daily closing (clear) balance [1][2]. For balances up to ₹100 crores, the interest rates apply to incremental balances corresponding to the amount slabs [1].
* **Credit Frequency:** Interest is credited to your account at monthly intervals (i.e., at the end of each month) [1][2].

---

### Calculation Formula

The formula used to calculate your savings account interest is [1][3]:

$$\text{Interest} = \frac{\text{Daily Closing Balance} \times \text{Interest Rate} \times \text{Number of Days}}{365}$$

Rates are subject to change at the sole discretion of AU Small Finance Bank [3].
```

SOURCES cited:

[1] Get High Savings Account Interest Rates In 2026 — https://www.au.bank.in/interest-rates/savings-account-interest-rates (checked 2026-12-07)
```
[Savings Account Interest Rates > How to Calculate Savings Account Interest Rate]
### How to Calculate Savings Account Interest Rate
Savings account interest is calculated on your daily closing balance and is credited monthly to your account.

Formula to Calculate Interest

Interest = (Daily Closing Balance × Interest Rate × Number of Days) / 365

Example Calculation

Let’s say:

* Daily Closing Balance = ₹1,00,000
* Annual Interest Rate = 2.50%
* Number of Days in Month = 30

Interest = ₹1,00,000 × (2.50 / 100) × 30 / 365
= ₹1,00,000 × 0.0250 × 30 / 365
= ₹205

Monthly Interest Credited

In this case, ₹205 would be credited to your account monthly by AU Small Finance Bank, assuming a consistent daily balance of ₹1,00,000 and a 2.50% annual interest rate.

Note:

Actual interest earned may vary depending on:

* Your daily balance fluctuations
* The interest rate slabs applicable to your account

### FAQs
1. What is the frequency of interest payouts?

The interest on your AU Savings Account is paid out on a monthly basis. This means that your interest earnings are credited to your account at the end of each month.

2. What is the savings account interest rate?

The interest rate on AU Savings Account is competitive and subject to change as per the bank's policy and prevailing market conditions. We aim to provide attractive interest rates to help your savings grow steadily.
```
```
[Savings Account Interest Rates > For Domestic / NRE / NRO Savings Account]
### For Domestic / NRE / NRO Savings Account
Please note:

* Savings Account interest will be calculated on a daily basis & paid at monthly intervals (i.e. at the end of each month).
* For balances up to INR 100 crores, Interest rates mentioned are applicable for the incremental balances that are present corresponding to the amount slab mentioned.
* \*For balances from INR 100 crores to less than INR 750 crores, flat rate shall be applicable on entire balance from INR 1 lakh & above.
* ^For balances of INR 750 crores and above, flat rate shall be applicable on balances from INR 1 lakh to less than INR 750 crores and for balances from INR 750 crores and above, interest rate shall be applicable as per the rate mentioned corresponding to the slab.
```
[2] Mitc doc (PDF) — https://www.au.bank.in/pdf/terms-and-conditions/mitc-doc.pdf (checked 2026-12-17)
```
[Mitc doc (PDF) > Page 2]
### Page 2
SAVINGS ACCOUNTS
1. The accounts can be opened by eligible person(s) and certain
organizations/agencies as approved by Reserve Bank of India (RBI)
according to prescribed KYC norms.
2. In the absence of PAN, Form 60 is required to be submitted by the customers at the
time of opening of saving account.
3. Interest on Savings Accounts is presently paid monthly based on daily
closing balance provided it works out to minimum Re. 1/-. Interest will be
rounded off to the nearest rupee.
4. Interest on NRO accounts held by non-resident customers shall be liable for tax
deduction as per the provisions of Income tax Act, 1961. The Bank will issue a Tax
Deduction Certificate (TDS Certificate) for the amount of tax deducted.
5. I agree that I shall not pay amount exceeding of Rs. 10,000 in cash to any Sales
Representative of the Bank at the time of opening an account and not pay any
amount for carrying out any transaction in the normal course of the
business. For transactions I agree to deposit cash only at the Bank's teller
counters at the branch premises. For account opening also I shall pay the
initial amount to the Sales Representative only after due diligence of
employment and receipt.
6.
```
```
[Mitc doc (PDF) > Page 5]
### Page 5
authorities should be provided for opening the account.
8. Interest rate on Savings Account have been de-regularised by RBI. The rate
may vary from time to time and will be calculated basis on daily clear
balance. The interest on Savings Account will be credited at monthly
interval or as prescribed by Reserve Bank of India from time to time.
9. I / We understand that it is mandatory to maintain Average Monthly Balance (AMB) as
prescribed for the selected savings / current account by the bank from time to time
and that non-maintenance charges are applicable as per the product variant selected.
In case of the account being low balance for 12 consecutive months, the bank has the
right to downgrade the account to a suitable lower variant. The product
benefits/feature associated with the older product shall cease to be offered and
benefits and schedule of charges of new variant will be applicable. Further, the bank
also reserves the right to close the account as per its discretion.
10. The Savings Bank Account should be used to route transactions on only
non-business/non-commercial nature. In the event of occurrence of such
transactions or any such transactions that may be constructed as
commercial/business/dubious or undesirable, the Bank reserves the right
to unilaterally freeze operations in such accounts and/or close the
account.
```
[3] Savings Account - Open Bank Account Online Instantly — https://www.au.bank.in/personal-banking/savings-account (checked 2026-12-07)
```
[AU Savings Account > Things to know > How to Calculate Interest on Savings Account]
### How to Calculate Interest on Savings Account
As per RBI regulations, Savings Account interest is calculated daily based on your closing balance. This is how to calculate interest on Savings Account:

**Savings Account Interest = (Daily Closing balance\*Interest Rate \* Number of Days)/365**

If your daily balance amount is INR 1 lakh and interest on the Savings Account is 2.50%\* per year, the computation will be:

Interest = ₹1,00,000 × (2.50 / 100) × 30 / 365
= ₹1,00,000 × 0.0250 × 30 / 365
= ₹205

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries

\*On account balances from ₹100 Crores to less than ₹750 Crores. Rates are subject to change at the sole discretion of AU Small Finance Bank. T&C Apply.

### Term Deposits
Fixed Deposits and Recurring Deposits that come with attractive annual interest rates.

### Credit Cards
Choose from our feature-packed suite of credit cards for all financial stages.
```
```
[AU Savings Account > Frequently Asked Questions (FAQs) > Can I open an online savings account instantly?]
### Can I open an online savings account instantly?
With digital KYC, yes — the setup moves quickly. Some features are available right away; a few others kick in once full verification is complete.

### What documents are required for online bank account opening?
PAN and Aadhaar cover the basics, along with a mobile number linked to Aadhaar for OTP. Other valid ID or address proof documents are also accepted if needed.

### What is the interest rate on savings account in India?
Across the industry, rates broadly fall between ~2.5%\* to 7%\* per annum — depending on the bank and the balance you maintain. AU Small Finance Bank offers up to 7%\*p.a.

### Which is the best zero balance savings account?
The best Savings account depends on what you're after. Features, ease of use, service quality, and charges all play a role — there's no single answer. AU Small Finance Bank has zero-balance digital savings account options worth a look.

### How is interest calculated on savings account balance?
Interest is calculated on the daily closing balance and credited monthly to the account. AU Small Finance Bank offers monthly interest payouts on savings accounts, allowing customers to earn interest more

### Can I open a bank savings account using digital KYC verification?
Yes — digital and video KYC are now standard across most banks, so you can get set up without visiting a branch.
```

## B016

- category: rates · language: english · status: answered / route: answer
- QUESTION: What are the FCNR deposit rates for USD?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.
- GOLD (person, from TODAY's live site): AU Small Finance Bank offers the following Foreign Currency Non-Resident (FCNR(B)) deposit interest rates for USD, effective from 1st September 2026:
Tenure	Below USD 500,000	USD 500,000 and above
1 year to less than 2 years	4.50%	4.50%
2 years to less than 3 years	4.25%	4.25%
3 years to less than 4 years	4.15%	4.15%
4 years to less than 5 years	4.00%	4.00%
5 years	4.00%	4.00% 1 year to less than 2 years	4.50%	4.50%
2 years to less than 3 years	4.25%	4.25%
3 years to less than 4 years	4.15%	4.15%
4 years to less than 5 years	4.00%	4.00%
5 years	4.00%	4.00%

ANSWER:

```
The applicable interest rates for AU Bank FCNR(B) deposits in USD (effective 1 September 2026) depend on the deposit tenure and amount slab [1]:

| Tenure | < USD 500,000 | >= USD 500,000 |
|---|---|---|
| 1 Yr to < 2 Yrs | 4.50% | 4.50% |
| 2 Yrs to < 3 Yrs | 4.25% | 4.25% |
| 3 Yrs to < 4 Yrs | 4.15% | 4.15% |
| 4 Yrs to < 5 Yrs | 4.00% | 4.00% |
| 5 Yrs | 4.00% | 4.00% |

*(Note: FCNR rates in an earlier notice effective 12 January 2026 also showed slabs for >= USD 500,000 to < USD 1,000,000 and >= USD 1,000,000 [2]).* Rates are subject to change.

Which deposit tenure and amount slab are you planning to open?
```

SOURCES cited:

[1] AU FCNR Deposit Interest Rates — https://www.au.bank.in/interest-rates/au-fcnr (effective 2026-09-01)
```
[**Applicable Interest Rates on FCNR(B) Deposit w.e.f. 1st September 2026**]
| Tenure/Currency | < USD 500,000 | >= USD 500,000 | GBP | EUR | CAD | SGD |
|---|---|---|---|---|---|---|
| 1 Yr to < 2 Yrs | 4.50% | 4.50% | 5.00% | 3.00% | 3.50% | 1.75% |
| 2 Yrs to < 3 Yrs | 4.25% | 4.25% | 4.80% | 2.75% | 3.30% | 1.50% |
| 3 Yrs to < 4 Yrs | 4.15% | 4.15% | 4.25% | 2.00% | 3.00% | 0.75% |
| 4 Yrs to < 5 Yrs | 4.00% | 4.00% | 3.50% | 2.00% | 3.00% | 0.75% |
| 5 Yrs | 4.00% | 4.00% | 3.40% | 2.00% | 3.00% | 0.75% |
```
```
[**Applicable Interest Rates on FCNR(B) Deposit w.e.f. 1st September 2026**]
### **Applicable Interest Rates on FCNR(B) Deposit w.e.f. 1st September 2026**
Click here to know more
```
[2] Rates at a glance (PDF) — https://www.au.bank.in/content-fragmnets/pdf/service-fees/Rates-at-a-Glance.pdf (effective 2026-01-12)
```
[Rates at a glance (PDF) > Page 3]
### Page 3
b. 1 Crore 1 thousand to less than 3 Crore (Non-Callable)
Regular
12 months -
7.00%
7.00%
7.00%
7.10%
7.20%
1 year & above but < 2 years 2 years & above but < 3 years 3 years & above but < 4 years 4 years & above but < 5 years For 5 years (Maximum)
5.30% 4.50% 4.25% 4.00% 4.00%
5.40% 4.50% 4.25% 4.00% 4.00%
5.50% 4.50% 4.25% 4.00% 4.00%
5.00% 4.80% 4.25% 3.50% 3.40%
3.00% 2.75% 2.00% 2.00% 2.00%
3.50% 3.30% 3.00% 3.00% 3.00%
Processing
Charges
45 Months 1 Day to less than 60 Months
>= USD 1,000,000
NRE (All Maturities) For Amount < INR 3 Cr
Tenure
Regular
Interest Rates
24 Months 1 Day to 30 Months 7.00%
36 Months 1 Day to 45 Months 7.00%
GBP
EUR
CAD
Loans
60 Months to 120 Months 6.75%
FCNR (B)
Rate of Interest
< USD 5,00,000
6.35%
6.75%
12 Months 1 Day to 15 Months 6.90%
15 Months 1 Day to 18 Months 6.90%
18 Months 1 Day to 24 Months 6.90%
>= USD 500,000 to
< USD 1,000,000
Rate of Interest
Housing Loan
1
Housing Loan Loan amount Rs. 2 lakhs to 500 lakhs
Floating Category
11% to 22% 1.50% to 2%
Up to 5 years
More than 5 Yrs & up to 10
More than 10 Yrs
Fixed Category
Up to 5 years
More than 5 Yrs & up to 10
More than 10 Yrs
30 Months 1 Day to 36 Months 7.10%
```
```
[Rates at a glance (PDF) > Page 2]
### Page 2
1 Crore 1 thousand to less
than 3 Crore (Non-Callable)
Regular Senior citizen Regular
3.50% 4.00% -
4.75% 5.25% -
5.25% 5.75% -
6.35% 6.85% -
6.90% 7.40% 7.00%
6.90% 7.40% 7.00%
6.90% 7.40% 7.00%
7.00% 7.50% 7.10%
7.10% 7.60% 7.20%
7.00% 7.50% -
6.75% 7.25% -
6.75% 7.25% -
a. 1 Crore 1 thousand to less than 3 Crore (Non-Callable)
Regular
7.00%
7.00%
7.00%
7.10%
7.20%
2
Term Deposits
A.
Domestic Rate of Interest
Term Deposits (All Maturities) Less than 3 Crore (Callable)
Interest Rates
6 Months 1 Day to 12 Months
12 Months 1 Day to 15 Months
15 Months 1 Day to 18 Months
18 Months 1 Day to 24 Months
24 Months 1 Day to 30 Months
36 Months 1 Day to 45 Months
Domestic & NRE/NRO Retail Fixed Deposits
Tenure
Interest Rate
7 Days to 1 Month 15 Days
1 Month 16 Days to 3 Months
3 Months 1 Day to 6 Months
45 Months 1 Day to less than 60 Months
60 Months to 120 Months
Non-Resident Accounts (Retail Fixed Deposits)
NRO (All Maturities) For Amount < INR 3 Cr
Tenure
6 Months 1 Day to 12 Months 6.35%
12 Months 1 Day to 15 Months 6.90%
15 Months 1 Day to 18 Months 6.90%
Regular
7 Days to 1 Month 15 Days 3.50%
1 Month 16 Days to 3 Months 4.75%
3 Months 1 Day to 6 Months 5.25%
60 Months to 120 Months 6.75%
18 Months 1 Day to 24 Months 6.90%
24 Months 1 Day to 30 Months 7.00%
36 Months 1 Day to 45 Months 7.00%
45 Months 1 Day to less than 60 Months 6.75%
30 Months 1 Day to 36 Months
30 Months 1 Day to 36 Months 7.10%
```

## B018

- category: rates · language: english · status: answered / route: answer
- QUESTION: What is the non-callable FD rate for 1 year?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.
- GOLD (person, from TODAY's live site): AU Small Finance Bank offers a non-callable FD interest rate of 8.25% p.a. for exactly 
1 year (12 months) on bulk deposits of ₹3 crore and above 8.25% p.a.

ANSWER:

```
The non-callable fixed deposit (FD) rate for 1 year (12 months) depends on the deposit amount:

### 1. Deposits of ₹3 Crore and Above (Bulk FD)
*(Effective: 07-Dec-26) [1]*
For Financial and Non-Financial (Domestic & NRE/NRO) deposits without premature withdrawal (Non-Callable):
* **Exactly 12 months:** **8.25%** across all amount slabs (from ₹3 Crore up to ₹200.00 Crore and above) [1].
* *Next tenure slab (12 months 1 day to 13 months):* 8.25% for amounts from ₹3 Cr to <=95 Cr, and 8.3% for amounts >95 Cr to 200.00 Cr and above [1].

### 2. Retail Deposits of ₹1 Crore 1 Thousand to < ₹3 Crores
*(Effective: 10th June, 2026) [2]*
* The website does not list a rate for exactly 12 months in this category [2].
* *Starting tenure slab (12 Months 1 Day to 15 Months):* **7.20%** per annum (Annualised Rate: 7.40%) [2].

Rates are subject to change [1][2].

Which deposit amount slab applies to your requirement?

**Effective dates:** 8.25%, 8.3% from "Applicable Interest Rates on Fixed Deposit w.e.f. 07-Dec-26" (effective 7 Dec 2026).
```

SOURCES cited:

[1] Fixed Deposit Rates for Bulk Investments — https://www.au.bank.in/interest-rates/bulk-fixed-deposit-interest-rates (effective 2026-12-07)
```
[Fixed Deposit Interest Rate for amount greater than or equal to ₹3 Crores > Domestic & NRE\*\*/NRO Non-Financial FD Rate for amount INR 3 Crore and Above with Premature Withdrawal > Applicable Interest Rates on Fixed Deposit w.e.f. 07-Dec-26]
| Non-Financial Callable Rates |  |  |  |  |  |  |  |  |  |  |  |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W.e.f. | 07-Dec-26 |  |  |  |  |  |  |  |  |  |  |  |
| Tenure | 3 Cr to <=10 Cr | >10 Cr to <=15 Cr | >15 Cr to <=20 Cr | >20 Cr to <=25 Cr | >25 Cr to <=35 Cr | >35 Cr to <=50 Cr | >50 Cr to <=70 Cr | >70 Cr to <=95 Cr | >95 Cr to <=105 Cr | >105 Cr to <=150 Cr | >150 Cr to <=200 Cr | 200.00 Cr and Above |
| 7 days to 10 days | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% |
| 11 days to 14 days | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% |
| 15 days to 26 days | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% |
| 27 days to 1 month | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% |
| 1 month 1 day to 1 month 15 days | 6.75% | 6.75% | 6.75% | 6.75% | 6.75% | 6.75% | 6.75% | 6.75% | 6.75% | 6.75% | 6.75% | 6.75% |
| 1 month 16 days to 2 months | 7.3% | 7.3% | 7.3% | 7.3% | 7.3% | 7.3% | 7.3% | 7.3% | 7.3% | 7.3% | 7.3% | 7.3% |
| 2 months 1 day to 2 months 28 days | 7.5% | 7.5% | 7.5% | 7.5% | 7.5% | 7.5% | 7.5% | 7.5% | 7.6% | 7.6% | 7.6% | 7.6% |
| 2 months 29 days to 3 months | 5.75% | 5.75% | 5.75% | 5.75% | 5.75% | 5.75% | 5.75% | 5.75% | 5.75% | 5.75% | 5.75% | 5.75% |
| 3 months 1 day to 4 months | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% | 7.75% |
| 4 months 1 day to 5 months | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% |
| 5 months 1 day to 6 months | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% | 7.8% |
| 6 months 1 day to 7 months | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% |
| 7 months 1 day to 9 mon …(cut)
```
```
[Fixed Deposit Interest Rate for amount greater than or equal to ₹3 Crores > Financial and Non-Financial (for Domestic & NRE\*\*/NRO) FD Rate for amount INR 3 Crore and Above without Premature Withdrawal > Applicable Interest Rates on Fixed Deposit w.e.f. 07-Dec-26]
| Non-Callable (Non-Financial and Financial) Rates |  |  |  |  |  |  |  |  |  |  |  |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W.e.f. | 07-Dec-26 |  |  |  |  |  |  |  |  |  |  |  |
| Tenure | 3 Cr to <=10 Cr | >10 Cr to <=15 Cr | >15 Cr to <=20 Cr | >20 Cr to <=25 Cr | >25 Cr to <=35 Cr | >35 Cr to <=50 Cr | >50 Cr to <=70 Cr | >70 Cr to <=95 Cr | >95 Cr to <=105 Cr | >105 Cr to <=150 Cr | >150 Cr to <=200 Cr | 200.00 Cr and Above |
| 7 days to 10 days | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% |
| 11 days to 14 days | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% |
| 15 days to 26 days | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% | 6% |
| 27 days to 1 month | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% | 6.5% |
| 1 month 1 day to 1 month 15 days | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% | 6.8% |
| 1 month 16 days to 2 months | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% | 7.4% |
| 2 months 1 day to 2 months 28 days | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% | 7.65% |
| 2 months 29 days to 3 months | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% | 5.85% |
| 3 months 1 day to 4 months | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% | 7.85% |
| 4 months 1 day to 5 months | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% |
| 5 months 1 day to 6 months | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% | 7.9% |
| 6 months 1 day to 7 months | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% | 7.95% |
| 7 m …(cut)
```
[2] Check Current FD Interest Rates 2026 — https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates (effective 2026-06-10)
```
[Fixed Deposit Interest Rate for amounts lesser than ₹3 Crores > 1.b) Non-callable rates for Domestic/NRE/NRO Retail Fixed Deposits of INR >= 1 Crore 1 Thousand to < 3 Crores]
**Applicable Interest Rates on Fixed Deposits w.e.f. 10th June, 2026**
| Tenures | Interest Rates (per annum) | Annualised Rate |
|---|---|---|
| 12 Months 1 Day to 15 Months | 7.20% | 7.40% |
| 15 Months 1 Day to 18 Months | 7.10% | 7.29% |
| 18 months 1 days to 24 months | 7.10% | 7.29% |
| 24 Months 1 Day to 30 Months | 7.20% | 7.40% |
| 30 Months 1 Day to 36 Months | 7.50% | 7.71% |
```
```
[Fixed Deposit Interest Rate for amounts lesser than ₹3 Crores > 1.a) Domestic, NRE\*\* & NRO Retail Fixed Deposit Interest Rates (for amounts less than INR 3 Crore)]
**Applicable Interest Rates on Fixed Deposits w.e.f. 1st September, 2026**
| Tenures | Interest Rates (per annum) | Annualized Yield |
|---|---|---|
| 7 Days to 1 Month 15 Days | 3.50% | - |
| 1 Month 16 Days to 3 Months | 4.75% | - |
| 3 Month 1 Day to 6 Months | 5.25% | 5.35% |
| 6 Months 1 Day to 12 Months | 6.35% | 6.50% |
| 12 Months 1 Day to 15 Months | 7.10% | 7.29% |
| 15 Months 1 Day to 18 Months | 7.00% | 7.19% |
| 18 months 1 days to 24 months | 7.00% | 7.19% |
| 24 Months 1 Day to 30 Months | 7.10% | 7.29% |
| 30 Months 1 Day to 36 Months | 7.40% | 7.61% |
| 36 Months 1 Day to 45 Months | 7.00% | 7.19% |
| 45 Months 1 Day to less than 60 Months | 6.75% | 6.92% |
| 60 Months to 120 Months | 6.75% | 6.92% |
```

## B019

- category: rates · language: english · status: answered / route: answer
- QUESTION: What is the penalty for breaking an FD early?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.
- GOLD (person, from TODAY's live site): AU Small Finance Bank charges a 1% penalty on premature withdrawal of a callable 
Fixed Deposit (FD).
The interest rate is calculated by taking the lower of:
- The original contracted FD interest rate.
- The interest rate applicable on the booking date for the actual period the deposit was held. charges a 1% penalty

ANSWER:

```
The penalty for premature withdrawal/closure of a callable Fixed Deposit (FD) is a **1% reduction** in the interest rate (as listed on the website on 07 Dec 2026 [1]; effective 01 Sep 2026 for retail FDs [2]). 

Rates and charges are subject to change.

Key details regarding interest calculation and premature withdrawal:
* **Interest Rate Applied:** Interest is paid at the lower of the contractual rate or the rate applicable on the booking date for the period the deposit actually remained with the bank, minus the 1% penalty rate [1][3][2].
* **Minimum Period:** No interest is paid if the deposit is withdrawn before completing the minimum period [1][3] (no interest is paid if a retail FD is withdrawn within 7 days of booking [2]).
* **Principal Amount:** The premature penalty reduces the interest rate earned; it does not affect your principal deposit amount [4]. If interest was already paid out at the original rate, the excess is adjusted from the payout [4].
* **Exceptions:** Non-callable FDs and tax-saving FDs (which have a mandatory 5-year lock-in under Section 80C) cannot be closed early in the usual manner [4].
```

SOURCES cited:

[1] Term Deposits FAQs – Key Information for Depositors — https://www.au.bank.in/term-deposits-faq (checked 2026-12-07)
```
[Fixed Deposits > What interest rate do I get if I encash my FD prematurely?]
### What interest rate do I get if I encash my FD prematurely?
The Bank, on request from you, allows withdrawal of a callable Fixed Deposit before completion of the period of the deposit agreed upon at the time of placement of the deposit. This will be subject to penalty as may be applicable at the time of withdrawal.
In such cases, the interest paid will be lower by the Penalty rate (Penal Rate) from the rate prevailing on the date of placement of the deposit for the period for which the deposit remained with the Bank or the contractual rate, whichever is lower. No interest will be paid on premature withdrawals of deposit(s) which has remained with the Bank for less than the minimum period. This minimum period is the one that is pre-decided for each type of FD and communicated at the time of booking the FD.
Current penalty rate for premature withdrawal is 1%.

### How can I change my existing FD’s account tenure?
Tenure selected for the fixed deposit account cannot be changed once the account is opened. You can close the existing fixed deposit account and open a new account with the desired tenure.
```
```
[Fixed Deposits > Will changes to my deposit portfolio affect my TDS liability?]
### Will changes to my deposit portfolio affect my TDS liability?
Yes. If the change or enhancement in your deposit portfolio earns a cumulative interest of greater than Rs. 50,000/- (Rs. 100,000/- in case of Senior Citizen) in a financial year along with that of the earlier portfolio, then you will be liable for TDS on your current portfolio.
Note: If interest on the current portfolio is not sufficient to cover TDS, then TDS will be recovered from the principal.

### When is TDS deducted for a Regular FD?
TDS is deducted every time the Bank pays/reinvests interest during the Financial Year. In addition, TDS is also deducted on interest accrued (but not yet paid) at the end of Financial Year i.e. on 31st March. Additionally, TDS can be deducted when FD is closed on or before maturity.

### If I am a senior citizen, what documents are required for me to open a senior citizen FD?
We do not require any additional document to open senior citizen FD. Age (DOB) proof is required to onboard the customer and basis of Age proof, Senior Citizen FD will be automatically offered.

### Can I prematurely liquidate a FD online through Net Banking or Mobile Banking?
Yes, you can prematurely liquidate a FD online through Net Banking or Mobile Banking, provided FD is booked under callable product and lien is not marked at the time of premature liquidation.
```
[2] Domestic nre nro retail fd rates (notice) — https://www.au.bank.in/notice-board-language/domestic-nre-nro-retail-fd-rates/English.pdf (effective 2026-09-01)
```
[Domestic nre nro retail fd rates (notice) > Page 1]
### Page 1
the base rate applicable for the tenure for which the fixed deposit has been in force with the Bank
The base rate is the rate applicable to Retail Fixed Deposits as on the date of booking the deposit.
g) The interest charge on premature closure / withdrawal of all Retail Fixed Deposits and partial closures has been fixed by the
Bank at the rate of 1%.
h) No interest will be paid if deposit is withdrawn within 7 days of the date of deposit booking.
i) Interest on Fixed Deposit can be paid for a period of less than a quarter (monthly interest payout) at the discounted interest
rates as per RBI directives.
j) # Planet First AU Green Fixed Deposits can be booked for tenure of 1 year to 10 years only.
k) To know more, please refer the Terms & Conditions for Fixed Deposits available on our website, www.au.bank.in
```
```
[Domestic nre nro retail fd rates (notice) > Page 1]
### Page 1
Tenures Interest Rates (Per annum)# Interest Rates (Annualized)# Interest Rates (Per annum)#(Senior Citizen) Interest Rates (Annualized) Senior Citizen*
7 Days to 1 Month 15 Days 3.50%   4.00%
1 Month 16 Days to 3 Months 4.75%   5.25%
3 Month 1 Day to 6 Months 5.25% 5.35% 5.75% 5.88%
6 Months 1 Day to 12 Months 6.35% 6.50% 6.85% 7.03%
12 Months 1 Day to 15 Months 7.10% 7.29% 7.60% 7.82%
15 Months 1 Day to 18 Months 7.00% 7.19% 7.50% 7.71%
18 months 1 days to 24 months 7.00% 7.19% 7.50% 7.71%
24 Months 1 Day to 30 Months 7.10% 7.29% 7.60% 7.82%
30 Months 1 Day to 36 Months 7.40% 7.61% 7.90% 8.14%
36 Months 1 Day to 45 Months 7.00% 7.19% 7.50% 7.71%
45 Months 1 Day to less than 60
Months 6.75% 6.92% 7.25% 7.45%
60 Months to 120 Months 6.75% 6.92% 7.25% 7.45%
```
[3] Basis for interest calculation on term deposits (notice) — https://www.au.bank.in/notice-board-language/basis-for-interest-calculation-on-term-deposits/English.pdf (checked 2026-12-17)
```
[Basis for interest calculation on term deposits (notice) > Page 3]
### Page 3
Version – April 2026
• In case requests for opening Fixed Deposits are received on Sunday from customers walking
into a branch working on Sunday, the Fixed Deposit will be opened on the next business
Working Day.
• If a fixed deposit is maturing for payment on a non-business working day, interest shall be paid
at the originally contracted rate on the original principal deposit amount for the non-business
working day, intervening between the date of the maturity of the specified term of the deposit
and the date of payment of the proceeds of the deposit on the succeeding working day.

15. Premature/partial closure/ withdrawal of Fixed Deposits:

• In the event of the Term being closed/ withdrawn before completing the original term of such
deposit, as per the terms & conditions of Fixed/Term deposit accounts of the bank, interest
will be calculated at the rate applicable for the period for which deposit has actually remained
with the Bank or contracted rate whichever is lower, subject to a premature penalty, if any.
The interest charge, if any will be communicated to the customer at the time of booking the
Fixed.
• In case the fixed Deposit is withdrawn before completion of the minimum period, no interest
shall be paid on such premature withdrawal.

16. Premature Renewal of Fixed Deposit
```
```
[Basis for interest calculation on term deposits (notice) > Page 2]
### Page 2
Version – April 2026

7. Splitting of fixed Deposit: In case of splitting of the amount of fixed deposit at the request
from the claimant/s of deceased depositors or Joint account holders, no penalty for premature
withdrawal of the term deposit shall be levied if the period and aggregate amount of the
deposit do not undergo any change.

Tax Deduction at Source: Tax is deducted at source on interest on Fixed Deposit held by the
resident if the interest paid/compounded/ accrued by bank for the financial year exceeds
the threshold limit specified under Income Tax Act. Currently, the threshold limit for this
purpose is Rs. 50,000/- p.a. “Further, in case of a resident senior citizen whose age is 60
years or more tax shall be deducted at applicable rate if the interest paid/ compounded
/accrued during financial year exceeds or likely to exceed Rs. 1,00,000/-.”
8. For pay-out FDs (with quarterly/monthly interest payment), tax will deducted on each interest
payment/interest accrued on 31st March of every year. For Cumulative FD, TDS is deducted
every time the Bank pays/ compounding interest during the Financial Year or interest accrued
on 31st March of every year. TDS amount calculated on interest
payment/compounding/accrual on 31st March is remitted to tax authorities on behalf of
customer by the Bank.
```
[4] FD Premature Closure: What to Know — https://www.au.bank.in/blogs/things-to-consider-before-initiating-premature-closure-of-your-fixed-deposit (checked 2026-12-07)
```
[Things to Know Before Premature Closure of Your Fixed Deposit (FD) > Frequently Asked Questions (FAQs) > Can I close my fixed deposit before maturity?]
### Can I close my fixed deposit before maturity?
Yes, most fixed deposits can be closed before maturity, except tax-saving FDs during their five-year lock-in and non-callable deposits. When you close early, the bank pays interest at the rate applicable for the period the deposit actually ran, and a premature withdrawal penalty may be deducted from that rate.

### What is the penalty for breaking an FD?
The penalty is a reduction in the interest rate applied when you withdraw before maturity. It varies by bank, deposit type and sometimes the period completed. The penalty terms are disclosed when you open the FD and are listed in the bank's schedule of charges, so check them for your deposit before you close it.

### Will I lose my principal if I break my FD early?
Generally, no. Premature closure affects the interest you earn, not your principal. You receive your deposit amount along with interest recalculated at the revised rate, minus any penalty. If interest was already paid out at the higher original rate, the excess is adjusted from the payout.
```
```
[Things to Know Before Premature Closure of Your Fixed Deposit (FD) > What happens when you close a fixed deposit before maturity?]
### What happens when you close a fixed deposit before maturity?
**When you close an FD early, the bank usually pays interest at the rate applicable for the period the deposit actually stayed with it, not the original contracted rate, and may also deduct a premature withdrawal penalty. Any extra interest already paid out is recovered from the amount you receive.**

You get your principal back along with the revised interest, minus any penalty. In most cases, the amount you receive is lower than what you would have earned by staying invested until maturity, which is why it helps to weigh the cost before deciding.

### How premature closure actually works
Banks follow a broadly similar process when you break an FD:

* **The applicable rate is identified.** The bank looks up the interest rate it offered, on the date you opened the FD, for the period the deposit actually ran.
* **The penalty is applied.** A premature withdrawal penalty, if applicable, is deducted from that rate.
* **Interest is recalculated** for the full period at the revised rate.
* **Interest already paid is adjusted.** If you had opted for monthly or quarterly payouts at the original rate, the excess is recovered.
* **The balance is credited** to your linked savings account.

The revised interest rate is often lower than the original one, because shorter tenures usually carry lower rates and the penalty reduces it further.
```

## B020

- category: rates · language: english · status: answered / route: answer
- QUESTION: From what date are the current FD rates effective?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.
- GOLD (person, from TODAY's live site): The current retail Fixed Deposit (FD) interest rates of AU Small Finance Bank are effective 
from 16th December 2026. 16th December 2026.

ANSWER:

```
The effective date depends on the type of Fixed Deposit (FD) and table:

* **Domestic, NRE & NRO Retail FDs (amounts less than ₹3 Crore):** Effective from **1st September, 2026** [1][2].
* **Senior Citizen Retail FDs (amounts less than ₹3 Crore):** The main website schedule lists these rates effective from **10th June, 2026** [1], whereas the retail FD notice lists them alongside general rates w.e.f. **1st September, 2026** [2].
* **Rates at a quick glance notice (including Non-Callable and Bulk ₹3 Crore to ₹10 Crore FDs):** Effective from **1st October, 2026** [3].

*Note: Interest rates are subject to periodic changes [2].*

Which FD type or tenure are you interested in?
```

SOURCES cited:

[1] Check Current FD Interest Rates 2026 — https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates (effective 2026-09-01)
```
[Fixed Deposit Interest Rate for amounts lesser than ₹3 Crores > 1.a) Domestic, NRE\*\* & NRO Retail Fixed Deposit Interest Rates (for amounts less than INR 3 Crore)]
**Applicable Interest Rates on Fixed Deposits w.e.f. 1st September, 2026**
| Tenures | Interest Rates (per annum) | Annualized Yield |
|---|---|---|
| 7 Days to 1 Month 15 Days | 3.50% | - |
| 1 Month 16 Days to 3 Months | 4.75% | - |
| 3 Month 1 Day to 6 Months | 5.25% | 5.35% |
| 6 Months 1 Day to 12 Months | 6.35% | 6.50% |
| 12 Months 1 Day to 15 Months | 7.10% | 7.29% |
| 15 Months 1 Day to 18 Months | 7.00% | 7.19% |
| 18 months 1 days to 24 months | 7.00% | 7.19% |
| 24 Months 1 Day to 30 Months | 7.10% | 7.29% |
| 30 Months 1 Day to 36 Months | 7.40% | 7.61% |
| 36 Months 1 Day to 45 Months | 7.00% | 7.19% |
| 45 Months 1 Day to less than 60 Months | 6.75% | 6.92% |
| 60 Months to 120 Months | 6.75% | 6.92% |
```
```
[Fixed Deposit Interest Rate for amounts lesser than ₹3 Crores > Terms and Conditions]
### Terms and Conditions
1. Retail Fixed Deposits are single Fixed Deposits booked for an amount less than INR 3 Crore w.e.f 8th June 2024.
2. \*\* For NRE Fixed Deposit: tenures of 12 months & above are applicable.
3. Interest rates are subject to periodic changes. The applicable interest rates will be offered based on the date and time of receipt of the funds by the Bank. The depositor shall ascertain the rates on the booking date of Fixed Deposit.
4. Only resident Indian individual Senior Citizen (of 60 years of age and above) are eligible for the Senior Citizen Interest rate specified. The special rates are applicable only for Resident deposits.
5. The Bank computes interest based on the actual number of months & days in a year. In case, the deposit is spread over a leap and a non-leap year, the interest is calculated based on the number of days i.e. 366 days in a leap year & 365 days in a non-leap year. The period of Fixed Deposit is calculated in number of months & days.
6. The interest rate applicable on premature closure of Fixed Deposits (all amounts) will be lower of:
```
[2] Domestic nre nro retail fd rates (notice) — https://www.au.bank.in/notice-board-language/domestic-nre-nro-retail-fd-rates/English.pdf (effective 2026-09-01)
```
[Domestic nre nro retail fd rates (notice) > Page 1]
### Page 1
Tenures Interest Rates (Per annum)# Interest Rates (Annualized)# Interest Rates (Per annum)#(Senior Citizen) Interest Rates (Annualized) Senior Citizen*
7 Days to 1 Month 15 Days 3.50%   4.00%
1 Month 16 Days to 3 Months 4.75%   5.25%
3 Month 1 Day to 6 Months 5.25% 5.35% 5.75% 5.88%
6 Months 1 Day to 12 Months 6.35% 6.50% 6.85% 7.03%
12 Months 1 Day to 15 Months 7.10% 7.29% 7.60% 7.82%
15 Months 1 Day to 18 Months 7.00% 7.19% 7.50% 7.71%
18 months 1 days to 24 months 7.00% 7.19% 7.50% 7.71%
24 Months 1 Day to 30 Months 7.10% 7.29% 7.60% 7.82%
30 Months 1 Day to 36 Months 7.40% 7.61% 7.90% 8.14%
36 Months 1 Day to 45 Months 7.00% 7.19% 7.50% 7.71%
45 Months 1 Day to less than 60
Months 6.75% 6.92% 7.25% 7.45%
60 Months to 120 Months 6.75% 6.92% 7.25% 7.45%
```
```
[Domestic nre nro retail fd rates (notice) > Page 1]
### Page 1
www.au.bank.in
AU SMALL FINANCE BANK
RETAIL FIXED DEPOSIT RATES
Mentioned below are the applicable Fixed Deposit Interest Rates effective 1st September 2026, until modified.

FOR RETAIL DOMESTIC/ NRE** / NRO / PLANET FIRST# FIXED DEPOSITS (for Fixed Deposits less than
INR 3 Crore)

*Only resident Indian Senior Citizen customers, having a banking relationship with AU Small Finance Bank are eligible for the
above-mentioned rates.
TERMS & CONDITIONS APPLICABLE
a) Retail Fixed Deposits are single Fixed Deposits booked for an amount less than INR 3 Crore.
b) Interest rates are subject to periodic changes.
c) ** For NRE Fixed Deposit: tenures of 12 months & above are applicable.
d) #Above rates are applicable for Interbank Fixed Deposits as well
e) Only Resident Indian Senior Citizens (of 60 years of age or above) are eligible for the Senior Citizen Fixed Deposit Interest
rate specified. The special rates are applicable only for Resident deposits.
f) The interest rate applicable on premature closure of Fixed deposits will be lower of:
(i). the base rate for the original/contracted tenure for which the fixed deposit has been booked, OR
(ii).
```
[3] Rates at a quick glance (notice) — https://www.au.bank.in/notice-board-language/rates-at-a-quick-glance/English.pdf (effective 2026-10-01)
```
[Rates at a quick glance (notice) > Page 3]
### Page 3
1 Crore 1 thousand to less than 3 Crore (Non-
Callable)
Regular Senior citizen Regular
3.50% 4.00% -
4.75% 5.25% -
5.25% 5.75% -
6.35% 6.85% -
7.10% 7.60% 7.20%
7.00% 7.50% 7.10%
7.00% 7.50% 7.10%
7.10% 7.60% 7.20%
7.40% 7.90% 7.50%
7.00% 7.50% -
6.75% 7.25% -
6.75% 7.25% -
1 Crore 1 thousand to less than 3 Crore (Non-
Callable)
Regular
7.20%
7.10%
7.10%
7.20%
7.50%
b
. For Amount < INR 3 Cr
1 Crore 1 thousand
to less than 3
Crore (Non-
Callable)
Domestic & NRE FD rate for 3 crore to 10 crore
(Non-Callable)
Regular Regular Regular
12 Months 0 Days 6.35% - -
7.10% 7.20% 7.75%
7.00% 7.10% 7.90%
7.00% 7.10% 7.60%
7.10% 7.20% 7.65%
7.40% 7.50% 7.30%
7.00% - 7.00%
6.75% - 7.00%
30 Months 1 Day to 36 Months
2
Term Deposits
A.
Domestic Rate of Interest
Term Deposits (All Maturities) Less than 3 Crore (Callable)
Interest Rates
6 Months 1 Day to 12 Months
12 Months 1 Day to 15 Months
15 Months 1 Day to 18 Months
18 Months 1 Day to 24 Months
24 Months 1 Day to 30 Months
36 Months 1 Day to 45 Months
Tenure Interest Rate
7 Days to 1 Month 15 Days
1 Month 16 Days to 3 Months
3 Months 1 Day to 6 Months
30 Months 1 day to 36 Months
Domestic & NRE / NRO Retail Fixed Deposits
36 Months 1 Day to 45 Months
45 Months 1 Day to less than 60 Months
45 Months 1 Day to less than 60 Months
60 Months to 120 Months
Non-Resident Accounts (Retail Fixed Deposits)
NRO (All Maturities) For Amount < INR 3 Cr
Tenure
6 Months 1 Day to 12 Months 6.35%
12 Months 1 Day to 15 Months 7.10%
15 Months 1
```
```
[Rates at a quick glance (notice) > Page 3]
### Page 3
Day to 18 Months 7.00%
Regular
7 Days to 1 Month 15 Days 3.50%
1 Month 16 Days to 3 Months 4.75%
3 Months 1 Day to 6 Months 5.25%
7.00%
24 Months 1 Day to 30 Months 7.10%
36 Months 1 Day to 45 Months 7.00%
45 Months 1 Day to less than 60 Months 6.75%
Interest Rates
24 Months 1 Day to 30 Months
7.40%30 Months 1 Day to 36 Months
12 Months 1 Day to 15 Months
15 Months 1 Day to 18 Months
18 Months 1 Day to 24 Months
60 Months to 120 Months 6.75%
NRE (All Maturities)
Tenure
18 Months 1 Day to 24 Months

### Page 4
6.75% - 7.00%60 Months to 120 Months
```

## B024

- category: rates · language: hinglish · status: answered / route: answer
- QUESTION: RD ka interest rate batao 1 saal ka  (English: Tell me the 1-year RD interest rate.)
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.
- GOLD (person, from TODAY's live site): For a 1-year (12-month) Recurring Deposit (RD), AU Small Finance Bank offers:
- Regular customers: 6.35% p.a.
- Senior citizens: 6.85% p.a. 6.35% p.a.
6.85% p.a.

ANSWER:

```
AU Small Finance Bank mein 1 saal (yaani exactly 12 months) ke Recurring Deposit (RD) par interest rates w.e.f. 1st September 2026 is prakaar hain [1]:

* **Exactly 12 Months (Slab: 7 Months to 12 Months):**
 * Resident Individuals / NRO / NRE: **6.35% p.a.** [1]
 * Senior Citizens: **6.85% p.a.** [1]

*Agle tenure slab (13 Months to 15 months) ke liye rate 7.10% p.a. (Senior Citizens ke liye 7.60% p.a.) hai [1].*

Interest rates samay-samay par badal sakte hain [1]. Senior Citizen rates keval domestic individual Senior Citizen customers ke liye eligible hain [1].

Kya aap regular customer ke liye RD dekh rahe hain ya senior citizen ke liye?
```

SOURCES cited:

[1] Check highest RD Interest Rates — https://www.au.bank.in/interest-rates/recurring-deposits-interest-rates (effective 2026-09-01)
```
[**Recurring Deposits** > **Applicable Interest Rates on Recurring Deposits w.e.f. 1st September, 2026**]
| For Resident Individuals / NRO / NRE* / Corporate Recurring Deposits | ROI p.a. | Senior Citizen ROI p.a.* |
|---|---|---|
| 3 Months | 4.75% | 5.25% |
| 4 Months to 6 Months | 5.25% | 5.75% |
| 7 Months to 12 Months | 6.35% | 6.85% |
| 13 Months to 15 months | 7.10% | 7.60% |
| 16 Months to 18 months | 7.00% | 7.50% |
| 19 Months to 24 Months | 7.00% | 7.50% |
| 25 Months to 30 months | 7.10% | 7.60% |
| 31 Months to 36 Months | 7.40% | 7.90% |
| 37 Months to 45 Months | 7.00% | 7.50% |
| 46 Months to 59 Months | 6.75% | 7.25% |
| 60 Months to 120 Months | 6.75% | 7.25% |
```
```
[**Recurring Deposits** > **Applicable Interest Rates on Recurring Deposits w.e.f. 1st September, 2026**]
### **Applicable Interest Rates on Recurring Deposits w.e.f. 1st September, 2026**
\*Only domestic individual Senior Citizen customers of AU Small Finance Bank are eligible for the mentioned rates

\*\*For NRE Recurring Deposit tenures of 12 months & above are applicable

**Terms and Conditions**

1. Interest rates are subject to periodic changes. The applicable interest rates will be offered based on the date and time of receipt of the funds by the Bank. The depositor shall ascertain the rates on the booking date of Recurring Deposit.
2. For Recurring Deposits, the interest rate applicable on premature closure of deposits will be the base rate applicable for the tenure for which the deposit has been in force with the Bank. The base rate is the rate applicable to Retail Fixed Deposits as on the date of booking the deposit.
3. For Recurring Deposits, the interest on Deposits is compounded at quarterly intervals, at the applicable rates. The interest will be calculated from the date the instalment is paid.
4. The Recurring Deposit shall mature on completion of the contracted tenure even if there are installments remaining to be paid.
5. If frequent defaults (non-payments) are observed in monthly instalments, and eight consecutive instalments fall in debts, the bank reserves the right to close the RD account, The interest rate applicable on such closed accounts will be as per the premature withdrawal policy of the bank. (w.e.f. 1st June, 2026)

6. The interest charge on premature closure of Recurring Deposits has been fixed by the Bank at the rate of 1%.
```

## B028

- category: rates · language: hindi · status: answered / route: answer
- QUESTION: बचत खाते पर ब्याज दर कितनी है?  (English: What is the savings account interest rate?)
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.
- GOLD (person, from TODAY's live site): AU Small Finance Bank offers savings account interest rates of 2.50% to 7.00% p.a., depending on the account balance, effective from 1st October 2026.
Savings account balance slab	Interest rate (p.a.)
Below ₹1 lakh	2.50%
₹1 lakh to below ₹3 lakh	2.50%
₹3 lakh to below ₹5 lakh	2.75%
₹5 lakh to below ₹10 lakh	3.50%
₹10 lakh to below ₹25 crore	6.50%
₹25 crore to below ₹100 crore	6.75%
₹100 crore to below ₹750 crore	7.00%
₹750 crore and above	4.00%
Interest calculation and payout:
- Interest is calculated daily based on the closing account balance.
- Interest is credited at the end of each month.
- Incremental slab-based interest applies to balances below ₹100 crore.
- Special interest calculation rules apply to balances of ₹100 crore and above. 2.50% to 7.00% p.a., effective from 1st October 2026.

Below ₹1 lakh	2.50%
₹1 lakh to below ₹3 lakh	2.50%
₹3 lakh to below ₹5 lakh	2.75%
₹5 lakh to below ₹10 lakh	3.50%
₹10 lakh to below ₹25 crore	6.50%
₹25 crore to below ₹100 crore	6.75%
₹100 crore to below ₹750 crore	7.00%
₹750 crore and above	4.00%

ANSWER:

```
AU Small Finance Bank के डोमेस्टिक / NRE / NRO बचत खाते (Savings Account) पर ब्याज दरें (1 अक्टूबर 2026 से प्रभावी) बैलेंस स्लैब के अनुसार इस प्रकार हैं [1]:

| बैलेंस स्लैब | ब्याज दर (प्रति वर्ष) |
|---|---|
| ₹1 लाख से कम | 2.50% [1] |
| ₹1 लाख से ₹3 लाख से कम | 2.50% [1] |
| ₹3 लाख से ₹5 लाख से कम | 2.75% [1] |
| ₹5 लाख से ₹10 लाख से कम | 3.50% [1] |
| ₹10 लाख से ₹25 करोड़ से कम | 6.50% [1] |
| ₹25 करोड़ से ₹100 करोड़ से कम | 6.75% [1] |
| ₹100 करोड़ से ₹750 करोड़ से कम | 7.00%* [1] |
| ₹750 करोड़ और उससे अधिक | 4.00%^ [1] |

*ब्याज दरें समय-समय पर बदल सकती हैं [1]। ₹100 करोड़ से कम के बैलेंस पर ब्याज इंक्रीमेंटल स्लैब (incremental slab) के आधार पर कैलकुलेट किया जाता है, यानी प्रत्येक स्लैब में आने वाले बैलेंस हिस्से पर संबंधित दर लागू होती है [1]। ब्याज की गणना दैनिक क्लोजिंग बैलेंस पर होती है और इसका भुगतान मासिक (monthly) किया जाता है [1]।*

आपके खाते में कितना बैलेंस रखने की योजना है, ताकि सटीक स्लैब बताया जा सके?
```

SOURCES cited:

[1] Get High Savings Account Interest Rates In 2026 — https://www.au.bank.in/interest-rates/savings-account-interest-rates (effective 2026-10-01)
```
[Savings Account Interest Rates > For Domestic / NRE / NRO Savings Account]
Applicable Interest Rates on Savings Bank Deposits w.e.f. 1st Oct'2026
| Balance Slab | Rate of Interest applicable (per annum) | Interest Calculation Methodology |
|---|---|---|
| Less than INR 1 Lakh | 2.50% | Interest will be calculated on an incremental slab basis for balances of less than ₹100 Crores. The applicable interest rate will be applied to the balance falling within each slab. For e.g. : A/c Balance of ₹30 Crores Less than ₹3 Lakhs (2.50%),next ₹2 Lakhs (2.75%), next ₹5 Lakhs (3.50%), next ₹24.90 Crores (6.50%),next ₹5 Crores (6.75%) |
| INR 1 Lakh to less than INR 3 Lakhs | 2.50% |  |
| INR 3 Lakhs to less than INR 5 Lakhs | 2.75% |  |
| INR 5 Lakhs to less than INR 10 Lakhs | 3.50% |  |
| INR 10 Lakhs to less than INR 25 Crores | 6.50% |  |
| INR 25 Crores to less than INR 100 Crores | 6.75% |  |
| INR 100 Crores to less than INR 750 Crores | 7.00%* | - For balances below ₹1 Lakh, an interest rate of 2.50% p.a. will be applicable. - For balances of ₹1 Lakh to less than ₹750 Crores, flat rate of 7.00% will be applied to the entire balance. For e.g. : A/c Balance of ₹200 Crores Less than ₹1 Lakh (2.50%), next ₹199.99 Crores (7.00%) |
| INR 750 Crores & above | 4.00%^ | - For balances below ₹1 Lakh, an interest rate of 2.50% p.a. will be applicable. - For balances from ₹1 Lakh to less than ₹750 Crores, flat rate of 7.00% will be applied to the entire balance. - For balances from ₹750 Crores and above, flat rate of 4.00% will be applied. For e.g. : A/c Balance of ₹800 Crores Less than ₹1 Lakh (2.50%), next ₹749.99 Crores (7.00%), next ₹50 Crores (4.00%) |
```
```
[Savings Account Interest Rates > How to Calculate Savings Account Interest Rate]
### How to Calculate Savings Account Interest Rate
Savings account interest is calculated on your daily closing balance and is credited monthly to your account.

Formula to Calculate Interest

Interest = (Daily Closing Balance × Interest Rate × Number of Days) / 365

Example Calculation

Let’s say:

* Daily Closing Balance = ₹1,00,000
* Annual Interest Rate = 2.50%
* Number of Days in Month = 30

Interest = ₹1,00,000 × (2.50 / 100) × 30 / 365
= ₹1,00,000 × 0.0250 × 30 / 365
= ₹205

Monthly Interest Credited

In this case, ₹205 would be credited to your account monthly by AU Small Finance Bank, assuming a consistent daily balance of ₹1,00,000 and a 2.50% annual interest rate.

Note:

Actual interest earned may vary depending on:

* Your daily balance fluctuations
* The interest rate slabs applicable to your account

### FAQs
1. What is the frequency of interest payouts?

The interest on your AU Savings Account is paid out on a monthly basis. This means that your interest earnings are credited to your account at the end of each month.

2. What is the savings account interest rate?

The interest rate on AU Savings Account is competitive and subject to change as per the bank's policy and prevailing market conditions. We aim to provide attractive interest rates to help your savings grow steadily.
```

## B034

- category: charges · language: english · status: answered / route: answer
- QUESTION: What are the cash deposit charges at a branch?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
Cash deposit charges at AU Bank branches depend on the specific account variant you hold. Here are the charges for the available accounts (as listed on the website on 07 Dec 2026) [1]:

* **AU Digital Savings Account:** Free up to 5 transactions or INR 1 Lakh per month, whichever is earlier; post which INR 5 / 1000 (min. INR 100) [1].
* **AU Maximum Savings Account:** Free up to 5 transactions or INR 3 Lakhs per month, whichever is earlier; post which INR 5 / 1000 (min. INR 100) [1].
* **AU Royale Savings Account & AU Royale Salary Account:** Free up to 7 transactions or INR 5 Lakhs per month, whichever is earlier; post which INR 5 / 1000 (min. INR 100) [1].
* **AU NRO Savings Account:** 5 transactions or INR 5 Lakh free per month, whichever is earlier; post which INR 5/1000 (min. 100) [1].
* **AU Eternity Savings Account:** Free up to INR 7 Lakhs; post which INR 5 / 1000 (min. INR 100) [1].
* **AU Lite Savings Account:** No free cash limits (includes deposit & withdrawal); charges are INR 5 / 1000 (min. INR 100) [1].
* **AU Institution Savings - Non Cash Deposit A/c:** Marked as NA [1].

*Rates and charges can change.*

Which AU Bank account variant do you hold?
```

SOURCES cited:

[1] Service Fees, Charges & Bank Tarrifs Details — https://www.au.bank.in/service-fee (checked 2026-12-07)
```
[Service Fees and Charges > AU Institution Savings - Non Cash Deposit A/c - Service Fees and Charges > AU Institution Savings - Non Cash Deposit A/c: Payment And Collection Services]
| PARAMETERS | PARTICULARS |
|---|---|
| ## Cash Deposit - All Branches | NA |
| RTGS Carried out at Branch | Nil |
| NEFT Carried out at Branch | Nil |
| IMPS Online | Nil |
| Deposit Of Low Denomination Note And Coins - Per Day (Currency Note Of INR 50 & Below) | Low Denomination Notes - Upto INR 10,000 : Nil Above INR 10,000 : 0.5% Of The LDN Deposited (Min Amount : Rs 50/-) Coins - Upto INR 100 : Nil Above INR 100 : 5% On Entire Amount of Coins Deposited To Charged |
| Pick-Up Or Delivery Of Instruments | 10 Visits Per Month Free, Thereafter INR 100 / Visit |
| Cash Pick-Up / Delivery^ | 5 Visits / Month Free, Thereafter INR 250 / Transaction Up To INR 2 Lakhs |
| Cancellation / Revalidation Of DD | INR 100 / Instrument |
```
```
[Service Fees and Charges > Au Nro Savings Account - Service Fees and Charges > Au Nro Savings Account: Payment And Collection Services]
| PARAMETERS | PARTICULARS |
|---|---|
| Cash Deposit - All Branches | 5 Transactions Or INR 5 Lakh Free Per Month Whichever Is Earlier. Post Which INR 5/1000 (Min. 100) |
| RTGS Carried out at Branch | INR 10 / Transaction |
| NEFT Carried out at Branch | Up To 1 Lakh : INR 2 / Transaction Above 1 Lakh : INR 10 / Transaction |
| IMPS Online | Nil |
| Deposit Of Low Denomination Note And Coins - Per Day (Currency Note Of INR 50 & Below) | NA |
| Pick-Up Or Delivery Of Instruments | 10 Visits / Month Free, INR 100 / Visit Thereafter |
| Cash Pick-Up / Delivery^ | On Call Service: 10 Free Visit Per Month, Thereafter- Up To INR 2 Lakhs - INR 750 INR 2 Lakhs To Less Than INR 5 Lakhs - INR 1100 INR 5 Lakhs To Less Than INR 10 Lakhs - INR 1800 Above 10 Lakhs - Contact Branch |
| Cancellation / Revalidation Of DD | INR 100 / Instrument |
```

## B038

- category: charges · language: english · status: answered / route: answer
- QUESTION: What is the charge for a cheque return or bounce?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
The charge for a cheque return depends on your account type and whether it is a cheque you issued that bounced due to insufficient funds, or a cheque you deposited that was returned [1]. 

*(Note: Rates and charges can change.)*

### 1. Inward Cheque Issued (Returned due to Insufficient Funds)
*(As listed on the website on 7 Dec 2026)*

* **AU BSBDA Savings Account:** 1st transaction – INR 500; thereafter, INR 550 [1].
* **AU Smart Saver Savings Account:** 1st transaction – INR 500; thereafter, INR 550 [1].
* **AU Royale Salary Account:** 1st transaction – INR 500; thereafter, INR 550 [1].
* **AU NRO Platinum World Savings Account:** INR 500 per instance [1].

*(For Fincare merged accounts like 101 Virtual, 101 Priority Virtual, BSBDA, and NRO Savings, the charge is also: 1st transaction – INR 500; thereafter – INR 550 [2][3][4][5] as listed on 17 Dec 2026).*

---

### 2. Cheque Deposited (Other bank cheque deposited in your account and returned)
*(As listed on the website on 7 Dec 2026)*

* **AU Smart Saver Savings Account:** INR 100 per cheque [1].
* **AU BSBDA Savings Account:** INR 200 per cheque [1].
* **AU Royale Salary Account:** INR 200 per cheque [1].
* **AU NRO Platinum World Savings Account:** INR 200 per cheque [1].

*(For Fincare 101 Virtual and NRO Savings accounts, CTS Cheque Deposited Return is ₹0 [2][5]; for Fincare BSBDA, CTS Cheque Deposited Return for other reasons is ₹200 [4] as listed on 17 Dec 2026).*

Which specific account variant do you hold?
```

SOURCES cited:

[1] Service Fees, Charges & Bank Tarrifs Details — https://www.au.bank.in/service-fee (checked 2026-12-07)
```
[Service Fees and Charges > AU BSBDA Savings Account - Service Fees and Charges > AU BSBDA Savings Account: Transactions]
| PARAMETERS | PARTICULARS |
|---|---|
| Instrument / Instruction Issued (Such As An Inward Cheque / ECS / NACH) from your Account, Returned Due To Insufficient Funds | 1 st transaction – INR 500; thereafter, INR 550 |
| Standing Instructions Failure Due To Insufficient Funds | INR 100 / Instance |
| Return Handling Charges For Other Bank Cheques Deposited In Your Account but Returned (Local / Outstation) | INR 200 / Cheque |
| Stop Payment Of Cheques - Branch | INR 50 / Instruction |
| Retrieval Of Cheque / Instruction | INR 50 / Cheque |
| SMS Alerts* | INR 30 Ps. Per SMS Charge, Max Cap at INR 15 / Quarter (Only Non-Mandatory SMS) |
| AEPS Mini Statement | Free |
| Account Closure Fees | Free |
| Charges For Statement Printout at Branches | INR 100 / Instance |
```
```
[Service Fees and Charges > AU Smart Saver Savings Account - Service Fees and Charges > AU Smart Saver Savings Account: Transactions]
| PARAMETERS | PARTICULARS |
|---|---|
| Instrument / Instruction issued (such as an Inward cheque / ECS / NACH) from your account, returned due to insufficient funds | 1st transaction - INR 500; thereafter - INR 550 |
| Standing Instructions failure due to insufficient funds | INR 100 / instance |
| Return handling charges for other bank cheques deposited in your account but returned (Local / Outstation) | INR 100 / cheque |
| Stop payment of cheques - Branch | INR 50 / instruction |
| Retrieval of cheque / instruction | NA |
| SMS Alerts* | INR 30 ps. Per SMS charge, max cap at INR 15/qtr (only non-mandatory SMS) |
| AEPS mini statement - Post free transactions | NA |
| Account Closure fees | Nil |
| Charges for statement printout at branches | NA |
```
[2] 101 virtual revise (PDF) — https://www.au.bank.in/content-fragmnets/pdf/service-fees/fincare/savings-account/101-Virtual-revise.pdf (checked 2026-12-17)
```
[101 virtual revise (PDF) > Page 2]
### Page 2
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
CTS Cheque Deposited return ₹ 00
CTS Cheque Deposited return
(Outward) - Other Reasons ₹ 00 NA
CTS Cheque issued return/NACH/ECS 1st transaction - INR 500;
thereafter - INR 550
CTS Cheque issued return/NACH/ECS
(Inward) - Other Reasons Nil
Standing Instruction Failure -  ₹100 Per Instance  NA
Instakit Cheque book (25 Leaves /
Book#) NA
Instakit Cheque book (100 Leaves /
Book) NA
Issuance / Reissuance cheque book (25
Leaves / Book) ₹50
Issuance / Reissuance cheque book
(100 Leaves / Book) NA
Stop Payment per Cheque ₹50
Per Instance
Stop Payment - Cheque series ₹50
#Cheque book facility would be available only for customer who have completed FUll KYC. Please
complete FULL kyc for cheque facility
Alerts & Notiﬁcation
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Subcription for SMS Alerts (on value
added services)
30 ps per SMS, max cap at ₹15
/ qtr NA
Cash Transactions
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Cash deposit transactions (home & non
home branch)
After the free limit, ₹5 per 1,000.
Minimum charge of ₹100 No free transactions
Cash withdrawal transactions (home &
non home branch) Nil Unlimited
Lockers Charges
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Locker charges - Category A (Small) ₹2,000
Category C (Med) ₹3,000
Category F (Large) ₹5000
Cheque
```
```
[101 virtual revise (PDF) > Page 3]
### Page 3
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
IMPS Transfer
Upto ₹10,000 : ₹2.5/TX
>₹10,001 to ₹1 Lakh : ₹5/TX
>₹1 Lakh : ₹15/TX
NA
RTGS Transfer Above ₹2 Lakh : ₹10/TX NA
NEFT Transfer Upto ₹1,00,000 : ₹2/TX Above ₹1 Lakh : ₹10/TX NA
Demand Draft Issuance Nil Unlimited
DD Cancellation / Duplicate Instrument
issuance ₹100 /- per Instrument
Revalidation NA
Terms and Conditions
*Fees mentioned are exclusive of GST. The applicable taxes/cess are subject to changes from time to
time.
*NEFT and RTGS Initiated through online channels are not chargeable.
*The above fees are subject to revision with prior intimation of 30 days to account holders.
*Abbreviations/short-forms used ‘INR’ India Rupees, ‘tx’-transaction,’p.m.’, ‘<’-less than, ‘>’-greater than,
‘min’-minimum, ‘max’ maximum, ‘ATM’-Automatic Teller Machine,
‘RTGS’-Real time Gross Settlement, ‘NEFT’-National  Electronic Fund Transfer. ‘DD’-Demand Draft, ‘ECS’-
Electronics Clearing System, ‘SMS’- Short Message Service, ‘Fin’-Financial.
*The terms and conditions as deﬁned by AU SMall Finance Bank  apply, Please refer https://www.aubank.
in/
*This Service Fees document is eﬀective and is applicable until further modiﬁed.
Transfer
- Standard charges applicable for all other services and products, not listed above
- Debit Card annual charges (inclusive of taxes) for ﬁrst year is levied on debit card issuance date and
on card anniversary date for subsequent years.
```
[3] 101 priority virtual (PDF) — https://www.au.bank.in/content-fragmnets/pdf/service-fees/fincare/savings-account/101-Priority-Virtual.pdf (checked 2026-12-17)
```
[101 priority virtual (PDF) > Page 2]
### Page 2
Cheque
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
CTS Cheque Deposited Return/NACH ₹
CTS Cheque Deposited Return/NACH
Return (Outward) - Other Reasons ₹ 00 NA
CTS Cheque issued return/NACH
Funds
1st transaction - INR 500;
thereafter - INR 550
CTS Cheque issued return/NACH
Return/ECS (Inward) - Other Reasons ₹500 NA
Standing Instruction Failure -  ₹100 Per Instance January’25
NA
Instakit Cheque book (25 Leaves /
Book#) NA
Instakit Cheque book (100 Leaves /
Book) NA
Issuance / Reissuance Cheque book (25
Leaves / Book)
1 Free per qurter subsequent
chargeable ₹50
per instance
1 Free per Quarter
Issuance / Reissuance Cheque book
(100 Leaves / Book) NA
Stop Payment per Cheque ₹50
NA
Stop Payment - Cheque series ₹50
#Cheque book facility would be available only for customer who have completed FUll KYC. Please
complete FULL kyc for cheque facility.
Alerts & Notiﬁcation
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Subcription for SMS Alerts (on value
added services) Nil NA
Cash Transactions
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Cash deposit transactions (home & non
home branch)
After the free limit, ₹5 per 1,000.
Minimum charge of ₹100 No free transactions
Cash withdrawal transactions (home &
non home branch) Nil Unlimited
Lockers Charges
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Locker charges - Category A (Small) ₹2,000
Category C (Med) ₹3,000
Category F (Large) ₹5000
```
```
[101 priority virtual (PDF) > Page 3]
### Page 3
Transfer
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
IMPS Transfer
Upto ₹10,000 : ₹2.5/TX
>₹10,001 to ₹1 Lakh : ₹5/TX
>₹1 Lakh : ₹15/TX 50 Per month free
transaction across NEFT,
RTGS and  IMPSRTGS Transfer Above ₹2 Lakh : Up to ₹10/TX
NEFT Transfer Upto ₹1,00,000 : Upto ₹2/TX Above ₹1 Lakh : ₹10/TX
Demand Draft Issuance Nil Unlimited
DD Cancellation / Duplicate Instrument
issuance ₹100 /- per Instrument
Revalidation NA
Terms and Conditions
*Fees mentioned are exclusive of GST. The applicable taxes/cess are subject to changes from time to
time.
*NEFT and RTGS Initiated through online channels are not chargeable.
*The above fees are subject to revision with prior intimation of 30 days to account holders.
*Abbreviations/short-forms used ‘INR’ India Rupees, ‘tx’-transaction,’p.m.’, ‘<’-less than, ‘>’-greater than,
‘min’-minimum, ‘max’ maximum, ‘ATM’-Automatic Teller Machine,
‘RTGS’-Real time Gross Settlement, ‘NEFT’-National  Electronic Fund Transfer.
```
[4] Bsbda savings account1 (PDF) — https://www.au.bank.in/content-fragmnets/pdf/service-fees/fincare/savings-account/BSBDA-Savings-Account1.pdf (checked 2026-12-17)
```
[Bsbda savings account1 (PDF) > Page 2]
### Page 2
Cheque
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
CTS Cheque Issued Return/NACH Re- 1st transaction - INR 500;
thereafter - INR 550
CTS Cheque Issued Return/NACH Re-
turn/ECS (Inward) - Other Reasons Nil Unlimited
CTS Cheque Deposited Return (Out- ₹0
CTS Cheque Deposited Return (Out-
ward) - Other Reasons ₹200 NA
cient Funds ₹100 Per Instance   NA
Instakit Cheque book (25 Leaves /
Book) NA
Instakit Cheque book (100 Leaves /
Book) NA
Issuance / Reissuance Cheque book (25
Leaves / Book) NA
Issuance / Reissuance Cheque book
(100 Leaves / Book) NA
Stop Payment per Cheque ₹50 NA
Stop Payment - Cheque series ₹50 NA

Alerts & Notiﬁcation
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Subcription for SMS Alerts (on value
added services)
30 ps per SMS. Max cap at ₹15
/ qtr NA
Charges will be debited in every succeeding month for eligible customers
Cash Transactions
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Cash deposit transactions (home & non
home branch) Nil Unlimited
Cash withdrawal transactions (home &
non home branch) Nil Unlimited
```
```
[Bsbda savings account1 (PDF) > Page 3]
### Page 3
Transfer
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
IMPS Transfer
Up to ₹10,000 : ₹2.5/TX
₹10,001 - ₹1 Lakh : ₹5/TX
Above ₹1 Lakh : ₹15/TX
First 4 transaction free per
month
RTGS Transfer Above ₹2 Lakh : ₹10/TX First 4 transaction free per month
NEFT Transfer Upto ₹1,00,000 : ₹2/TX Above ₹1 Lakh : ₹10/TX NA
Demand Draft Issuance Nil Unlimited
DD Cancellation / Duplicate Instrument
issuance ₹100 /- per Instrument
Revalidation NA
Terms and Conditions
*Fees mentioned are exclusive of GST. The applicable taxes/cess are subject to changes from time to
time.
* NEFT and RTGS Initiated through online channels are not chargeable.
* The above fees are subject to revision with prior intimation of 30 days to account holders.
* Abbreviations/short-forms used ‘INR’ India Rupees, ‘tx’-transaction,’p.m.’, ‘<’-less than, ‘>’-greater than,
‘min’-minimum, ‘max’ maximum, ‘ATM’-Automatic Teller Machine,
‘RTGS’-Real time Gross Settlement, ‘NEFT’-National  Electronic Fund Transfer. ‘DD’-Demand Draft, ‘ECS’-
Electronics Clearing System, ‘SMS’- Short Message Service, ‘Fin’-Financial.
*The terms and conditions as deﬁned by AU SMall Finance Bank  apply, Please refer https://www.aubank.
in/
```
[5] Nro savings account (PDF) — https://www.au.bank.in/content-fragmnets/pdf/service-fees/fincare/savings-account/NRO%20Savings%20Account.pdf (checked 2026-12-17)
```
[Nro savings account (PDF) > Page 2]
### Page 2
Cheque
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
CTS Cheque Deposited Return ₹ 00 Per Instance
CTS Cheque Deposited Return
(Outward) - Other Reasons ₹ 00 Nil
CTS Cheque Issued Return/NACH
Funds
CTS Cheque Issued Return/NACH
Return (Inward) - Other Reasons Nil Unlimited
Standing Instruction Failure - ₹100 Per Instance  NA
Instakit Cheque book (25 Leaves /
Book) Nil
Instakit Cheque book (100 Leaves /
Book) NA
Issuance / Reissuance Cheque book (25
Leaves / Book) ₹50 Per Instance
Issuance / Reissuance Cheque book
(100 Leaves / Book) NA
Stop Payment per Cheque ₹50 NA
Stop Payment - Cheque series ₹50 NA
Alerts & Notiﬁcation
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Subscription for SMS Alerts (on value
added services) ₹0
Cash Transactions
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Cash deposit transactions (home & non
home branch) Nil Unlimited
Cash withdrawal transactions (home &
non home branch) Nil Unlimited
Lockers Charges
Service / Transaction Type Charges (Excluding GST) Waiver / Beneﬁts
Locker Charges - Category A (Small) ₹2,000 Annually
Category C (Medium) ₹3,000 Annually
Category F (Large) ₹5000 Annually
1st transaction - INR 500;
thereafter - INR 550
```
```
[Nro savings account (PDF) > Page 3]
### Page 3
Transfer
Service / Transaction Type Charges (Excluding GST)
IMPS Transfer
Up to ₹10,000 : ₹2.5/TX
₹10,001 - ₹1 Lakh : ₹5/TX
Above ₹1 Lakh : ₹15/TX 50 per month Transaction free across RTGS, NEFT and
IMPSRTGS Transfer Above ₹2 Lakh : ₹10/TX
NEFT Transfer* Upto ₹1,00,000 : ₹2/TX Above ₹1 Lakh : ₹10/TX
Demand Draft Issuance Nil Unlimited
DD Cancellation / Duplicate Instrument
issuance ₹100 /- per Instrument
Revalidation NA
Terms and Conditions
*Fees mentioned are exclusive of GST. The applicable taxes/cess are subject to changes from time to
time.
*NEFT and RTGS Initiated through online channels are not chargeable.
*The above fees are subject to revision with prior intimation of 30 days to account holders.
*Abbreviations/short-forms used ‘INR’ India Rupees, ‘tx’-transaction,’p.m.’, ‘<’-less than, ‘>’-greater than,
‘min’-minimum, ‘max’ maximum, ‘ATM’-Automatic Teller Machine,
‘RTGS’-Real time Gross Settlement, ‘NEFT’-National  Electronic Fund Transfer.
```

## B042

- category: charges · language: english · status: answered / route: answer
- QUESTION: What is the cash withdrawal fee on a credit card?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
The cash withdrawal (cash advance) fee on an AU Small Finance Bank credit card is:

* **Standard Cash Advance Fee:** 2.5% of the amount withdrawn or ₹500, whichever is higher [1][2].
* **Zenith+ and Traverse (NRI) Cards:** Zero cash withdrawal fees [1].

Along with the cash advance fee, interest/charges on revolving credit also apply from the date of withdrawal until the date of full payment [1][2][1].

*Rates and charges are effective as on 1 Dec 2026 (checked on 17 Dec 2026) and are subject to change [1].*

Which AU Bank credit card variant do you hold?
```

SOURCES cited:

[1] Soc cc mitc(with schedule of charges) (PDF) — https://www.aubank.in/SOC_CC-MITC(with-Schedule-of-Charges).pdf (effective 2026-12-01)
```
[Soc cc mitc(with schedule of charges) (PDF) > Page 2]
### Page 2
Interest charges
are also applicable for Cash withdrawal along with Cash advance charges
       The following illustration would indicate the methodology of calculating Charges on Revolving Credit:
• Assume that a Cardholder has paid all previous dues and do not have any outstanding in his Card Account. His
statement date is 15th of every month and applicable Charges on Revolving Credit are at 3.75% p.m.
1. Fees and Charges
A. Card Annual/Renewal Fees/Joining Fees
The Card Annual/Renewal fees may vary for each AU Small Finance Bank Credit Cardholder, on different card
variants, from time to time. The fees are communicated to the Cardholder at the time of  applying  for the Credit
Card. Detailed fees structure applicable on your Credit Card:
B. Cash Advance Fees
The Cardholder can use the Card to access cash in an emergency from domestic/international ATMs. A
transaction fee of 2.5% or INR 500 whichever is higher would be levied on the amount withdrawn and would be
```
```
[Soc cc mitc(with schedule of charges) (PDF) > Page 10]
### Page 10
o a minimum of ₹ 500
Late Payment Charges 15% of Total Amount Due (Minimum ₹ 10, Maximum ₹ 1300)
Cash Advance Charges
2.5% of amount withdrawn, subject to a minimum of ₹ 500
Zero Cash Withdrawal Fees for Zenith+ and Traverse (NRI)
Last updated on 1st Dec'2026

### Page 11
Version: 2.08 | Date: 13th February' 2024
Last updated on 1st Dec'2026
EMI Conversion Charges
Fuel Surcharge Waiver
(applicable for transactions
between ` 400 to ` 5,000)
Xpress EMI: 1% of the Amount being converted to EMI, subject to a
minimum of ₹ 99 + GST
Instant EMI: ₹ 199 + GST as Processing Fees on every EMI transaction
done at any Point-of-Sale unit or through Payment Gateway
Xpress EMI: Zero processing fee on converting transactions into EMI via
Laksya, AU CA, AU CS credit card
^The Fuel transaction surcharge is levied by the acquirer (merchant's bank
providing terminal/ payment gateway). Fuel Surcharge Waiver will be
capped at 1% of the eligible fuel transaction amounts. GST on Fuel
surcharge will not be reversed. The value on charge slip will differ from the
Credit Card statement since the Surcharge & GST is levied by acquiring
bank post the transaction.
```
[2] Mitc(with schedule of charges) (PDF) — https://www.au.bank.in/pdf/xpress-loan/mitc(with-schedule-of-charges).pdf (checked 2026-12-17)
```
[Mitc(with schedule of charges) (PDF) > Page 3]
### Page 3
Over limit Charges are applicable on total outstanding exceeding the Credit
Limit at the rate of 2.5% of the over limit amount subject to minimum of ₹ 500.
• Cash advance Charges would be applicable if Credit Card is used to withdraw Cash from ATM. Interest charges
are also applicable for Cash withdrawal along with Cash advance charges
       The following illustration would indicate the methodology of calculating Charges on Revolving Credit:
• Assume that a Cardholder has paid all previous dues and do not have any outstanding in his Card Account. His
statement date is 15th of every month and applicable Charges on Revolving Credit are at 3.75% p.m.
1. Fees and Charges
A. Card Annual/Renewal Fees/Joining Fees
The Card Annual/Renewal fees may vary for each AU Small Finance Bank Credit Cardholder, on different card
variants, from time to time. The fees are communicated to the Cardholder at the time of  applying for the Credit
Card. Detailed fees structure applicable on your Credit Card:
B. Cash Advance Fees
The Cardholder can use the Card to access cash in an emergency from domestic/international ATMs. A
transaction fee of 2.5% or INR 500 whichever is higher would be levied on the amount withdrawn and would be
billed to the Cardholder in the next statement. All cash advances also carry a finance charge equal to charges on
revolving credit (please refer schedule of charges) from the date of withdrawal until the date of full payment.
C.
```
```
[Mitc(with schedule of charges) (PDF) > Page 2]
### Page 2
Over limit Charges are applicable on total outstanding exceeding the Credit
Limit at the rate of 2.5% of the over limit amount subject to minimum of ₹ 500.
• Cash advance Charges would be applicable if Credit Card is used to withdraw Cash from ATM. Interest charges
are also applicable for Cash withdrawal along with Cash advance charges
       The following illustration would indicate the methodology of calculating Charges on Revolving Credit:
• Assume that a Cardholder has paid all previous dues and do not have any outstanding in his Card Account. His
statement date is 15th of every month and applicable Charges on Revolving Credit are at 3.75% p.m.
1. Fees and Charges
A. Card Annual/Renewal Fees/Joining Fees
The Card Annual/Renewal fees may vary for each AU Small Finance Bank Credit Cardholder, on different card
variants, from time to time. The fees are communicated to the Cardholder at the time of  applying for the Credit
Card. Detailed fees structure applicable on your Credit Card:
B. Cash Advance Fees
The Cardholder can use the Card to access cash in an emergency from domestic/international ATMs. A
transaction fee of 2.5% or INR 500 whichever is higher would be levied on the amount withdrawn and would be
billed to the Cardholder in the next statement. All cash advances also carry a finance charge equal to charges on
revolving credit (please refer schedule of charges) from the date of withdrawal until the date of full payment.
C.
```

## B046

- category: charges · language: english · status: answered / route: answer
- QUESTION: What is the foreclosure charge on a car loan?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
For a car loan, the pre-payment / fore-closure charges are as follows:

* **Paid before 12 months:** 5% of the balance amount [1][2]
* **Paid after 12 months:** 4% of the balance amount [1][2]

**Exceptions (as on 1 Dec 2026):**
* **Nil / No pre-payment charges** on floating rate loans granted for business purpose to Individuals and MSEs (for loans sanctioned after 1st January’26) [1].
* **Nil / No pre-payment charges** on floating rate loans granted for ‘Other than Business’ purposes to individual borrowers with or without co-obligant(s) [1].

*(Note: Rates and charges can change.)*

**Related Foreclosure Fees:**
* **Foreclosure statement charges:** ₹ 200 under Wheels Product schedule (charges are reversed if the account is foreclosed within 15 days from the date of request) [1] / INR 500 as listed on the New Car Loan page on 7 Dec 2026 [2].
* **Cash collection charges (if more than ₹ 20,000 at the time of prepayment/foreclosure):** ₹ 5 per thousand [1][2].
```

SOURCES cited:

[1] Charges For Wheels Product — https://www.au.bank.in/charges-for-wheels-product (effective 2026-12-01)
```
[Schedule of charges for Wheels Product (Vehicle Loans)]
**(with effect from 1st Dec 2026)**
| Products | Two-Wheeler | Three-Wheeler | Car | CV & CE | Tractor & Farm Equip |  |
|---|---|---|---|---|---|---|
| A. | Onboarding Charges |  |  |  |  |  |
| 1 | Processing Fees – New Vehicles | Up to 4% of Loan Amount | Up to 2% of Loan Amount | Up to 1.5% of Loan Amount | Up to 1.5% of Loan Amount | Up to 1.5% of Loan Amount |
| 2 | Processing Fees – Used Vehicles | - | Up to 2% of Loan Amount | Up to 2.5% of Loan Amount | Up to 2.5% of Loan Amount | Up to 2.5% of Loan Amount |
| 3 | Documentation Charges | Up to ₹ 2000 | Up to ₹ 2500 | Up to ₹ 3000 | Up to ₹ 3000 | Up to ₹ 3000 |
| 4 | Stamp duty charges | As per State’s Stamp Act |  |  |  |  |
| 5 | Stamping expenses* | ₹ 100 | ₹ 200 | ₹ 200 | ₹ 200 | ₹ 200 |
| 6 | Valuation Charges for Used/Refinance Vehicles | - | Up to ₹ 750 | Up to ₹ 750 | Up to ₹ 1000 | Up to ₹ 1000 |
| 7 | RC charge | - | ₹ 600 | ₹ 600 | ₹ 600 | ₹ 600 |
| 8 | RTO charge | - | At Actuals |  |  |  |
| 9 | ROC Filing Charges (only for Corporate cases) | At Actuals |  |  |  |  |
| 10 | PDD Charge | ₹ 700 | - | - | - | - |
| B. | Servicing Charges during the loan |  |  |  |  |  |
| 1 | Statement of Account and/or Duplicate Repayment Schedule through AU 0101/ Digital Channels | Free |  |  |  |  |
| 2 | Statement of Account and/or Duplicate Repayment Schedule through Branch/Assisted channels | ₹ 200 |  |  |  |  |
| 3 | Government Subsidy Scheme Facilitation & Claim Handling | - | Free |  |  |  |
| 4 | Loan cancelation | Nil for Cancelation upto 7 days. ₹1000 for Cancellation after 7 days, Cancellation to be received within 30 days or 1st EMI presentation date whichever is earlier. |  |  |  |  |
| Post which it will be treated as foreclosure. |  |  |  |  |  |  |
| (Interest as per Case ROI is charged upto cancelat …(cut)
```
```
[Schedule of charges for Wheels Product (Vehicle Loans)]
**(with effect from 1st Dec 2026)**
| Products | Two-Wheeler | Three-Wheeler | Car | CV & CE | Tractor & Farm Equip |  |
|---|---|---|---|---|---|---|
| 8 - d | Issue of Notice U/s 13(2) of SARFAESI Act | Up to ₹ 11,100 |  |  |  |  |
| 8 - e | Enforcement Action U/s 14 SARFAESI Act | Up to ₹ 17,000 |  |  |  |  |
| 8 - f | Any Other Legal Action taken by or against Bank | At Actuals |  |  |  |  |
```
[2] New Car Loan - Apply for a New Car Finance — https://www.au.bank.in/personal-banking/vehicle-loan/car-loan/new-car-loan (checked 2026-12-07)
```
[New Car Loan > Quick links > Rates & charges]
| Loan Processing Charges – New Vehicles | Up to 2% of Loan Amount |
|---|---|
| Loan Processing Charges – Used Vehicles | Up to 3% of Loan Amount |
| Documentation Charges | Up to INR 5000 |
| Interest on overdue installment | At the contracted rate of Interest (Loan IRR) |
| Penal Charges on installment default | Rs 0.65 per Rs 1000 (or every part thereof) will be charged daily on overdue installment |
| Prepayment/Fore-closure charges | 5% of Balance amount, if paid before 12 months |
| 4% of Balance amount, if paid after 12 months |  |
| Collection Charges | INR 600 per visit |
| Cheque/SI/ACH/ECS Return Charges | INR 500 |
| Issuance of Duplicate NOC | INR 500 |
| Statement of Account | INR 500 |
| Duplicate Amortisation/Repayment Schedule | INR 500 |
| Swap Charges (Replacement of PDC/Change of Bank) | INR 1,000 |
| Stamp Duty | As per State’s Stamp Act |
| Stamping expenses* | INR200 |
| Foreclosure statement charges | INR 500 |
| Change in Instalment date | INR 500 plus difference period interest (if any) |
| Duplicate Copy of Property/ Loan Document | INR 1,000 |
| Valuation Charges for Used/Refinance Vehicles | Up to INR 1000 |
| Special NOC without removing of Hypothecation | INR 500 |
| Vintage Model Fees (applicable if vehicle model is more than 10 years old in 4W & 6 years in 3W) (including GST) | INR 1,500 |
| Legal/Sarfaesi /Incidental Charges | - |
| Arbitration | Up to ₹ 5,100 |
| Execution of Arbitration Awards | Up to ₹ 6,800 |
| Complaint U/s 138 (NI Act)/25 (PASS Act) | Up to ₹ 6,800 |
| Issue of Notice U/s 13(2) of SARFAESI Act | Up to ₹ 11,100 |
| Enforcement Action U/s 14 SARFAESI Act | Up to ₹ 17,000 |
| Any Other Legal Action taken by or against Bank | At Actuals |
| Repossession Charges | Up to INR 10000 |
| Tele Collection Charges | INR 40 | …(cut)
```
```
[New Car Loan > Not sure which product is right for you? > Can I make a prepayment or foreclosure before the maturity date and is there any charge or fee levied against it?]
### Can I make a prepayment or foreclosure before the maturity date and is there any charge or fee levied against it?
Part prepayment is not allowed. Foreclosure can be done by paying outstanding principal, overdue EMIs, penalties, and charges. In addition, the Bank will charge some amount which can be 5% of outstanding principal if foreclosed within 12 months of the date of disbursement, and 3% of outstanding principal if foreclosed after 12 months from the date of disbursement of the loan.

### Can I deposit my instalment amount at any branch?
Yes. Instalments can be deposited at any branch of AU Small Finance Bank.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries
```

## B050

- category: charges · language: hinglish · status: answered / route: answer
- QUESTION: dusre bank ke ATM se paise nikalne ka charge kya hai  (English: What is the charge for withdrawing from another bank's ATM?)
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
Dusre bank ke ATM se cash nikalne (financial transaction) ke charges aapke AU Bank account ke variant par depend karte hain (rates aur charges badal sakte hain) [1][2]:

Website par listed details ke anusaar (charges as listed on the website on 07 Dec 2026 aur 17 Dec 2026):

* **AU Royale Savings Account for Company Secretaries / Chartered Accountants:** Non-AU SFB ATM par India ke andar charges **NiL** hain [2]. Outside India dusre bank ke ATM par financial transaction ka charge **INR 150 / instance** hai [2].
* **AU NRE Royale World Savings Account:** Non-AU SFB ATM par India ke andar charges **Nil** hain [2]. Outside India dusre bank ke ATM par financial transaction ka charge **INR 100 / instance** hai [2].
* **AU Institution Savings - Non Cash Deposit A/c:** Non-AU SFB ATM par India ke andar charges **Nil** hain [2]. Outside India dusre bank ke ATM par financial transaction ka charge **INR 150 / instance** hai [2].
* **NRI Savings Account (20109 / 20110):** Bank ATM within India par financial transaction ka charge **INR 23 per transaction** hai [1].

Aapke paas AU Bank ka kaun sa savings account variant hai?
```

SOURCES cited:

[1] Nri savings account 20109 20110 (PDF) — https://www.au.bank.in/content-fragmnets/pdf/service-fees/nri-accounts/NRI-Savings-Account-20109-20110.pdf (checked 2026-12-17)
```
[Nri savings account 20109 20110 (PDF) > Page 3]
Bank ATM within India: INR 23 per transaction    | INR 23 per transaction
| for Financial Transaction | for Financial Transaction
| INR 10 per transaction     ' INR 10 per transaction for
```
```
[Nri savings account 20109 20110 (PDF) > Page 3]
Bank ATM within India; INR 23 per transaction for ; INR 23 per transaction for
| financial transactions       , financial transactions
```
[2] Service Fees, Charges & Bank Tarrifs Details — https://www.au.bank.in/service-fee (checked 2026-12-07)
```
[Service Fees and Charges > AU Royale Savings Account for Company Secretaries - Service Fees and Charges > AU Royale Savings Account for Company Secretaries: Debit Card]
| PARAMETERS | PARTICULARS |
|---|---|
| Card | AU Royale Debit Card |
| Transactions at non AU SFB ATM within India | NiL |
| Annual Fees | NiL |
| Transactions at AU SFB ATM | Unlimited |
| Transactions at other bank ATM outside India | INR 150 / instance for financial transactions, INR 25 / instance for non-financial transactions |
| ATM declines due to insufficient funds (Within / Outside India) | INR 25 / instance for other bank ATM |
| Replacement of lost / stolen card | INR 200 / instance |
| Cross Currency Mark-up (When you use your debit card for international transactions, a certain mark -up fee is levied on the amount) | 1.50% |
```
```
[Service Fees and Charges > AU Royale Savings Account for Chartered Accountant - Service Fees and Charges > AU Royale Savings Account for Chartered Accountant: Debit Card]
| PARAMETERS | PARTICULARS |
|---|---|
| Card | AU Royale Debit Card |
| Transactions at non AU SFB ATM within India | NiL |
| Annual Fees | NiL |
| Transactions at AU SFB ATM | Unlimited |
| Transactions at other bank ATM outside India | INR 150 / instance for financial transactions, INR 25 / instance for non-financial transactions |
| ATM declines due to insufficient funds (Within / Outside India) | INR 25 / instance for other bank ATM |
| Replacement of lost / stolen card | INR 200 / instance |
| Cross Currency Mark-up (When you use your debit card for international transactions, a certain mark -up fee is levied on the amount) | 1.50% |
```

## B054

- category: charges · language: hindi · status: answered / route: answer
- QUESTION: डिमांड ड्राफ्ट बनवाने का शुल्क क्या है?  (English: What is the demand draft charge?)
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
डिमांड ड्राफ्ट (DD) बनवाने का शुल्क आपके खाते के प्रकार और माध्यम पर निर्भर करता है:

* **AU ivy (Resident and NR):** NetBanking या AU 0101 App के माध्यम से AU Small Finance Bank स्थानों पर देय DD जारी करवाना निःशुल्क (Free) है (वेबसाइट पर 17 दिसंबर 2026 को जांचे गए विवरण के अनुसार) [1]।
* **AU Digital Savings Account:** Net / Mobile Banking के जरिए AU SFB स्थानों पर देय DD के लिए ₹50 डिलीवरी शुल्क लिया जाता है (वेबसाइट पर 7 दिसंबर 2026 को जांचे गए विवरण के अनुसार) [2]।

इसके अलावा, DD रद्द (Cancellation) या पुनर्मूल्यांकन (Revalidation) कराने पर ₹100 प्रति इंस्ट्रूमेंट का शुल्क लगता है (AU Digital, AU BSBDA, AU BSBDA Small और AU Institution Savings - Non Cash Deposit खातों के लिए; वेबसाइट पर 7 दिसंबर 2026 को जांचे गए विवरण के अनुसार) [2]।

बैंक के शुल्क समय-समय पर बदल सकते हैं।

आपके पास AU Bank का कौन-सा खाता है, और आप DD किस माध्यम (शाखा या ऑनलाइन) से बनवाना चाहते हैं?
```

SOURCES cited:

[1] Au ivy resident and nr soc (PDF) — https://www.au.bank.in/pdf/au-ivy-world/au_ivy_resident_and_nr_soc.pdf (checked 2026-12-17)
```
[Au ivy resident and nr soc (PDF) > Page 6]
.        |                   sien        j                                             of Demand Drafts
|                     4     eae                                                                      2                        a
```
```
[Au ivy resident and nr soc (PDF) > Page 5]
### Page 5
e             =                                P
AUO101 App / Phone Banking / AU Branch                              ee See Nl                        ae        -                              ,        :
‘                                                        a                                     a                                                                      Unlimited Demand Drafts (DDs) payable at AU Small Finance
Free local cheque collection                              a                                                                                                                                                                       Bank and correspondent bank locations
at AU Bank locations                                                     ——                                                    :                       .
_—  |   ee SSS    q                                       a    No charges if instruments / instructions (e.g., inward cheque,
   Free retrieval of                                                                                                                 SS ———_—EOEOLSSSSSSSS SS                                             (ics) }3=9ECS, NACH) issued from your account are returned due to
me cheques / instructions                                            *                                                          ™                                       _                                                        ee insufficient funds
+
No charges for
```
[2] Service Fees, Charges & Bank Tarrifs Details — https://www.au.bank.in/service-fee (checked 2026-12-07)
```
[Service Fees and Charges > AU Digital Savings Account - Service Fees and Charges > AU Digital Savings Account: Delivery Fees]
| PARAMETERS | PARTICULARS |
|---|---|
| Outstation Cheque Collection - Corresponding & Other Bank Locations | INR 50 Charged Towards Delivery Fees |
| DD Payable at AU SFB Locations - Net / Mobile Banking | INR 50 Charged Towards Delivery Fees |
| Issuance Of Adhoc Account Statement Dispatched To Your Address Through Courier | INR 50 Charged Towards Delivery Fees |
| Issuance Of Subsequent Cheque Book | INR 50 Charged Towards Delivery Fees |
```
```
[Service Fees and Charges > AU BSBDA Savings Account - Service Fees and Charges > AU BSBDA Savings Account: Delivery Fees]
| PARAMETERS | PARTICULARS |
|---|---|
| Outstation Cheque Collection - Corresponding & Other Bank Locations | INR 50 Charged Towards Delivery Fees |
| DD Payable at AU SFB Locations - Net / Mobile Banking | INR 50 Charged Towards Delivery Fees |
| Issuance Of Adhoc Account Statement Dispatched To Your Address Through Courier | INR 50 Charged Towards Delivery Fees |
| Issuance Of Subsequent Cheque Book | INR 50 Charged Towards Delivery Fees |
```

## B059

- category: cards · language: english · status: answered / route: answer
- QUESTION: What is the annual fee of the Zenith credit card and how can it be waived?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
For the AU Bank **Zenith Credit Card**, the annual/renewal fee and waiver conditions are:

* **Annual Fee:** ₹7,999 (plus GST/applicable taxes) (Effective: 1 Dec 2026 [1]; also listed as ₹7,999 + GST on the credit card schedule of charges [2] and ₹7,999 under rates effective 1 Oct 2026 [3]).
* **1st Year Fee Waiver:** Waived on spending ₹1,25,000 within the first 90 days of card setup (retail spends only) [1]. If retail spend conditions are not met, the annual fee is charged in the subsequent statement after completing 90 days from the card setup date [4].
* **2nd Year Onwards Fee Waiver:** Waived on annual retail spends of ₹8,00,000 or more in a year [2], [1].

*(Note: Rates and charges can change. Retail spends include POS and online transactions, and exclude loans, cash withdrawals, balance transfers, fees, charges, and GST [4].)*

*(If you are asking about the **Zenith⁺ Credit Card**, its joining/annual fee is ₹4,999 + applicable taxes, charged on activation, with a 2nd year onwards fee waiver on ₹8 Lakhs net retail spends in the previous card anniversary year [2], [5], [4].)*
```

SOURCES cited:

[1] Soc cc mitc(with schedule of charges) (PDF) — https://www.aubank.in/SOC_CC-MITC(with-Schedule-of-Charges).pdf (effective 2026-12-01)
```
[Soc cc mitc(with schedule of charges) (PDF) > Page 2]
### Page 2
Description
of Charges
Annual/Renewal
Fee
Spends Condition
for
Annual/Renewal
Fee
Waiver (Only
Retail Spends are
considered)
Additional
Card Fee Lifetime Free
Prathama
Altura
Altura Plus
Vetta
Zenith
Business Cash-
back
Laksya
Altura Plus
Altura
Vetta
CheQ AU
Credit Card
1st Year Annual Fee waiver
Zenith
Zenith+,
Traverse
Tejas
Ananta
Xcite ACE
LIT, InstaPay, AU KOSMO, ixigo AU, AU CA, AU CS, Paytm AU
AU Zaggle
₹ 100
₹ 1000
₹ 499
Xcite
Xcite Ultra
AU NOMO
AU Spont
₹ 249
₹ 749
₹ 299
Lifetime Free
₹ 199
₹ 2999
Lifetime free (₹999 + GST one-time fee applicable for LED Card only).
₹ 7999
₹ 4999
₹ 500
₹ 2000
₹ 749
Business
Cashback
₹ 99 /month Get waiver on spending `10,000 within
the statement cycle
AU Small Finance Bank Credit Cards
Spend ` 10,000 within the statement cycle
Spend ` 1,25,000 within first 90 days of card set up
Spend ` 40,000 within first 90 days of card set up
Spend ` 20,000 within first 90 days of card set up
Spend ` 10,000 within first 90 days of card set up
Altura Spend ₹ 40,000 in a year and get waiver for next year Annual Fee
Altura Plus
Vetta & Tejas
Zenith+
Zenith
2nd Year onwards - Annual Fee waiver
Spend ₹ 5,00,000 in a year & get waiver for next year Annual Fee
Ananta Spend ₹3,00,000 in a year & get waiver for next year Annual Fee
Prathama Spend ₹75,000 in a year and get waiver for next year Annual Fee
Spend ₹ 8,00,000 in a year & get waiver for next year Annual Fee
Xcite Spend ₹ 1,00,000 in a year & get waiver for next year Annual Fee
Xcite ACE, Xcite
```
```
[Soc cc mitc(with schedule of charges) (PDF) > Page 2]
### Page 2
Ultra & Laksya Spend ₹ 2,00,000 in a year & get waiver for next year Annual Fee
Traverse (NRI) Spend ₹ 6,00,000 in a card anniversary year and get waiver for next year Annual Fee
Spend ₹ 1,50,000 in a year & get waiver for next year Annual Fee
Spend ₹ 80,000 in a year and get waiver for next year Annual Fee
Last updated on 1st Dec'2026
`199
(one time)

### Page 3
billed to the Cardholder in the next statement. All cash advances also carry a finance charge equal to charges on
revolving credit (please refer schedule of charges) from the date of withdrawal until the date of full payment.
C. Service and Transaction Charges
Fees & Charges including overdue charges levied on monthly/annualized basis, as may be applicable from time
to time, are payable by Cardholders for specific services provided by AU Small Finance Bank to the Cardholder or
for defaults committed by the Cardholder with reference to his card account.
AU Small Finance Bank retains the right to alter any charges or fees from time to time or to introduce any new
charges or fees, as it may deem appropriate, with due intimation to customer. Please refer  'Schedule of Charges'
for detailed fees and charges structure applicable on your Credit Card.
D.
```
[2] Schedule of charges cc (PDF) — https://www.au.bank.in/pdf/credit-card/Schedule-of-Charges-CC.pdf (checked 2026-12-17)
```
[Schedule of charges cc (PDF) > Page 2]
### Page 2
2nd year onwards fee
waiver off on ₹80,000 annual spends
Spont ₹299 + GST
Zenith ₹7999 + GST; 2nd year onwards fee waived off on annual spends of ₹800,000 or more
Vetta ₹2999 + GST; 2nd year onwards fee waived off on annual spends of ₹300,000 or more
Zenith+ ₹4999 + GST; 2nd year onwards fee waived off on annual spends of ₹800,000 or more
Traverse ₹4999 + GST; 2nd year onwards fee waived off on annual spends of ₹600,000 or more
₹249 + GST; 2nd year onwards fee waived off on annual
spends of ₹100,000 or more
₹749 + GST; 2nd year onwards fee waived off on annual
spends of ₹ 100,000 or more
₹99 + GST; Monthly Fee reversed on minimum spends
of ₹10,000 in monthly statement cycle
Note:
AU LIT Credit Card is a lifetime-free, customisable credit card that allows
customers to subscribe to optional features for an applicable fee.
NOMO ₹199 + GST; (One-time Fee)
₹999 + GST; (One-time Fee)
NIL
CheQ AU Credit
Card (LED
version)
Business
Cashback
LIT/ InstaPay /
AU Kosmo/
ixigo/ AU CS/
AU CA/ Paytm
AU/ AU Zaggle
```
```
[Schedule of charges cc (PDF) > Page 2]
### Page 2
Last updated on 3rd Dec'2026
AU Bank Schedule of Charges / Key Fact Statement (AU Retail Credit Cards)
Particulars Applicable Charges
Joining / Annual Membership Fees
Membership
Fee (charged
annually
unless
otherwise
specified)
Prathama
Tejas
Laksya
Ananta
Xcite Ace/ Xcite
Xcite Ultra
₹500 + GST; 2nd year onwards fee waived off on annual
spends of ₹150,000 or more
₹100 + GST; 2nd year onwards fee waived off on annual
spends of ₹75,000 or more
₹1000 + GST; 2nd year onwards fee waived off on annual
spends of ₹200,000 or more
₹2000 + GST; 2nd year onwards fee waived off on annual
spends of ₹300,000 or more
Altura
₹199 + GST;  1st year fee waiver on ₹10,000 spends
within 90 days. 2nd year onwards fee waiver off on
₹40,000 annual spends
Altura+
₹499 + GST; 1st year fee waiver on ₹20,000 spends
within 90 days of card set up.
```
[3] Rates at a quick glance (notice) — https://www.au.bank.in/notice-board-language/rates-at-a-quick-glance/English.pdf (effective 2026-10-01)
```
[Rates at a quick glance (notice) > Page 8]
### Page 8
199 (One time joining Fee)
ABC Biz Rs.49 monthly fee
Insta Pay Credit Card Lifetime Free
AU KOSMO Credit card Lifetime Free
Late Payment Charges 15% of Total Amount Due (Minimum ₹10, Maximum ₹1300).
Overlimit Charges 2.5% of overlimit amount, subject to minimum ₹500.
Corporate credit card (Annual fee)- 0
Ixigo Lifetime free card
ABC Flex Lifetime free card
ABC Nxt Lifetime free card
ABC Pro Rs.999 per annum
2
Credit Cards
Interest Charges on Revolving Credit
Zenith+ Card: 1.99% per month (23.88% p.a.).
AU CA: 2.99% per month (35.88% p.a.)
All other AU Retail Cards: 3.75% per month (45% p.a.)
Altura Card (Annual Fee) – 199
Altura+ Card (Annual Fee) – 499
Vetta card (Annual Fee) – 2,999
Zenith card (Annual Fee) – 7,999
Zenith+ card (Annual Fee) – 4,999
LIT Card Lifetime free card (customizable card – fee as per customer selection)
Xcite Card Annual Card Membership Fee - Rs. 249 + applicable taxes
Xcite Ace Card Annual Card Membership Fee - Rs. 749 + applicable taxes
Xcite Ultra Card Annual Card Membership Fee - Rs. 749 + applicable taxes
Business cashback card (Monthly fee)- 99
```
```
[Rates at a quick glance (notice) > Page 8]
### Page 8
Statement Duplication Charges ₹100 per duplicated physical statement.
Outstation Cheque Processing ₹25 per cheque.
Xpress Loan/SmartLoan Processing fee: 2% of loan amount. Pre-closure charges: 3% of balance principal.
Annual Fees
Other Charges
Foreign Currency Markup Charges
Altura, Altura Plus, LIT, Business Cashback, AU KOSMO, AU SPONT & SwipeUp - Xcite Series of Cards: 3.49%
Vetta: 2.99%
ABC Pro, AU CA and Zenith: 1.99%, Zenith+, NOMO, Traverse (NRI): 0.99%
ABC Flex, ABC Nxt, ABC Biz: 3.5%, ixigo AU: NIL
Card Tranfer Charges Rs. 199 + GST
EMI Conversion Charges Xpress EMI: 1% of amount (Min ₹99 + GST) Instant EMI: ₹199 + GST per transaction.
Reward Redemption Fee ₹99 + GST per successful redemption.
Payment Return Charges 2% of Total Amount Due or Minimum ₹500, whichever is higher, for cheque/ECS/NACH/Autopay failure.
SPONT Annual/Renewal Fee -Rs. 299
Cash Advance Charges 2.5% of cash withdrawal amount or ₹500 whichever is higher. Zero cash withdrawal fee for Zenith+ and Traverse (NRI).
Outstation Cheque Processing Charges Rs. 25
AU CA Metal Credit Card Lifetime Free
AU Traverse Credit Card ₹4,999 + applicable taxes
AU Purchase Credit Card Lifetime Free
AU Fi MagniFi Credit Card Lifetime Free
NOMO Rs.
```
[4] Apply for Credit Card Online & Get Instant Approval — https://www.au.bank.in/personal-banking/credit-cards (checked 2026-12-07)
```
[Credit Cards > Fees & Charges > When is the Card Annual fee charged?]
### When is the Card Annual fee charged?
Annual Card fee is charged in subsequent statement after 90 days completion of card set up date, in case retail spends based fee waiver condition is not met. If the Cardholder meets the spends based fee waiver conditions, then the Card Annual fee is waived. Zenith+ Credit card joining membership fee will be charged on card activation.

Example – If the card is set up on 1st January 2021 and statement date is 15th of every month, then the Card Annual fee for 1st year will be charged in 15th April 2021 statement and for 2nd year onwards, it will be charged in 15th January statement. This is applicable when retail spends based fee waiver condition is not met.

### What is included in Retail Spends?
Retail spends includes POS (both Contactless and Chip+PIN) and E-com/Online transactions. It does not include other transactions like Loan amount, Cash withdrawal, Balance transfer, any fees & charges including GST.

### What is Interest free credit period?
You can enjoy upto 48 days of Interest free credit period on your AU Credit Card. For more details, refer to Most Important Terms & Conditions document.

### What are the different Credit Card fees & charges applicable?
Please refer to our Most Important Terms & Conditions document for detailed Schedule of charges.
```
```
[Credit Cards > Product Features Related > Are the services availed through Concierge chargeable?]
### Are the services availed through Concierge chargeable?
Yes. Concierge services are complimentary, however, any booking/third party expense is payable by the cardholder, as applicable.

### What is AU Rewardz and what are its benefits?
AU Rewardz is AU Small Finance Bank’s Credit Card Loyalty Rewards Program that makes the banking experience a rewarding journey for Credit Card members by giving them Reward Points for transactions made using AU Credit Card. Under the AU Rewardz Program, the Credit Card member earns Reward Points for using his/her eligible AU Credit Card for shopping, dining, watching movies, paying bills, and more. Such accumulated Reward Points can be redeemed against a wide range of catalogue products and services such as e-gift cards, merchandise, travel tickets, movie tickets, recharges and more.

To view your Reward Points balance, to redeem your Reward Points or to see more details, please visit https://rewardz.au.bank.in

### What is the value of 1 Reward Point?
Value of 1 Reward Point is 0.25 paise for all categories excluding E-vouchers where the value for 1 Reward Point is 0.20 paise. For Zenith+ Value of 1 Reward Point is INR 1.
```
[5] Apply for Zenith⁺ Plus Metal Credit Card — https://www.au.bank.in/nri-banking/credit-cards/zenith-plus-credit-card (checked 2026-12-07)
```
[Zenith⁺ Credit Card > Things to know > Fees and charges]
### Fees and charges
* Zenith⁺ Credit Card Joining/Annual Membership Fee: Rs. 4,999 + applicable taxes
* Conditions for Zenith⁺ Annual Membership Fee waiver: For 2nd year onwards fee waiver: Rs. 8 Lakhs net retail spends done in previous card anniversary year.

Click here to view Key Fact Statement.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries

Why AU

* ### National presence

Bank with us across 1042 branches & ATMs.
* ### Get a bit more

Enjoy quality services at competitive rates.
* ### Visit branches without the wait

Our ample touchpoints ensure all our customers are conveniently served.
* ### Superfast app

Manage and track all your transactions on the AU 0101 App.
* ### Sustained growth

Expanding by every quarter, with a balance sheet of over ₹1 lakh crore.

### Bank anywhere anytime, on the AU 0101
mobile app

* Invest in SIPs
* Apply for car loan
* Get video assistance

Download the app

30 lakh customers banking on app

### Not sure if this card is right for you?
* Personal assistance
* No spam

### Customer support
24x7 help

Get support

### Zenith Credit Card
Get Premium Rewards Just Like You Lifestyle

### ixigo AU Credit Card
India's Most Rewarding Travel Credit Card

### Altura+ Credit Card
Multiply Rewards. Multiply Luxury.
```
```
[Zenith⁺ Credit Card > Great things are best enjoyed together]
### Great things are best enjoyed together
Refer this account to your friends and family.

Share

* **Monthly Milestone:** Say 'Yes' to benefits of an opulent lifestyle with 1,000 Reward Points (1 Reward Point = Rs. 1) on a minimum retail spend\* of RS. 75,000 per statement cycle.

\*Note: Utility, Insurance, Rent, Education & Govt, Fuel, Cash, & EMI transactions are not eligible for monthly milestone calculation.
* **Taj Epicure:** Complimentary Taj Epicure Membership on minimum net retail spends of Rs. 12 Lakh in a card anniversary year. Know More

* **Complimentary Domestic Airport Lounges:** Unwind in comfort with 16 complimentary domestic lounge accesses annually (4 per quarter) with your AU Zenith+ Credit Card.  For eligible list of Domestic Airport lounges, click here. For detailed terms & conditions, click here
* **Complimentary International Airport Lounges**: Relax and rejuvenate with 16 complimentary international airport lounge access annually (4 per quarter) using your Priority Pass. For eligible list of International Airport lounges, click here.
* **Airport Meet & Assist:** Get end-to-end airport VIP check-in with 4 complimentary services annually (1 per quarter). To book call concierge on 1800 210 0298 (toll free) or 022-42320298. Know more

* + Add Companionship To The Story
```

## B063

- category: cards · language: english · status: answered / route: answer
- QUESTION: What is the eligibility for an AU credit card?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
The eligibility criteria for an AU Bank credit card depend on the specific card variant and your residential status:

### 1. Resident Indian Credit Cards
*(e.g., AU SPONT, AU Zaggle, AU Kosmo, Paytm AU, Xcite Ultra, CheQ AU)* [1][2][3][4][5][6]
* **Primary Cardholder Age:**
 * **Salaried:** 21 years to 60 years [1][2][3][4][5][6]
 * **Self-Employed:** 25 years to 65 years [1][2][3][4][5][6]
* **Add-on Cardholder Age:** Must be over 18 years [1][3][4][5][6]
* **Residential Status:** Resident Indian [1][2][3][4][5][6]

*(Note: These criteria are indicative. AU Small Finance Bank reserves the right to approve or decline applications [1][2][3][4][5][6]).*

---

### 2. NRI Credit Card (AU Traverse Credit Card)
* **Residential Status:** Non-Resident Indian (NRI) [7]
* **Primary Cardholder Age:** 18 years to 75 years [7]
* **Account Requirements:** Must hold both an NRE banking account and an NRE FD account with AU Small Finance Bank [7].

Which AU credit card variant are you planning to apply for?
```

SOURCES cited:

[1] Apply for AU Spont Credit Card — https://www.au.bank.in/personal-banking/credit-cards/au-spont-credit-card (checked 2026-12-07)
```
[AU SPONT Credit Card > Things to know > Eligibility Criteria]
### Eligibility Criteria
- Primary cardholder age group

* Self Employed: 25 years to 65 years
* Salaried: 21 years to 60 years

- Add-on cardholder

* Should be over 18 years

- Resident Indian

Note: These criteria are only indicative. AU Small Finance Bank reserves the right to approve or decline applications for Credit Card.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries

### AU InstaPay Credit Card
Ditch the Wallet, Keep the Perks: Link Your Virtual Card to UPI

### AU LIT Credit Card
Build Your Own Card with Cashback, Rewards, Lounge, Forex, OTT & more

### AU Altura+ Credit Card
Multiply Rewards. Multiply Luxury

### Will I receive a physical AU SPONT Credit Card?
AU SPONT will be a physical as well as virtual card both. Users can access digital card through digital channels such as AU0101, ChatBot, IVR and Website.
```
```
[AU SPONT Credit Card > Frequently Asked Questions (FAQs) > How can I make UPI payments via AU SPONT Credit Card?]
### How can I make UPI payments via AU SPONT Credit Card?
* Download the UPI Third Party Application (eg. BHIM, GPay and Mobikwik) from the Play Store/App Store.
* Verify the Mobile Number on the UPI Application and complete registration- on application.
* Post successful registration, select the option “Add Credit Card/ Link Credit Card”.
* Select Credit Card Issuer Bank (AU Small finance Bank).
* Select your AU Small Finance Bank Credit Card to be linked.
* Confirm the details displayed on the screen.
* Proceed to generate UPI PIN (if not already done).

### When will be my cashback get posted?
Cashback will be posted in the statement date and will be reflected in your monthly statement.

### Where can I check my Coins balance?
Login to AU0101 application → AU SPONT Credit Card → My Coins Section.

### Will I be able to register my RuPay Credit Card on UPI, if my mobile number on UPI application is not linked with RuPay Credit Card?
For a user to register their RuPay Credit Card on UPI application they must have the same mobile number linked with their RuPay Credit Card and UPI application.

### How can I link my AU RuPay Credit Card on UPI application if I have changed my mobile number?
If a user has changed their mobile number, they must update the same for RuPay Credit Card too. Post updating, they have to re-register their Credit Card on UPI application.
```
[2] AU Zaggle Credit Card - 8% Zagg Coins on UPI & Spends — https://www.au.bank.in/personal-banking/credit-cards/au-zaggle-credit-card (checked 2026-12-07)
```
[AU Zaggle Credit Card > Things to know > Eligibility]
### Eligibility
- Primary cardholder age group

* Self Employed: 25 years to 65 years
* Salaried: 21 years to 60 years

- Resident Indian

These criteria are only indicative. AU Small Finance Bank reserves the right to approve or decline applications for Credit Card.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries

*AU Small Finance Bank and Zaggle have a revenue sharing agreement as co-branded partners.*

### Ananta credit card
Thoughtfully crafted for elevated lifestyles, travel and dining

### Laksya Credit Card
Turn everyday expenses into the most rewarding experiences

### Zenith+ Credit Card
The Crowning Symbol Of Success

### Not sure which product is right for you?
* Personal assistance
* No spam

### Customer support
24x7 help

Get support

### How can I apply for AU Zaggle Credit Card?
You can apply for the AU Zaggle Credit Card through the zagg.money App.

### Will I receive a physical credit card after applying?
Yes, your physical AU Zaggle Credit Card will be delivered to your registered address. You can also access your digital card through AU 0101, website, chatbot, IVR, and the zagg.money App.

### Can I apply for both variants of AU Zaggle Credit Card?
No, you can apply for only one network variant of the card.
```
```
[AU Zaggle Credit Card > Frequently Asked Questions (FAQs) > When will my Zagg Coins be credited?]
### When will my Zagg Coins be credited?
Rewards earned during a statement cycle will be credited to your Zagg Coins account on your statement generation date and can be viewed through the zagg.money App.

### Where can I check my reward balance?
Your reward balance will be available on the zagg.money App.

### Where can I view product offers for the AU Zaggle Credit Card?
You can visit offers.aubank.in to explore eligible offers.

### How do I manage transaction limits and card controls?
You can enable or disable transaction types, manage limits, and block/unblock your card through the AU 0101 App or zagg.money App.

### Can I register my AU Zaggle Credit Card on UPI with a different mobile number?
No, the mobile number linked to your Credit Card must match the mobile number registered on the UPI app.

### Where can I redeem my Zagg Coins points?
You can redeem your Reward Points through the zagg.money App.

Important:

* Minimum 1,000 Reward Points required for redemption
* Reward Points are valid for 2 years from the statement credit month

### When will redeemed Zagg Coins be posted in my Account?
Redeemed Zagg Coins will be posted to your Account, within 30 days from the redemption date from zagg.money App.

### How can I pay my AU Zaggle Credit Card bill?
You can pay your bill through AU 0101, IMPS/NEFT, and the zagg.money App.
```
[3] AU Kosmo Credit Card with Exciting Rewards — https://www.au.bank.in/personal-banking/credit-cards/kosmo-credit-card (checked 2026-12-07)
```
[AU Kosmo Credit Card > Things to know > Eligibility Criteria]
### Eligibility Criteria
*Primary**cardholder**age**group*

* Self Employed: 25 years to 65 years
* Salaried: 21 years to 60 years

*Add-on**cardholder*

* Should be over 18 years

*Resident**Indian*

These criteria are only indicative. AU Small Finance Bank reserves the right to approve or decline applications for Credit Card.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries

### Quick links
Track application

Customer support

Make payments

MITC

CMA

### AU LIT Credit Card
Build Your Own Card with Cashback, Rewards, Lounge, Forex, OTT & more

### Prathama Credit Card
Make your first move & each spend work harder for you

### Tejas Credit Card
Maximise your savings and rewards with each spend

### Why AU
* ### National presence

Bank with us through a network of 3,000+ touchpoints.
* ### Get a bit more

Enjoy quality services at competitive rates.
* ### Visit branches without the wait

Our ample touchpoints ensure all our customers are conveniently served.
* ### Superfast app

Manage and track all your transactions on the AU 0101 App.
* ### Sustained growth

Expanding by every quarter, with a balance sheet of over ₹1 lakh crore.

### Bank anywhere anytime, on the AU 0101
mobile app

* View balance and transactions
* Download account statement
* Request cheque book

Download the app

40+ lakh customers banking on app
```
```
[AU Kosmo Credit Card > Not sure which product is right for you?]
### Not sure which product is right for you?
* Personal assistance
* No spam

### Customer support
24x7 help

Get support

### How can I apply for the AU KOSMO Credit Card?
You can apply for the highest rewards Credit Card, the AU KOSMO Credit Card, by applying through the Kiwi App. To download it, click here.

### Will I receive a physical Credit Card by applying for the AU KOSMO Credit Card?
Yes, you will receive a physical AU KOSMO Credit Card at your registered address with the Bank. You can also access the digital card through digital channels such as AU 0101 mobile app, Chatbot, IVR, website, and the Kiwi App.

### Will I have to pay any joining or renewal fee for availing the AU KOSMO Credit Card?
The AU KOSMO Credit Card is the best rewards Credit Card with no annual fee. Therefore, you will not be charged any joining or renewal fee.
```
[4] Apply Paytm AU Credit Card – Earn Rewards on UPI & Daily Spends — https://www.au.bank.in/personal-banking/credit-cards/paytm-au-credit-card (checked 2026-12-07)
```
[**Paytm AU Credit Card** > Things to know > Eligibility Criteria]
### Eligibility Criteria
- Primary cardholder age group

* Self Employed: 25 years to 65 years
* Salaried: 21 years to 60 years

- Add-on cardholder

* Should be over 18 years

- Resident Indian

Note: These criteria are only indicative. AU Small Finance Bank reserves the right to approve or decline applications for Credit Card.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries

*\*AU Small Finance Bank and Paytm have a revenue sharing agreement as co-branded partners.*

### Ananta Credit Card
Thoughtfully crafted for elevated lifestyles, travel and dining

### Laksya Credit Card
Turn everyday expenses into the most rewarding experiences

### AU LIT Credit Card
Build Your Own Card with Cashback, Rewards, Lounge, Forex, OTT & more

### How do I start earning higher rewards?
Activate your Paytm AU credit card,  link it on the Paytm app, and start using Paytm UPI Scan & Pay for maximum rewards.

### What is the value of a Reward Point?
1 Reward Point = INR 1 (when redeemed across Paytm Gold)

1 Reward Point = INR 0.5 (when redeemed across other categories)

### Where can I redeem Reward Points?
Reward points can be redeemed on the Paytm app against Paytm Gold and via AU Small Finance Bank rewards portal.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries
```
```
[**Paytm AU Credit Card** > Great things are best enjoyed together]
### Great things are best enjoyed together
Refer this account to your friends and family.

Share

* 2 Reward Points per ₹100 spent using Paytm UPI on transaction value between ₹100 – ₹2,000
* 1 Reward Point per ₹100 spent using Paytm UPI on transaction value > ₹2,000
* 1 Reward Point per ₹400 spent on UPI transactions via other UPI apps.

* 12 Complimentary Domestic Airport Lounge Access on booking return flight tickets via Paytm Travel on the Paytm app.
* Minimum round trip booking value: ₹5,000
* Complimentary Domestic Airport Lounge can be accessed using Lounge QR.
* Lounge QR can be generated post booking of round trip via Paytm app.
* QR once generated cannot be cancelled or reversed.
* Max 4 lounge can be redeemed per booking.
* Min round trip value for generating 1 Lounge QR is ₹5,000

* 5 Reward Points per ₹100 spent on Paytm Travel & Paytm Gold
* 1 Reward Point per ₹100 spent on Paytm Utility Bill payments via Paytm app.

* 1 Reward Point per ₹100 spent on online spends
* 1 Reward Point per ₹100 spent on offline spends

* 1 Reward Point = ₹1 (when redeemed as Paytm Gold on the Paytm app)
* 1 Reward Point = ₹0.5 (when redeemed on the AU Rewardz)

* **MakeMyTrip**: 2 Complimentary Domestic Flight Seats (max value ₹350) + Flat 15% off hotels
* **Times Prime Membership**: Complimentary Annual Membership
* **Alaya Stays**: Stay 3 nights, pay 2 nights + 50% off 2nd night
```
[5] Xcite Ultra Credit Card- Luxury And Double Delight — https://www.au.bank.in/personal-banking/credit-cards/swipeup-program/xcite-ultra-credit-card (checked 2026-12-07)
```
[XCITE ULTRA Credit Card > Things to know > Eligibility Criteria]
### Eligibility Criteria
Primary cardholder age group

* Self Employed: 25 years to 65 years
* Salaried: 21 years to 60 years

Add-on cardholder

* Should be over 18 years

Resident Indian

Note: These criteria are only indicative. AU Small Finance Bank reserves the right to approve or decline applications for Credit Card.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries

### Laksya Credit Card
Turn everyday expenses into the most rewarding experiences

### Tejas Credit Card
Maximise your savings and rewards with each spend

### AU Vetta
Credit Card

Premium lifestyle deserves premium rewards

### Why AU
* ### National presence

Bank with us through a network of 3,000+ touchpoints.
* ### Get a bit more

Enjoy quality services at competitive rates.
* ### Visit branches without the wait

Our ample touchpoints ensure all our customers are conveniently served.
* ### Superfast app

Manage and track all your transactions on the AU 0101 App.
* ### Sustained growth

Expanding by every quarter, with a balance sheet of over ₹1 lakh crore.

### Bank anywhere anytime, on the AU 0101
mobile app

* View balance and transactions
* Download account statement
* Request cheque book

Download the app

40+ lakh customers banking on app

### Not sure which product is right for you?
* Personal assistance
* No spam
```
```
[XCITE ULTRA Credit Card > Great things are best enjoyed together]
### Great things are best enjoyed together
Refer this account to your friends and family.

Share

With effect from 10th April 2026, 2 complementary domestic lounge access every quarter is based on completing minimum spend of ₹50,000 in the previous quarter.

* For eligible list of Domestic Airport lounges, click here.
* For detailed terms & conditions, click here.

* 1 Reward Point per ₹100 spent on Utility & Telecom and Insurance spends.
* 4 Reward Points per ₹100 on offline spends.
* 8 Reward Points per ₹100 on online spends.
* 12 Reward Points per ₹100 on international spends.

* Air accident cover: ₹50 lacs
* Card liability cover: In an unfortunate event of loss of credit card, you carry zero liability on any fraudulent transactions made with card after reporting the loss to the bank. Also, you are protected against card counterfeit/skimming and online frauds.
* Credit shield: Up to ₹2 lacs
* Purchase protection: Up to ₹25,000
* Other travel related covers: In event of baggage loss, baggage delay, delay in flight, loss of passport and plane hijack.
* Please click here to view detailed terms and conditions. To claim any of the mentioned insurance benefits, please call our customer care no. 1800 1200 1500.

Some of them are:

* E-vouchers of top brands
* Merchandise
* Mobile/DTH recharges
* Flight/Hotel bookings and much more Click Here to explore our AU Rewardz offerings.

* Note: Excluding spends done on Rent, Wallet, Fuel, EMI, Cash, Quasi Cash, Education & Govt.
```

## B067

- category: cards · language: english · status: answered / route: answer
- QUESTION: Does AU Bank offer a credit card against a fixed deposit?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
Yes, AU Small Finance Bank offers a secured credit card against a Fixed Deposit (FD), known as the **AU NOMO Credit Card** [1].

Key details about the card include:
* **Collateral & Lien:** The card is issued against an FD, and a lien is marked on 100% of the FD value [1]. The bank uses the FD as collateral if outstanding dues are not paid [1].
* **Credit Limit:** The credit limit on the secured credit card is up to 80% of the Fixed Deposit principal amount (accrued interest does not count toward the limit), or as decided by the bank [2][3][2][3].
* **FD Eligibility Requirements:**
 * Must be in the name of a single individual (sole ownership only; joint ownership, tax-saving, third-party, HUF, partnership firm, and non-callable FDs are not eligible) [1][2][3].
 * Minimum FD amount is ₹20,000 [1].
 * Must be in cumulative/re-invest and auto-renewed mode [1].
 * If opening a new FD specifically to avail the card, the deposit must have a minimum tenure of 2 years in auto-renewal mode [2][3].
* **Applicant Eligibility:** Resident Indian aged 18 years or above with an eligible FD in their name at AU Small Finance Bank [1].
* **Key Conditions:** You cannot break or make partial withdrawals from the linked FD until all credit card dues are cleared and the card is terminated [2][3][4].
```

SOURCES cited:

[1] NOMO FD Credit Card - Apply for Credit Card Against FD — https://www.au.bank.in/personal-banking/credit-cards/nomo-credit-card (checked 2026-12-07)
```
[AU NOMO Credit Card > Frequently Asked Questions (FAQs) > What is AU NOMO Credit Card? How it is different from other Credit Cards?]
### What is AU NOMO Credit Card? How it is different from other Credit Cards?
AU NOMO Credit Card is a Credit Card backed by a Fixed Deposit which is refundable. It helps you get a Credit Card even if you don’t have strong bureau footprints, which further helps to build your Credit Score.

### Why do I need to create an FD for AU NOMO Credit Card?
The AU NOMO Credit Card is issued against a Fixed Deposit. This FD amount acts as a collateral, and is hence required to use this Credit Card. Upon successful creation of your FD, a lien will be marked on 100% of the FD value.

### How does an FD act as collateral to avail AU NOMO Credit Card?
A Fixed Deposit (FD) acts as collateral for an AU NOMO Credit Card, as the bank puts a lien on the FD until the customer returns the Credit Card. If the customer defaults on the FD Credit Card payments, the bank can use the FD to cover the outstanding balance.

### What all Fixed Deposits can be used for applying for an AU NOMO Credit Card?
* Fixed Deposits which are in the name of single individual only shall be eligible for AU NOMO Credit Cards. This program is applicable to FDs with sole ownership only and not applicable to joint ownership FD’s, tax saving FD, Third Party FD & NO-callable FD.
* Fixed Deposit Amount should be at least ₹20,000.
* Fixed Deposit should be in cumulative/re-invest and auto-renewed mode.
```
```
[AU NOMO Credit Card > More from the world of AU > Fixed Deposit]
### Fixed Deposit
Grow your savings with high interest rates & choice of interest payment. Senior Citizens\* can earn up to 0.50% p.a. additional interest

### AU InstaPay Credit Card
Virtual card. Real good benefits.

### AU ixigo Credit Card
Endless rewards for endless travel plans.

### AU Altura+ Credit Card
Multiply rewards. Multiply luxury.

### AU Vetta Credit Card
Premium lifestyle deserves premium rewards.

### Bank anywhere anytime, on the AU 0101
mobile app

* View balance and transactions
* Download account statement
* Request cheque book

Download the app

40+ lakh customers banking on app

### Not sure which product is right for you?
* Personal assistance
* No spam

### Customer support
24x7 help

Get support

### What are the benefits of a Secured Credit Card?
There are numerous benefits of using a Secured Credit Card against Fixed Deposits. It helps to build your Credit history. You can get this without submitting any documents or income proofs. Also, you continue to earn interest on your Fixed Deposits while enjoying the benefits of a Credit Card.

### What is the eligibility criteria for AU NOMO Credit Card?
* The applicant must be aged 18 years or above
* The applicant must qualify as a Resident Indian
* The applicant needs to have a Fixed Deposit in his/her name with AU Small Finance Bank
```
[2] Credit card member agreement (PDF) — https://www.au.bank.in/pdf/xpress-loan/credit-card-member-agreement.pdf (checked 2026-12-17)
```
[Credit card member agreement (PDF) > Page 22]
### Page 22
Bank can decide to change the tenure of
such deposits from time to time.
23.3   In the event that Cardmember has an existing fixed deposit with AU SFB, Bank at its discretion
can provide the facility to link the fixed deposit to the Cardmember’s Credit Card account and
the fixed deposit shall be converted into an auto-renewal, reinvest mode with immediate effect.
Fixed deposits opened by HUFs, Joint account holders or partnership firms are not eligible for
availing secured card.
23.4  Upon renewal of Fixed Deposit marked lien against the Secured Credit Card, the confirmation
of deposit will not be dispatched to the Fixed Deposit account holders.
23.5  The credit limit on the card will be a function of the principal amount of Fixed Deposit; the
interest accrued on Fixed Deposits will not have any bearing on the credit limit assigned to the
customers.
23.6  The Cardmember /Joint Fixed Deposit Holders, as the case may be, shall not be able to break
or make any part withdrawals from the Fixed Deposit linked to the Secured Credit Card unless
all the dues are paid under the Secured Credit Card and the Secured Credit Card is
terminated.
23.7    The bank reserves the right to liquidate the entire fixed deposit associated with the credit card,
including accrued interest and applicable charges, to offset any outstanding dues under the
AU Secured Credit Card and any linked multi-card (if applicable), in the event of below
scenarios:
23.7.1 In the event of cancellation of the secured cre
```
```
[Credit card member agreement (PDF) > Page 22]
### Page 22
23. Fixed Deposit Lien Process for Secured Credit Card
The terms and conditions listed below are applicable for the AU Small Finance Bank Secured Credit
Card and will be over and in addition to the general Terms and Conditions of the Credit Cardmember
Agreement governing the Credit Card facilities of AU Small Finance Bank and Terms & Conditions
governing AU Small Finance Bank's Fixed Deposit.
23.1  The credit limit on the Secured Credit Card shall be up to eighty per cent (80%) of the Fixed
Deposit amount or as may be decided by AU Small Finance Bank from time to time.
23.2  In the event that a Cardmember is opting & consenting to create a new fixed deposit with AU
SFB for the purpose of availing a Credit Card, the fixed deposit opened shall have a minimum
period of 2 years and shall be in auto renewal mode.
```
[3] Credit card member agreement (PDF) — https://www.au.bank.in/credit-cards/credit-card-member-agreement.pdf (effective 2026-07-01)
```
[Credit card member agreement (PDF) > Page 26]
### Page 26
Fixed Deposit Lien Process for Secured Credit Card
The terms and conditions listed below are applicable for the AU Small Finance Bank Secured Credit
Card and will be over and in addition to the general Terms and Conditions of the Credit Cardmember
Agreement governing the Credit Card facilities of AU Small Finance Bank and Terms & Conditions
governing AU Small Finance Bank's Fixed Deposit.
24.1  The credit limit on the Secured Credit Card shall be up to eighty per cent (80%) of the Fixed
Deposit amount or as may be decided by AU Small Finance Bank from time to time.
24.2  In the event that a Cardmember is opting & consenting to create a new fixed deposit with AU
SFB for the purpose of availing a Credit Card, the fixed deposit opened shall have a minimum
period of 2 years and shall be in auto renewal mode. Bank can decide to change the tenure of
such deposits from time to time.
```
```
[Credit card member agreement (PDF) > Page 27]
### Page 27
24.3   In the event that Cardmember has an existing fixed deposit with AU SFB, Bank at its discretion
can provide the facility to link the fixed deposit to the Cardmember’s Credit Card account and
the fixed deposit shall be converted into an auto-renewal, reinvest mode with immediate effect.
Fixed deposits opened by HUFs, Joint account holders or partnership firms are not eligible for
availing secured card.
24.4  Upon renewal of Fixed Deposit marked lien against the Secured Credit Card, the confirmation
of deposit will not be dispatched to the Fixed Deposit account holders.
24.5  The credit limit on the card will be a function of the principal amount of Fixed Deposit; the
interest accrued on Fixed Deposits will not have any bearing on the credit limit assigned to the
customers.
24.6  The Cardmember /Joint Fixed Deposit Holders, as the case may be, shall not be able to break
or make any part withdrawals from the Fixed Deposit linked to the Secured Credit Card unless
all the dues are paid under the Secured Credit Card and the Secured Credit Card is
terminated.
24.7    The bank reserves the right to liquidate the entire fixed deposit associated with the credit card,
including accrued interest and applicable charges, to offset any outstanding dues under the
AU Secured Credit Card and any linked multi-card (if applicable), in the event of below
scenarios:
24.7.1 In the event of cancellation of the secured credit card by Cardmember/ by Bank.
24.7.2 Termination / withdrawal / cancel
```
[4] Credit card member agreement (PDF) — https://www.au.bank.in/pdf/credit-card/credit-card-member-agreement.pdf (checked 2026-12-17)
```
[Credit card member agreement (PDF) > Page 34]
### Page 34
Fixed Deposit Lien Process for Secured Credit Card
  The terms and conditions listed below are applicable for the AU Small Finance Bank
Secured Credit Card and will be over and in addition to the general Terms and
Conditions of the Credit Cardmember Agreement governing the Credit Card facilities of
AU Small Finance Bank and Terms & Conditions governing AU Small Finance Bank's
Fixed Deposit.
23.1   The credit limit on the Secured Credit Card shall be up to eighty per cent (80%) of the
Fixed Deposit amount or as may be decided by AU Small Finance Bank from time to time.
23.2    In the event that a Cardmember is opting & consenting to create a new fixed deposit with
AU SFB for the purpose of availing a Credit Card, the fixed deposit opened shall have a
minimum period of 2 years and shall be in auto renewal mode. Bank can decide to
change the tenure of such deposits from time to time.
23.3   In the event that Cardmember has an existing fixed deposit with AU SFB, Bank at its
discretion can provide the facility to link the fixed deposit to the Cardmemberʼs Credit
Card account and the fixed deposit shall be converted into an auto-renewal, reinvest
mode with immediate effect.
```
```
[Credit card member agreement (PDF) > Page 35]
### Page 35
23.6    The Cardmember /Joint Fixed Deposit Holders, as the case may be, shall not be able to
break or make any part withdrawals from the Fixed Deposit linked to the Secured Credit
Card unless all the dues are paid under the Secured Credit Card and the Secured Credit
Card is terminated.
23.7    The bank reserves the right to liquidate the entire fixed deposit associated with the
credit card, including accrued interest and applicable charges, to offset any outstanding
dues under the AU Secured Credit Card and any linked multi-card (if applicable), in the
event of below scenarios:
23.8  In the event of cancellation of the secured credit card by Cardmember/ by Bank.
23.9   Termination / withdrawal / cancellation of the fixed deposit or if,
23.10   Cardmember fails to pay the amount outstanding on the Credit Card (including any
linked multi-card) within 60 days from the due date as mentioned in the Card Statement,
or in case of
23.11    Termination of the Fixed Deposit upon Cardmember demise.
  In the above scenario, any active loan plans will be foreclosed and associated charges
will be adjusted against the Fixed Deposit.
  23.8  In case of liquidation of Fixed Deposit(s), the Bank shall not be responsible for any
foreseeable loss of interest.
23.12     In case of non-payment of dues, the Bank shall report the AU Secured Credit Card held
by Cardmember as delinquent to the Credit Information Companies (CICs), authorized
by the RBI and such reporting shall affect your credit score
```

## B071

- category: cards · language: english · status: answered / route: answer
- QUESTION: Does the Zenith+ card include golf benefits?
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
Yes, the AU Zenith⁺ Credit Card includes complimentary golf benefits [1][2]:

* **Complimentary Rounds/Lessons:** Up to 8 complimentary golf games or lessons per calendar year, with a maximum of 2 complimentary rounds/lessons per calendar quarter [1][2].
* **Carry Forward:** Unutilized rounds or lessons do not carry forward to the next calendar quarter [2].
* **Slot Limits:** A cardholder can hold only one confirmed slot at any point in time and one confirmed slot per day [2].
* **How to Book:** Bookings are processed through Greenedge Enterprise Private Limited (GEPL). You must call the concierge desk on 1800 210 0298 (toll-free) or 022-42320298 to place a request, and booking confirmations are sent via email [1][2].
* **Inclusions & Exclusions:** 
 * A golf round generally includes only the Green Fee [2]. Caddie fees, buggy fees, caddie tips, and other services are not included and must be paid directly to the golf course or service provider [2].
 * A golf lesson generally provides 1 bucket of balls and 1 golf club used during the lesson [2].
```

SOURCES cited:

[1] Apply for Zenith⁺ Plus Metal Credit Card — https://www.au.bank.in/nri-banking/credit-cards/zenith-plus-credit-card (checked 2026-12-07)
```
[Zenith⁺ Credit Card > Great things are best enjoyed together]
### Great things are best enjoyed together
Enjoy up to 16 complimentary buy-one-get-one movie/event tickets on BookMyShow annually using Zenith+ Credit Card (4 tickets per quarter with discount up to Rs. 500 per ticket). Know More
* + Swing into your ace game with exclusive golf games/ lessons

Enhance your game with up to 8 complimentary golf games or lessons annually (2 per calendar quarter). To book call concierge on 1800 210 0298 (toll free) or 022-42320298. Know More

* Zero liability on fraudulent transactions done on your lost card after you report the card loss to the bank.
* Protect your card against counterfeit/skimming and online frauds

* + Up to Rs.2 cr: Air accident cover
  + Up to Rs.15 lakhs: Credit shield & Card Liability
  + Up to Rs.50,000 Purchase protection cover
  + Zero liability on fraudulent transactions done on your lost card after you report the card loss to the bank.
  + Protect your card against counterfeit/skimming and online frauds.
  + Travel Cove on baggage delay, delay in flight, loss of passport and plane hijack.

Now convert transactions of Rs.500 and above with a minimum total value of Rs 2,000 into EMI, club up to 20 billed or unbilled transactions together for conversion.

You may now convert eligible credit card transactions into EMIs using any of the following channels:
```
```
[Zenith⁺ Credit Card > Great things are best enjoyed together]
### Great things are best enjoyed together
* AU 0101 App: Convert your transaction in to EMI in 2 steps. To convert, click here
* Net-Banking: Convert your transaction into EMI in 2 steps. To covert, click here
* Auro Chat-bot: Convert your transaction into EMI in 2 steps. To covert, click here
* WhatsApp Banking:  Just write “Hi” on our official AU Bank channel over WhatsApp: (8383838399) and proceed
* On Call: 1800 1200 1500 (Our Customer Care team will help you convert instantly)
* IVR (Interactive Voice Response)

* Experience luxury stay at ITC Hotels (India’s third largest Hotel chain with an array of brands offer available at 40+ properties). Stay for 3, Pay for 2 and 50% savings on the 2nd night. Know More
* Exclusive Stay Offers with Elivaas (Curated luxury villa vacations at coveted Indian destinations, offers available at 150+ luxury villas). Stay for 3, Pay for 2 and 50% savings on the 2nd night. Know More
* Complimentary Visa Meet & Greet services (available at all major Indian airports for International flights (to/from) from India). Offered only to Cross-border active customers meeting a specific spends threshold and repeat customers can avail a 10% discount. Know More
* Premium Dining Program Dine with Visa, offering reservations & curated menus that help cardholders enjoy a unique culinary experience. Know More

* Enjoy now amazing offers available on your Zenith*+* RuPay Credit Card. Know More
```
[2] Au zenith plus credit card golf booking terms and conditions (PDF) — https://www.au.bank.in/pdf/zenith-plus-credit-card/au-zenith-plus-credit-card-golf-booking-terms-and-conditions.pdf (checked 2026-12-17)
```
[Au zenith plus credit card golf booking terms and conditions (PDF) > Page 1]
### Page 1
FINANCE
BANK
AU Zenith* Credit Card Complimentary Golf Games/Lessons Terms & Conditions

e AU Small Finance Bank Golf Program Benefits provides complimentary Golf rounds to the
following Credit Cards as a part of the product features.

a. AU Zenith* Credit Cardholders can enjoy up to 8 complimentary golf rounds/lessons per
calendar year and a maximum of 2 complimentary golf rounds/lessons per calendar
quarter.

b. Unutilized complimentary golf rounds/lessons will not be carried forward in next calendar
quarter.

e This facility / benefit is being facilitated to AU Zenith* Credit Cardholders through “Greenedge
Enterprise Private Limited” (GEPL) who represents a Service provider, and the bookings shall be
processed through the Service provider only.

e AU Zenith* Credit Cardholders needs to call on concierge desk 1800 210 0298 (toll free) or 022-
42320298 to place the request. Cardholders will receive the booking confirmation on email.

e A Cardholder can hold only one confirmed slot at any point of time and one confirmed slot per
day.

e AU Small Finance Bank reserves the right to change/replace the golf clubs and golf learning
facilities at which golf benefits are being offered under this Program without any notice to the
Customers.

e Bookings are subject to availability. Bookings on weekdays & weekends are subject to minimum
flight requirement and other requirements as mandated by the golf courses such as mandatory
club member.
```
```
[Au zenith plus credit card golf booking terms and conditions (PDF) > Page 2]
### Page 2
SMALL
joining and any other requirements. The golf club reserves the right to reject/restrict play in
the event of not fulfilling these requirements.

e The golf club reserves the right to reject/restrict play in event of not fulfilling these
requirements.

e Customers cannot entertain their guests/family members/friends at the golf club without
explicit permission to do so.

e The list of Golf Clubs included in the program are subject to change.

e Golf Courses will not be accessible on tournament days and other holidays closed for guests.

e Golf clubs will not entertain any correspondence / enquiries and /or attempts for bookings
directly from the participating golfers and golf clubs will not respond directly to any such
enquiries.

e Golf course terms and conditions apply and are subject to change.

e Access to the golf clubs cannot be used by the participating golfers in conjunction with any
other promotional golf program or to participate in any private event, tournament, or any
other special golf day arrangement.

e The golfer (Zenith* Cardholder) will be solely liable for any violations by them of any local
rules/policies of the golf clubs including behaviour on the course/property. The Service
Provider will not be held liable for any such violations. The card members will be solely
responsible for any damage to the golf course/property/equipment/practice areas/etc.

PAYMENT T&CS:
```

## B075

- category: cards · language: hinglish · status: answered / route: answer
- QUESTION: credit card ka bill kaise pay karu app se?  (English: How do I pay my credit card bill from the app?)
- EXPECTED BEHAVIOUR: Answers from the AU page(s), cited, with the page's own date for figures; nothing invented. REVIEW: confirm the source page, add the gold answer and must_contain figures.

ANSWER:

```
AU 0101 App se AU Credit Card ka bill pay karne ke steps yeh hain [1][2][3]:

1. AU 0101 App me log in karein aur **Credit Card** par click karein [1][3].
2. **Pay Bill** par click karein [1][3].
3. Jo amount pay karna hai woh select ya enter karein (jaise Total Amount, TAD/MAD ya koi specific amount) aur **Proceed** par click karein [1][2][3].
4. Apna bank account select karein [1][3].
5. MPIN ya OTP se verification karke payment complete karein [2][3].

(Agar aapke paas ABC Biz, ABC Pro ya ABC Flex/Nxt card hai, toh aap ABCL app ke 'Credit Card Services' section me jakar bhi 'Pay Bill' ke zariye payment kar sakte hain [4][5][6].)
```

SOURCES cited:

[1] AU 0101 App FAQs — https://www.au.bank.in/personal-banking/digital-banking/au-0101-mobile-banking-app/faqs (checked 2026-12-07)
```
[CREDIT CARD > How do I pay my Credit Card bill through AU 0101 App?]
### How do I pay my Credit Card bill through AU 0101 App?
Login to AU 0101 App and click on Credit Card.

- Select Pay Bill.
- Enter Total Amount, Enable Auto Pay & Tap on Proceed.
- Select your bank account & pay your Credit Card bill.

### How do I check my Credit Card statement on AU 0101 App?
* Login to AU 0101 App and click on Credit Card.
* Select View Statement and check the unbilled transactions or click on “Monthly” to view statements of previous months.

### How do I block my Credit Card?
* Login to the AU 0101 App and click on Credit Card.
* Select Service Request and click on Block/Unblock Credit Card.
* Select either to block the card temporarily or permanently.
* Under ‘Permanent’, there is an option to select ‘Block with Replacement’, to receive a new Credit Card.

### How do I replace my Credit Card with the help of AU 0101 App?
Login to AU 0101 App and select Credit Card.

- Click on 3-dot menu in the right corner and then on Replace Credit Card.
- Select reason for replacing the card & confirm.

### How can I reset my Credit Card PIN on AU 0101 App?
- Login to AU 0101 App and select Credit Card.
- Select 3-dot menu in the right corner and click Set/Reset PIN
- Enter new 4-digit pin & submit.
```
```
[BILL PAYMENT > How can I pay bills via AU 0101 App?]
### How can I pay bills via AU 0101 App?
**Existing Customers:**
- Login to AU 0101 App
- Click on Bill Pay and select bill category.
- Choose from various billers to pay your bills, enter Details and select your bank A/c no or select your AU Credit Card.
- Confirm Bill Details and proceed to payment.

**Non-AU Small Finance Bank Customers:**
- Open AU 0101 App and click on Bill Pay and select bill category.
- Choose from various billers to pay your bills and enter Details.
- Confirm Bill Details and enter UPI ID to pay from.
- Approve payment collect request on entered UPI ID through the respective UPI App.

### How do I set up automatic bill payments through AU 0101 App?
Automatic Bill Payments can be set by you if you are an existing customer with us holding a Current or Savings Account:
- Login to AU 0101 App and click on Bill Pay.
- Select Bill Category and choose from various billers to pay your bills.
- Post bill payment, click on set up standing instructions.
- Choose the max. amount to be paid every month, date range and click on submit.
- Enter your mPIN to confirm and set up auto bill payment.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries
```
[2] Credit Card Bill Payment – Fast and Secure Online — https://www.au.bank.in/credit-cards-bill-payment (checked 2026-12-07)
```
[Credit Card Bill Payment > Convenient ways to pay your AU Credit Card Bills]
### Convenient ways to pay your AU Credit Card Bills
With the rise in usage of Digital Banking, there are several ways you can make Credit Card bill payments online, it’s simple and easy. If you prefer to pay your bills via offline modes, we have a variety of options for offline payments too.

Pay your AU Credit Card bill by using any of the below channels as per your convenience. We advise you to refrain making payments through other modes and use only bank authorized modes.

### Pay Online via AU 0101
Now pay your AU Credit Card bill online with AU 0101 App / NetBanking

**a.****AU 0101 App**

* Login to AU 0101 App
* Select ‘Credit Card’ and then click on ‘Pay bill’
* Select the amount you wish to pay and click on ‘Proceed’
* Enter OTP for verification

**b.****AU 0101 NetBanking**

* Log in to AU 0101 NetBanking with your Username and Password
* Select Credit Card and then click on ‘Pay Bill’
* Select the amount you wish to pay and click on ‘Proceed’
* Enter OTP for verification

**To download AU 0101 App:** Open  Playstore or  Appstore on your Mobile> In search tab enter ‘AU 0101’> Click on install > Refer above steps to make payment.
```
```
[Credit Card Bill Payment > Customer holding other Bank Savings or Current Account > Bill Payments via Bharat Connect]
### Bill Payments via Bharat Connect
* Visit any other Bank Net/Mobile Banking or your preferred payment App.
* Select AU Bank Credit Card under Bharat Connect Bill payment.
* Add biller by entering Registered Mobile Number and last 4 digit of your AU Credit Card.
* Total Amount Due or Minimum Amount Due will reflect on your Mobile/Desktop screen.
* Choose the amount you wish to pay & enter OTP/MPIN for verification.

### Cash payment at AU branches
* Visit nearest AU Bank Branch
* Fill Cash deposit Slip by entering the AU Credit Card number and amount you wish to pay.
* Submit the Cash deposit slip & Cash at the counter.
* Amount will reflect in your card account within 48 hrs.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries
```
[3] Pay Credit Card Bill Using AU 0101 App Online — https://www.au.bank.in/support/contact-us/retail/credit-card/statement-and-card-or-bill-details-and-payment/how-do-i-pay-my-credit-card-bill-through-au-0101-app (checked 2026-12-07)
```
[]
# How do I pay my Credit Card bill through AU 0101 App?

1) Login to AU 0101 App and click on Credit Card
2) Click on 'Pay Bill' in Credit Card Dashboard
3) Select TAD/MAD or enter any amount & click on Proceed
4) Select your bank account
5) Verify via MPIN

## Was this helpful?

Please do not include any personal details in your comment.

## Couldn’t find what you’re looking for?

### Ask auro

Online

Proceed

### Call us

Wait time: 4 min

Try now

### Email Us

Response time: 2 days

Try now

### Visit your branch

Locate us

### Video call us

Wait time: 5 min

Click here

### WhatsApp us

Wait time: <1 min

Try now

### Raise a complaint

Try now

Banking Services (Toll-Free)

1800 1200 1200
1800 26 66677
1800 313 313

Credit Card Services (Toll-Free)

1800 1200 1500
+91-141 7141100
(Customers Travelling Overseas)

Forex Card (India)

1800 1200 1200
(Toll-Free Number)
1860 1200 1200
(Non-Toll-Free Number)

NRI Banking Services (Calling from overseas phone numbers)

+91 141 7141000
(Non-Toll-Free)
+91 141 6673220
(Non-Toll-Free)

(Forex Cards-Domestic customers Travelling overseas)

+91 141 6133000
 (Non-Toll-Free)

Customer Care

[email protected]

Credit Cards

[email protected]

Premium Credit Cards

[email protected]

Commercial Credit Cards

[email protected]

NRI Services

[email protected]

Investor Relations

[email protected]

Media Queries

[email protected]
```
[4] Apply for ABC Biz Credit Card Online — https://www.au.bank.in/personal-banking/credit-cards/abc-biz-credit-card (checked 2026-12-07)
```
[Frequently Asked Questions (FAQs) > How can I pay my ABC Biz Credit Card bill?]
### How can I pay my ABC Biz Credit Card bill?
Here’s how you can pay your ABC Biz Credit Card bill

On the ABCL app

* Log in to the ABCL app Credit Card Services flow using your mPIN.
* Go to the Account Summary and tap on 'Pay Bill’.
* Review and select your preferred bill amount.
* Choose a payment method and settle your ABC Biz Credit Card bill.

Card bill. For AU Small Finance Bank account holders

1. AU Small Finance Bank account holders can also make payments through the AU 0101 app or NetBanking.
2. Payments can be made using the Autopay facility wherein based on the standing instruction given, funds can be automatically transferred from the cardholder's AU Small Finance Bank account to the cardholder's credit card account on the due date.
3. Payments can also be made via an AU Small Finance Bank cheque. Please submit this at any of our branches. Write the cheque payable to "AU Credit Card Number xxxx xxxx xxxx xxxx" and deposit it at least 3 working days before the due date for timely processing.

### I have not received my monthly credit card statement. What should I do?
Please write to us at creditcard.support@aubank.in or call us at 1800 1200 1500 for assistance. If you wish to know the Outstanding Amount on your Travel Credit Card, you can use our 'AURO' chatbot service on the website (under 'View Card Information'), or log into our NetBanking or Mobile Banking Application.
```
```
[Frequently Asked Questions (FAQs) > How do I enable/disable transaction types on my ABC Biz Credit Card?]
### How do I enable/disable transaction types on my ABC Biz Credit Card?
You can enable/disable transactions on your ABCL Credit Card by following any of the steps below:

* Log in to the ABCL app with your registered mobile number > Credit Card Login > Card Controls
* Visit our website www.aubank.in > Credit Cards section > Credit Card Services > Enable/Disable Transaction Types and follow the steps as briefed.
* Log in to our NetBanking or Mobile Banking application > Visit the 'Manage Limits' section and follow the steps as briefed.
* Call our Customer Care No. 1800 1200 1500 and enable or disable transaction types through the IVR service.

### What are the MCCs that are not eligible for earning Reward Points?
You cannot earn reward points on spends that are mapped under these MCC codes - 5172, 5541, 5542, 5552, 5983, 6513, 5094, 5944, Cash Withdrawals, BBPS C EMI transactions.

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries

### “I have been using AU Bank’s LIT Credit Card since the past 5 years and have loved the experience.”
> Join the tribe of AU card holders

[![

Your browser does not support the video tag.
](https://www.au.bank.in/content/dam/aubank/in/en/common/app-component/you-tube.png)](https://www.au.bank.in/content/dam/aubank/in/en/au-0101/banners/couplevideo.mp4)
```
[5] Apply for ABC Pro Credit Card for Cashback — https://www.au.bank.in/personal-banking/credit-cards/abc-pro-credit-card (checked 2026-12-07)
```
[Frequently Asked Questions (FAQs) > How can I pay my ABC Pro Credit Card bill?]
### How can I pay my ABC Pro Credit Card bill?
Here’s how you can pay your ABC Pro Credit Card bill

On the ABCL app

* Log in to the ABCL app Credit Card Services flow using your mPIN.
* Go to the Account Summary and tap on 'Pay Bill’.
* Review and select your preferred bill amount.
* Choose a payment method and settle your ABC Pro Credit Card bill.

For AU Small Finance Bank account holders

1. AU Small Finance Bank account holders can also make payments through the AU 0101 app or NetBanking.
2. Payments can be made using the Autopay facility wherein based on the standing instruction given, funds can be automatically transferred from the cardholder's AU Small Finance Bank account to the cardholder's credit card account on the due date.
3. Payments can be made using the Autopay facility wherein based on the standing instruction given, funds can be automatically transferred from the cardholder's AU Small Finance Bank account to the cardholder's credit card account on the due date.

### I have not received my monthly credit card statement. What should I do?
Please write to us at creditcard.support@aubank.in or call us at 1800 1200 1500 for assistance. If you wish to know the Outstanding Amount on your Travel Credit Card, you can use our 'AURO' chatbot service on the website (under 'View Card Information'), or log into our NetBanking or Mobile Banking Application.
```
```
[Benefits that match your lifestyle > Contactless Card Usage]
### Contactless Card Usage
Use your Credit Card to make quick,     secure & easy payments by just tapping the card and paying at participating merchants without entering Credit Card PIN for spends up to ₹5,000

### Xpress EMI
Convert transactions into EMIs       effortlessly

### Add-on Cards
Offer your benefits to your loved ones, through our Add-on card offering. What's more? Your Add-on card comes free for lifetime! So, go ahead and avail it

### Comprehensive Protection Cover
Get card liability, air accident and other    travel covers

### Fees and Charges
*Joining**Fee*

* Enjoy the benefits of ABC PRO Credit Card with the joining fee of just ₹999
* Spend ₹15,000 in the first 30 days to get your 1st year fee waived off

*Renewal**Fee*

* Renew your Credit Card at ₹999
* Get a Renewal Fee Waiver on achieving spend of ₹1.5 lac

\*There is a revenue sharing agreement between AU Small Finance Bank and Aditya Birla Capital Limited for the co-brand partnership.

### Eligibility Criteria
*Primary**cardholder**age**group*

* Self Employed: 25 years to 65 years
* Salaried: 21 years to 60 years

*Add-on**cardholder*

* Should be over 18 years

*Resident**Indian*

See all

Try saying something

Fees & charges

Product features

Statement and payment

Lost/stolen/damaged card

General Queries

### Total benefits with your card
See breakup

You pay

₹2,999\*

Your benefits

₹2,000\*

See breakup
```
