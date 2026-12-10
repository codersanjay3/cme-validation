"""
flows.py: the monthly net flow panel of docs/tsr/PREREGISTRATION.md (section 5), and a
whole-panel quality check with NO alignment to report dates (section 12, step 1).

Flow: (sales + reinvestments - redemptions) in the month, from the three monthly fields of
each N-PORT report, as a percentage of net assets at the series' previous report. A report
covers its own month and the two before it; where two reports cover the same month, the
later-filed one is used. Data rules fixed in the pre-registration: values above 100% of
assets in absolute size are dropped as errors, the rest is winsorized at the 1st and 99th
percentiles of the whole panel.

Universe: the 4,617 non-ETF equity series (tsr_cache/targets.csv), every month of
2019-10 to 2026-09. The check reports distributions and residual moments over the whole
panel; nothing is split by report date, cohort or gap.

Run from the repo root:  python tsr/flows.py
Outputs: tsr_cache/flows.parquet and flows_etf.parquet (gitignored), results/tsr_flow_panel_check.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "tsr_cache"


def build(targets="targets.csv"):
    t = pd.read_csv(CACHE / targets, dtype={"cik": str})
    r = pd.read_parquet(ROOT / "nport_panel_data" / "reports.parquet")
    r = r[r.series_id.isin(set(t.SERIES_ID))].sort_values(["series_id", "report_date", "filing_date"])
    r = r.drop_duplicates(["series_id", "report_date"], keep="last")
    r["prev_na"] = r.groupby("series_id").net_assets.shift()
    r["m3"] = r.report_date.dt.to_period("M")
    rows = []
    for j, lag in ((1, 2), (2, 1), (3, 0)):
        f = (r[f"sales_flow_mon{j}"].fillna(0) + r[f"reinvestment_flow_mon{j}"].fillna(0)
             - r[f"redemption_flow_mon{j}"].fillna(0))
        ok = r[[f"sales_flow_mon{j}", f"redemption_flow_mon{j}"]].notna().all(axis=1)
        rows.append(pd.DataFrame({"series_id": r.series_id, "month": r.m3 - lag, "flow_usd": f, "prev_na": r.prev_na,
                                  "registrant": r.registrant_cik, "filed": r.filing_date})[ok])
    p = pd.concat(rows, ignore_index=True).sort_values("filed").drop_duplicates(["series_id", "month"], keep="last")
    p = p[(p.prev_na > 0)]
    p["flow_pct"] = 100 * p.flow_usd / p.prev_na
    return p.drop(columns="filed").sort_values(["series_id", "month"]).reset_index(drop=True)


def demean(df, col, keys, iters=20):
    x = df[col].astype(float).copy()
    for _ in range(iters):
        for k in keys:
            x = x - x.groupby(df[k]).transform("mean")
    return x


def main():
    p = build()
    n0 = len(p)
    bad = p.flow_pct.abs() > 100
    p = p[~bad].copy()
    lo, hi = p.flow_pct.quantile([0.01, 0.99])
    p["flow"] = p.flow_pct.clip(lo, hi)
    p.to_parquet(CACHE / "flows.parquet")
    p["m"] = p.month.astype(str)
    p["resid"] = demean(p, "flow", ["series_id", "m"])
    p = p.sort_values(["series_id", "month"])
    lagged = p.groupby("series_id").resid.shift()
    same = (p.month - p.groupby("series_id").month.shift()).apply(lambda x: getattr(x, "n", np.nan)) == 1
    ar1 = float(np.corrcoef(p.resid[same], lagged[same])[0, 1])
    # within registrant-month co-movement of residuals (intraclass correlation)
    g = p.groupby(["registrant", "m"]).resid
    k = g.transform("size")
    s = g.transform("sum")
    multi = k > 1
    pair_mean = ((s[multi] - p.resid[multi]) * p.resid[multi] / (k[multi] - 1)).mean()
    icc = float(pair_mean / p.resid.var())
    out = {"script": "tsr/flows.py", "universe_series": int(p.series_id.nunique()), "months": [str(p.month.min()), str(p.month.max())],
           "rows_before_rules": int(n0), "rows_dropped_abs_over_100pct": int(bad.sum()),
           "share_dropped": float(bad.sum() / n0), "winsor_bounds_pct": [float(lo), float(hi)],
           "flow_pct_percentiles": {str(q): float(p.flow.quantile(q)) for q in (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99)},
           "mean": float(p.flow.mean()), "sd": float(p.flow.std()),
           "sd_within_series": float(demean(p, "flow", ["series_id"], 1).std()),
           "sd_resid_series_and_month_fe": float(p.resid.std()),
           "ar1_resid": ar1, "icc_resid_within_registrant_month": icc,
           "series_per_registrant_mean": float(p.groupby("registrant").series_id.nunique().mean()),
           "note": "whole panel, no alignment to report dates, cohorts or gaps"}
    if (CACHE / "targets_etf.csv").exists():   # F4: ETF-named series, same rules, the main panel's bounds
        e = build("targets_etf.csv")
        bad_e = e.flow_pct.abs() > 100
        e = e[~bad_e].copy()
        e["flow"] = e.flow_pct.clip(lo, hi)
        e.to_parquet(CACHE / "flows_etf.parquet")
        out["etf_named"] = {"series": int(e.series_id.nunique()), "rows": int(len(e)),
                            "rows_dropped_abs_over_100pct": int(bad_e.sum()),
                            "note": "same rules; clipped to the main panel's winsor bounds; no event alignment"}
    (ROOT / "results" / "tsr_flow_panel_check.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
