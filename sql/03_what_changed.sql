-- Split the change in the overall decline rate into parts that add up exactly.
--
--   overall rate = share * autopay_rate + (1 - share) * other_rate
--
-- Using the average of the two months as the weight leaves nothing unexplained:
--   AutoPay became a bigger share   = change in share        * (avg autopay_rate - avg other_rate)
--   AutoPay debits failed more      = change in autopay_rate * avg share
--   Other payments failed more      = change in other_rate   * (1 - avg share)

create or replace table what_changed as
with ends as (
    select
        max(case when month = getvariable('from_month') then autopay_share_of_requests / 100 end) as s0,
        max(case when month = getvariable('to_month')   then autopay_share_of_requests / 100 end) as s1,
        max(case when month = getvariable('from_month') then autopay_rate end) as a0,
        max(case when month = getvariable('to_month')   then autopay_rate end) as a1,
        max(case when month = getvariable('from_month') then other_rate end)   as o0,
        max(case when month = getvariable('to_month')   then other_rate end)   as o1,
        max(case when month = getvariable('from_month') then all_rate end)     as r0,
        max(case when month = getvariable('to_month')   then all_rate end)     as r1
    from monthly
)
select
    r0                                               as rate_before,
    r1                                               as rate_after,
    r1 - r0                                          as total_change,
    (s1 - s0) * ((a0 + a1) / 2 - (o0 + o1) / 2)      as autopay_bigger_share,
    (a1 - a0) * (s0 + s1) / 2                        as autopay_failed_more,
    (o1 - o0) * (1 - (s0 + s1) / 2)                  as other_payments_failed_more
from ends;

-- The first idea was that payments moved toward banks that decline more.
-- Same method, bank by bank, for payments that are not AutoPay, on banks present in both months.
create or replace table bank_mix as
with b as (
    select
        x.bank_slug,
        x.other_requests / sum(x.other_requests) over ()     as w0,
        y.other_requests / sum(y.other_requests) over ()     as w1,
        100 * x.other_declines / x.other_requests            as r0,
        100 * y.other_declines / y.other_requests            as r1
    from split x
    join split y using (bank_slug)
    where x.month = getvariable('from_month')
      and y.month = getvariable('to_month')
)
select
    count(*)                                 as banks_in_both,
    sum(w1 * r1) - sum(w0 * r0)              as change_other_rate,
    sum((w1 - w0) * (r0 + r1) / 2)           as moved_between_banks,
    sum((r1 - r0) * (w0 + w1) / 2)           as changed_within_banks
from b;
