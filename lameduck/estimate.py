"""
estimate.py: the pre-registered lame-duck estimate (docs/lameduck/PREREGISTRATION.md,
PR #18). Section numbers below refer to that file.

Modes (run from the repo root):
  python lameduck/estimate.py size [--runs 100]
      Step 2 (section 12). Fake events on control series only: for each real usable
      announcement, the same announcement and end dates and the same number of series, but
      the series are drawn from equity funds that never appear in lameduck_events.csv.
      Reports the share of runs with p < 0.05 for beta. Output: results/lameduck_size_check.json
  python lameduck/estimate.py real --prereg <commit>
      Step 3. Refuses to run unless PREREGISTRATION.md at <commit> is marked BINDING (see check_binding).
      Output: results/lameduck_estimate.json

Blindness. In size mode the outcome columns (turnover, flows) of every series in
lameduck_events.csv are never read from disk (parquet row filter). Treated report dates and
the equity test (stock count, equity share), with no outcomes, are used exactly as in
lameduck/coverage.py.

Implementation choices the pre-registration leaves open (fixed here, before any outcome):
- A control needs at least 2 rows in its stack's span (one row is absorbed by its own fixed
  effect). Controls are drawn with numpy default_rng([20261128, variant, adsh digits]).
- "No event from 12 months before the stack's first treated row to 12 months after its
  last": an event blocks a series if its [announcement, end] interval (announcement only,
  if no end) overlaps that window; a departure filing blocks it if its date is inside.
- Cluster-robust variance CR1: G/(G-1) * (N-1)/(N-K), K = slopes + quarter-by-stack
  levels (series-by-stack effects are nested in clusters). p from t(G-1); joint tests F(q, G-1).
- F1 (fake date): treated rows dated before the real announcement only; a series enters if
  it has at least 2 fake-pre and 1 fake-lame row (fake post rows may be cut off by the real
  announcement). Fresh controls by the usual rule for the fake span.
- F2 (leads): within each treated series the earliest kept pre row is the reference; lead
  dummies for the later pre rows k = -3, -2, -1.
- Wild cluster bootstrap: restricted (null imposed), Rademacher, bootstrap-t with CR1.
- Size check: each fake announcement uses the end date of the real announcement's first
  series for all its fake series. Fake series must also have no departure filing within 24
  months of the window. Controls exclude every series in lameduck_events.csv (blindness).
- Sole vs team split (section 9 item 7) dropped: see lameduck/departures.py.

Weights (amendment to the draft, 2026-11-29, before sign-off). The draft's section 6 gave
treated rows 1/(treated series) and control rows 1/(controls), so a stack's 1 to 3 treated
series carried half its weight. The synthetic test found that this makes the quarter-by-stack
effects absorb treated noise: under iid noise the CR1 standard error was 0.81 of the true
spread and the test rejected 13% of the time at 5% (wild bootstrap no better). Primary weights
are now 1/(treated series in the announcement) for EVERY row of the stack, treated and
control: each announcement still counts once, and within a stack every series counts the
same (SE ratio 1.19, rejection 2%; unweighted 1.10 and 4%). The draft weights are kept as
robustness R0. See test_estimate.test_weights_monte_carlo.
"""
import argparse, json, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "nport_panel_data"
SEED = 20261128
N_CONTROLS = 200
PRE_KEEP, POST_KEEP = 4, 4
MIN_PRE, MIN_LAME, MIN_POST, MIN_CTRL_ROWS = 2, 1, 2, 2
FAKE_SHIFT = pd.Timedelta(days=365)
PAD = pd.DateOffset(months=12)
PREREG = "docs/lameduck/PREREGISTRATION.md"
MAX_LAME_IDX = 5  # event-time path: lame reports 0..5, the 6th and later pooled into 5


# ---------------------------------------------------------------- data

@dataclass
class Data:
    dates: dict             # series_id -> (report_date array, prev_report_date array), gap-3 rows
    rows: pd.DataFrame      # series_id, report_date, prev_report_date (gap-3 rows, no outcomes)
    out: Optional[pd.DataFrame]  # series_id, report_date, y_min, y_split, flow
    info: pd.DataFrame      # series_id, report_date, is_eq (per report, sorted)
    cik: pd.Series          # series_id -> registrant_cik (latest)
    events: pd.DataFrame    # series_id, adsh, ann, end, end_source, n_series_in_filing
    busy: pd.DataFrame      # series_id, b0, b1 (events and departures)
    code: np.ndarray        # integer series code of each row in `rows`
    sids: np.ndarray        # series_id of each code


