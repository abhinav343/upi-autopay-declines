# Problem statement

**Who has the problem.** Anyone who watches UPI decline rates: a bank's payments team, a payment
app, or a journalist. NPCI's bank tables show business declines at the top banks rising from under
5% of requests in 2023 to over 11% in late 2026. A business decline is a "no" for a reason such as
low balance, a wrong PIN or a limit.

**The question.** Did paying by UPI get worse for people, or did something else change?

**Why it matters.** The two answers need different fixes. If people's own payments fail more often,
a bank should look at PIN entry, limits and risk rules. If automatic debits are behind it, the
place to look is how often merchants and lenders try to collect, and from whom.

**The idea tested.** NPCI publishes a separate table for AutoPay debits (subscriptions, loan
instalments, SIPs). If those debits are counted inside the main table, they can be taken out, bank
by bank and month by month, to see what is left.

## What would prove the idea wrong

The method only works if AutoPay debits really are inside the main table. I couldn't
find NPCI saying so, so it has to be tested:

1. No bank may ever have more AutoPay declines than total declines, beyond rounding.
2. When a bank's AutoPay declines rise by 1, its total declines should rise by about 1.
3. Pairing banks with another bank's AutoPay numbers should break tests 1 and 2.
4. RBI's separate count of successful payments should match NPCI's approved payments, which shows
   that the main table's request count includes the failures.

I looked at the totals before writing these tests, so they are checks on a pattern I had already
seen, not predictions made in advance.
