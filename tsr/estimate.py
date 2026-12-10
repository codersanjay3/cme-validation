"""
estimate.py: the estimates of docs/tsr/PREREGISTRATION.md (sections 6 to 10).

    flow[i,t] = alpha[i] + gamma[cohort, style, t] + beta * Post[i,t] * Gap[i] + e[i,t]

Regression engine: lameduck/estimate.py `fit` (weighted alternating projections, CR1 by
registrant with t(G-1), restricted wild cluster bootstrap, joint Wald), reused unchanged.
Its "stack" is the cohort-by-style cell here, so its fixed effects are series and
cell-by-calendar-month, exactly the pre-registered ones.

Modes (run from the repo root):
    python tsr/estimate.py size                    blind size check, fake 2020-2022 events
    python tsr/estimate.py real --prereg <commit>  refuses unless that commit's
                                                   pre-registration is marked BINDING
Outputs: results/tsr_size_check.json, results/tsr_estimate.json.

Blindness: `size` reads flows only in 2020-01 to 2022-12, aligned to fake events, with gaps
permuted within cohort and style. Fund returns are read only by `real` (positive control).
"""
import argparse
import importlib.util
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates  # noqa: E402

_spec = importlib.util.spec_from_file_location("lameduck_estimate", ROOT / "lameduck" / "estimate.py")
lde = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lde)

SEED = 20261209
PREREG = "docs/tsr/PREREGISTRATION.md"
WINDOW = (-6, 5)
MIN_PRE, MIN_POST = 4, 3
MAX_LAG_MONTHS = 4
MIN_NET_ASSETS = 1e7
SESOI = 0.02
SIZE_SPAN = (pd.Period("2020-01", "M"), pd.Period("2022-12", "M"))


@dataclass
class Data:
    S: pd.DataFrame            # one row per series: SERIES_ID, cik, cohort, style, active, etf, event, gap, ...
    F: pd.DataFrame            # flows: series_id, month (Period M), flow, prev_na
    R: pd.DataFrame = None     # fund returns: series_id, month, ret12 (real run only)


# ---------------------------------------------------------------- data

def _value_at(lines, member, date, tol=7):
    t = pd.Timestamp(date)
    best = [r["value"] for r in lines if r["member"] == member and r["end"] and r["value"] is not None
            and abs((pd.Timestamp(r["end"]) - t).days) <= tol]
    return best[0] if best else None


def series_table():
    """Index data and dates only (no flows, no fund returns). Non-ETF universe, plus the
    ETF-named series (falsification F4) when their reports have been fetched."""
    parts = [_series_table("targets.csv", "ix", False)]
    if (gates.CACHE / "targets_etf.csv").exists() and (gates.CACHE / "ix_etf").exists():
        parts.append(_series_table("targets_etf.csv", "ix_etf", True))
    return pd.concat(parts, ignore_index=True)


