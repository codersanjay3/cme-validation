"""
scope.py: counts and variances for the within-stock absorption test
(docs/absorption/SCOPING.md). It reads no outcome of the test.

The test (to be pre-registered): within a stock, in a stress quarter, do long-horizon
13F holders buy the shares that short-horizon holders sell? The outcome is a change in
holdings by horizon class in a stress quarter. So this script:

- never computes a 13F holdings change ending in a QUARANTINE quarter (each stress
  quarter, the quarter after it, all of 2022 and 2023Q1). `changes()` refuses;
- reads holdings LEVELS in any quarter (who holds what before a stress quarter);
- in normal quarters, computes the spread of each class's net change on its own, and
  the first stage of the instrument (flow-induced selling -> short-horizon selling).
  It never relates long-horizon changes to short-horizon changes or to the instrument,
  in any quarter, because that relation is the test;
- in stress quarters, reads N-PORT fund flows only to size the instrument.

Run from the repo root (no network): python absorption/scope.py [--panel DIR] [--out FILE]
  --panel  13F panel folder (default panel_13f/; e.g. panel_13f/pre_cme-23d for the
           build before rule 6). The output's "panel_13f" key records which build
           was read (folder, sha256 of its build_report.json, whether rule 6 ran).
Output: results/absorption_scoping.json. Deterministic (no randomness).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "rebuild_13f"))
from build_panel import SPLITS  # noqa: E402

P13 = ROOT / "panel_13f"
NP = ROOT / "nport_panel_data"

EPISODES = {"2015Q3": "August 2015 China devaluation selloff",
            "2018Q4": "Q4 2018 selloff",
            "2020Q1": "COVID crash",
            "2022Q2": "2022 bear market, worst quarter"}
ALTERNATES = {"2022Q1": "2022 bear market, first quarter", "2022Q3": "2022 bear market, third quarter"}
QUARANTINE = frozenset(["2015Q3", "2015Q4", "2018Q4", "2019Q1", "2020Q1", "2020Q2",
                        "2022Q1", "2022Q2", "2022Q3", "2022Q4", "2023Q1"])
FIRST_B, LAST_B = "2015Q2", "2026Q2"   # first quarter with an 8-quarter look-back (13F starts 2013Q1)
LOOKBACK, MIN_LOOKBACK = 8, 4
MIN_13F_VALUE = 1e8                    # stock sample: 13F holdings worth at least $100M before the quarter
OUTFLOW = -0.05                        # fund outflow threshold for flow-induced selling
MIN_NET_ASSETS = 1e6
PRICE_TOL = np.log(2)                  # N-PORT rows whose implied price is >2x off the CUSIP median are dropped


def qi(p):
    return int(p[:4]) * 4 + int(p[5]) - 1


def qs(i):
    return f"{i // 4}Q{i % 4 + 1}"


def q_months(p):
    """The three calendar months of quarter p, as pandas Periods."""
    y, q = int(p[:4]), int(p[5])
    return [pd.Period(year=y, month=3 * (q - 1) + k, freq="M") for k in (1, 2, 3)]


# ---------------------------------------------------------------- 13F side

LEVEL_LOG = {}
ROW_TOL_13F = np.log(10)


def levels(period):
    """Holdings levels at a quarter end. Allowed for any quarter: a level is not a trade.
    Rows whose implied price (value / shares) is more than 10x off the CUSIP's median are
    dropped: either the share count or the value is wrong (397 filer-quarters in the panel,
    e.g. CIK 1589176 in 2018Q2-Q3 at 500,000x; bead cme-23d). Value is
    then shares x the CUSIP's median price, so one bad filer cannot move value shares."""
    p = pd.read_parquet(P13 / "positions" / f"{period}.parquet", columns=["cik", "cusip", "shares", "value_usd"])
    p = p[(p.shares > 0) & (p.value_usd > 0)]
    lp = np.log(p.value_usd / p.shares)
    med = lp.groupby(p.cusip).transform("median")
    bad = (lp - med).abs() > ROW_TOL_13F
    LEVEL_LOG[period] = {"rows": int(len(p)), "rows_dropped": int(bad.sum()),
                         "filers_touched": int(p.cik[bad].nunique())}
    p = p[~bad].copy()
    p["value_usd"] = p.shares * np.exp(med[~bad])
    return p


_TAU = None


