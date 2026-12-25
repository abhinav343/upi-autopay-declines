# Why UPI's decline rate doubled

**[See the interactive page](https://abhinav343.github.io/upi-autopay-declines/)** · [One-page memo](docs/memo.md)

Banks now decline about 1 in 9 UPI requests for business reasons, up from 1 in 22 three years ago.
That sounds like UPI is getting worse for the people who use it. Is it?

**Not for payments people make themselves.** The rise comes from AutoPay: the automatic debits
for subscriptions, loan instalments and SIPs. Take those out and the rate went from 4.3% to 4.0%.

| Share of requests declined | Nov 2023 | Nov 2026 |
|---|---|---|
| All UPI requests (what NPCI's table shows) | 4.6% | 11.2% |
| AutoPay debits only | 47.1% | 76.7% |
| **Everything except AutoPay** | **4.3%** | **4.0%** |

AutoPay is 10% of requests and 68% of declines.

## What pushed the rate up

The rate rose 6.60 points. Split exactly:

| Cause | Points |
|---|---|
| AutoPay became a bigger share of requests | +5.26 |
| AutoPay debits failed more often | +1.61 |
| Everything else | −0.27 |

The other obvious suspect, payments moving to banks that decline more, turned out to be small
(+0.14 points on non-AutoPay payments).

## Why it matters

In the last year the published decline rate rose at all 40 banks that can be compared. Without AutoPay it
rose at 15. A bank reading only the published number could spend its time on PIN screens and limits
when the extra declines are automatic debits. The banks that did get worse, Jio Payments Bank,
Indian Bank and Bank of Baroda, are hard to spot in the published figure.

![Power BI table of banks, sorted by yearly change without AutoPay](powerbi/images/banks.jpg)

## Is AutoPay really inside the main table?

Everything depends on that, and I couldn't find NPCI saying so. Four checks:

- AutoPay declines never exceed total declines, in 2,321 bank-months.
- When a bank's AutoPay declines rise by 1, its total rises by 1.02 (95% interval 0.97 to 1.09).
- Giving each bank another bank's AutoPay numbers drops that to 0.63 and makes 6.7% of rows impossible.
- RBI's separate count of successful payments is within 1% of NPCI's approved payments, so the main
  table's request count does include failures.

I had already seen the totals when I wrote these, so they are checks, not predictions.

## Limits

- The table counts **attempts**. NPCI allows one attempt and three retries, so one missed instalment can count
  four times. The share of separate debits that finally succeed could be anywhere from 22% to 90%.
- NPCI doesn't publish reasons by bank, so I can't say why debits fail.
- In 56 bank-months the AutoPay table shows more *technical* failures than the main table. NPCI seems to
  sort those differently. I only use business declines.
- Only banks in both of NPCI's top-50 tables are used: 91% to 99% of the listed volume.
- One blank cell (IndusInd Bank, May 2025) is filled from the other two percentages.

## Run it

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src/run.py          # results in data/results
python src/build_site.py   # data for site/index.html
pytest
```

The data is already in `data/raw`. `python src/download.py --refresh` fetches it again.

| Folder | What is there |
|---|---|
| `sql/` | the analysis, in five short files |
| `src/run.py` | runs the SQL and the checks |
| `site/` | the interactive page |
| `powerbi/` | a [Power BI report](powerbi/BUILD_GUIDE.md) on a star schema, saved as text files |

## Data

NPCI's monthly bank tables and RBI's bank-wise UPI counts, compiled by
[Payments Report](https://payments.report) under CC BY 4.0. Not affiliated with NPCI, RBI or any bank.