def build_data(rows, info, cik, events, departures, out):
    rows = rows.sort_values(["series_id", "report_date"]).reset_index(drop=True)
    dates = {k: (g.report_date.to_numpy(), g.prev_report_date.to_numpy())
             for k, g in rows.groupby("series_id", sort=False)}
    ev = events.copy()
    ev["n_series_in_filing"] = ev.groupby("adsh").series_id.transform("nunique")
    b_ev = pd.DataFrame({"series_id": ev.series_id, "b0": ev.ann, "b1": ev.end.fillna(ev.ann)})
    b_dep = pd.DataFrame({"series_id": departures.series_id, "b0": departures.filed, "b1": departures.filed})
    busy = pd.concat([b_ev, b_dep], ignore_index=True)
    code, sids = pd.factorize(rows.series_id)
    return Data(dates, rows, out, info.sort_values(["series_id", "report_date"]).reset_index(drop=True),
                cik, ev, busy, code, np.asarray(sids))


def load_events():
    ev = pd.read_csv(ROOT / "results" / "lameduck_events.csv", dtype=str, keep_default_na=False)
    ev["ann"] = pd.to_datetime(ev.filed)
    ev["end"] = pd.to_datetime(ev.end.replace("", None), errors="coerce")
    return ev[["series_id", "adsh", "ann", "end", "end_source"]]


def load_real_data(exclude_outcomes=frozenset()):
    """Outcome columns are read only for series NOT in exclude_outcomes."""
    events = load_events()
    dep = pd.read_csv(ROOT / "results" / "lameduck_departures.csv", dtype=str)
    dep["filed"] = pd.to_datetime(dep.filed)
    t = pd.read_parquet(D / "tau.parquet", columns=["series_id", "report_date", "prev_report_date", "gap_months"])
    t = t[t.gap_months == 3].drop(columns="gap_months")
    r = pd.read_parquet(D / "reports.parquet", columns=["series_id", "report_date", "registrant_cik",
                                                        "net_assets", "n_stocks", "eq_value_usd"])
    info = pd.DataFrame({"series_id": r.series_id, "report_date": r.report_date,
                         "is_eq": (r.n_stocks >= 20) & (r.eq_value_usd >= 0.8 * r.net_assets)})
    cik = r.sort_values("report_date").groupby("series_id").registrant_cik.last()
    flt = [("series_id", "not in", sorted(exclude_outcomes))] if exclude_outcomes else None
    o = pd.read_parquet(D / "tau.parquet", columns=["series_id", "report_date", "prev_report_date", "gap_months",
                                                    "turnover_min", "turnover_split"], filters=flt)
    o = o[o.gap_months == 3]
    fl = pd.read_parquet(D / "reports.parquet", filters=flt,
                         columns=["series_id", "report_date", "net_assets"] +
                                 [f"{k}_flow_mon{m}" for k in ("sales", "reinvestment", "redemption") for m in (1, 2, 3)])
    net = sum(fl[f"sales_flow_mon{m}"] + fl[f"reinvestment_flow_mon{m}"] - fl[f"redemption_flow_mon{m}"] for m in (1, 2, 3))
    fl = pd.DataFrame({"series_id": fl.series_id, "report_date": fl.report_date, "net": net, "na": fl.net_assets})
    o = o.merge(fl[["series_id", "report_date", "net"]], on=["series_id", "report_date"], how="left")
    o = o.merge(fl[["series_id", "report_date", "na"]].rename(columns={"report_date": "prev_report_date"}),
                on=["series_id", "prev_report_date"], how="left")
    out = pd.DataFrame({"series_id": o.series_id, "report_date": o.report_date,
                        "y_min": np.log(o.turnover_min + 0.01),
                        "y_split": np.where(o.turnover_split > 1e-3, np.log(o.turnover_split.clip(lower=1e-3)), np.nan),
                        "flow": np.where(o.na > 0, o.net / o.na, np.nan)})
    return build_data(t, info, cik, events, dep, out)


# ---------------------------------------------------------------- event timing