def horizon_class(b):
    """S / M / L by tercile of mean split-rebased turnover over the 8 quarters before b
    (at least 4 present). Uses institution-level turnover only, which earlier work
    (Stage 1) already used in every quarter."""
    global _TAU
    if _TAU is None:
        _TAU = pd.read_parquet(P13 / "tau.parquet", columns=["cik", "period", "turnover_split"])
        _TAU["qi"] = _TAU.period.map(qi)
    lo, hi = qi(b) - LOOKBACK, qi(b) - 1
    t = _TAU[(_TAU.qi >= lo) & (_TAU.qi <= hi)].groupby("cik").turnover_split.agg(["mean", "count"])
    t = t[t["count"] >= MIN_LOOKBACK]["mean"]
    return pd.qcut(t.rank(method="first"), 3, labels=["L", "M", "S"]).astype(str)


def stock_split_factor(pa, pb):
    """Per CUSIP: k when the common price ratio b/a is within 10% of 1/k and the median
    continuing holder's share ratio is within 2% of k (the panel's price-confirmed rule,
    applied at the stock level so every holder is rebased alike). Else 1."""
    price_a = (pa.value_usd / pa.shares).groupby(pa.cusip).median()
    price_b = (pb.value_usd / pb.shares).groupby(pb.cusip).median()
    m = pa[["cik", "cusip", "shares"]].merge(pb[["cik", "cusip", "shares"]], on=["cik", "cusip"], suffixes=("_a", "_b"))
    m = m[(m.shares_a > 0) & (m.shares_b > 0)]
    sr = (m.shares_b / m.shares_a).groupby(m.cusip).median()
    pr = (price_b / price_a).reindex(sr.index)
    k = pd.Series(1.0, index=sr.index)
    for s in SPLITS:
        for f in (s, 1.0 / s):
            hit = ((sr / f - 1).abs() < 0.02) & ((pr * f - 1).abs() < 0.10) & (k == 1.0)
            k[hit] = f
    return k


def sample_frame(pa, cls):
    """Stocks eligible before a quarter: 13F value >= MIN_13F_VALUE and at least one
    short- and one long-horizon holder. Levels only."""
    x = pa.assign(c=pa.cik.map(cls).fillna("U"))
    g = x.groupby("cusip")
    out = pd.DataFrame({"S13a": g.shares.sum(), "V13a": g.value_usd.sum(),
                        "n_S": x[x.c == "S"].groupby("cusip").cik.nunique(),
                        "n_L": x[x.c == "L"].groupby("cusip").cik.nunique(),
                        "sh_S": x[x.c == "S"].groupby("cusip").shares.sum(),
                        "sh_L": x[x.c == "L"].groupby("cusip").shares.sum()}).fillna(0)
    out = out[(out.V13a >= MIN_13F_VALUE) & (out.n_S >= 1) & (out.n_L >= 1)]
    out["share_S"] = out.sh_S / out.S13a
    out["share_L"] = out.sh_L / out.S13a
    return out


def changes(a, b, cls):
    """Per-CUSIP net share change by class from a to b, over filers present in both,
    in b's share units, scaled by all 13F shares at a. Refuses quarantined quarters."""
    if b in QUARANTINE:
        raise SystemExit(f"changes() refused: {b} is quarantined (stress quarter or its reversal quarter).")
    if qi(b) - qi(a) != 1:
        raise ValueError("a must be the quarter before b")
    pa, pb = levels(a), levels(b)
    samp = sample_frame(pa, cls)
    k = stock_split_factor(pa, pb).reindex(samp.index).fillna(1.0)
    both = set(pa.cik) & set(pb.cik)
    m = pa[pa.cik.isin(both) & pa.cusip.isin(samp.index)][["cik", "cusip", "shares"]].merge(
        pb[pb.cik.isin(both) & pb.cusip.isin(samp.index)][["cik", "cusip", "shares"]],
        on=["cik", "cusip"], how="outer", suffixes=("_a", "_b")).fillna({"shares_a": 0.0, "shares_b": 0.0})
    m["d"] = m.shares_b - m.shares_a * m.cusip.map(k)
    m["c"] = m.cik.map(cls).fillna("U")
    d = m.pivot_table(index="cusip", columns="c", values="d", aggfunc="sum").reindex(samp.index).fillna(0.0)
    for c in "SMLU":
        if c not in d:
            d[c] = 0.0
    den = samp.S13a * k
    out = pd.DataFrame({"x_S": d["S"] / den, "y_L": d["L"] / den, "tot": d[list("SMLU")].sum(axis=1) / den,
                        "x_nonL": d[list("SMU")].sum(axis=1) / den,
                        "n_splits": (k != 1.0).astype(int)})
    return out, samp, k


