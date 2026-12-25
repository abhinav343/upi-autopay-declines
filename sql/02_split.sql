-- Take AutoPay debits out of the main table, bank by bank.
-- A bank-month is used only if NPCI lists the bank in BOTH tables that month.

create or replace table split as
select
    u.month,
    u.bank_slug,
    u.bank_name,
    u.requests                                   as all_requests,
    u.approved                                   as all_approved,
    u.business_declines                          as all_declines,
    a.requests                                   as autopay_requests,
    a.approved                                   as autopay_approved,
    a.business_declines                          as autopay_declines,
    u.requests - a.requests                      as other_requests,
    u.business_declines - a.business_declines    as other_declines,
    u.technical_declines                         as all_technical,
    a.technical_declines                         as autopay_technical,
    u.rounding_error + a.rounding_error          as rounding_error
from bank_month u
join bank_month a
  on  a.source_table = 'autopay'
  and a.month        = u.month
  and a.bank_slug    = u.bank_slug
where u.source_table = 'all_upi'
  and u.month >= date '2022-01-01';

-- Monthly picture: rates are total declines over total requests, so big banks count for more.
create or replace table monthly as
select
    s.month,
    count(*)                                                    as banks,
    sum(all_requests)                                           as all_requests,
    sum(autopay_requests)                                       as autopay_requests,
    sum(all_declines)                                           as all_declines,
    sum(autopay_declines)                                       as autopay_declines,
    sum(other_declines)                                         as other_declines,
    100 * sum(all_declines)     / sum(all_requests)             as all_rate,
    100 * sum(autopay_declines) / sum(autopay_requests)         as autopay_rate,
    100 * sum(other_declines)   / sum(other_requests)           as other_rate,
    100 * sum(autopay_requests) / sum(all_requests)             as autopay_share_of_requests,
    100 * sum(autopay_declines) / sum(all_declines)             as autopay_share_of_declines,
    100 * sum(all_requests) / any_value(t.total)                as coverage_pct
from split s
join (select month, sum(requests) as total
      from bank_month where source_table = 'all_upi' group by month) t using (month)
group by s.month
order by s.month;