def phase_rows(data, sid, A, E, upper=None, lame_mode="binary"):
    """Kept rows of one treated series (section 4), or None if the series has no rows."""
    d = data.dates.get(sid)
    if d is None:
        return None
    rd, pv = d
    if upper is not None:
        m = rd < np.datetime64(upper)
        rd, pv = rd[m], pv[m]
    A64, E64 = np.datetime64(A), np.datetime64(E)
    pre = np.where(rd < A64)[0][-PRE_KEEP:]
    lame = np.where((rd >= A64) & (rd <= E64))[0]
    post = np.where(rd > E64)[0][:POST_KEEP]
    span = (rd[lame] - np.maximum(pv[lame], A64)) / (rd[lame] - pv[lame])
    if lame_mode == "full_only":
        lame, span = lame[span >= 1], span[span >= 1]
    n = len(pre)
    f = pd.DataFrame({
        "report_date": np.concatenate([rd[pre], rd[lame], rd[post]]),
        "lame": np.r_[np.zeros(n), span if lame_mode == "share" else np.ones(len(lame)), np.zeros(len(post))],
        "post": np.r_[np.zeros(n + len(lame)), np.ones(len(post))],
        "k": np.r_[np.arange(-n, 0), np.zeros(len(lame) + len(post))],
        "li": np.r_[np.full(n, -1), np.minimum(np.arange(len(lame)), MAX_LAME_IDX), np.full(len(post), -1)],
        "pi": np.r_[np.zeros(n + len(lame)), np.arange(1, len(post) + 1)],
    })
    f.attrs.update(n_pre=n, n_lame=len(lame), n_post=len(post))
    return f


def usable_ids(data, A, E):
    """Series with at least 2 pre, 1 lame and 2 post rows for dates (A, E): counts only."""
    rd = data.rows.report_date.to_numpy()
    A64, E64 = np.datetime64(A), np.datetime64(E)
    n = len(data.sids)
    pre = np.bincount(data.code, rd < A64, minlength=n)
    lame = np.bincount(data.code, (rd >= A64) & (rd <= E64), minlength=n)
    post = np.bincount(data.code, rd > E64, minlength=n)
    return set(data.sids[(pre >= MIN_PRE) & (lame >= MIN_LAME) & (post >= MIN_POST)])


def usable(f, min_post=MIN_POST):
    return f is not None and f.attrs["n_pre"] >= MIN_PRE and f.attrs["n_lame"] >= MIN_LAME and f.attrs["n_post"] >= min_post


# ---------------------------------------------------------------- stacks

_status_cache = {}


def equity_at(data, A):
    key = (id(data), pd.Timestamp(A))
    if key not in _status_cache:
        r = data.info[data.info.report_date < pd.Timestamp(A)]
        _status_cache[key] = r.groupby("series_id", sort=False).is_eq.last()
    return _status_cache[key]


def busy_ids(data, w0, w1):
    b = data.busy
    return set(b.series_id[(b.b0 <= w1) & (b.b1 >= w0)])


def adsh_key(adsh):
    return int("".join(ch for ch in str(adsh) if ch.isdigit()) or 0)


def control_rows(data, A, s0, s1, exclude, allowed, rng_key, n_controls=N_CONTROLS):
    w0, w1 = s0 - PAD, s1 + PAD
    eq = equity_at(data, A)
    rr = data.rows[(data.rows.report_date >= s0) & (data.rows.report_date <= s1)]
    cnt = rr.series_id.value_counts()
    cand = set(cnt.index[cnt >= MIN_CTRL_ROWS]) & set(eq.index[eq.to_numpy()])
    cand -= busy_ids(data, w0, w1) | set(exclude)
    if allowed is not None:
        cand &= allowed
    cand = sorted(cand)
    rng = np.random.default_rng(rng_key)
    pick = rng.choice(len(cand), size=min(n_controls, len(cand)), replace=False) if cand else []
    chosen = [cand[i] for i in sorted(pick)]
    c = rr[rr.series_id.isin(chosen)][["series_id", "report_date"]].copy()
    return c, len(cand)