def wins(s, p=0.01):
    lo, hi = s.quantile([p, 1 - p])
    return s.clip(lo, hi)


# ---------------------------------------------------------------- N-PORT side

_FLOWS = None


def fund_flows():
    """Monthly net flow per series from every report (3 months each), latest report wins."""
    global _FLOWS
    if _FLOWS is None:
        r = pd.read_parquet(NP / "reports.parquet")
        r["m3"] = r.report_date.dt.to_period("M")
        rows = []
        for j, lag in ((1, 2), (2, 1), (3, 0)):
            f = (r[f"sales_flow_mon{j}"].fillna(0) + r[f"reinvestment_flow_mon{j}"].fillna(0)
                 - r[f"redemption_flow_mon{j}"].fillna(0))
            ok = r[[f"sales_flow_mon{j}", f"redemption_flow_mon{j}"]].notna().all(axis=1)
            rows.append(pd.DataFrame({"series_id": r.series_id, "month": r.m3 - lag, "flow": f,
                                      "filing_date": r.filing_date})[ok])
        fl = pd.concat(rows, ignore_index=True).sort_values("filing_date")
        _FLOWS = fl.drop_duplicates(["series_id", "month"], keep="last").set_index(["series_id", "month"]).flow
    return _FLOWS


_REPORTS = None


def base_holdings(a):
    """Each series' latest report dated in quarter a: net assets and cleaned holdings."""
    global _REPORTS
    if _REPORTS is None:
        _REPORTS = pd.read_parquet(NP / "reports.parquet", columns=["series_id", "report_date", "net_assets"])
    ms = q_months(a)
    rep = _REPORTS[_REPORTS.report_date.dt.to_period("M").isin(ms)].sort_values("report_date")
    rep = rep.drop_duplicates("series_id", keep="last")
    hs = []
    for m in ms:
        f = NP / "holdings" / f"{m}.parquet"
        if f.exists():
            hs.append(pd.read_parquet(f))
    if not hs:
        return None, None, {}
    h = pd.concat(hs, ignore_index=True)
    h = h.merge(rep[["series_id", "report_date"]], on=["series_id", "report_date"])
    lp = np.log(h.value_usd / h.shares)
    bad = (lp - lp.groupby(h.cusip).transform("median")).abs() > PRICE_TOL
    info = {"rows": int(len(h)), "rows_dropped_price_check": int(bad.sum()),
            "shares_share_dropped": float(h.shares[bad].sum() / h.shares.sum())}
    return rep.set_index("series_id").net_assets, h[~bad], info


def fit(a, b, samp, k):
    """Flow-induced selling: sum over series with quarter flow < OUTFLOW of flow x shares
    held at a, in b units, over all 13F shares at a. Also the all-flow version."""
    na, h, info = base_holdings(a)
    if na is None:
        return None, None, {}
    fl = fund_flows()
    months = q_months(b)
    idx = pd.MultiIndex.from_product([na.index, months])
    q = fl.reindex(idx).unstack()
    q = q[q.notna().all(axis=1)].sum(axis=1)
    na = na.reindex(q.index)
    f = (q / na)[(na > MIN_NET_ASSETS)]
    f = f[f.between(-1, 1)]
    hh = h[h.series_id.isin(f.index) & h.cusip.isin(samp.index)].assign(f=lambda d: d.series_id.map(f))
    hh["press"] = hh.f * hh.shares * hh.cusip.map(k).fillna(1.0)
    den = samp.S13a * k.reindex(samp.index).fillna(1.0)
    z_out = hh[hh.f < OUTFLOW].groupby("cusip").press.sum().reindex(samp.index).fillna(0.0) / den
    z_all = hh.groupby("cusip").press.sum().reindex(samp.index).fillna(0.0) / den
    info.update({"series_with_flow": int(len(f)), "series_outflow_lt_5pct": int((f < OUTFLOW).sum()),
                 "median_series_flow": float(f.median())})
    return z_out, z_all, info


def ols(y, x):
    """Slope, HC1 t and R2 of y on x with a constant (one cross-section)."""
    X = np.column_stack([np.ones(len(x)), x])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    XtX = np.linalg.inv(X.T @ X)
    V = XtX @ (X.T * e ** 2) @ X @ XtX * len(y) / (len(y) - 2)
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    return float(b[1]), float(b[1] / np.sqrt(V[1, 1])), float(r2)


