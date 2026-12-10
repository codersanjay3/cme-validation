"""
coverage.py: counts for the data steps of docs/tsr/PREREGISTRATION.md (section 12, step 1).

1. Placebo F1 feasibility: for each active series with a gap (both a broad and an
   additional index with 1-year returns), does the annual report's line graph give values
   for BOTH of those index members at the two previous fiscal year-ends (E - 1 year and
   E - 2 years, within 7 days)? Those values give the placebo gap over the prior fiscal
   year. Only existence is counted here; no placebo gap is computed.
2. Semiannual exposure (robustness R8): series whose semiannual tailored report filed
   between the compliance date and their first annual report already showed index rows.

Run from the repo root (no network):  python tsr/coverage.py
Output: results/tsr_coverage.json
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates  # noqa: E402


def near(dates, target, tol=7):
    t = pd.Timestamp(target)
    return any(abs((pd.Timestamp(d) - t).days) <= tol for d in dates if d)


def main():
    t = pd.read_csv(gates.CACHE / "targets.csv", dtype={"cik": str})
    active = set(t.SERIES_ID[~t.series_name.str.contains(r"\bINDEX\b", case=False, regex=True, na=False)])
    best = {}
    for f in sorted((gates.CACHE / "ix").glob("*.json")):
        j = json.loads(f.read_text())
        for sid in j["target_series"]:
            prev = best.get(sid)
            if prev is None or prev["filed"] > j["filed"]:
                best[sid] = {**j, "sid": sid}
    n_gap = n_line = n_placebo = n_semi_overlap = n_semi_flag = 0
    for sid, j in best.items():
        if sid not in active:
            continue
        ps = j.get("prior_semiannual")
        if ps and sid in ps["series_overlap"]:
            n_semi_overlap += 1
            n_semi_flag += sid in ps["series_with_index_rows"]
        for c in sorted(j["series"].get(sid, [])):
            rows = [r for r in j["index_rows"] if r["class"] == c and not gates.is_fund_row(r)]
            if not rows:
                continue
            yr = gates.one_year(rows, j["report"])
            b = [r for r in yr if r["axis"] == "broad"]
            a = [r for r in yr if r["axis"] == "additional"]
            if b and a:
                n_gap += 1
                mem = {b[0]["member"], a[0]["member"]}
                lines = [r for r in (j.get("line_rows") or []) if r["member"] in mem and not gates.is_fund_row(r)]
                if lines:
                    n_line += 1
                e = pd.Timestamp(j["report"])
                ok = all(near([r["end"] for r in lines if r["member"] == m], e - pd.DateOffset(years=k))
                         for m in mem for k in (1, 2))
                n_placebo += ok
            break
    out = {"script": "tsr/coverage.py", "active_series_matched": sum(s in active for s in best),
           "gap_series": n_gap, "gap_series_with_line_graph_for_both_indexes": n_line,
           "gap_series_with_values_at_E_minus_1_and_2_years": n_placebo,
           "placebo_share_of_gap_series": n_placebo / max(n_gap, 1),
           "semiannual_report_before_annual_series": n_semi_overlap,
           "semiannual_report_showed_index_rows_series": n_semi_flag}
    (ROOT / "results" / "tsr_coverage.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