def build_stack(data, stack_id, A, treated, rng_key, upper=None, min_post=MIN_POST, lame_mode="binary",
                exclude=(), allowed=None, weight_scheme="stack"):
    """treated: list of (series_id, A, E). Returns a stack frame, or None."""
    parts = []
    for sid, a, e in treated:
        f = phase_rows(data, sid, a, e, upper=upper, lame_mode=lame_mode)
        if usable(f, min_post):
            f = f.assign(series_id=sid)
            parts.append(f)
    if not parts:
        return None
    tr = pd.concat(parts, ignore_index=True)
    tr["treated"] = 1.0
    s0, s1 = tr.report_date.min(), tr.report_date.max()
    n_tr = tr.series_id.nunique()
    c, n_pool = control_rows(data, A, s0, s1, exclude=set(tr.series_id) | set(exclude), allowed=allowed,
                             rng_key=rng_key)
    if c.empty:
        return None
    n_c = c.series_id.nunique()
    for col in ("lame", "post", "k", "pi"):
        c[col] = 0.0
    c["li"] = -1
    c["treated"] = 0.0
    if weight_scheme == "announcement":
        tr["w"], c["w"] = 1.0 / n_tr, 1.0 / n_c
    elif weight_scheme == "stack":
        tr["w"], c["w"] = 1.0 / n_tr, 1.0 / n_tr
    else:
        tr["w"], c["w"] = 1.0, 1.0
    s = pd.concat([tr, c], ignore_index=True)
    s["stack"] = stack_id
    s.attrs.update(n_treated=n_tr, n_controls=n_c, n_pool=n_pool)
    return s


def treated_sample(data, end_sources=("stated",), max_series=None):
    """Usable equity treated series (section 3), grouped by announcement."""
    ev = data.events[data.events.end_source.isin(end_sources) & data.events.end.notna()]
    if max_series is not None:
        ev = ev[ev.n_series_in_filing <= max_series]
    keep = []
    for e in ev.sort_values(["ann", "adsh", "series_id"]).itertuples():
        eq = equity_at(data, e.ann)
        if not bool(eq.get(e.series_id, False)):
            continue
        if usable(phase_rows(data, e.series_id, e.ann, e.end)):
            keep.append((e.adsh, e.series_id, e.ann, e.end))
    return pd.DataFrame(keep, columns=["adsh", "series_id", "ann", "end"])


def assemble(stacks, data, ycol):
    s = pd.concat([x for x in stacks if x is not None], ignore_index=True)
    s["q"] = pd.PeriodIndex(s.report_date, freq="Q").astype(str)
    s["cik"] = s.series_id.map(data.cik).fillna(s.series_id)
    s = s.merge(data.out[["series_id", "report_date", ycol]], on=["series_id", "report_date"], how="left")
    return s.dropna(subset=[ycol])


def build_all(data, sample, variant=0, shift=None, lame_mode="binary", weight_scheme="stack",
              exclude=(), allowed=None):
    stacks = []
    for i, (adsh, g) in enumerate(sample.groupby("adsh", sort=True)):
        A = g.ann.iloc[0]
        tr = list(zip(g.series_id, g.ann, g.end))
        upper, min_post = None, MIN_POST
        if shift is not None:
            tr = [(s, a - shift, e - shift) for s, a, e in tr]
            upper, min_post, A = A, 0, A - shift
        stacks.append(build_stack(data, i, A, tr, [SEED, variant, adsh_key(adsh)], upper=upper,
                                  min_post=min_post, lame_mode=lame_mode, exclude=exclude, allowed=allowed,
                                  weight_scheme=weight_scheme))
    return stacks


# ---------------------------------------------------------------- estimation

def demean(M, w, groups, tol=1e-10, maxit=20000):
    """Weighted alternating projections: residual of each column on all group dummies."""
    M = np.array(M, dtype=float, copy=True)
    sws = [np.bincount(g, w) for g in groups]
    for _ in range(maxit):
        worst = 0.0
        for g, sw in zip(groups, sws):
            for j in range(M.shape[1]):
                mu = np.bincount(g, w * M[:, j], minlength=len(sw)) / sw
                M[:, j] -= mu[g]
                worst = max(worst, float(np.abs(mu).max()))
        if worst < tol:
            return M
    raise RuntimeError("demeaning did not converge")


