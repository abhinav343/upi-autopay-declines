"""Checks on the arithmetic and on the claims made in the README."""

import pandas as pd
import pytest

import run


@pytest.fixture(scope="module")
def con():
    return run.connect()


@pytest.fixture(scope="module")
def split(con):
    s = con.sql("select * from split").df()
    s["month"] = pd.to_datetime(s.month)
    return s


def test_one_row_per_bank_month(split):
    assert not split.duplicated(["month", "bank_slug"]).any()


def test_split_adds_back_to_the_total(split):
    assert (split.autopay_requests + split.other_requests - split.all_requests).abs().max() < 1
    assert (split.autopay_declines + split.other_declines - split.all_declines).abs().max() < 1


def test_no_bank_has_more_autopay_declines_than_declines(con):
    problems, tested = con.sql(
        "select problems, tested from checks where check_name like 'AutoPay declines%'").fetchone()
    assert tested > 2000 and problems == 0


def test_parts_of_the_change_add_up_exactly(con):
    w = con.sql("select * from what_changed").df().iloc[0]
    parts = w.autopay_bigger_share + w.autopay_failed_more + w.other_payments_failed_more
    assert parts == pytest.approx(w.total_change, abs=1e-9)
    assert w.total_change == pytest.approx(w.rate_after - w.rate_before, abs=1e-9)


def test_bank_mix_parts_add_up_exactly(con):
    b = con.sql("select * from bank_mix").df().iloc[0]
    assert b.moved_between_banks + b.changed_within_banks == pytest.approx(b.change_other_rate, abs=1e-9)


def test_the_change_formula_on_numbers_worked_out_by_hand():
    # 10% share failing half the time, 90% failing 5%: 9.5%.  Then 20% share: 14%.
    s0, s1, a, o = 0.10, 0.20, 50.0, 5.0
    assert (s1 - s0) * (a - o) == pytest.approx((s1 * a + (1 - s1) * o) - (s0 * a + (1 - s0) * o))


def test_headline_numbers(con):
    m = con.sql("select * from monthly").df().set_index("month")
    assert m.all_rate["2023-11-01"] == pytest.approx(4.64, abs=0.01)
    assert m.all_rate["2026-11-01"] == pytest.approx(11.24, abs=0.01)
    assert m.other_rate["2023-11-01"] == pytest.approx(4.26, abs=0.01)
    assert m.other_rate["2026-11-01"] == pytest.approx(3.97, abs=0.01)
    assert m.coverage_pct.min() > 90


def test_matches_npci_published_autopay_table(con):
    # Read from NPCI's own AutoPay page for November 2026.
    row = con.sql("""select requests, business_decline_pct from bank_month
        where source_table = 'autopay' and month = date '2026-11-01'
          and bank_slug = 'state-bank-of-india'""").fetchone()
    assert row[0] / 1e6 == pytest.approx(625.22, abs=0.01) and row[1] == 71.66


def test_slope_recovers_a_known_answer():
    import numpy as np
    rng = np.random.default_rng(0)
    d = pd.DataFrame({"bank": "x", "autopay": rng.normal(0, 5, 400),
                      "other_requests": rng.normal(0, 50, 400), "size": 1000.0})
    d["all"] = 1.0 * d.autopay + 0.04 * d.other_requests + rng.normal(0, 0.1, 400)
    assert run.slope(d) == pytest.approx(1.0, abs=0.01)


@pytest.mark.parametrize("approved, failed, low, high", [
    (100, 0, 1.0, 1.0),        # nothing failed
    (100, 300, 0.25, 1.0),     # every success could be a fourth try
    (100, 700, 0.125, 0.5),    # 400 failures left over make at least 100 failed debits
])
def test_retry_bounds(approved, failed, low, high):
    assert run.retry_bounds(approved, failed) == pytest.approx((low, high))


def test_power_bi_files_match_the_analysis(tmp_path, split, con):
    run.export_powerbi(split, tmp_path)
    fact = pd.read_csv(tmp_path / "fact_declines.csv")
    nov = fact[fact.month == "2026-11-01"]
    rate = 100 * nov.business_declines.sum() / nov.requests.sum()
    assert rate == pytest.approx(con.sql("select last(all_rate order by month) from monthly").fetchone()[0], abs=1e-4)
    banks = pd.read_csv(tmp_path / "dim_bank.csv")
    assert set(fact.bank_slug) == set(banks.bank_slug) and banks.bank_slug.is_unique
