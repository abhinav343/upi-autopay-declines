"""Turn the saved results into the small data file the web page reads."""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "data" / "results"


def main() -> None:
    monthly = pd.read_csv(RESULTS / "monthly.csv")
    split = pd.read_csv(RESULTS / "split.csv")
    card = pd.read_csv(RESULTS / "bank_scorecard.csv")
    changed = pd.read_csv(RESULTS / "what_changed.csv").iloc[0].round(3).to_dict()
    evidence = json.loads((RESULTS / "evidence.json").read_text(encoding="utf-8"))

    def series(frame):
        return {
            "month": frame.month.str[:7].tolist(),
            "all": (100 * frame.all_declines / frame.all_requests).round(3).tolist(),
            "other": (100 * frame.other_declines / frame.other_requests).round(3).tolist(),
            "autopay": (100 * frame.autopay_declines / frame.autopay_requests).round(2).tolist(),
            "share": (100 * frame.autopay_requests / frame.all_requests).round(2).tolist(),
        }

    everyone = monthly.assign(other_requests=monthly.all_requests - monthly.autopay_requests)
    banks = {"All listed banks": series(everyone)}
    for name in card.bank_name:
        rows = split[split.bank_name == name].sort_values("month")
        banks[name] = series(rows)

    columns = ["bank_name", "requests_mn", "all_rate", "other_rate", "autopay_rate",
               "autopay_share_of_declines", "other_rate_change_1y"]
    table = json.loads(card[columns].round(2).to_json(orient="records"))
    payload = {"banks": banks, "table": table, "changed": changed, "evidence": evidence}
    (ROOT / "site" / "data.js").write_text(
        "window.DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n", encoding="utf-8")
    print("site/data.js written")


if __name__ == "__main__":
    main()