def fit(df, ycol, xcols, weighted=True, boot=None, joint=None):
    """WLS with series-by-stack and quarter-by-stack effects, CR1 by registrant.
    boot: (coef name, draws, seed) for a restricted wild cluster bootstrap p-value.
    joint: list of coef names for a joint Wald F test."""
    w = df.w.to_numpy(float) if weighted else np.ones(len(df))
    g1 = df.groupby(["stack", "series_id"], sort=False).ngroup().to_numpy()
    g2 = df.groupby(["stack", "q"], sort=False).ngroup().to_numpy()
    Mt = demean(np.column_stack([df[ycol].to_numpy(float)] + [df[c].to_numpy(float) for c in xcols]), w, [g1, g2])
    y, X = Mt[:, 0], Mt[:, 1:]
    keep = np.abs(X).max(axis=0) > 1e-9
    xcols = [c for c, k in zip(xcols, keep) if k]
    X = X[:, keep]
    cl = pd.factorize(df.cik)[0]
    G, N, k = cl.max() + 1, len(y), X.shape[1]
    A = X.T @ (X * w[:, None])
    Ainv = np.linalg.inv(A)
    b = Ainv @ (X.T @ (w * y))
    e = y - X @ b
    S = np.column_stack([np.bincount(cl, w * X[:, j] * e, minlength=G) for j in range(k)])
    c = G / (G - 1) * (N - 1) / (N - k - (g2.max() + 1))
    V = c * Ainv @ (S.T @ S) @ Ainv
    se = np.sqrt(np.diag(V))
    tcrit = stats.t.ppf(0.975, G - 1)
    res = {"n_rows": int(N), "n_clusters": int(G), "n_stacks": int(df["stack"].nunique()),
           "n_treated_series": int(df[df.treated == 1].groupby(["stack", "series_id"]).ngroups),
           "coef": {}}
    for j, name in enumerate(xcols):
        t = b[j] / se[j]
        res["coef"][name] = {"b": float(b[j]), "se": float(se[j]), "t": float(t),
                             "p": float(2 * stats.t.sf(abs(t), G - 1)),
                             "ci95": [float(b[j] - tcrit * se[j]), float(b[j] + tcrit * se[j])]}
    if joint:
        idx = [xcols.index(n) for n in joint if n in xcols]
        if idx:
            bb, VV = b[idx], V[np.ix_(idx, idx)]
            F = float(bb @ np.linalg.solve(VV, bb) / len(idx))
            res["joint"] = {"names": [xcols[i] for i in idx], "F": F, "df": [len(idx), int(G - 1)],
                            "p": float(stats.f.sf(F, len(idx), G - 1))}
    if boot:
        name, B, seed = boot
        res["coef"][name]["p_wild_bootstrap"] = wild_p(X, y, w, cl, G, c, xcols.index(name), B, seed)
    return res


def wild_p(X, y, w, cl, G, c, j, B, seed, chunk=500):
    """Restricted wild cluster bootstrap-t p-value for coefficient j (Rademacher)."""
    Xr = np.delete(X, j, axis=1)
    br = np.linalg.solve(Xr.T @ (Xr * w[:, None]), Xr.T @ (w * y))
    fr = Xr @ br
    ur = y - fr
    Ainv = np.linalg.inv(X.T @ (X * w[:, None]))
    a = Ainv[j]
    z = X @ a
    b0 = Ainv @ (X.T @ (w * fr))
    Sg = np.column_stack([np.bincount(cl, w * X[:, l] * ur, minlength=G) for l in range(X.shape[1])])
    f = np.bincount(cl, w * z * fr, minlength=G)
    s = np.bincount(cl, w * z * ur, minlength=G)
    h = np.column_stack([np.bincount(cl, w * z * X[:, l], minlength=G) for l in range(X.shape[1])])
    # observed t
    b = Ainv @ (X.T @ (w * y))
    e = y - X @ b
    qo = np.bincount(cl, w * z * e, minlength=G)
    t_obs = b[j] / np.sqrt(c * (qo ** 2).sum())
    rng = np.random.default_rng(seed)
    hits = 0
    for start in range(0, B, chunk):
        n = min(chunk, B - start)
        v = rng.choice([-1.0, 1.0], size=(n, G))
        bstar = b0[None, :] + (v @ Sg) @ Ainv.T
        q = f[None, :] + v * s[None, :] - bstar @ h.T
        tstar = bstar[:, j] / np.sqrt(c * (q ** 2).sum(axis=1))
        hits += int((np.abs(tstar) >= abs(t_obs)).sum())
    return hits / B