def fund_response(a, b):
    """N-PORT only: slope of a fund's holdings change (at start-of-quarter prices, over its
    start value) on its own quarter flow. Checks that the flow data move holdings at all."""
    na0, h0, _ = base_holdings(a)
    na1, h1, _ = base_holdings(b)
    fl = fund_flows()
    q = fl.reindex(pd.MultiIndex.from_product([na0.index, q_months(b)])).unstack()
    q = q[q.notna().all(axis=1)].sum(axis=1)
    f = q / na0.reindex(q.index)
    f = f[(na0.reindex(f.index) > MIN_NET_ASSETS) & f.between(-1, 1)]
    p0 = (h0.value_usd / h0.shares).groupby(h0.cusip).median()
    v0 = h0.assign(v=h0.shares * h0.cusip.map(p0)).groupby("series_id").v.sum()
    m = h0[["series_id", "cusip", "shares"]].merge(h1[["series_id", "cusip", "shares"]], on=["series_id", "cusip"],
                                                    how="outer", suffixes=("0", "1")).fillna(0)
    m["dv"] = (m.shares1 - m.shares0) * m.cusip.map(p0)
    j = pd.concat([f.rename("f"), (m.groupby("series_id").dv.sum() / v0).rename("d")], axis=1).dropna()
    j = j[j.index.isin(set(h1.series_id))]
    j = j.clip(j.quantile(0.01), j.quantile(0.99), axis=1)
    b_, t_, r2 = ols(j.d.to_numpy(), j.f.to_numpy())
    return {"funds": int(len(j)), "b": b_, "t": t_, "r2": r2}


# ---------------------------------------------------------------- main

def panel_identity(p13):
    """Which 13F panel build was read: folder, build_report.json hash, rule-6 flag."""
    rp = p13 / "build_report.json"
    rep = json.loads(rp.read_text()) if rp.exists() else {}
    try:
        rel = str(p13.resolve().relative_to((ROOT / "panel_13f").resolve().parent))
    except ValueError:
        rel = p13.name
    return {"dir": rel, "build_report_sha256": hashlib.sha256(rp.read_bytes()).hexdigest() if rp.exists() else None,
            "rule6_implied_price_check": "implied_price_check" in rep, "positions": rep.get("positions"),
            "tau_rows": rep.get("tau_rows")}