def _series_table(targets_file, ix_dir, etf):
    t = pd.read_csv(gates.CACHE / targets_file, dtype={"cik": str})
    t["active"] = ~t.series_name.str.contains(r"\bINDEX\b", case=False, regex=True, na=False)
    t["style"] = t.series_name.fillna("").map(gates.style)
    best = {}
    for f in sorted((gates.CACHE / ix_dir).glob("*.json")):
        j = json.loads(f.read_text())
        for sid in j["target_series"]:
            rows = None
            for c in sorted(j["series"].get(sid, [])):
                rc = [r for r in j["index_rows"] if r["class"] == c and not gates.is_fund_row(r)]
                if rc:
                    rows = rc
                    break
            prev = best.get(sid)
            if prev is not None and (prev["rows"] or not rows) and prev["j"]["filed"] <= j["filed"]:
                continue
            best[sid] = {"j": j, "rows": rows or []}
    out = []
    for sid, v in best.items():
        j, rows = v["j"], v["rows"]
        if not rows:
            continue
        e = pd.Timestamp(j["report"])
        yr = gates.one_year(rows, j["report"])
        b = [r for r in yr if r["axis"] == "broad"]
        a = [r for r in yr if r["axis"] == "additional"]
        if not b:
            continue
        has_addl = any(r["axis"] == "additional" for r in rows)
        gap = 100 * (a[0]["value"] - b[0]["value"]) if a else (0.0 if not has_addl else np.nan)
        pgap = 0.0 if not has_addl else np.nan
        if a:
            lines = [r for r in (j.get("line_rows") or []) if not gates.is_fund_row(r)]
            vals = [_value_at(lines, m, e - pd.DateOffset(years=k)) for m in (a[0]["member"], b[0]["member"]) for k in (1, 2)]
            if all(x not in (None, 0) for x in vals):
                ra, rb = vals[0] / vals[1] - 1, vals[2] / vals[3] - 1
                pgap = 100 * (ra - rb)
        ps = j.get("prior_semiannual") or {}
        semi = sid in (ps.get("series_with_index_rows") or [])
        out.append({"SERIES_ID": sid, "filed": j["filed"], "report": j["report"], "gap": gap, "placebo_gap": pgap,
                    "semi_exposed": semi, "semi_filed": ps.get("filed") if semi else None})
    d = t.merge(pd.DataFrame(out), on="SERIES_ID")
    d["event"] = pd.to_datetime(d.filed).dt.to_period("M")
    d["exposure"] = [pd.Period(s, "M") if isinstance(s, str) else e for s, e in zip(d.semi_filed, d.event)]
    lag = (d.event - pd.to_datetime(d.report).dt.to_period("M")).apply(lambda x: x.n)
    d = d[lag <= MAX_LAG_MONTHS].copy()
    d["cohort"] = d.fye_month.astype(int)
    d["etf"] = etf
    return d.rename(columns={"cik": "registrant"}).reset_index(drop=True)


def load_flows():
    parts = [pd.read_parquet(gates.CACHE / "flows.parquet")]
    if (gates.CACHE / "flows_etf.parquet").exists():
        parts.append(pd.read_parquet(gates.CACHE / "flows_etf.parquet"))
    return pd.concat(parts, ignore_index=True)[["series_id", "month", "flow", "prev_na"]]


def load_returns():
    """Trailing 12-month fund return, lagged one month (real run only: positive control)."""
    r = pd.read_parquet(ROOT / "nport_panel_data" / "reports.parquet")
    r = r.sort_values(["series_id", "report_date", "filing_date"]).drop_duplicates(["series_id", "report_date"], keep="last")
    r["m3"] = r.report_date.dt.to_period("M")
    parts = [pd.DataFrame({"series_id": r.series_id, "month": r.m3 - lag, "ret": r[f"monthly_total_return{j}"],
                           "filed": r.filing_date}) for j, lag in ((1, 2), (2, 1), (3, 0))]
    m = pd.concat(parts).dropna(subset=["ret"]).sort_values("filed").drop_duplicates(["series_id", "month"], keep="last")
    m = m.sort_values(["series_id", "month"])
    m["lr"] = np.log1p(m.ret.clip(-99, None) / 100)
    m["ret12"] = 100 * np.expm1(m.groupby("series_id").lr.transform(lambda s: s.rolling(12, min_periods=12).sum().shift(1)))
    return m[["series_id", "month", "ret12"]]


# ---------------------------------------------------------------- panel and fits

