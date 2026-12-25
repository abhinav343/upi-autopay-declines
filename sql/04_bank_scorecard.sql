-- How each bank looks in the latest month, before and after AutoPay is taken out.

create or replace table bank_scorecard as
with latest as (
    select * from split where month = getvariable('to_month')
),
a_year_ago as (
    select * from split where month = getvariable('to_month') - interval 1 year
)
select
    l.bank_name,
    l.all_requests / 1e6                                              as requests_mn,
    100 * l.all_declines     / l.all_requests                         as all_rate,
    100 * l.autopay_declines / l.autopay_requests                     as autopay_rate,
    100 * l.other_declines   / l.other_requests                       as other_rate,
    100 * l.autopay_declines / l.all_declines                         as autopay_share_of_declines,
    rank() over (order by l.all_declines   / l.all_requests   desc)   as worst_rank_all,
    rank() over (order by l.other_declines / l.other_requests desc)   as worst_rank_other,
    100 * l.other_declines / l.other_requests
      - 100 * y.other_declines / y.other_requests                     as other_rate_change_1y
from latest l
left join a_year_ago y using (bank_slug)
order by l.all_requests desc;
