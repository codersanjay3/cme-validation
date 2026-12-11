"""
power.py: minimum detectable beta for docs/tsr/PREREGISTRATION.md (section 11), from
whole-panel flow moments (results/tsr_flow_panel_check.json, no event alignment) and the
gap distribution (index returns only, tsr_cache/).

beta is the coefficient on Post x Gap. For one series, the post-minus-pre change in mean
flow has variance 2 * s^2 * f / W, where s is the residual flow sd, W = 6 months per side
and f the AR(1) inflation of a 6-month mean. Then
    se(beta) = sqrt(2 * s^2 * f / W) / (sd_gap * sqrt(N)) * sqrt(DEFF),
    DEFF = 1 + (m - 1) * icc_flow * icc_gap        (m series per registrant),
    MDE = 2.8 * se(beta)                           (80% power, 5% two-sided).
sd_gap and icc_gap are within cohort-by-style cells (the comparison the design uses).
The pre and post means are treated as independent, which overstates the variance a little.
Gap sd is taken within the section 6 cells (cohort by event month by style, cells of 5 or
more). Universe and rows as in tsr/gates.py (ETF flag, one class per series by pick_class_rows).

SESOI benchmark (section 10): the whole-panel slope of monthly flow (% of assets, the
section 5 panel) on the fund's lagged trailing 12-month return (12 consecutive months),
with calendar-month effects (cross-sectional, as the positive control) and registrant
clusters, over 2020-01 to 2022-12 only: the size-check span, outside every window of
sections 6 and 8, with no alignment to report dates and no gap. Needs tsr_cache/flows.parquet
(tsr/flows.py) and nport_panel_data/reports.parquet.

Run from the repo root:  python tsr/power.py      Output: results/tsr_power.json
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates  # noqa: E402
import flows  # noqa: E402

W, SESOI = 6, 0.02
BENCH_SPAN = (pd.Period("2020-01", "M"), pd.Period("2022-12", "M"))


def gaps():
    t = gates.load_targets()
    rec = {}
    for f in sorted((gates.CACHE / "ix").glob("*.json")):
        j = json.loads(f.read_text())
        for sid in j["target_series"]:
            rows = gates.pick_class_rows(j, sid)
            prev = rec.get(sid)
            if prev is not None and (prev["rows"] or not rows) and prev["filed"] <= j["filed"]:
                continue
            rec[sid] = {"filed": j["filed"], "report": j["report"], "rows": rows or []}
    out = []
    for sid, v in rec.items():
        yr = gates.one_year(v["rows"], v["report"])
        b = [r for r in yr if r["axis"] == "broad"]
        a = [r for r in yr if r["axis"] == "additional"]
        if v["rows"]:
            out.append({"SERIES_ID": sid, "event_month": str(v["filed"])[:7], "gap": 100 * (a[0]["value"] - b[0]["value"]) if a and b else
                        (0.0 if b and not any(r["axis"] == "additional" for r in v["rows"]) else np.nan)})
    d = t.merge(pd.DataFrame(out), on="SERIES_ID")
    return d[d.active]


def icc(x, groups):
    g = x.groupby(groups)
    k, s = g.transform("size"), g.transform("sum")
    m = k > 1
    return float(((s[m] - x[m]) * x[m] / (k[m] - 1)).mean() / x.var())


def mde(s, rho, sd_gap, n, deff):
    f = 1 + 2 * sum((1 - k / W) * rho ** k for k in range(1, W))
    se = np.sqrt(2 * s ** 2 * f / W) / (sd_gap * np.sqrt(n)) * np.sqrt(deff)
    return float(2.8 * se), float(se), float(f)


def flow_performance_benchmark():
    spec = importlib.util.spec_from_file_location("lameduck_estimate", ROOT / "lameduck" / "estimate.py")
    lde = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lde)
    uni = set(gates.load_targets().SERIES_ID)
    f = pd.read_parquet(gates.CACHE / "flows.parquet")
    f = f[f.series_id.isin(uni) & (f.month >= BENCH_SPAN[0]) & (f.month <= BENCH_SPAN[1])]
    r = flows.load_returns()
    rw, bounds = flows.winsor_returns(r, uni)
    out = {"span": [str(BENCH_SPAN[0]), str(BENCH_SPAN[1])],
           "note": "month effects only, registrant clusters; no report-date alignment, no gap"}
    for label, rr in (("raw_ret12", r), ("ret12_winsorized_1_99", rw)):
        df = f.merge(rr, on=["series_id", "month"]).dropna(subset=["ret12"])
        n_series = int(df.series_id.nunique())
        df = df.assign(stack="all", series_id="all", q=df.month.astype(str), cik=df.registrant, treated=1, w=1.0)
        c = lde.fit(df.reset_index(drop=True), "flow", ["ret12"], weighted=False)["coef"]["ret12"]
        out[label] = {"rows": int(len(df)), "series": n_series, "slope_pct_assets_per_month_per_point": c["b"],
                      "se": c["se"], "p": c["p"], "ci95": c["ci95"]}
    out["ret12_winsor_bounds_pct"] = list(bounds)
    return out


def main():
    fl = json.loads((ROOT / "results" / "tsr_flow_panel_check.json").read_text())
    d = gaps()
    res = {}
    for label, sub in (("gap_sample_only", d.dropna(subset=["gap"])[lambda x: x.gap != 0]),
                       ("gap_sample_plus_broad_only_at_zero", d.dropna(subset=["gap"]))):
        # section 6 cells: cohort (FYE month) by event month (N-CSR filing month) by style
        sub = sub.assign(cell=sub["style"] + "|" + sub.fye_month.astype(str) + "|" + sub.event_month)
        sub = sub[sub.groupby("cell").SERIES_ID.transform("size") >= 5]
        g = sub.gap - sub.groupby("cell").gap.transform("mean")
        sd_gap, icc_gap = float(g.std()), icc(g, sub.cik)
        m = float(sub.groupby("cik").SERIES_ID.size().mean())
        deff = 1 + (m - 1) * fl["icc_resid_within_registrant_month"] * icc_gap
        mde_v, se, f = mde(fl["sd_resid_series_and_month_fe"], fl["ar1_resid"], sd_gap, len(sub), deff)
        res[label] = {"series": int(len(sub)), "registrants": int(sub.cik.nunique()), "sd_gap_within_cell_pp": sd_gap,
                      "icc_gap_within_registrant": icc_gap, "series_per_registrant": m, "deff": float(deff),
                      "ar1_inflation": f, "se_beta": se, "mde_beta": mde_v, "mde_over_sesoi": mde_v / SESOI}
    res["sesoi_benchmark_flow_performance"] = flow_performance_benchmark()
    out = {"script": "tsr/power.py", "inputs": {"resid_sd_pct": fl["sd_resid_series_and_month_fe"], "ar1": fl["ar1_resid"],
                                                "icc_flow": fl["icc_resid_within_registrant_month"], "window_months": W,
                                                "sesoi": SESOI}, **res}
    (ROOT / "results" / "tsr_power.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