def add_event_time(df):
    df = df.copy()
    tr = df.treated == 1
    first_k = df[tr].groupby(["stack", "series_id"]).k.transform("min")
    is_pre = tr & (df.lame == 0) & (df.post == 0)
    lead_cols = []
    for k in (-3, -2, -1):
        col = f"lead{k}"
        df[col] = 0.0
        df.loc[is_pre & (df.k == k) & (df.k > first_k.reindex(df.index).fillna(0)), col] = 1.0
        lead_cols.append(col)
    lame_cols = []
    for l in range(MAX_LAME_IDX + 1):
        col = f"lame_{l}"
        df[col] = ((df.li == l) & tr).astype(float)
        lame_cols.append(col)
    post_cols = []
    for p in range(1, POST_KEEP + 1):
        col = f"post_{p}"
        df[col] = ((df.pi == p) & tr & (df.post == 1)).astype(float)
        post_cols.append(col)
    return df, lead_cols, lame_cols, post_cols


# ---------------------------------------------------------------- analyses

def main_estimate(data, sample, ycol="y_min", variant=0, B=0, **kw):
    weighted = kw.pop("weighted", True)
    s = assemble(build_all(data, sample, variant=variant, **kw), data, ycol)
    return fit(s, ycol, ["lame", "post"], weighted=weighted, boot=("lame", B, SEED) if B else None), s


def full_analysis(data, B=9999):
    out = {}
    samp = treated_sample(data)
    out["sample"] = {"announcements": int(samp.adsh.nunique()), "series_events": int(len(samp))}
    main, s_main = main_estimate(data, samp, B=B)
    out["main"] = main
    out["main"]["controls_per_stack_median"] = float(s_main[s_main.treated == 0].groupby("stack").series_id.nunique().median())
    # F1 fake date
    f1 = assemble(build_all(data, samp, variant=1, shift=FAKE_SHIFT), data, "y_min")
    out["F1_fake_date"] = fit(f1, "y_min", ["lame", "post"])
    # F2 leads and event-time path
    et, leads, lames, posts = add_event_time(s_main)
    out["F2_leads"] = fit(et, "y_min", leads + ["lame", "post"], joint=leads)
    out["event_time_path"] = fit(et, "y_min", leads + lames + posts)
    # F3 same-family funds
    out["F3_same_family"] = family_placebo(data, samp)
    # robustness (section 9)
    narrow = treated_sample(data, max_series=5)
    out["R1_at_most_5_series"] = main_estimate(data, narrow)[0]
    out["R2_stated_or_notice"] = main_estimate(data, treated_sample(data, end_sources=("stated", "later_notice")))[0]
    out["R3_exposure_share"] = main_estimate(data, samp, lame_mode="share")[0]
    out["R4_full_interval_only"] = main_estimate(data, samp, lame_mode="full_only")[0]
    out["R0_draft_weights_controls_sum_to_1"] = main_estimate(data, samp, weight_scheme="announcement")[0]
    out["R5_unweighted"] = main_estimate(data, samp, weight_scheme="none", weighted=False)[0]
    out["R6_wild_bootstrap_p"] = main["coef"]["lame"].get("p_wild_bootstrap")
    out["R7_sole_vs_team"] = "dropped: no fixed text rule separates them (lameduck/departures.py)"
    # secondary outcomes (section 5)
    out["S1_log_turnover_split"] = main_estimate(data, samp, ycol="y_split")[0]
    out["S2_net_flow"] = main_estimate(data, samp, ycol="flow")[0]
    etf, leads_f, lames_f, posts_f = add_event_time(assemble(build_all(data, samp), data, "flow"))
    out["S2_net_flow_event_time"] = fit(etf, "flow", leads_f + lames_f + posts_f)
    out["verdict"] = verdict(out)
    return out


def family_placebo(data, samp):
    stacks = []
    trust = data.cik
    for i, (adsh, g) in enumerate(samp.groupby("adsh", sort=True)):
        A, E = g.ann.iloc[0], g.end.iloc[0]
        ciks = set(trust.reindex(g.series_id).dropna())
        eq = equity_at(data, A)
        ok = usable_ids(data, A, E)
        fam = [s for s in trust.index[trust.isin(ciks)]
               if s not in set(g.series_id) and s in ok and bool(eq.get(s, False))]
        keep = []
        for s in fam:
            f = phase_rows(data, s, A, E)
            if s not in busy_ids(data, f.report_date.min() - PAD, f.report_date.max() + PAD):
                keep.append(s)
        fam = keep
        if fam:
            stacks.append(build_stack(data, i, A, [(s, A, E) for s in fam], [SEED, 3, adsh_key(adsh)],
                                      exclude=set(g.series_id)))
    if not any(x is not None for x in stacks):
        return {"note": "no same-family series"}
    return fit(assemble(stacks, data, "y_min"), "y_min", ["lame", "post"])


