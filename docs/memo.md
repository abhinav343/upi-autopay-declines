# Memo: report AutoPay declines separately

**To:** a payments product head at a bank or UPI app
**Decision:** split the decline rate into AutoPay and everything else before setting targets on it

**What the published number says.** Business declines went from 4.6% of UPI requests in November 2023 to
11.2% in November 2026.

**What is underneath.** AutoPay debits grew from 0.9% to 10% of requests, and 77% of them are now declined.
Without them the rate went from 4.3% to 4.0%. AutoPay accounts for all of the 6.6-point rise.

**Why it changes what you do.** A team told to "bring the decline rate down" would look at PINs, limits
and app screens. None of those touch an automatic debit.

**What I would do**

1. Report two numbers every month: decline rate without AutoPay, and AutoPay success per debit due.
2. Get the decline reasons for AutoPay from internal logs. The public data has none. If low balance
   leads, test moving the debit date closer to payday, or a reminder the day before.
3. Look separately at banks whose rate rose without AutoPay in the last year: Jio Payments Bank (+3.5
   points), Indian Bank (+1.2) and Bank of Baroda (+1.1).

**What could make this wrong.** The table counts attempts, and one missed instalment can be tried four
times. So 77% declined does not mean 77% of instalments fail. The final failure rate could be
anywhere from 10% to 78%. Only a bank's own data can settle that, which is why step 1 comes first.