def panel(data, sample, event_col="event", gap_col="gap", weights="equal", shift=0, leads=False):
    s = sample.dropna(subset=[gap_col]).copy()
    s["ev"] = s[event_col] - shift if shift else s[event_col]
    df = data.F.merge(s[["SERIES_ID", "registrant", "cohort", "style", "ev", gap_col]], left_on="series_id",
                      right_on="SERIES_ID")
    df["rel"] = (df.month - df.ev).apply(lambda x: x.n)
    df = df[(df.rel >= WINDOW[0]) & (df.rel <= WINDOW[1])].copy()
    first = df.sort_values("rel").groupby("series_id").head(1).set_index("series_id")
    big = first.prev_na[first.prev_na >= MIN_NET_ASSETS].index
    df = df[df.series_id.isin(big)]
    pre = df[df.rel < 0].groupby("series_id").size()
    post = df[df.rel >= 0].groupby("series_id").size()
    ok = pre[pre >= MIN_PRE].index.intersection(post[post >= MIN_POST].index)
    df = df[df.series_id.isin(ok)].copy()
    df["stack"] = df.cohort.astype(str) + "|" + df["style"]
    df["q"] = df.month.astype(str)
    df["cik"] = df.registrant
    df["treated"] = 1
    df["pg"] = (df.rel >= 0) * df[gap_col]
    if weights == "assets":
        df["w"] = df.series_id.map(first.prev_na) / df.series_id.map(first.prev_na).mean()
    else:
        df["w"] = 1.0
    if leads:
        for k in range(WINDOW[0] + 1, WINDOW[1] + 1):
            df[f"k{k}"] = (df.rel == k) * df[gap_col]
    return df.reset_index(drop=True)


def main_fit(data, sample, B=0, **kw):
    weights = kw.pop("weights", "equal")
    df = panel(data, sample, weights=weights, **kw)
    r = lde.fit(df, "flow", ["pg"], weighted=(weights != "equal"), boot=("pg", B, SEED) if B else None)
    r["n_series"] = int(df.series_id.nunique())
    return r


def leads_fit(data, sample, **kw):
    df = panel(data, sample, leads=True, **kw)
    ks = [f"k{k}" for k in range(WINDOW[0] + 1, WINDOW[1] + 1)]
    pre = [f"k{k}" for k in range(WINDOW[0] + 1, 0)]
    r = lde.fit(df, "flow", ks, weighted=False, joint=pre)
    r["n_series"] = int(df.series_id.nunique())
    return r


def positive_control(data, sample):
    """Pre-window slope of flows on the lagged trailing 12-month fund return, within
    cohort-style-month cells (no series effect: cross-sectional flow-performance)."""
    df = panel(data, sample)
    df = df[df.rel < 0].merge(data.R, on=["series_id", "month"]).dropna(subset=["ret12"])
    df["series_id"] = "all"   # the engine's series effect then equals the cell effect
    r = lde.fit(df, "flow", ["ret12"], weighted=False)
    c = r["coef"]["ret12"]
    r["pass"] = bool(c["b"] > 0 and c["p"] < 0.05)
    return r


def full_analysis(data, B=9999):
    S = data.S
    samp = S[S.active & ~S.etf]
    o = {"sample": {"series": int(len(samp)), "with_gap": int(samp.gap.notna().sum()),
                    "gap_nonzero": int((samp.gap.fillna(0) != 0).sum())}}
    o["main"] = main_fit(data, samp, B=B)
    o["positive_control"] = positive_control(data, samp) if data.R is not None else None
    o["F1_prior_year_placebo"] = main_fit(data, samp, gap_col="placebo_gap", shift=12)
    o["F2_leads"] = leads_fit(data, samp)
    flat = samp[samp.gap.fillna(1) == 0]
    o["F3_broad_only_count"] = int(len(flat))
    etf = S[S.etf & S.active]
    o["F4_etf_named"] = main_fit(data, etf) if len(etf) else "not available: ETF-named reports not fetched"
    o["R1_asset_weights"] = main_fit(data, samp, weights="assets")
    o["R3_no_december"] = main_fit(data, samp[samp.cohort != 12])
    o["R8_first_exposure_event"] = main_fit(data, samp, event_col="exposure")
    o["R9_drop_semiannual_exposed"] = main_fit(data, samp[~samp.semi_exposed])
    o["R6_wild_bootstrap_p"] = o["main"]["coef"]["pg"].get("p_wild_bootstrap")
    o["verdict"] = verdict(o)
    return o


