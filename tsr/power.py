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

Run from the repo root:  python tsr/power.py      Output: results/tsr_power.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates  # noqa: E402

W, SESOI = 6, 0.02


def gaps():
    t = pd.read_csv(gates.CACHE / "targets.csv", dtype={"cik": str})
    t["active"] = ~t.series_name.str.contains(r"\bINDEX\b", case=False, regex=True, na=False)
    t["style"] = t.series_name.fillna("").map(gates.style)
    rec = {}
    for f in sorted((gates.CACHE / "ix").glob("*.json")):
        j = json.loads(f.read_text())
        for sid in j["target_series"]:
            rows = None
            for c in sorted(j["series"].get(sid, [])):
                rc = [r for r in j["index_rows"] if r["class"] == c and not gates.is_fund_row(r)]
                if rc:
                    rows = rc
                    break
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
            out.append({"SERIES_ID": sid, "gap": 100 * (a[0]["value"] - b[0]["value"]) if a and b else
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


def main():
    fl = json.loads((ROOT / "results" / "tsr_flow_panel_check.json").read_text())
    d = gaps()
    res = {}
    for label, sub in (("gap_sample_only", d.dropna(subset=["gap"])[lambda x: x.gap != 0]),
                       ("gap_sample_plus_broad_only_at_zero", d.dropna(subset=["gap"]))):
        sub = sub.assign(cell=sub["style"] + "|" + sub.fye_month.astype(str))
        sub = sub[sub.groupby("cell").SERIES_ID.transform("size") >= 5]
        g = sub.gap - sub.groupby("cell").gap.transform("mean")
        sd_gap, icc_gap = float(g.std()), icc(g, sub.cik)
        m = float(sub.groupby("cik").SERIES_ID.size().mean())
        deff = 1 + (m - 1) * fl["icc_resid_within_registrant_month"] * icc_gap
        mde_v, se, f = mde(fl["sd_resid_series_and_month_fe"], fl["ar1_resid"], sd_gap, len(sub), deff)
        res[label] = {"series": int(len(sub)), "registrants": int(sub.cik.nunique()), "sd_gap_within_cell_pp": sd_gap,
                      "icc_gap_within_registrant": icc_gap, "series_per_registrant": m, "deff": float(deff),
                      "ar1_inflation": f, "se_beta": se, "mde_beta": mde_v, "mde_over_sesoi": mde_v / SESOI}
    out = {"script": "tsr/power.py", "inputs": {"resid_sd_pct": fl["sd_resid_series_and_month_fe"], "ar1": fl["ar1_resid"],
                                                "icc_flow": fl["icc_resid_within_registrant_month"], "window_months": W,
                                                "sesoi": SESOI}, **res}
    (ROOT / "results" / "tsr_power.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
