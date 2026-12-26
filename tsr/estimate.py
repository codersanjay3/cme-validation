"""
estimate.py: the estimates of docs/tsr/PREREGISTRATION.md (sections 6 to 10).

    flow[i,t] = alpha[i] + gamma[cohort, event month, style, t] + beta * Post[i,t] * Gap[i] + e[i,t]

Regression engine: lameduck/estimate.py `fit` (weighted alternating projections, CR1 by
registrant with t(G-1), restricted wild cluster bootstrap, joint Wald), reused unchanged.
Its "stack" is the cohort-by-event-month-by-style cell here, so its fixed effects are series
and cell-by-calendar-month, the pre-registered ones (section 6).

Implemented (section 8, 9): main beta with wild bootstrap (R6); positive control (7);
F1 prior-year placebo with the same-graph placebo gap; F2 leads with the path
(figures/tsr_leads.png in the real run); F3 broad-only vs |gap| < 1; F4 ETFs; R0 stacked
difference over years; R1 asset weights; R2 window -3..+3; R3 no December; R5 closest-style
additional index; R7 registrant-by-month effects; R8 first-exposure event; R9 drop
semiannual-exposed. R4 is dropped (section 9). Verdict: section 10, a failed positive
control first.

Modes (run from the repo root):
    python tsr/estimate.py sample                  sample counts by exclusion reason (index
                                                   data and dates only)
    python tsr/estimate.py size                    blind size check, fake 2020-2022 events
    python tsr/estimate.py real --prereg <commit>  refuses unless check_binding passes: the
                                                   commit exists and is an ancestor of HEAD,
                                                   its pre-registration header has the exact
                                                   line "**Status: BINDING...", the working
                                                   file is identical to it, and the
                                                   pre-registration and code are committed
Outputs: results/tsr_sample.json, results/tsr_size_check.json, results/tsr_estimate.json.

Blindness: `sample` reads no flow. `size` reads flows only in 2020-01 to 2022-12, aligned to
fake events, with gaps permuted within cohort and style. Fund returns are read only by
`real` (positive control).
"""
import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import flows  # noqa: E402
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

SMALL_IDX = re.compile(r"RUSSELL 2000|RUSSELL MICROCAP|S&P (SMALLCAP )?600|MSCI USA SMALL|CRSP US SMALL")
MID_IDX = re.compile(r"RUSSELL MIDCAP|RUSSELL 2500|S&P (MIDCAP )?400|CRSP US MID")
LARGE_IDX = re.compile(r"RUSSELL 1000|RUSSELL TOP 200|S&P 500|S&P 100\b|CRSP US LARGE")


def index_style(name):
    """gates.style for an index name, reading index-family size words (Russell 2000,
    S&P 400, ...) as small, mid or large (robustness R5)."""
    n = (name or "").upper()
    word = "SMALL" if SMALL_IDX.search(n) else "MID" if MID_IDX.search(n) else "LARGE" if LARGE_IDX.search(n) else ""
    return gates.style(f"{n} {word}")


def closest_additional(fund_style, add_rows):
    """R5: among the 1-year additional rows, the one with the fund's style label, else the
    one sharing its size or value/growth tilt, else the first (document order)."""
    if not add_rows:
        return None
    labs = [index_style(r.get("name")) for r in add_rows]
    for r, lab in zip(add_rows, labs):
        if lab == fund_style:
            return r
    if "_" in fund_style:
        size, tilt = fund_style.split("_")
        for r, lab in zip(add_rows, labs):
            if "_" in lab:
                s2, t2 = lab.split("_")
                if (size != "allcap" and s2 == size) or (tilt != "blend" and t2 == tilt):
                    return r
    return add_rows[0]


def semi_info(j, sid):
    """(showed index rows in a semiannual report before the annual one, its filing date).
    Per-series field when fetched, else the 2026-12-09 registrant-level flag (lower bound).
    The date is returned only when that report showed index rows: a semiannual report
    without the comparison is not an exposure (R8), whichever field is used."""
    by = j.get("prior_semiannual_by_series")
    if by is not None:
        x = by.get(sid) or {}
        semi = bool(x.get("has_index_rows"))
        return semi, (x.get("filed") if semi else None)
    ps = j.get("prior_semiannual") or {}
    semi = sid in (ps.get("series_with_index_rows") or [])
    return semi, (ps.get("filed") if semi else None)


