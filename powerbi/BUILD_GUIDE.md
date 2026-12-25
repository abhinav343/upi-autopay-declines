# Build the Power BI report

Time: about two hours the first time. You need Power BI Desktop (free, Microsoft Store). No account is
needed to build and save the file.

The measures below were written from the SQL and have not been run in Power BI. The table at the end
gives the answers they should produce, so check each one as you go.

## 1. Load

Get data > Text/CSV, and load these from `powerbi/data`:

| File | What it is |
|---|---|
| `fact_declines.csv` | one row per bank, month and payment type (AutoPay or Everything else) |
| `dim_bank.csv` | bank names |
| `dim_month.csv` | calendar |

In Power Query, set both `month` columns to **Date** and the two count columns to **Whole number**.

## 2. Relate

In Model view, drag:

- `dim_bank[bank_slug]` to `fact_declines[bank_slug]`
- `dim_month[month]` to `fact_declines[month]`

Both should be one-to-many with a single filter direction. This shape is called a **star schema**: one table
of events in the middle and lookup tables around it. Hide the key columns in the fact table so people
filter from the lookup tables. Sort `month_name` by `month_number`.

## 3. Measures

```DAX
Requests = SUM ( fact_declines[requests] )

Declines = SUM ( fact_declines[business_declines] )

Decline rate = DIVIDE ( [Declines], [Requests] )

Decline rate without AutoPay =
CALCULATE ( [Decline rate], fact_declines[payment_type] = "Everything else" )

AutoPay decline rate =
CALCULATE ( [Decline rate], fact_declines[payment_type] = "AutoPay" )

AutoPay share of requests =
DIVIDE ( CALCULATE ( [Requests], fact_declines[payment_type] = "AutoPay" ), [Requests] )

AutoPay share of declines =
DIVIDE ( CALCULATE ( [Declines], fact_declines[payment_type] = "AutoPay" ), [Declines] )

Without AutoPay, change in a year =
VAR ThisMonth = MAX ( dim_month[month] )
VAR Now =
    CALCULATE ( [Decline rate without AutoPay], dim_month[month] = ThisMonth )
VAR YearAgo =
    CALCULATE (
        [Decline rate without AutoPay],
        REMOVEFILTERS ( dim_month ),
        dim_month[month] = EDATE ( ThisMonth, -12 )
    )
RETURN
    IF ( NOT ISBLANK ( Now ) && NOT ISBLANK ( YearAgo ), Now - YearAgo )
```

Format the rates and shares as percentages with one decimal.

`DIVIDE` matters: averaging the banks' percentages would count a small bank as much as SBI.

## 4. Pages

1. **The story.** Line chart: `dim_month[month]` on the x axis, `Decline rate` and
   `Decline rate without AutoPay` as two lines. Three cards for the latest month. A bank slicer.
2. **The banks.** Table of banks with all rates and the yearly change, sorted by the change. Conditional
   formatting on the change column only.
3. **How it works.** A text box with the source, the definition of a business decline and the limits
   from the README.

Turn on Edit interactions so the bank slicer changes the lines but not the bank table.

## 5. Check your answers

Set the month to November 2026 with all banks selected:

| Measure | Expected |
|---|---|
| Requests | 26,431 million |
| Decline rate | 11.2% |
| Decline rate without AutoPay | 4.0% |
| AutoPay decline rate | 76.7% |
| AutoPay share of requests | 10.0% |
| AutoPay share of declines | 68.2% |
| State Bank of India, decline rate without AutoPay | 3.8% |
| Jio Payments Bank, change in a year without AutoPay | +3.5 points |

Save as `powerbi/upi_declines.pbix`.
