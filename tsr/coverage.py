"""
coverage.py: counts for the data steps of docs/tsr/PREREGISTRATION.md (section 12, step 1).

Universe and rows as in tsr/gates.py: the non-ETF universe after the ticker flag
(gates.load_targets), each series' earliest first annual report with index rows, one class
per series (gates.pick_class_rows).

1. Placebo F1 feasibility: for each active series with a gap (both a broad and an
   additional index with 1-year returns), can the annual report's line graph give the
   return of BOTH of those index members over the previous fiscal year (E - 2 years to
   E - 1 year)? Rule (gates.graph_return): both values from the same line graph, the
   series' own classes first; if that graph also plots E, its implied last-year return must
   match the index row within 1 point. Only existence is counted; no placebo gap is
   reported. The 2026-12-09 rule (any line row of the filing at each date, possibly from
   different graphs) is also counted, for the record.
2. Semiannual exposure (robustness R8): series whose semiannual tailored report filed
   between the compliance date and their first annual report already showed index rows.
   The cached flag (fetch.py --extras, 2026-12-09) opened only the registrant's latest
   N-CSRS and read only the "recent" submissions block, so these counts are LOWER BOUNDS.
   Where a report carries the per-series field written by the corrected --extras
   (prior_semiannual_by_series), that field is used instead.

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


def first_reports(ix_dir="ix"):
    """Each series' earliest report with index rows (same rule as gates.py and estimate.py)."""
    best = {}
    for f in sorted((gates.CACHE / ix_dir).glob("*.json")):
        j = json.loads(f.read_text())
        for sid in j["target_series"]:
            rows = gates.pick_class_rows(j, sid)
            prev = best.get(sid)
            if prev is not None and (prev["rows"] or not rows) and prev["j"]["filed"] <= j["filed"]:
                continue
            best[sid] = {"j": j, "rows": rows or []}
    return best


def semi_flag(j, sid):
    """(had a semiannual report before the annual one, it showed index rows, per-series source?)"""
    by = j.get("prior_semiannual_by_series")
    if by is not None:
        x = by.get(sid)
        return (x is not None, bool(x and x.get("has_index_rows")), True)
    ps = j.get("prior_semiannual") or {}
    return (sid in (ps.get("series_overlap") or []), sid in (ps.get("series_with_index_rows") or []), False)


def exposure_timing():
    """Section 14 item 6: in the estimation sample (estimate.series_table, active non-ETF),
    how many series showed the index rows in a semiannual report, and how many months before
    their first annual report (event month minus exposure month). Dates only."""
    import estimate
    S = estimate.series_table()
    s = S[S.active & ~S.etf]
    out = {}
    for name, x in (("kept", s), ("gap_nonzero", s[s.gap.notna() & (s.gap != 0)])):
        e = x[x.semi_exposed.astype(bool)]
        lead = (e.event - e.exposure).apply(lambda p: p.n)
        lo, hi = -estimate.WINDOW[0], 1
        out[name] = {"series": int(len(x)), "exposed": int(len(e)), "exposed_registrants": int(e.registrant.nunique()),
                     "months_before_annual": {str(k): int(v) for k, v in lead.value_counts().sort_index().items()},
                     "exposure_inside_pre_window": int(lead.between(hi, lo).sum()),
                     "exposure_before_pre_window": int((lead > lo).sum())}
    return out


def main():
    t = gates.load_targets()
    active = set(t.SERIES_ID[t.active])
    best = first_reports()
    n = {"gap": 0, "line": 0, "placebo": 0, "placebo_old_rule": 0, "semi_overlap": 0, "semi_flag": 0,
         "semi_per_series_source": 0}
    n["matched"] = 0
    for sid, v in best.items():
        if sid not in active or not v["rows"]:
            continue
        n["matched"] += 1
        j = v["j"]
        ov, fl, src = semi_flag(j, sid)
        n["semi_overlap"] += ov
        n["semi_flag"] += fl
        n["semi_per_series_source"] += src
        yr = gates.one_year(v["rows"], j["report"])
        b = [r for r in yr if r["axis"] == "broad"]
        a = [r for r in yr if r["axis"] == "additional"]
        if not (b and a):
            continue
        n["gap"] += 1
        mem = {b[0]["member"], a[0]["member"]}
        lines = [r for r in (j.get("line_rows") or []) if r["member"] in mem and not gates.is_fund_row(r)]
        n["line"] += bool(lines)
        e = pd.Timestamp(j["report"])
        n["placebo_old_rule"] += all(near([r["end"] for r in lines if r["member"] == m], e - pd.DateOffset(years=k))
                                     for m in mem for k in (1, 2))
        n["placebo"] += all(gates.graph_return(j, sid, x["member"], x["value"]) is not None for x in (a[0], b[0]))
    out = {"script": "tsr/coverage.py", "universe": "gates.load_targets(): non-ETF after the ticker flag",
           "active_series_matched": int(sum(s in active and bool(v["rows"]) for s, v in best.items())),
           "gap_series": n["gap"], "gap_series_with_line_graph_for_both_indexes": n["line"],
           "gap_series_with_placebo_return_same_graph": n["placebo"],
           "placebo_share_of_gap_series": n["placebo"] / max(n["gap"], 1),
           "gap_series_with_values_at_E_minus_1_and_2_years_old_rule": n["placebo_old_rule"],
           "semiannual_report_before_annual_series": n["semi_overlap"],
           "semiannual_report_showed_index_rows_series": n["semi_flag"],
           "semiannual_counts_are_lower_bounds": n["semi_per_series_source"] < n["matched"],
           "semiannual_series_from_per_series_field": n["semi_per_series_source"],
           "note": ("semiannual counts from the per-series field (every N-CSRS filed between 2024-07-25 and the annual "
                    "report, all submissions pages)" if n["semi_per_series_source"] == n["matched"] else
                    "some semiannual counts come from the registrant's latest N-CSRS only (recent submissions block): lower bounds")}
    out["semiannual_exposure_timing"] = exposure_timing()
    (ROOT / "results" / "tsr_coverage.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
