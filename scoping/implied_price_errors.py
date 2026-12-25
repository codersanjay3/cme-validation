"""
implied_price_errors.py: list the 13F panel filer-quarters whose reported value and
share counts disagree by more than 10x (bead cme-23d), say which side is wrong, and
measure what is left after rule 6 of rebuild_13f/build_panel.py.

Filer-quarter check (the definition used when the bead was filed):
    ratio = sum(reported value) / sum(shares x common price)
    common price = median of value / shares across all filers of the CUSIP-quarter
    flagged if ratio > 10 or ratio < 0.1
Side: each row is classified by build_panel.classify_rows() (value wrong, shares
wrong, side unknown, two-holder CUSIP, placeholder CUSIP, ok). The filer-quarter's
side is the class with the largest dollar gap |value - shares x common price|.
Concentration: per quarter, the largest filer's share of panel value at the common
price (share-weighted) and of reported value.

Inputs: positions built by rules 1-4 (the panel before the fix, kept in
panel_13f/pre_cme-23d/positions) and, if present, the rebuilt positions.
Run from the repo root:
    python scoping/implied_price_errors.py [--before DIR] [--after DIR]
Output: results/scoping_implied_price_errors.json. Deterministic.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "rebuild_13f"))
import build_panel as bp


def periods_in(d):
    return sorted((f.stem for f in Path(d).glob("*.parquet")), key=bp.qnum)


def filer_quarters(p):
    p = p[(p.shares > 0) & (p.value_usd > 0)]
    med = (p.value_usd / p.shares).groupby(p.cusip).transform("median")
    g = p.assign(vc=p.shares * med).groupby("cik").agg(value=("value_usd", "sum"), value_common=("vc", "sum"),
                                                       rows=("cusip", "size"))
    g["ratio"] = g.value / g.value_common
    g["share_of_common_value"] = g.value_common / g.value_common.sum()
    g["share_of_reported_value"] = g.value / g.value.sum()
    return g, med


def scan(d, classify):
    d, ps = Path(d), periods_in(d)
    out, conc, actions = [], {}, {}
    load = lambda q: pd.read_parquet(d / f"{q}.parquet") if q else None
    for i, q in enumerate(ps):
        cur = load(q)
        g, med = filer_quarters(cur)
        conc[q] = {"top_common_value_cik": str(g.share_of_common_value.idxmax()),
                   "top_common_value_share": round(float(g.share_of_common_value.max()), 4),
                   "top_reported_value_cik": str(g.share_of_reported_value.idxmax()),
                   "top_reported_value_share": round(float(g.share_of_reported_value.max()), 4)}
        bad = g[(g.ratio > 10) | (g.ratio < 0.1)].copy()
        if classify:
            prev = load(ps[i - 1]) if i > 0 and bp.qnum(q) - bp.qnum(ps[i - 1]) == 1 else None
            nxt = load(ps[i + 1]) if i + 1 < len(ps) and bp.qnum(ps[i + 1]) - bp.qnum(q) == 1 else None
            c = bp.classify_rows(cur, prev, nxt)
            for k, v in c.action.value_counts().items():
                actions[k] = actions.get(k, 0) + int(v)
            c = c[c.cik.isin(bad.index)]
            c = c[(c.shares > 0) & (c.value_usd > 0)]
            c["gap"] = (c.value_usd - c.shares * med.reindex(c.index)).abs()
            w = c[c.action.ne("ok")].groupby(["cik", "action"]).gap.sum().unstack(fill_value=0.0)
            nflag = c[c.action.ne("ok")].groupby("cik").size()
            bad["rows_flagged"] = nflag.reindex(bad.index).fillna(0).astype(int)
            bad["side"] = w.idxmax(axis=1).reindex(bad.index).fillna("none_flagged")
        bad["period"] = q
        out.append(bad.reset_index())
    lst = pd.concat(out, ignore_index=True)
    return lst, conc, actions, len(ps)


def summarise(lst, conc, n_fq):
    s = {"filer_quarters": n_fq, "flagged_over_10x": int(len(lst)),
         "value_too_large": int((lst.ratio > 10).sum()), "value_too_small": int((lst.ratio < 0.1).sum()),
         "quarters_top_common_value_share_over_0.12": {q: v["top_common_value_share"] for q, v in conc.items()
                                                       if v["top_common_value_share"] > 0.12},
         "quarters_top_reported_value_share_over_0.12": {q: v["top_reported_value_share"] for q, v in conc.items()
                                                         if v["top_reported_value_share"] > 0.12}}
    if "side" in lst:
        s["side_counts"] = lst.side.value_counts().to_dict()
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", default=str(ROOT / "panel_13f" / "pre_cme-23d" / "positions"))
    ap.add_argument("--after", default=str(ROOT / "panel_13f" / "positions"))
    a = ap.parse_args()
    lst, conc, actions, _ = scan(a.before, classify=True)
    n_fq = sum(len(filer_quarters(pd.read_parquet(f))[0]) for f in sorted(Path(a.before).glob("*.parquet")))
    out = {"definition": "ratio = sum(value) / sum(shares x CUSIP-quarter median of value/shares across filers); "
                         "flagged if ratio > 10 or < 0.1. Side = rule-6 row class with the largest dollar gap.",
           "before_fix": summarise(lst, conc, n_fq), "row_actions_before_fix": actions}
    lst["ratio"] = lst.ratio.round(6)
    out["flagged_filer_quarters"] = lst.sort_values(["period", "cik"])[
        ["cik", "period", "ratio", "side", "rows", "rows_flagged", "share_of_common_value",
         "share_of_reported_value"]].round(6).to_dict("records")
    if Path(a.after).exists() and Path(a.after).resolve() != Path(a.before).resolve():
        la, ca, _, _ = scan(a.after, classify=False)
        n_fq_a = sum(len(filer_quarters(pd.read_parquet(f))[0]) for f in sorted(Path(a.after).glob("*.parquet")))
        out["after_fix"] = summarise(la, ca, n_fq_a)
        out["after_fix"]["remaining"] = la[["cik", "period", "ratio", "rows"]].round(6).to_dict("records")
    (ROOT / "results").mkdir(exist_ok=True)
    json.dump(out, open(ROOT / "results" / "scoping_implied_price_errors.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "flagged_filer_quarters"}, indent=1))


if __name__ == "__main__":
    main()