def main():
    global P13
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", default=str(ROOT / "panel_13f"))
    ap.add_argument("--out", default=str(ROOT / "results" / "absorption_scoping.json"))
    args = ap.parse_args()
    P13 = Path(args.panel) if Path(args.panel).is_absolute() else ROOT / args.panel
    out = {"rules": {"episodes": EPISODES, "alternates": ALTERNATES, "quarantine": sorted(QUARANTINE),
                     "min_13f_value": MIN_13F_VALUE, "lookback": [LOOKBACK, MIN_LOOKBACK], "outflow": OUTFLOW},
           "episodes": {}, "normal_quarters": {}, "nport_price_check": {}}
    # 1. episode samples (levels before the quarter) and instrument size
    for b in list(EPISODES) + list(ALTERNATES):
        a = qs(qi(b) - 1)
        cls = horizon_class(b)
        pa = levels(a)
        samp = sample_frame(pa, cls)
        aum = pa.assign(c=pa.cik.map(cls).fillna("U")).groupby("c").value_usd.sum()
        e = {"pre_quarter": a, "institutions": {c: int((cls == c).sum()) for c in "SML"},
             "aum_share_by_class": {c: float(aum.get(c, 0) / aum.sum()) for c in "SMLU"},
             "stocks": int(len(samp)), "stocks_3plus_S_and_L": int(((samp.n_S >= 3) & (samp.n_L >= 3)).sum()),
             "median_share_S": float(samp.share_S.median()), "median_share_L": float(samp.share_L.median())}
        if (NP / "holdings" / f"{q_months(a)[-1]}.parquet").exists():
            pb_k = pd.Series(1.0, index=samp.index)   # split factors need b holdings: not read in a stress quarter
            z_out, z_all, info = fit(a, b, samp, pb_k)
            e["instrument"] = {**info, "stocks_with_flow_pressure": int((z_out < 0).sum()),
                               "pressure_quantiles": {str(p): float(z_out.quantile(p)) for p in (0.01, 0.05, 0.10, 0.25, 0.5)}}
            out["nport_price_check"][a] = {k2: v for k2, v in info.items() if k2.startswith(("rows", "shares"))}
        out["episodes"][b] = e
        print(b, json.dumps({k2: e[k2] for k2 in ("stocks", "stocks_3plus_S_and_L")}), flush=True)
    # 2. normal quarters: spreads of each class's change, and the instrument's first stage
    for i in range(qi(FIRST_B), qi(LAST_B) + 1):
        b, a = qs(i), qs(i - 1)
        if b in QUARANTINE or not (P13 / "positions" / f"{b}.parquet").exists():
            continue
        cls = horizon_class(b)
        ch, samp, k = changes(a, b, cls)
        xs, ys = wins(ch.x_S), wins(ch.y_L)
        n = {"stocks": int(len(ch)), "splits": int(ch.n_splits.sum()),
             "sd_x_S": float(xs.std()), "sd_y_L": float(ys.std()), "sd_tot": float(wins(ch.tot).std()),
             "p10_x_S": float(ch.x_S.quantile(0.10)), "mean_x_S": float(xs.mean())}
        # never: any statistic that uses x_S and y_L together, or y_L and the instrument
        if (NP / "holdings" / f"{q_months(a)[-1]}.parquet").exists() and i - 1 >= qi("2019Q4"):
            z_out, z_all, info = fit(a, b, samp, k)
            if z_out is not None and (z_out != 0).sum() > 50:
                bx, tx, r2x = ols(xs.to_numpy(), wins(z_out).to_numpy())
                bt, tt, r2t = ols(wins(ch.tot).to_numpy(), wins(z_out).to_numpy())
                ba, ta, r2a = ols(xs.to_numpy(), wins(z_all).to_numpy())
                bn, tn, r2n = ols(wins(ch.x_nonL).to_numpy(), wins(z_out).to_numpy())
                n["first_stage"] = {"x_S_on_outflow_pressure": {"b": bx, "t": tx, "F": tx ** 2, "r2": r2x},
                                    "total_13f_on_outflow_pressure": {"b": bt, "t": tt, "F": tt ** 2, "r2": r2t},
                                    "x_S_on_all_flow_pressure": {"b": ba, "t": ta, "F": ta ** 2, "r2": r2a},
                                    "x_nonL_on_outflow_pressure": {"b": bn, "t": tn, "F": tn ** 2, "r2": r2n},
                                    "stocks_with_pressure": int((z_out < 0).sum()), **info}
                out["nport_price_check"][a] = {k2: v for k2, v in info.items() if k2.startswith(("rows", "shares"))}
        out["normal_quarters"][b] = n
        print(b, n["stocks"], round(n["sd_x_S"], 4), round(n["sd_y_L"], 4),
              round(n.get("first_stage", {}).get("x_S_on_outflow_pressure", {}).get("F", float("nan")), 1), flush=True)
    # 3. power (normal-quarter spreads, episode sample sizes)
    nq = pd.DataFrame(out["normal_quarters"]).T
    fs = [v["first_stage"]["x_S_on_outflow_pressure"]["r2"] for v in out["normal_quarters"].values() if "first_stage" in v]
    sd_y, sd_x = float(nq.sd_y_L.median()), float(nq.sd_x_S.median())
    r2 = float(np.median(fs)) if fs else float("nan")
    pw = {"sd_y_L_median": sd_y, "sd_x_S_median": sd_x, "first_stage_r2_median": r2,
          "first_stage_quarters": len(fs), "per_episode": {}}
    for b, e in out["episodes"].items():
        N = e["stocks"]
        pw["per_episode"][b] = {
            "N": N,
            "mde_slope_ols": 2.8 * sd_y / (np.sqrt(N) * sd_x),
            "mde_slope_iv": (2.8 * sd_y / (np.sqrt(N) * sd_x * np.sqrt(r2))) if "instrument" in e and r2 == r2 else None,
            "mde_level_top_decile": 2.8 * sd_y / np.sqrt(N / 10)}
    out["power"] = pw
    out["13f_row_check"] = LEVEL_LOG
    out["fund_level_flow_check"] = {b: fund_response(qs(qi(b) - 1), b) for b in ("2021Q2", "2023Q4", "2024Q4", "2025Q3")}
    out["panel_13f"] = panel_identity(P13)
    Path(args.out).write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(pw, indent=1, default=float))


if __name__ == "__main__":
    main()
