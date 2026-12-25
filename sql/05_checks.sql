-- Tests of the one assumption everything rests on: AutoPay debits are inside the main table.
-- Each row says what was tested, what was found, and whether it passed.

create or replace table checks as
select 'AutoPay declines never exceed all declines' as check_name,
       count(*) filter (autopay_declines > all_declines + rounding_error) as problems,
       count(*) as tested
from split
union all
select 'AutoPay approvals never exceed all approvals',
       count(*) filter (autopay_approved > all_approved + rounding_error), count(*)
from split
union all
select 'AutoPay technical failures never exceed all technical failures',
       count(*) filter (autopay_technical > all_technical + rounding_error), count(*)
from split
union all
select 'Main table percentages add to 100',
       count(*) filter (abs(approved_pct + business_decline_pct + technical_decline_pct - 100) > 0.05),
       count(*)
from bank_month where source_table = 'all_upi' and month >= date '2022-01-01'
union all
select 'AutoPay table percentages add to 100',
       count(*) filter (abs(approved_pct + business_decline_pct + technical_decline_pct - 100) > 0.05),
       count(*)
from bank_month where source_table = 'autopay';

-- RBI counts successful payments separately. If NPCI's "requests" include failures,
-- NPCI requests x approved % should land on RBI's number.
create or replace table rbi_check as
select
    b.month,
    count(*)                                        as banks,
    sum(b.approved)                                 as npci_approved,
    sum(r.successful_payments)                      as rbi_successful,
    sum(r.successful_payments) / sum(b.approved)    as rbi_over_npci
from bank_month b
join rbi_success r using (month, bank_slug)
where b.source_table = 'all_upi'
group by b.month
order by b.month;