def _series_table(t, ix_dir="ix"):
    """t: targets with active, style, etf (gates.load_targets). Returns (series frame,
    exclusion counts for the active non-ETF series). Index data and dates only."""
    best = {}
    for f in sorted((gates.CACHE / ix_dir).glob("*.json")):
        j = json.loads(f.read_text())
        for sid in j["target_series"]:
            rows = gates.pick_class_rows(j, sid)
            prev = best.get(sid)
            if prev is not None and (prev["rows"] or not rows) and prev["j"]["filed"] <= j["filed"]:
                continue
            best[sid] = {"j": j, "rows": rows or []}
    styl = dict(zip(t.SERIES_ID, t["style"]))
    out, why = [], {}
    for sid, v in best.items():
        j, rows = v["j"], v["rows"]
        if not rows:
            why[sid] = "no_index_rows"
            continue
        yr = gates.one_year(rows, j["report"])
        b = [r for r in yr if r["axis"] == "broad"]
        a = [r for r in yr if r["axis"] == "additional"]
        if not b:
            why[sid] = ("no_broad_axis_row" if not any(r["axis"] == "broad" for r in rows)
                        else "broad_row_without_1y_return")
            continue
        has_addl = any(r["axis"] == "additional" for r in rows)
        if not a and has_addl:
            why[sid] = "additional_row_without_1y_return"
        gap = 100 * (a[0]["value"] - b[0]["value"]) if a else (0.0 if not has_addl else np.nan)
        ac = closest_additional(styl.get(sid, "allcap_blend"), a)
        gap_closest = 100 * (ac["value"] - b[0]["value"]) if a else gap
        pgap = 0.0 if not has_addl else np.nan
        if a:
            ra = gates.graph_return(j, sid, a[0]["member"], a[0]["value"])
            rb = gates.graph_return(j, sid, b[0]["member"], b[0]["value"])
            if ra is not None and rb is not None:
                pgap = 100 * (ra - rb)
        semi, sfiled = semi_info(j, sid)
        old_flag = j.get("prior_semiannual_by_series") is None and not ix_dir.startswith("ix_etf")
        out.append({"SERIES_ID": sid, "filed": j["filed"], "report": j["report"], "gap": gap,
                    "gap_closest": gap_closest, "placebo_gap": pgap, "broad_only": float(not has_addl),
                    "semi_exposed": semi, "semi_filed": sfiled, "semi_from_old_flag": old_flag})
    cols = ["SERIES_ID", "filed", "report", "gap", "gap_closest", "placebo_gap", "broad_only", "semi_exposed", "semi_filed", "semi_from_old_flag"]
    d = t.merge(pd.DataFrame(out, columns=cols), on="SERIES_ID")
    d["event"] = pd.to_datetime(d.filed).dt.to_period("M")
    d["exposure"] = [pd.Period(s, "M") if isinstance(s, str) else e for s, e in zip(d.semi_filed, d.event)]
    lag = (d.event - pd.to_datetime(d.report).dt.to_period("M")).apply(lambda x: x.n)
    for sid in d.SERIES_ID[lag > MAX_LAG_MONTHS]:
        why[sid] = "filed_more_than_4_months_after_fye"
    d = d[lag <= MAX_LAG_MONTHS].copy()
    d["cohort"] = d.fye_month.astype(int)
    d = d.rename(columns={"cik": "registrant"}).reset_index(drop=True)
    act = set(t.SERIES_ID[t.active & ~t.etf])
    s = d[d.SERIES_ID.isin(act)]
    counts = {"active_non_etf_universe": len(act),
              "matched_with_index_rows": int(sum(sid in act and bool(v["rows"]) for sid, v in best.items())),
              "no_report_found": int(len(act - set(best))),
              "excluded": {k: int(sum(1 for sid, w in why.items() if sid in act and w == k))
                           for k in ("no_index_rows", "no_broad_axis_row", "broad_row_without_1y_return",
                                     "filed_more_than_4_months_after_fye")},
              "kept": int(len(s)), "gap_nonzero": int((s.gap.notna() & (s.gap != 0)).sum()),
              "broad_only_gap_0": int((s.broad_only == 1).sum()),
              "gap_zero_with_additional": int(((s.gap == 0) & (s.broad_only == 0)).sum()),
              "no_gap_additional_without_1y_return": int(s.gap.isna().sum()),
              "with_gap": int(s.gap.notna().sum()),
              "placebo_gap_available": int((s.placebo_gap.notna() & (s.broad_only == 0)).sum()),
              "semiannual_exposed": int(s.semi_exposed.sum()),
              "semiannual_exposed_is_lower_bound": bool(s.semi_from_old_flag.any())}
    return d, counts