def verdict(o):
    b = o["main"]["coef"]["pg"]
    pl = o["F1_prior_year_placebo"]["coef"].get("pg", {"b": np.nan, "p": np.nan})
    pc = o["positive_control"]
    cond = {"1_beta_p_lt_0.05": b["p"] < 0.05,
            "2_positive_control": bool(pc and pc["pass"]),
            "3_placebo_p_ge_0.10_and_under_half_beta": pl["p"] >= 0.10 and abs(pl["b"]) < 0.5 * abs(b["b"]),
            "4_leads_joint_p_ge_0.05": o["F2_leads"].get("joint", {}).get("p", np.nan) >= 0.05,
            "5_same_sign_no_december": bool(np.sign(o["R3_no_december"]["coef"]["pg"]["b"]) == np.sign(b["b"]))}
    cond = {k: bool(v) for k, v in cond.items()}
    lo, hi = b["ci95"]
    if all(cond.values()):
        label = "CLEAR EFFECT"
    elif b["p"] >= 0.05 and -SESOI < lo and hi < SESOI:
        label = "PRECISE NULL (bound); idea dropped as a headline"
    elif b["p"] >= 0.05:
        label = "NOT DETECTABLE AT THIS SIZE; idea dropped"
    else:
        label = "STOP CONDITION FAILED; idea dropped"
    return {"conditions": cond, "label": label}


# ---------------------------------------------------------------- size check

def fake_events(S, rng):
    """Same calendar month of the year as each series' real event, in a year (drawn per
    cohort) that keeps the whole window inside 2020-01..2022-12; gaps permuted within
    cohort and style."""
    S = S.copy()
    S["event"] = S["event"].astype("period[M]")
    out = []
    for c, g in S.groupby("cohort"):
        years = [y for y in range(2019, 2024)
                 if all(SIZE_SPAN[0] <= pd.Period(year=y, month=e.month, freq="M") + WINDOW[0] and
                        pd.Period(year=y, month=e.month, freq="M") + WINDOW[1] <= SIZE_SPAN[1] for e in g.event)]
        y = int(rng.choice(years))
        g = g.copy()
        g["event"] = [pd.Period(year=y, month=e.month, freq="M") for e in g.event]
        out.append(g)
    S = pd.concat(out)
    S["gap"] = S.groupby(["cohort", "style"]).gap.transform(lambda x: rng.permutation(x.to_numpy()))
    return S


def size_check(data, runs=100):
    samp = data.S[data.S.active & ~data.S.etf]
    F = data.F[(data.F.month >= SIZE_SPAN[0]) & (data.F.month <= SIZE_SPAN[1])]
    d2 = Data(samp, F)
    res = []
    for r in range(runs):
        rng = np.random.default_rng([SEED, r])
        fs = fake_events(samp, rng)
        c = main_fit(d2, fs)["coef"]["pg"]
        res.append({"run": r, "b": c["b"], "se": c["se"], "p": c["p"]})
    p = np.array([x["p"] for x in res])
    b = np.array([x["b"] for x in res])
    return {"runs": runs, "seed": SEED, "span": [str(SIZE_SPAN[0]), str(SIZE_SPAN[1])],
            "rejection_5pct": float((p < 0.05).mean()), "pass_2_to_8pct": bool(0.02 <= (p < 0.05).mean() <= 0.08),
            "beta_sd": float(b.std()), "mean_se": float(np.mean([x["se"] for x in res])), "runs_detail": res}


def check_binding(text):
    lde.check_binding(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["size", "real"])
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--prereg")
    a = ap.parse_args()
    if a.mode == "size":
        data = Data(series_table(), load_flows())
        out = size_check(data, a.runs)
        (ROOT / "results" / "tsr_size_check.json").write_text(json.dumps(out, indent=1))
        print(json.dumps({k: v for k, v in out.items() if k != "runs_detail"}, indent=1))
        return
    if not a.prereg:
        raise SystemExit("--prereg <commit> required")
    txt = subprocess.run(["git", "show", f"{a.prereg}:{PREREG}"], capture_output=True, text=True, cwd=ROOT)
    if txt.returncode:
        raise SystemExit(f"cannot read {PREREG} at {a.prereg}")
    check_binding(txt.stdout)
    data = Data(series_table(), load_flows(), load_returns())
    out = full_analysis(data)
    out["prereg_commit"] = a.prereg
    out["code_commit"] = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    (ROOT / "results" / "tsr_estimate.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out["verdict"], indent=1))


if __name__ == "__main__":
    main()
