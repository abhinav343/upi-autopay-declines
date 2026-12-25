"""Run the SQL files in order, stress-test the key assumption, and save the results.

Run:  python src/run.py
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "results"
FROM_MONTH, TO_MONTH = "2023-11-01", "2026-11-01"  # the same month, three years apart


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute(f"set file_search_path = '{ROOT.as_posix()}'")
    con.execute(f"set variable from_month = date '{FROM_MONTH}'")
    con.execute(f"set variable to_month = date '{TO_MONTH}'")
    for path in sorted((ROOT / "sql").glob("*.sql")):
        con.execute(path.read_text(encoding="utf-8"))
    return con


def monthly_changes(split: pd.DataFrame) -> pd.DataFrame:
    """Month-to-month change in each bank's declines, skipping gaps in the record."""
    s = split.sort_values(["bank_slug", "month"]).copy()
    s["n"] = s.month.dt.year * 12 + s.month.dt.month
    g = s.groupby("bank_slug")
    d = pd.DataFrame({
        "bank": s.bank_slug,
        "all": g.all_declines.diff(),
        "autopay": g.autopay_declines.diff(),
        "other_requests": g.other_requests.diff(),
        "size": s.all_requests,
        "gap": g.n.diff(),
    })
    return d[d.gap == 1].drop(columns="gap")


def slope(d: pd.DataFrame) -> float:
    """If AutoPay declines rise by 1, how much do all declines rise?

    Regression in changes, holding the change in other requests fixed. Weighted by
    1/size because big banks have bigger swings.
    """
    w = 1 / np.sqrt(d["size"].to_numpy())
    x = np.column_stack([d.autopay, d.other_requests, np.ones(len(d))]) * w[:, None]
    return float(np.linalg.lstsq(x, d["all"].to_numpy() * w, rcond=None)[0][0])


def slope_interval(d: pd.DataFrame, draws: int = 1000, seed: int = 7) -> tuple[float, float]:
    """95% interval from resampling whole banks, since months within a bank are related."""
    rng = np.random.default_rng(seed)
    groups = [g for _, g in d.groupby("bank")]
    values = [slope(pd.concat([groups[i] for i in rng.integers(0, len(groups), len(groups))]))
              for _ in range(draws)]
    return tuple(float(v) for v in np.percentile(values, [2.5, 97.5]))


def placebo(split: pd.DataFrame, draws: int = 200, seed: int = 7) -> dict:
    """Give each bank the AutoPay numbers of another bank of similar size.

    The other bank's declines are scaled to this bank's size, so only the pairing is wrong.
    If the real tests pass just because every series trends upward, these would pass too.
    """
    rng = np.random.default_rng(seed)
    size = split.groupby("bank_slug").all_requests.mean().sort_values()
    order = size.index.to_numpy()
    slopes, broken = [], []
    for _ in range(draws):
        shift = rng.integers(1, 4, len(order)) * rng.choice([-1, 1], len(order))
        partner = {b: order[int(np.clip(i + s, 0, len(order) - 1))]
                   for i, (b, s) in enumerate(zip(order, shift))}
        s = split[["month", "bank_slug", "all_declines", "all_requests", "other_requests",
                   "rounding_error"]].copy()
        s["partner"] = s.bank_slug.map(partner)
        s = s[s.partner != s.bank_slug]
        p = split[["month", "bank_slug", "autopay_declines", "all_requests"]].rename(
            columns={"bank_slug": "partner", "all_requests": "partner_size"})
        s = s.merge(p, on=["month", "partner"])
        s["autopay_declines"] *= s.all_requests / s.partner_size
        broken.append((s.autopay_declines > s.all_declines + s.rounding_error).mean())
        slopes.append(slope(monthly_changes(s)))
    return {"slope_mean": float(np.mean(slopes)),
            "slope_highest": float(np.max(slopes)),
            "share_impossible_pct": float(100 * np.mean(broken))}


def retry_bounds(approved: float, failed: float, max_attempts: int = 4) -> tuple[float, float]:
    """Lowest and highest share of separate debits that could have ended in success.

    NPCI allows one attempt and three retries, and its table counts attempts. The low end
    assumes nobody retried. The high end packs as many failures as allowed behind successes.
    """
    low = approved / (approved + failed)
    left_over = max(0.0, failed - (max_attempts - 1) * approved)
    high = approved / (approved + left_over / max_attempts)
    return low, high


def export_powerbi(split: pd.DataFrame, folder: Path) -> None:
    """Star schema for Power BI: one fact table, two lookup tables."""
    folder.mkdir(parents=True, exist_ok=True)
    keys = ["month", "bank_slug"]
    autopay = split[keys].assign(
        payment_type="AutoPay", requests=split.autopay_requests,
        business_declines=split.autopay_declines)
    other = split[keys].assign(
        payment_type="Everything else", requests=split.other_requests,
        business_declines=split.other_declines)
    fact = pd.concat([autopay, other]).sort_values(keys + ["payment_type"])
    for column in ("requests", "business_declines"):
        fact[column] = fact[column].round().astype("int64")
    fact["month"] = fact.month.dt.strftime("%Y-%m-%d")
    fact.to_csv(folder / "fact_declines.csv", index=False)

    latest = split.sort_values("month").groupby("bank_slug").tail(1)
    (latest[["bank_slug", "bank_name"]].sort_values("bank_name")
     .to_csv(folder / "dim_bank.csv", index=False))
    months = pd.DataFrame({"month": pd.date_range(split.month.min(), split.month.max(), freq="MS")})
    months["year"] = months.month.dt.year
    months["month_name"] = months.month.dt.strftime("%b")
    months["month_number"] = months.month.dt.month
    months["month"] = months.month.dt.strftime("%Y-%m-%d")
    months.to_csv(folder / "dim_month.csv", index=False)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    con = connect()
    table = lambda name: con.sql(f"select * from {name}").df()
    split, monthly = table("split"), table("monthly")
    split["month"] = pd.to_datetime(split.month)

    changes = monthly_changes(split)
    low, high = slope_interval(changes)
    last = monthly.iloc[-1]
    failed = last.autopay_requests - split[split.month == TO_MONTH].autopay_approved.sum()
    bounds = retry_bounds(split[split.month == TO_MONTH].autopay_approved.sum(), failed)
    evidence = {
        "slope": slope(changes), "slope_low": low, "slope_high": high,
        "slope_rows": len(changes), "slope_banks": int(changes.bank.nunique()),
        "placebo": placebo(split),
        "autopay_success_per_debit_low": bounds[0], "autopay_success_per_debit_high": bounds[1],
    }

    for name in ("monthly", "what_changed", "bank_mix", "bank_scorecard", "checks", "rbi_check"):
        table(name).to_csv(OUT / f"{name}.csv", index=False, float_format="%.6g")
    split.to_csv(OUT / "split.csv", index=False, float_format="%.10g")
    (OUT / "evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")

    export_powerbi(split, ROOT / "powerbi" / "data")

    pd.set_option("display.width", 200, "display.max_columns", 30)
    print(monthly.iloc[[0, 22, 34, 46, -1]].T.to_string())
    for name in ("what_changed", "bank_mix", "checks"):
        print(f"\n{name}\n", table(name).T.to_string() if name != "checks" else table(name).to_string())
    print("\nbank_scorecard\n", table("bank_scorecard").round(2).to_string())
    print("\nRBI/NPCI ratio range", table("rbi_check").rbi_over_npci.min(), table("rbi_check").rbi_over_npci.max())
    print("\nevidence\n", json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