def series_table(with_counts=False):
    """Index data and dates only (no flows, no fund returns). Universe after the ETF flag;
    the ticker-flagged ETFs are kept with etf=True, and the ETF-named series are added
    (etf=True) when their reports have been fetched (`fetch.py --etf`): falsification F4."""
    d, counts = _series_table(gates.load_targets(with_etf=True))
    fa = d[d.etf & d.active]
    counts["ticker_flagged_etf"] = {"kept_active": int(len(fa)), "gap_nonzero": int((fa.gap.notna() & (fa.gap != 0)).sum())}
    if (gates.CACHE / "targets_etf.csv").exists() and (gates.CACHE / "ix_etf").exists():
        te = pd.read_csv(gates.CACHE / "targets_etf.csv", dtype={"cik": str})
        te = te[te.SERIES_ID.notna()].copy()
        te["active"] = ~te.series_name.str.contains(r"\bINDEX\b", case=False, regex=True, na=False)
        te["style"] = te.series_name.fillna("").map(gates.style)
        te["etf"] = True
        e, ce = _series_table(te, "ix_etf")
        d = pd.concat([d, e], ignore_index=True)
        fil = [json.loads(f.read_text()) for f in sorted((gates.CACHE / "ix_etf").glob("*.json"))]
        rows = {sid for j in fil for sid in j["target_series"] if gates.pick_class_rows(j, sid)}
        ea = e[e.active]
        counts["etf_named"] = {
            "targets": int(len(te)), "target_registrants": int(te.cik.nunique()),
            "filings": len(fil), "filing_registrants": len({j["cik"] for j in fil}),
            "series_with_index_rows": len(rows & set(te.SERIES_ID)),
            "kept_with_broad_row": int(len(e)), "with_gap": int(e.gap.notna().sum()),
            "gap_nonzero": int((e.gap.notna() & (e.gap != 0)).sum()),
            "f4_active_kept": int(len(ea)), "f4_active_gap_nonzero": int((ea.gap.notna() & (ea.gap != 0)).sum()),
            "note": "ETF-named series from fetch.py --etf; the 222 ticker-flagged ETFs are counted in ticker_flagged_etf"}

    return (d, counts) if with_counts else d


def load_flows():
    parts = [pd.read_parquet(gates.CACHE / "flows.parquet")]
    if (gates.CACHE / "flows_etf.parquet").exists():
        parts.append(pd.read_parquet(gates.CACHE / "flows_etf.parquet"))
    return pd.concat(parts, ignore_index=True)[["series_id", "month", "flow", "prev_na"]]


def load_returns():
    """Lagged trailing 12-month fund return from 12 consecutive months (flows.load_returns),
    winsorized at the 1st and 99th percentiles over the non-ETF universe (section 7).
    Real run only: positive control."""
    return flows.winsor_returns(flows.load_returns(), set(gates.load_targets().SERIES_ID))[0]


# ---------------------------------------------------------------- panel and fits

def panel(data, sample, event_col="event", gap_col="gap", weights="equal", shift=0, leads=False, window=WINDOW):
    """Event-window panel. Cells ("stack" for the engine) are cohort by event month by style
    (section 6), so the engine's effects are series and cell-by-calendar-month: within a cell
    every series has the same event month, and Post's main effect is absorbed."""
    s = sample.dropna(subset=[gap_col]).copy()
    s["ev"] = s[event_col] - shift if shift else s[event_col]
    df = data.F.merge(s[["SERIES_ID", "registrant", "cohort", "style", "ev", gap_col]], left_on="series_id",
                      right_on="SERIES_ID")
    df["rel"] = (df.month - df.ev).apply(lambda x: x.n)
    df = df[(df.rel >= window[0]) & (df.rel <= window[1])].copy()
    first = df.sort_values("rel").groupby("series_id").head(1).set_index("series_id")
    big = first.prev_na[first.prev_na >= MIN_NET_ASSETS].index
    df = df[df.series_id.isin(big)]
    pre = df[df.rel < 0].groupby("series_id").size()
    post = df[df.rel >= 0].groupby("series_id").size()
    min_pre, min_post = min(MIN_PRE, -window[0]), min(MIN_POST, window[1] + 1)
    ok = pre[pre >= min_pre].index.intersection(post[post >= min_post].index)
    df = df[df.series_id.isin(ok)].copy()
    df["stack"] = df.cohort.astype(str) + "|" + df.ev.astype(str) + "|" + df["style"]
    df["q"] = df.month.astype(str)
    df["cik"] = df.registrant
    df["treated"] = 1
    df["pg"] = (df.rel >= 0) * df[gap_col]
    if weights == "assets":
        df["w"] = df.series_id.map(first.prev_na) / df.series_id.map(first.prev_na).mean()
    else:
        df["w"] = 1.0
    if leads:
        for k in range(window[0] + 1, window[1] + 1):
            df[f"k{k}"] = (df.rel == k) * df[gap_col]
    return df.reset_index(drop=True)


