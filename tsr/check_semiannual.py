"""
check_semiannual.py: do semiannual tailored shareholder reports (Form N-CSRS) carry the
broad-index performance comparison? (PREREGISTRATION.md section 4, [CHECK].)

Takes a fixed sample of N-CSRS filings made after 2024-09-01 by the registrants of
tsr_cache/targets.csv whose submissions file is in tsr_cache/sub/ (every 20th such file in
sorted order, its first such filing; restricted to targets.csv because later fetches, such
as fetch.py --etf, add other registrants' files to sub/) and counts,
per filing, the average-annual-return facts (oef:AvgAnnlRtrPct), the index-axis contexts
and the line-graph facts. Counts only: no value is read or stored.

Run from the repo root (needs SEC_CONTACT_EMAIL):  python tsr/check_semiannual.py
Output: results/tsr_semiannual_check.json
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch  # noqa: E402


def sample_files():
    tg = set(pd.read_csv(fetch.CACHE / "targets.csv", dtype=str).cik.dropna().str.lstrip("0"))
    return [p for p in sorted((fetch.CACHE / "sub").glob("[0-9]*.json")) if p.stem.lstrip("0") in tg][::20]


def main():
    s = fetch.session()
    subs = sample_files()
    out = []
    for p in subs:
        j = json.loads(p.read_text())
        rec = j["filings"]["recent"]
        hits = [i for i, f in enumerate(rec["form"]) if f == "N-CSRS" and rec["filingDate"][i] >= "2024-09-01"]
        if not hits:
            continue
        i = hits[-1]   # earliest in the recent block (newest first)
        cik, acc, doc = p.stem, rec["accessionNumber"][i], rec["primaryDocument"][i]
        raw = fetch.get(s, f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{doc}", binary=True)
        if not raw:
            continue
        t = raw.decode("utf-8", "replace")
        out.append({"cik": cik, "acc": acc, "filed": rec["filingDate"][i],
                    "avg_annual_return_facts": len(re.findall(r'name="oef:AvgAnnlRtrPct"', t)),
                    "index_axis_contexts": len(re.findall(r"oef:(?:BroadBased|Additional)IndexAxis", t)),
                    "line_graph_facts": len(re.findall(r'name="oef:AcctVal"', t)),
                    "is_semiannual_report": bool(re.search(r"SemiAnnual|Semi-Annual|semi-annual", t))})
        print(out[-1], flush=True)
    res = {"filings_checked": len(out),
           "with_avg_annual_return_facts": sum(o["avg_annual_return_facts"] > 0 for o in out),
           "with_index_axis": sum(o["index_axis_contexts"] > 0 for o in out),
           "with_line_graph": sum(o["line_graph_facts"] > 0 for o in out), "filings": out}
    (ROOT / "results" / "tsr_semiannual_check.json").write_text(json.dumps(res, indent=1))
    print({k: v for k, v in res.items() if k != "filings"})


if __name__ == "__main__":
    main()