def verdict(o):
    b = o["main"]["coef"]["lame"]
    d = o["main"]["coef"]["post"]
    f1 = o["F1_fake_date"]["coef"].get("lame", {"b": np.nan, "p": np.nan})
    f2p = o["F2_leads"].get("joint", {}).get("p", np.nan)
    nb = o["R1_at_most_5_series"]["coef"]["lame"]["b"]
    cond = {
        "1_beta_p_lt_0.05": b["p"] < 0.05,
        "2_delta_positive_p_lt_0.05": d["b"] > 0 and d["p"] < 0.05,
        "3_fake_date_p_ge_0.10_and_under_half_beta": f1["p"] >= 0.10 and abs(f1["b"]) < 0.5 * abs(b["b"]),
        "4_leads_joint_p_ge_0.05": f2p >= 0.05,
        "5_same_sign_at_most_5_series": np.sign(nb) == np.sign(b["b"]),
    }
    cond = {k: bool(v) for k, v in cond.items()}
    lo, hi = b["ci95"]
    if not cond["2_delta_positive_p_lt_0.05"]:
        # Pre-registration section 7: if the positive control fails, the dates or
        # the data are wrong and beta is not interpreted (no bound, no "not
        # detectable"). Added 2026-12-10 after the binding run (audit older-prs
        # #11); that run's control passed (delta 0.069, p 0.001), so its label is
        # unchanged.
        label = "STOP CONDITION FAILED (positive control); beta not interpreted; idea dropped"
    elif all(cond.values()):
        label = "CLEAR EFFECT"
    elif b["p"] >= 0.05 and -0.10 < lo and hi < 0.10:
        label = "PRECISE NULL (bound); idea dropped as a headline"
    elif b["p"] >= 0.05:
        label = "NOT DETECTABLE AT THIS SIZE; idea dropped"
    else:
        label = "STOP CONDITION FAILED; idea dropped"
    return {"conditions": cond, "label": label}


# ---------------------------------------------------------------- size check

_W = {}


def _size_init(data=None):
    """data=None loads the real panel blind; tests pass a synthetic Data."""
    if data is None:
        data = load_real_data(exclude_outcomes=frozenset(load_events().series_id))
        if set(data.out.series_id) & set(data.events.series_id):
            raise SystemExit("size check would read treated outcomes")
    _W["data"] = data
    _W["pattern"] = size_pattern(data)


def size_pattern(data):
    """Real usable announcements: dates, series counts and fake-series candidates (no outcomes)."""
    samp = treated_sample(data)
    allowed = set(data.dates) - set(data.events.series_id)
    pat = []
    for adsh, g in samp.groupby("adsh", sort=True):
        A, E = g.ann.iloc[0], g.end.iloc[0]
        eq = equity_at(data, A)
        eq_ids = set(eq.index[eq.to_numpy()])
        blocked = busy_ids(data, A - 2 * PAD, E + 2 * PAD)
        cand = sorted((usable_ids(data, A, E) & allowed & eq_ids) - blocked)
        pat.append((adsh, A, E, len(g), cand))
    return pat


def size_one(run, scheme="stack"):
    data, pattern = _W["data"], _W["pattern"]
    allowed = set(data.dates) - set(data.events.series_id)
    rng = np.random.default_rng([SEED, 9, run])
    stacks = []
    for i, (adsh, A, E, n, cand) in enumerate(pattern):
        if not cand:
            continue
        pick = [cand[j] for j in sorted(rng.choice(len(cand), size=min(n, len(cand)), replace=False))]
        stacks.append(build_stack(data, i, A, [(s, A, E) for s in pick], [SEED, 10, run, adsh_key(adsh)],
                                  allowed=allowed, weight_scheme=scheme))
    s = assemble(stacks, data, "y_min")
    r = fit(s, "y_min", ["lame", "post"])
    return {"run": run, "weights": scheme, "beta": r["coef"]["lame"]["b"], "p_beta": r["coef"]["lame"]["p"],
            "delta": r["coef"]["post"]["b"], "p_delta": r["coef"]["post"]["p"],
            "n_stacks": r["n_stacks"], "n_treated_series": r["n_treated_series"], "n_rows": r["n_rows"]}