def _absorb_extra(df, cols, extra):
    """Residualize cols on the engine's two effects plus `extra` (a list of column names
    forming one more effect), so that lde.fit's own demeaning is then a no-op (R7)."""
    g1 = df.groupby(["stack", "series_id"], sort=False).ngroup().to_numpy()
    g2 = df.groupby(["stack", "q"], sort=False).ngroup().to_numpy()
    g3 = df.groupby(extra, sort=False).ngroup().to_numpy()
    M = lde.demean(df[cols].to_numpy(float), np.ones(len(df)), [g1, g2, g3])
    df = df.copy()
    df[cols] = M
    return df


def main_fit(data, sample, B=0, extra_fe=None, **kw):
    weights = kw.pop("weights", "equal")
    df = panel(data, sample, weights=weights, **kw)
    if extra_fe:
        df = _absorb_extra(df, ["flow", "pg"], extra_fe)
    r = lde.fit(df, "flow", ["pg"], weighted=(weights != "equal"), boot=("pg", B, SEED) if B else None)
    r["n_series"] = int(df.series_id.nunique())
    return r


def leads_fit(data, sample, window=WINDOW, **kw):
    df = panel(data, sample, leads=True, window=window, **kw)
    ks = [f"k{k}" for k in range(window[0] + 1, window[1] + 1)]
    pre = [f"k{k}" for k in range(window[0] + 1, 0)]
    r = lde.fit(df, "flow", ks, weighted=False, joint=pre)
    r["n_series"] = int(df.series_id.nunique())
    r["path"] = [{"month": int(k[1:]), **{x: r["coef"][k][x] for x in ("b", "se", "ci95")}}
                 for k in ks if k in r["coef"]]
    r["reference_month"] = window[0]
    return r


