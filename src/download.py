"""Download NPCI's bank-level UPI and AutoPay tables, as compiled by Payments Report.

Source: NPCI, compiled by Payments Report (payments.report), CC BY 4.0.

NPCI publishes two monthly tables for customers' banks ("remitter banks"):
  * every UPI payment request: volume, approved %, business decline %, technical decline %
  * AutoPay debits only (NPCI calls them mandate executions): the same four columns

Run:  python src/download.py            (skips files already saved)
      python src/download.py --refresh  (downloads everything again)
"""

from __future__ import annotations

import csv
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://payments.report"
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PAUSE_SECONDS = 0.25  # be polite: about four small files a second
HEADERS = {"User-Agent": "upi-declines-study/1.0 (public data, low rate)"}


def fetch_json(path: str):
    request = urllib.request.Request(BASE + path, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=40) as response:
        return json.load(response)


def bank_slugs() -> list[str]:
    """Every bank that appears in either NPCI table in any month."""
    slugs = {row["slug"] for row in fetch_json("/data/upi/banks.json")["remitter"]}
    panels = fetch_json("/data/extra/mandates.json")["panels"]
    months = next(p for p in panels if p["id"] == "autopay_exec")["meta"]["months"]
    for month in months:
        table = fetch_json(f"/data/extra/t_autopay_exec/{month}.json")
        slugs |= {row["slug"] for row in table["rows"] if row.get("slug")}
        time.sleep(PAUSE_SECONDS)
    return sorted(slugs)


def main(refresh: bool = False) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    out = RAW / "npci_bank_month.csv"
    if out.exists() and not refresh:
        print(f"{out.name} already saved; use --refresh to download again")
        return

    slugs = bank_slugs()
    print(f"{len(slugs)} banks to fetch")
    rows, missing = [], []
    for slug in slugs:
        try:
            bank = fetch_json(f"/data/banks/{slug}.json")
        except urllib.error.HTTPError as error:
            missing.append((slug, error.code))
            continue
        for key, table in (("upi_rem", "all_upi"), ("autopay_exec", "autopay")):
            series = bank["series"].get(key)
            if not series:
                continue
            for values in series["rows"]:
                r = dict(zip(series["cols"], values))
                rows.append([table, r["ym"], slug, bank["name"], bank.get("type"),
                             r["vol"], r["appr"], r["bd"], r["td"]])
        # RBI counts only successful payments, so it is an independent check on NPCI's table.
        rbi = bank["series"].get("rbi_upi")
        if rbi:
            for values in rbi["rows"]:
                r = dict(zip(rbi["cols"], values))
                rows.append(["rbi_success", r["ym"], slug, bank["name"], bank.get("type"),
                             r["remitter_vol"], None, None, None])
        time.sleep(PAUSE_SECONDS)

    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["source_table", "month", "bank_slug", "bank_name", "bank_type",
                         "requests", "approved_pct", "business_decline_pct",
                         "technical_decline_pct"])
        writer.writerows(sorted(rows, key=lambda r: (r[0], r[1], r[2])))
    print(f"saved {len(rows)} rows to {out}")
    if missing:
        print("no bank page for:", missing)


if __name__ == "__main__":
    main(refresh="--refresh" in sys.argv)
