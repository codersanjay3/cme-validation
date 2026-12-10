"""
gates.py: count gates 2 to 4 of idea 1 (docs/novelty-audit/ideas-round3-2026-12-08.md)
from the first annual tailored shareholder reports fetched by tsr/fetch.py.

Uses only filing dates, index names and index returns. No fund return, flow or holding
is read (fetch.py never keeps them).

Rules (fixed before the counts were looked at):
- Universe: the 4,617 non-ETF equity series of gate 1 (tsr_cache/targets.csv). "Active"
  drops series whose name contains the word INDEX (rough screen; the data do not flag
  index funds). A series is matched if an N-CSR whose report period is its first fiscal
  year-end on or after 2024-07-25 lists it in the header and has index rows for one of
  its classes. Index rows are the same for all classes of a series; the first class (by
  class id) with rows is used.
- Rows that filers tagged with an index axis but that are a share class's own return
  (fetch.is_fund_row) are excluded; fetch.py no longer keeps them.
- Gate 2 (benchmark change, proxy): share of matched active series whose first report
  shows at least one ADDITIONAL index next to the broad-based one. Under the old rule a
  fund showed one primary benchmark; a fund that now shows an additional index most
  likely had a narrower primary benchmark. Pass: >= 25%. Limits: a fund that dropped its
  old narrow benchmark entirely is missed; a fund that showed both before is counted.
- Gate 3 (intensity spread): for series with an additional index, gap = 1-year return of
  the first additional index minus that of the first broad-based index, over the fund's
  fiscal year (percentage points). Spread = standard deviation of the gap after removing
  style-by-FYE-cohort means, over groups of at least 5 series (funds compared at the same
  report date and style). Style is read from the fund name (size x value/growth, sector,
  international, other). Pass: >= 3 points.
- Gate 4 (timing): predicted filing month = FYE month + 2 (report within 60 days, N-CSR
  within 10 days after). Pass: >= 80% of matched series filed within one month of it.

Run from the repo root:  python tsr/gates.py     Output: results/tsr_gates.json
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "tsr_cache"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch import is_fund_row  # noqa: E402

STYLE_RULES = [   # first match wins
    ("emerging", r"EMERGING|FRONTIER"),
    ("international", r"INTERNATIONAL|INTL|EAFE|EUROPE|JAPAN|ASIA|PACIFIC|CHINA|INDIA|OVERSEAS|FOREIGN|EX[- ]?U\.?S|NON[- ]?U\.?S"),
    ("global", r"GLOBAL|WORLD"),
    ("sector", r"TECHNOLOGY|TECH\b|HEALTH|BIOTECH|PHARMA|REAL ESTATE|REIT|ENERGY|UTILIT|FINANCIAL|BANK|INSURANCE|"
               r"INDUSTRIAL|MATERIAL|CONSUMER|COMMUNICATION|MEDIA|TELECOM|GOLD|PRECIOUS|NATURAL RESOURCE|INFRASTRUCTURE|"
               r"SEMICONDUCTOR|SOFTWARE|INTERNET|INNOVATION|LEISURE|TRANSPORT|AGRICULTUR"),
]
SIZE = [("small", r"SMALL|MICRO"), ("mid", r"MID[- ]?CAP|\bMID\b|SMID"), ("large", r"LARGE|MEGA|BLUE CHIP")]
TILT = [("value", r"VALUE|DIVIDEND|INCOME|EQUITY INCOME"), ("growth", r"GROWTH|OPPORTUNIT|AGGRESSIVE")]


def style(name):
    n = name.upper()
    for lab, pat in STYLE_RULES:
        if re.search(pat, n):
            return lab
    size = next((lab for lab, pat in SIZE if re.search(pat, n)), "allcap")
    tilt = next((lab for lab, pat in TILT if re.search(pat, n)), "blend")
    return f"{size}_{tilt}"


def one_year(rows, end):
    e = pd.Timestamp(end)
    out = []
    for r in rows:
        if r["start"] and r["end"] and r["value"] is not None:
            st, en = pd.Timestamp(r["start"]), pd.Timestamp(r["end"])
            if abs((en - e).days) <= 7 and 330 <= (en - st).days <= 400:
                out.append(r)
    return out


def main():
    t = pd.read_csv(CACHE / "targets.csv", dtype={"cik": str})
    t["active"] = ~t.series_name.str.contains(r"\bINDEX\b", case=False, regex=True, na=False)
    t["style"] = t.series_name.fillna("").map(style)
    rec = {}
    files = sorted((CACHE / "ix").glob("*.json"))
    for f in files:
        j = json.loads(f.read_text())
        for sid in j["target_series"]:
            classes = j["series"].get(sid, [])
            rows = None
            for c in sorted(classes):
                rc = [r for r in j["index_rows"] if r["class"] == c and not is_fund_row(r)]
                if rc:
                    rows = rc
                    break
            prev = rec.get(sid)
            if prev is not None and (prev["rows"] or not rows) and prev["filed"] <= j["filed"]:
                continue   # keep the earliest filing that has index rows
            rec[sid] = {"acc": j["acc"], "filed": j["filed"], "report": j["report"], "rows": rows or []}
    m = []
    for sid, v in rec.items():
        yr = one_year(v["rows"], v["report"])
        broad = [r for r in yr if r["axis"] == "broad"]
        addl = [r for r in yr if r["axis"] == "additional"]
        m.append({"SERIES_ID": sid, "acc": v["acc"], "filed": v["filed"], "report": v["report"],
                  "has_rows": bool(v["rows"]), "n_broad_1y": len(broad), "n_addl_1y": len(addl),
                  "has_addl": any(r["axis"] == "additional" for r in v["rows"]),
                  "broad_name": broad[0]["name"] if broad else None, "addl_name": addl[0]["name"] if addl else None,
                  "gap_pp": 100 * (addl[0]["value"] - broad[0]["value"]) if broad and addl else None})
    m = pd.DataFrame(m)
    d = t.merge(m, on="SERIES_ID", how="left")
    d["matched"] = d.has_rows.fillna(False).astype(bool)
    act = d[d.active]
    am = act[act.matched]

    # gate 2
    g2 = float(am.has_addl.mean())
    # gate 3
    g = am.dropna(subset=["gap_pp"]).copy()
    g["cell"] = g["style"] + "|" + g.fye_month.astype(str)
    sizes = g.groupby("cell").SERIES_ID.transform("size")
    gg = g[sizes >= 5]
    resid = gg.gap_pp - gg.groupby("cell").gap_pp.transform("mean")
    spread = float(np.sqrt((resid ** 2).sum() / max(len(gg) - gg.cell.nunique(), 1)))
    within_style = g.gap_pp - g.groupby("style").gap_pp.transform("mean")
    # gate 4
    am = am.copy()
    fy = pd.to_datetime(am.report)
    fl = pd.to_datetime(am.filed)
    lag = (fl.dt.year - fy.dt.year) * 12 + (fl.dt.month - fy.dt.month)
    g4 = float(((lag - 2).abs() <= 1).mean())

    out = {
        "script": "tsr/gates.py", "filings_parsed": len(files),
        "universe": {"series": int(len(d)), "active": int(d.active.sum()),
                     "matched_all": int(d.matched.sum()), "matched_active": int(len(am)),
                     "matched_share_active": float(len(am) / d.active.sum()),
                     "found_filing_but_no_index_rows": int((d.has_rows == False).sum())},  # noqa: E712
        "gate2_additional_index": {"share_active_with_additional_index": g2, "pass_threshold": 0.25, "pass": g2 >= 0.25,
                                   "by_fye_month": am.groupby("fye_month").has_addl.mean().round(3).to_dict()},
        "gate3_gap_spread_pp": {"series_with_gap": int(len(g)), "series_in_cells_of_5plus": int(len(gg)),
                                "cells": int(gg.cell.nunique()),
                                "sd_within_style_by_cohort": spread, "sd_within_style": float(within_style.std()),
                                "sd_raw": float(g.gap_pp.std()), "gap_quantiles": {str(q): float(g.gap_pp.quantile(q))
                                                                                    for q in (0.05, 0.25, 0.5, 0.75, 0.95)},
                                "pass_threshold": 3.0, "pass": spread >= 3.0,
                                "series_by_style": g["style"].value_counts().to_dict()},
        "gate4_filing_timing": {"share_within_one_month_of_fye_plus_2": g4, "pass_threshold": 0.8, "pass": g4 >= 0.8,
                                "lag_months_distribution": lag.value_counts().sort_index().to_dict()},
        "broad_index_names_top": am.broad_name.value_counts().head(20).to_dict(),
        "additional_index_names_top": am.addl_name.value_counts().head(20).to_dict(),
        "series_with_two_or_more_broad_1y": int((am.n_broad_1y >= 2).sum()),
    }
    (ROOT / "results" / "tsr_gates.json").write_text(json.dumps(out, indent=1, default=lambda x: x if not hasattr(x, "item") else x.item()))
    print(json.dumps({k: out[k] for k in ("universe", "gate2_additional_index", "gate4_filing_timing")}, indent=1, default=str))
    print(json.dumps({k: v for k, v in out["gate3_gap_spread_pp"].items() if k != "series_by_style"}, indent=1))


if __name__ == "__main__":
    main()