def plot_leads(r, path):
    """F2 path: coefficients and 95% intervals by event month (reference month omitted)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    m = [x["month"] for x in r["path"]]
    b = np.array([x["b"] for x in r["path"]])
    lo = np.array([x["ci95"][0] for x in r["path"]])
    hi = np.array([x["ci95"][1] for x in r["path"]])
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.axhline(0, color="0.6", lw=0.8)
    ax.axvline(-0.5, color="0.6", lw=0.8, ls=":")
    ax.errorbar(m, b, yerr=[b - lo, hi - b], fmt="o", color="#1f4e79", capsize=3)
    ax.set_xlabel(f"Month relative to the N-CSR filing (reference: month {r['reference_month']})")
    ax.set_ylabel("Gap x month coefficient (% of assets per point)")
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def stacked_difference(data, sample):
    """R0: real minus prior-year beta in one model. Each year has its own series and
    cell-by-month effects (stacks prefixed by year); the coefficient on
    Post x Gap x real-year is the difference; registrant clusters."""
    s = sample.dropna(subset=["gap", "placebo_gap"])
    s = s[s.broad_only == 0]
    real = panel(data, s, gap_col="gap").assign(year="real")
    real["x"] = real["pg"]
    plac = panel(data, s, gap_col="placebo_gap", shift=12).assign(year="prior")
    plac["x"] = plac["pg"]
    df = pd.concat([real, plac], ignore_index=True)
    df["stack"] = df["year"] + "|" + df["stack"]
    df["x_real"] = df["x"] * (df["year"] == "real")
    r = lde.fit(df, "flow", ["x", "x_real"], weighted=False)
    r["n_series"] = int(s.SERIES_ID.isin(df.series_id).sum())
    r["difference"] = r["coef"].get("x_real")
    return r


def broad_only_fit(data, sample, band=1.0):
    """F3: broad-only series against gap-sample series with |gap| < band points, in the
    section 6 model: the coefficient on Post x BroadOnly."""
    s = sample[(sample.broad_only == 1) | ((sample.broad_only == 0) & (sample.gap.abs() < band))]
    r = main_fit(data, s, gap_col="broad_only")
    r["n_broad_only"] = int((s.broad_only == 1).sum())
    r["n_near_zero_gap"] = int((s.broad_only == 0).sum())
    return r


def positive_control(data, sample):
    """Pre-window slope of flows on the lagged trailing 12-month fund return, within
    section 6 cells by month (no series effect: cross-sectional flow-performance)."""
    df = panel(data, sample)
    df = df[df.rel < 0].merge(data.R, on=["series_id", "month"]).dropna(subset=["ret12"])
    df["series_id"] = "all"   # the engine's series effect then equals the cell effect
    r = lde.fit(df, "flow", ["ret12"], weighted=False)
    c = r["coef"]["ret12"]
    r["pass"] = bool(c["b"] > 0 and c["p"] < 0.05)
    return r


def _try(f, *a, **kw):
    try:
        return f(*a, **kw)
    except Exception as e:   # a robustness fit that cannot be estimated is reported, not fatal
        return {"error": f"{type(e).__name__}: {e}"}


def full_analysis(data, B=9999):
    S = data.S
    samp = S[S.active & ~S.etf]
    o = {"sample": {"series": int(len(samp)), "with_gap": int(samp.gap.notna().sum()),
                    "gap_nonzero": int((samp.gap.fillna(0) != 0).sum()),
                    "broad_only_gap_0": int((samp.broad_only == 1).sum())}}
    o["main"] = main_fit(data, samp, B=B)
    o["positive_control"] = positive_control(data, samp) if data.R is not None else None
    o["F1_prior_year_placebo"] = main_fit(data, samp, gap_col="placebo_gap", shift=12)
    o["F2_leads"] = leads_fit(data, samp)
    o["F3_broad_only_vs_near_zero_gap"] = _try(broad_only_fit, data, samp)
    etf = S[S.etf & S.active]
    o["F4_etf"] = main_fit(data, etf) if len(etf) else "not available: no ETF reports in the cache"
    o["R0_difference_over_years"] = _try(stacked_difference, data, samp)
    o["R1_asset_weights"] = main_fit(data, samp, weights="assets")
    o["R2_window_minus3_plus3"] = main_fit(data, samp, window=(-3, 3))
    o["R3_no_december"] = main_fit(data, samp[samp.cohort != 12])
    o["R4_prospectus_event"] = "dropped before sign-off (section 9): no per-series prospectus dates"
    o["R5_closest_style_additional_index"] = main_fit(data, samp, gap_col="gap_closest")
    o["R6_wild_bootstrap_p"] = o["main"]["coef"]["pg"].get("p_wild_bootstrap")
    o["R7_registrant_by_month_fe"] = _try(main_fit, data, samp, extra_fe=["cik", "q"])
    o["R8_first_exposure_event"] = main_fit(data, samp, event_col="exposure")
    o["R9_drop_semiannual_exposed"] = main_fit(data, samp[~samp.semi_exposed.astype(bool)])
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
    if not cond["2_positive_control"]:
        # Sections 7 and 10: a failed (or missing) positive control means the data or the
        # construction are wrong; beta is not interpreted (no bound, no "not detectable").
        label = "STOP CONDITION FAILED (positive control); beta not interpreted; idea dropped"
    elif all(cond.values()):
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
    """Real events moved back by a whole number of years (drawn per cohort) so that every
    window of the cohort lies inside 2020-01..2022-12. Calendar months and the cohort's
    real spread of filing months (including any straddle of a year end) are kept; gaps are
    permuted within cohort and style."""
    S = S.copy()
    S["event"] = S["event"].astype("period[M]")
    out = []
    for c, g in S.groupby("cohort"):
        ks = [k for k in range(1, 10)
              if all(SIZE_SPAN[0] <= e - 12 * k + WINDOW[0] and e - 12 * k + WINDOW[1] <= SIZE_SPAN[1] for e in g.event)]
        if not ks:
            raise ValueError(f"cohort {c}: no whole-year shift fits its windows in the size-check span")
        k = int(rng.choice(ks))
        g = g.copy()
        g["event"] = [e - 12 * k for e in g.event]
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


# ---------------------------------------------------------------- sign-off guard

STATUS_LINE = re.compile(r"\*\*Status: BINDING\b[^\n]*")
NOT_BINDING = re.compile(r"\b(DRAFT|NOT|PENDING|AWAIT\w*|PROPOSED|TENTATIVE|UNTIL|UNLESS|ONCE|IF)\b|\?", re.I)


def check_binding_text(text):
    """The header block (before the first '## ' section) must contain exactly one status
    line, it must read '**Status: BINDING...' exactly, and neither it nor the title may say
    draft, not, pending, awaiting, proposed, tentative, until, unless, once or if."""
    head = re.split(r"^## ", text, maxsplit=1, flags=re.M)[0]
    status = [ln.strip() for ln in head.splitlines() if re.search(r"status\s*:", ln, re.I)]
    if len(status) != 1:
        raise SystemExit(f"{PREREG}: need exactly one status line in the header, found {len(status)}; real run refused.")
    ln = status[0]
    if not STATUS_LINE.fullmatch(ln):
        raise SystemExit(f"{PREREG}: status line is not '**Status: BINDING...'; real run refused.")
    title = head.strip().splitlines()[0] if head.strip() else ""
    if NOT_BINDING.search(ln[len("**Status: BINDING"):]) or re.search(r"DRAFT", title, re.I):
        raise SystemExit(f"{PREREG}: header still qualifies the status (draft/not/pending/...); real run refused.")


def _git(root, *args, binary=False):
    r = subprocess.run(["git", *args], capture_output=True, cwd=root, text=not binary)
    return r.returncode, r.stdout


def check_binding(commit, root=ROOT, code_paths=("tsr", "lameduck/estimate.py")):
    """Refuse the real run unless:
    1. `commit` names an existing commit (stored as its full hash) that is HEAD or an
       ancestor of HEAD;
    2. the pre-registration at that commit passes check_binding_text;
    3. the working copy's pre-registration is byte-identical to that commit's (sha256);
    4. the pre-registration and the estimation code have no uncommitted change.
    Returns the record stored with the results."""
    rc, full = _git(root, "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
    if rc or not full.strip():
        raise SystemExit(f"--prereg {commit}: no such commit; real run refused.")
    full = full.strip()
    rc, _ = _git(root, "merge-base", "--is-ancestor", full, "HEAD")
    if rc:
        raise SystemExit(f"--prereg {full}: not an ancestor of HEAD; real run refused.")
    rc, blob = _git(root, "show", f"{full}:{PREREG}", binary=True)
    if rc:
        raise SystemExit(f"cannot read {PREREG} at {full}; real run refused.")
    check_binding_text(blob.decode("utf-8"))
    work = Path(root) / PREREG
    if not work.exists() or hashlib.sha256(work.read_bytes()).hexdigest() != hashlib.sha256(blob).hexdigest():
        raise SystemExit(f"working {PREREG} differs from the one at {full}; real run refused.")
    rc, dirty = _git(root, "status", "--porcelain", "--", PREREG, *code_paths)
    if rc or dirty.strip():
        raise SystemExit(f"uncommitted changes to the pre-registration or the code:\n{dirty}real run refused.")
    _, head = _git(root, "rev-parse", "HEAD")
    return {"prereg_commit": full, "prereg_sha256": hashlib.sha256(blob).hexdigest(), "code_commit": head.strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["size", "sample", "real"])
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--prereg")
    a = ap.parse_args()
    if a.mode == "sample":
        _, counts = series_table(with_counts=True)
        out = {"script": "tsr/estimate.py sample", "note": "index data and dates only; no flow or fund return read",
               **counts}
        (ROOT / "results" / "tsr_sample.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out, indent=1))
        return
    if a.mode == "size":
        data = Data(series_table(), load_flows())
        out = size_check(data, a.runs)
        (ROOT / "results" / "tsr_size_check.json").write_text(json.dumps(out, indent=1))
        print(json.dumps({k: v for k, v in out.items() if k != "runs_detail"}, indent=1))
        return
    if not a.prereg:
        raise SystemExit("--prereg <commit> required")
    rec = check_binding(a.prereg)
    data = Data(series_table(), load_flows(), load_returns())
    out = full_analysis(data)
    out.update(rec)
    plot_leads(out["F2_leads"], ROOT / "figures" / "tsr_leads.png")
    (ROOT / "results" / "tsr_estimate.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out["verdict"], indent=1))


if __name__ == "__main__":
    main()
