"""
flows.py: the monthly net flow panel of docs/tsr/PREREGISTRATION.md (section 5), and a
whole-panel quality check with NO alignment to report dates (section 12, step 1).

Flow: (sales + reinvestments - redemptions) in the month, from the three monthly fields of
each N-PORT report, as a percentage of net assets at the series' previous report. A report
covers its own month and the two before it; where two reports cover the same month, the
later-filed one is used. Data rules fixed in the pre-registration: values above 100% of
assets in absolute size are dropped as errors, the rest is winsorized at the 1st and 99th
percentiles of the whole panel.

Universe: the non-ETF equity series after the ticker flag (tsr/gates.py load_targets; the
4,616 series of tsr_cache/targets.csv minus 222 flagged ETFs). The winsor bounds and every
moment of the check come from the universe only. The panel file also holds the flagged ETFs
(same rules, clipped to the universe's bounds) so that falsification F4 can use them, and
the ETF-named series (tsr_cache/targets_etf.csv, after fetch.py --etf) go to
flows_etf.parquet with the same rules and bounds.
Flow months run from 2019-08 to 2026-07, from reports filed between 2019-10 and 2026-09;
not every series covers every month. The check reports distributions and residual moments
over the whole panel; nothing is split by report date, cohort or gap.

Also here: load_returns, the lagged trailing 12-month fund return (positive control and the
SESOI benchmark), built only from 12 consecutive monthly returns.

Needs nport_panel_data/reports.parquet (built by the nport_panel pipeline; see DATA.md).
Run from the repo root:  python tsr/flows.py
Outputs: tsr_cache/flows.parquet and flows_etf.parquet (gitignored), results/tsr_flow_panel_check.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "tsr_cache"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates  # noqa: E402


def trailing12(m):
    """m: series_id, month (Period M), lr (log return). Sum of the 12 previous months' log
    returns (t-12..t-1), NaN unless all 12 consecutive months are present."""
    out = []
    for sid, d in m.groupby("series_id", sort=False):
        s = d.set_index("month").lr
        full = s.reindex(pd.period_range(s.index.min(), s.index.max(), freq="M"))
        r = full.rolling(12, min_periods=12).sum().shift(1)
        out.append(pd.Series(r.reindex(s.index).to_numpy(), index=d.index))
    return pd.concat(out) if out else pd.Series(dtype=float)


def load_returns():
    """Trailing 12-month fund return in percent, lagged one month: series_id, month, ret12."""
    r = pd.read_parquet(ROOT / "nport_panel_data" / "reports.parquet")
    r = r.sort_values(["series_id", "report_date", "filing_date"]).drop_duplicates(["series_id", "report_date"], keep="last")
    r["m3"] = r.report_date.dt.to_period("M")
    parts = [pd.DataFrame({"series_id": r.series_id, "month": r.m3 - lag, "ret": r[f"monthly_total_return{j}"],
                           "filed": r.filing_date}) for j, lag in ((1, 2), (2, 1), (3, 0))]
    m = pd.concat(parts).dropna(subset=["ret"]).sort_values("filed").drop_duplicates(["series_id", "month"], keep="last")
    m = m.sort_values(["series_id", "month"]).reset_index(drop=True)
    m["lr"] = np.log1p(m.ret.clip(-99, None) / 100)
    m["ret12"] = 100 * np.expm1(trailing12(m))
    return m[["series_id", "month", "ret12"]]


def winsor_returns(r, ids):
    """Clip ret12 at the 1st and 99th percentiles over the given series, all months (N-PORT
    monthly returns contain data errors of up to 10^6 percent). Returns (frame, bounds)."""
    lo, hi = r[r.series_id.isin(ids)].ret12.quantile([0.01, 0.99])
    return r.assign(ret12=r.ret12.clip(lo, hi)), (float(lo), float(hi))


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
    uni = set(gates.load_targets().SERIES_ID)
    full = build()
    p = full[full.series_id.isin(uni)]
    n0 = len(p)
    bad = p.flow_pct.abs() > 100
    p = p[~bad].copy()
    lo, hi = p.flow_pct.quantile([0.01, 0.99])
    p["flow"] = p.flow_pct.clip(lo, hi)
    fl = full[~full.series_id.isin(uni)]
    bad_fl = fl.flow_pct.abs() > 100
    fl = fl[~bad_fl].copy()
    fl["flow"] = fl.flow_pct.clip(lo, hi)
    pd.concat([p, fl], ignore_index=True).sort_values(["series_id", "month"]).reset_index(drop=True).to_parquet(
        CACHE / "flows.parquet")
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
           "note": "whole panel, no alignment to report dates, cohorts or gaps",
           "etf_flagged_in_file": {"series": int(fl.series_id.nunique()), "rows": int(len(fl)),
                                   "rows_dropped_abs_over_100pct": int(bad_fl.sum()),
                                   "note": "ticker-flagged ETFs (F4), same rules, the universe's bounds; not in any moment above"}}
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
