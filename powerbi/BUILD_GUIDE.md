# The Power BI report

![First page of the report](images/story.jpg)

**To open it:** double-click `upi_declines.pbip` in Power BI Desktop (free, Windows) and select **Refresh now**. If it asks how to
connect, choose **Anonymous**. The data comes from this repository, so no login is needed.

The report is saved as text files, so changes show up in git like any other code. The rest of this page explains how to
build the same report from scratch.

Allow about two hours the first time. No account is needed to build and save the file. The table at the end gives
the answers to check against.

## 1. Load

Get data > Text/CSV, and load these from `powerbi/data`:

| File | What it is |
|---|---|
| `fact_declines.csv` | one row per bank, month and payment type (AutoPay or Everything else) |
| `dim_bank.csv` | bank names |
| `dim_month.csv` | calendar |

In Power Query, set both `month` columns to **Date** and the two count columns to **Whole number**.

Then add two things:

- in `dim_month`, a true/false column `is_latest`: `[month] = List.Max(Typed[month])`, where `Typed` is the step before it
- a small table `Causes` (Home > Enter data) with columns `cause` and `order`: AutoPay grew, 1; AutoPay failed more, 2;
  Everything else, 3. Sort `cause` by `order`.

## 2. Relate

In Model view, drag:

- `dim_bank[bank_slug]` to `fact_declines[bank_slug]`
- `dim_month[month]` to `fact_declines[month]`

Both should be one-to-many with a single filter direction. This shape is called a **star schema**: one table
of events in the middle and lookup tables around it. Hide the key columns in the fact table so people
filter from the lookup tables. Sort `month_name` by `month_number`.

## 3. Measures

Put these in an empty table called `Key measures` (Power BI does not allow the name `Measures`). A measure can't share a name with a column in its own table, and
keeping them apart avoids that.

```DAX
Total requests = SUM ( fact_declines[requests] )

Total declines = SUM ( fact_declines[business_declines] )

Requests (million) = [Total requests] / 1000000

Decline rate = DIVIDE ( [Total declines], [Total requests] )

Decline rate without AutoPay =
CALCULATE ( [Decline rate], fact_declines[payment_type] = "Everything else" )

AutoPay decline rate = CALCULATE ( [Decline rate], fact_declines[payment_type] = "AutoPay" )

AutoPay share of requests =
DIVIDE ( CALCULATE ( [Total requests], fact_declines[payment_type] = "AutoPay" ), [Total requests] )

AutoPay share of declines =
DIVIDE ( CALCULATE ( [Total declines], fact_declines[payment_type] = "AutoPay" ), [Total declines] )

Change in a year without AutoPay (points) =
VAR ThisMonth = MAX ( dim_month[month] )
VAR RateNow =
    CALCULATE ( [Decline rate without AutoPay], dim_month[month] = ThisMonth )
VAR RateYearAgo =
    CALCULATE (
        [Decline rate without AutoPay],
        REMOVEFILTERS ( dim_month ),
        dim_month[month] = EDATE ( ThisMonth, -12 )
    )
RETURN
    IF ( NOT ISBLANK ( RateNow ) && NOT ISBLANK ( RateYearAgo ), 100 * ( RateNow - RateYearAgo ) )

Points added since Nov 2023 =
VAR FromMonth = DATE ( 2023, 11, 1 )
VAR ToMonth = MAXX ( ALL ( dim_month ), dim_month[month] )
VAR ShareBefore = CALCULATE ( [AutoPay share of requests], REMOVEFILTERS ( dim_month ), dim_month[month] = FromMonth )
VAR ShareAfter = CALCULATE ( [AutoPay share of requests], REMOVEFILTERS ( dim_month ), dim_month[month] = ToMonth )
VAR AutoBefore = CALCULATE ( [AutoPay decline rate], REMOVEFILTERS ( dim_month ), dim_month[month] = FromMonth )
VAR AutoAfter = CALCULATE ( [AutoPay decline rate], REMOVEFILTERS ( dim_month ), dim_month[month] = ToMonth )
VAR OtherBefore = CALCULATE ( [Decline rate without AutoPay], REMOVEFILTERS ( dim_month ), dim_month[month] = FromMonth )
VAR OtherAfter = CALCULATE ( [Decline rate without AutoPay], REMOVEFILTERS ( dim_month ), dim_month[month] = ToMonth )
VAR BiggerShare = ( ShareAfter - ShareBefore ) * ( AutoBefore + AutoAfter - OtherBefore - OtherAfter ) / 2
VAR FailedMore = ( AutoAfter - AutoBefore ) * ( ShareBefore + ShareAfter ) / 2
VAR EverythingElse = ( OtherAfter - OtherBefore ) * ( 1 - ( ShareBefore + ShareAfter ) / 2 )
RETURN
    IF (
        NOT ISBLANK ( ShareBefore ) && NOT ISBLANK ( ShareAfter ),
        100
            * SUMX (
                VALUES ( Causes[order] ),
                SWITCH ( Causes[order], 1, BiggerShare, 2, FailedMore, 3, EverythingElse )
            )
    )
```

Format the rates and shares as percentages with one decimal. `Points added since Nov 2023` is the same exact split as
`sql/03_what_changed.sql`.

`DIVIDE` matters: averaging the banks' percentages would count a small bank as much as SBI.

## 4. Pages

1. **The story.** Line chart: `dim_month[month]` on the x axis, `Decline rate` and
   `Decline rate without AutoPay` as two lines. Five cards filtered to `is_latest`. A bar chart of
   `Points added since Nov 2023` by `Causes[cause]`. A bank slicer.
2. **The banks.** Table of banks with all rates and the yearly change, sorted by the change and filtered to
   `is_latest`.
3. **How it works.** A text box with the source, the definition of a business decline and the limits
   from the README.

## 5. Check your answers

For November 2026 with all banks selected:

| Measure | Expected |
|---|---|
| Requests | 26,431 million |
| Decline rate | 11.2% |
| Decline rate without AutoPay | 4.0% |
| AutoPay decline rate | 76.7% |
| AutoPay share of requests | 10.0% |
| AutoPay share of declines | 68.2% |
| Points added since Nov 2023 | +5.26, +1.61 and −0.27 |
| State Bank of India, decline rate without AutoPay | 3.8% |
| Jio Payments Bank, change in a year without AutoPay | +3.5 points |

