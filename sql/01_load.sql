-- One clean row per bank per month, with counts worked out from NPCI's percentages.
-- "requests" counts every attempt, so one instalment tried four times counts four times.

create or replace table bank_month as
with raw as (
    select * replace (
        -- One cell is blank at source (IndusInd Bank, AutoPay, May 2025). The three percentages
        -- add to 100, so it is filled with what is left over.
        coalesce(business_decline_pct, 100 - approved_pct - technical_decline_pct)
            as business_decline_pct
    )
    from read_csv(
        'data/raw/npci_bank_month.csv',
        header = true,
        types = {'requests': 'DOUBLE', 'month': 'VARCHAR'}
    )
)
select
    source_table,
    cast(month || '-01' as date)                as month,
    bank_slug,
    bank_name,
    requests,
    approved_pct,
    business_decline_pct,
    technical_decline_pct,
    requests * approved_pct          / 100.0    as approved,
    requests * business_decline_pct  / 100.0    as business_declines,
    requests * technical_decline_pct / 100.0    as technical_declines,
    -- NPCI prints percentages to two decimals, so a count can be off by this much
    requests * 0.005 / 100.0                    as rounding_error
from raw
where source_table in ('all_upi', 'autopay');

create or replace table rbi_success as
select cast(month || '-01' as date) as month, bank_slug, requests as successful_payments
from read_csv('data/raw/npci_bank_month.csv', header = true,
              types = {'requests': 'DOUBLE', 'month': 'VARCHAR'})
where source_table = 'rbi_success';