def summarize_size(res):
    rej = float(np.mean([r["p_beta"] < 0.05 for r in res]))
    return {"runs": len(res), "rejection_rate_beta_p_lt_0.05": rej,
            "rejection_rate_delta_p_lt_0.05": float(np.mean([r["p_delta"] < 0.05 for r in res])),
            "pass_2_to_8_percent": bool(0.02 <= rej <= 0.08),
            "mean_beta": float(np.mean([r["beta"] for r in res])),
            "sd_beta": float(np.std([r["beta"] for r in res], ddof=1)),
            "mean_n_stacks": float(np.mean([r["n_stacks"] for r in res])),
            "mean_n_treated_series": float(np.mean([r["n_treated_series"] for r in res]))}


def run_size(runs, workers):
    t0 = time.time()
    jobs = [(r, sch) for sch in ("stack", "announcement") for r in range(runs)]
    with ProcessPoolExecutor(max_workers=workers, initializer=_size_init) as ex:
        res = list(ex.map(size_one, *zip(*jobs)))
    out = {"seed": SEED, "primary_weights": "stack",
           "stack": summarize_size([r for r in res if r["weights"] == "stack"]),
           "announcement_draft_weights": summarize_size([r for r in res if r["weights"] == "announcement"]),
           "minutes": round((time.time() - t0) / 60, 1),
           "note": "fake events on series never in lameduck_events.csv; no treated outcome read",
           "per_run": res}
    json.dump(out, open(ROOT / "results" / "lameduck_size_check.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "per_run"}, indent=1))


# ---------------------------------------------------------------- guard and CLI

_NOT_BINDING = ("draft", "not binding", "not yet", "pending", "once", "?", "proposed")


def check_binding_text(text):
    """The header must carry exactly one '**Status: BINDING' line with no qualifier,
    and the title must not say draft."""
    lines = text.splitlines()
    head = lines[:6]
    status = [l for l in head if l.strip().startswith("**Status:")]
    if len(status) != 1 or not status[0].strip().startswith("**Status: BINDING"):
        raise SystemExit("PREREGISTRATION.md at that commit has no single '**Status: BINDING' line; real run refused.")
    low = status[0].lower()
    if any(q in low for q in _NOT_BINDING) or (lines and "draft" in lines[0].lower()):
        raise SystemExit("PREREGISTRATION.md status line is qualified or the title says draft; real run refused.")


def _git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT)


def check_binding(commit):
    """Real run guard (tightened 2026-12-10, after the one binding run, audit vsev finding):
    the commit must exist and be HEAD or an ancestor of HEAD, its pre-registration must be
    BINDING, the working copy must equal it, the tree must be clean, and no real-run output
    may exist yet (one real run only)."""
    full = _git("rev-parse", "--verify", f"{commit}^{{commit}}")
    if full.returncode:
        raise SystemExit(f"unknown commit {commit}; real run refused.")
    full = full.stdout.strip()
    if _git("merge-base", "--is-ancestor", full, "HEAD").returncode:
        raise SystemExit(f"{commit} is not HEAD or an ancestor of HEAD; real run refused.")
    txt = _git("show", f"{full}:{PREREG}")
    if txt.returncode:
        raise SystemExit(f"cannot read {PREREG} at {commit}")
    check_binding_text(txt.stdout)
    if (ROOT / PREREG).read_text() != txt.stdout:
        raise SystemExit("working PREREGISTRATION.md differs from the binding commit; real run refused.")
    if _git("status", "--porcelain", "--", PREREG, "lameduck").stdout.strip():
        raise SystemExit("uncommitted changes in lameduck/ or the pre-registration; real run refused.")
    if (ROOT / "results" / "lameduck_estimate.json").exists():
        raise SystemExit("results/lameduck_estimate.json exists: the one real run has already been made.")
    return full


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["size", "real"])
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--prereg", help="commit of the binding pre-registration (real mode)")
    a = ap.parse_args()
    if a.mode == "size":
        run_size(a.runs, a.workers)
        return
    if not a.prereg:
        raise SystemExit("--prereg <commit> required")
    full = check_binding(a.prereg)
    out = full_analysis(load_real_data())
    out["prereg_commit"] = full
    code = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    out["code_commit"] = code
    json.dump(out, open(ROOT / "results" / "lameduck_estimate.json", "w"), indent=1, default=float)
    print(json.dumps(out["verdict"], indent=1))


if __name__ == "__main__":
    main()
