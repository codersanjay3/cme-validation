"""
gates.py: count gates 2 to 4 of idea 1 (docs/novelty-audit/ideas-round3-2026-12-08.md)
from the first annual tailored shareholder reports fetched by tsr/fetch.py.

Uses only filing dates, index names and index returns. No fund return, flow or holding
is read (fetch.py never keeps them).

Rules (fixed before the counts were looked at; the ETF flag and the class rule were added
2026-12-10 after an audit, before any outcome was read):
- Universe: the non-ETF equity series of gate 1. tsr_cache/targets.csv holds the 4,617
  non-ETF-NAMED series (name without the word ETF). ETFs whose names lack the word (Select
  Sector SPDRs, ProShares, WisdomTree, First Trust AlphaDEX, Vanguard ETF share classes)
  are then removed by `etf_flags`, from share-class ticker symbols in the cached N-CSR
  headers: a series is an ETF if any class has an exchange-style symbol (1 to 4 letters;
  mutual fund symbols are 5 letters ending in X), or if it has no symbol and every
  ticker-bearing target series of its registrant is an ETF (an ETF-only trust). The
  flagged series are listed in results/tsr_etf_flags.csv. "Active" drops series whose
  name contains the word INDEX (rough screen; the data do not flag index funds). A series
  is matched if an N-CSR whose report period is its first fiscal year-end on or after
  2024-07-25 lists it in the header and has index rows for one of its classes.
- Class rule (`pick_class_rows`): classes of a series usually show the same index rows,
  but some filers tag the broad index as "additional" on one class (for example
  S000026024 in 0001104659-25-020739). The rows of the first class (by class id) with both
  a 1-year broad and a 1-year additional row are used; else the first with a 1-year broad
  row; else the first with any index rows.
- Rows that filers tagged with an index axis but that are a share class's own return
  (fetch.is_fund_row) are excluded; fetch.py no longer keeps them.
- Gate 2 (benchmark change, proxy): share of matched active series whose first report
  shows at least one index tagged as ADDITIONAL. Some filers tag every index, the broad
  one included, as additional (no broad-axis row); the share without them is also given. Under the old rule a
  fund showed one primary benchmark; a fund that now shows an additional index most
  likely had a narrower primary benchmark. Pass: >= 25%. Limits: a fund that dropped its
  old narrow benchmark entirely is missed; a fund that showed both before is counted.
- Gate 3 (intensity spread): for series with an additional index, gap = 1-year return of
  the first additional index minus that of the first broad-based index, over the fund's
  fiscal year (percentage points). Spread = standard deviation of the gap after removing
  style-by-FYE-cohort means, over groups of at least 5 series (funds compared at the same
  report date and style). Style is read from the fund name (size x value/growth, sector,
  international, other). Pass: >= 3 points.
- Gate 4 (timing): predicted filing month = FYE month + 2 (report within 60 days, N-CSR
  within 10 days after). Pass: >= 80% of matched series filed within one month of it.

Also rechecks gate 1 (non-December FYE months with at least 150 series) on the universe
after the ETF flag.

Run from the repo root (no network):  python tsr/gates.py
Outputs: results/tsr_gates.json, results/tsr_etf_flags.csv
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "tsr_cache"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch  # noqa: E402
from fetch import is_fund_row  # noqa: E402

STYLE_RULES = [   # first match wins
    ("emerging", r"EMERGING|FRONTIER"),
    ("international", r"INTERNATIONAL|INTL|EAFE|EUROPE|JAPAN|ASIA|PACIFIC|CHINA|INDIA|OVERSEAS|FOREIGN|EX[- ]?U\.?S|NON[- ]?U\.?S"),
    ("global", r"GLOBAL|WORLD"),
    ("sector", r"TECHNOLOGY|TECH\b|HEALTH|BIOTECH|PHARMA|REAL ESTATE|REIT|ENERGY|UTILIT|FINANCIAL|BANK|INSURANCE|"
               r"INDUSTRIAL|MATERIAL|CONSUMER|COMMUNICATION|MEDIA|TELECOM|GOLD|PRECIOUS|NATURAL RESOURCE|INFRASTRUCTURE|"
               r"SEMICONDUCTOR|SOFTWARE|INTERNET|INNOVATION|LEISURE|TRANSPORT|AGRICULTUR"),
]
SIZE = [("small", r"SMALL|MICRO"), ("mid", r"MID[- ]?CAP|\bMID\b|SMID"), ("large", r"LARGE|MEGA|BLUE CHIP")]
TILT = [("value", r"VALUE|DIVIDEND|INCOME|EQUITY INCOME"), ("growth", r"GROWTH|OPPORTUNIT|AGGRESSIVE")]
EXCH_TICKER = re.compile(r"[A-Z]{1,4}")    # exchange-listed symbol
MF_TICKER = re.compile(r"[A-Z]{4}X")       # mutual fund symbol (NASDAQ fund convention)


def style(name):
    n = name.upper()
    for lab, pat in STYLE_RULES:
        if re.search(pat, n):
            return lab
    size = next((lab for lab, pat in SIZE if re.search(pat, n)), "allcap")
    tilt = next((lab for lab, pat in TILT if re.search(pat, n)), "blend")
    return f"{size}_{tilt}"


def one_year(rows, end):
    e = pd.Timestamp(end)
    out = []
    for r in rows:
        if r["start"] and r["end"] and r["value"] is not None:
            st, en = pd.Timestamp(r["start"]), pd.Timestamp(r["end"])
            if abs((en - e).days) <= 7 and 330 <= (en - st).days <= 400:
                out.append(r)
    return out


def pick_class_rows(j, sid):
    """Index rows (fund rows excluded) of one series in one report, by the class rule in the
    module docstring. None if no class of the series has index rows."""
    cand = []
    for c in sorted(j["series"].get(sid, [])):
        rc = [r for r in j["index_rows"] if r["class"] == c and not is_fund_row(r)]
        if rc:
            cand.append(rc)
    if not cand:
        return None

    def axes(rc):
        return {r["axis"] for r in one_year(rc, j["report"])}

    for need in ({"broad", "additional"}, {"broad"}):
        for rc in cand:
            if need <= axes(rc):
                return rc
    return cand[0]


def _value_near(rows, date, tol=7):
    t = pd.Timestamp(date)
    v = [r["value"] for r in rows if r["end"] and r["value"] not in (None, 0)
         and abs((pd.Timestamp(r["end"]) - t).days) <= tol]
    return v[0] if v else None


def graph_return(j, sid, member, one_year_value, check=0.01):
    """Placebo index return over the previous fiscal year (E-2 to E-1) for one index member,
    read within ONE line graph of the annual report (line rows with the same class label),
    so that both values share a starting amount. Graphs of the series' own classes are tried
    first (by class id), then the others. If the graph also plots E, its implied last-year
    return must be within `check` (1 point) of the index row's 1-year return, else the next
    graph is tried. None if no graph qualifies. Index rows only; no fund value is read."""
    e = pd.Timestamp(j["report"])
    lines = [r for r in (j.get("line_rows") or []) if r["member"] == member and not is_fund_row(r)]
    own = sorted(j["series"].get(sid, []))
    order = own + sorted({str(r["class"]) for r in lines} - set(own))
    for c in order:
        g = [r for r in lines if str(r["class"]) == c]
        v1, v2 = _value_near(g, e - pd.DateOffset(years=1)), _value_near(g, e - pd.DateOffset(years=2))
        if not (v1 and v2):
            continue
        v0 = _value_near(g, e)
        if v0 is not None and abs(v0 / v1 - 1 - one_year_value) > check:
            continue
        return v1 / v2 - 1
    return None


def target_tickers(t):
    """Ticker symbols per series from the cached headers of the N-CSR filings fetch.py
    considered for the targets (report period = a target fiscal year-end of the registrant).
    Cache only, no network."""
    tick = {}
    for cik, ends in t.groupby("cik").target_end.agg(set).items():
        for f in fetch.ncsr_filings(None, cik):
            if f["report"] in ends:
                raw = fetch.get(None, "", fetch.CACHE / "hdr" / f"{f['acc']}.sgml")
                for sid, tk in fetch.header_tickers(raw).items():
                    tick.setdefault(sid, set()).update(tk)
    return tick


def etf_flags(t, tick):
    """ETF flag for each target series (rule in the module docstring)."""
    d = t[["SERIES_ID", "cik", "series_name"]].copy()
    d["tickers"] = [sorted(tick.get(s, ())) for s in d.SERIES_ID]
    d["exch"] = [any(EXCH_TICKER.fullmatch(x) for x in L) for L in d.tickers]
    d["mf"] = [any(MF_TICKER.fullmatch(x) for x in L) for L in d.tickers]
    has = d.tickers.map(len) > 0
    etf_only = d[has].groupby("cik").exch.all()
    etf_only = set(etf_only[etf_only].index)
    d["etf_rule"] = np.where(d.exch, "exchange ticker", np.where(~has & d.cik.isin(etf_only), "ETF-only registrant", ""))
    d["etf"] = d.etf_rule != ""
    return d


def load_targets(with_etf=False):
    """tsr_cache/targets.csv with active, style and the ETF flag. Default: the non-ETF universe."""
    t = pd.read_csv(CACHE / "targets.csv", dtype={"cik": str})
    t = t[t.SERIES_ID.notna()].reset_index(drop=True)   # one N-PORT row has no series id
    t["active"] = ~t.series_name.str.contains(r"\bINDEX\b", case=False, regex=True, na=False)
    t["style"] = t.series_name.fillna("").map(style)
    fl = etf_flags(t, target_tickers(t))
    t["etf"] = fl.etf.to_numpy()
    t["etf_rule"] = fl.etf_rule.to_numpy()
    t["tickers"] = [" ".join(x) for x in fl.tickers]
    return t if with_etf else t[~t.etf].reset_index(drop=True)


def main():
    t_all = load_targets(with_etf=True)
    flagged = t_all[t_all.etf]
    flagged[["SERIES_ID", "cik", "series_name", "fye_month", "tickers", "etf_rule"]].to_csv(
        ROOT / "results" / "tsr_etf_flags.csv", index=False)
    t = t_all[~t_all.etf].copy()
    rec = {}
    files = sorted((CACHE / "ix").glob("*.json"))
    for f in files:
        j = json.loads(f.read_text())
        for sid in j["target_series"]:
            rows = pick_class_rows(j, sid)
            prev = rec.get(sid)
            if prev is not None and (prev["rows"] or not rows) and prev["filed"] <= j["filed"]:
                continue   # keep the earliest filing that has index rows
            rec[sid] = {"acc": j["acc"], "filed": j["filed"], "report": j["report"], "rows": rows or []}
    m = []
    for sid, v in rec.items():
        yr = one_year(v["rows"], v["report"])
        broad = [r for r in yr if r["axis"] == "broad"]
        addl = [r for r in yr if r["axis"] == "additional"]
        m.append({"SERIES_ID": sid, "acc": v["acc"], "filed": v["filed"], "report": v["report"],
                  "has_rows": bool(v["rows"]), "n_broad_1y": len(broad), "n_addl_1y": len(addl),
                  "any_broad": any(r["axis"] == "broad" for r in v["rows"]),
                  "has_addl": any(r["axis"] == "additional" for r in v["rows"]),
                  "broad_name": broad[0]["name"] if broad else None, "addl_name": addl[0]["name"] if addl else None,
                  "gap_pp": 100 * (addl[0]["value"] - broad[0]["value"]) if broad and addl else None})
    m = pd.DataFrame(m)
    d = t.merge(m, on="SERIES_ID", how="left")
    d["matched"] = d.has_rows.fillna(False).astype(bool)
    act = d[d.active]
    am = act[act.matched]

    # gate 1 recheck on the universe after the ETF flag
    nd = t[t.fye_month != 12]
    g1 = nd.fye_month.value_counts().sort_index()
    g1a = nd[nd.active].fye_month.value_counts().sort_index()
    # gate 2
    g2 = float(am.has_addl.mean())
    nb = am[am.has_addl & ~am.any_broad]          # every index tagged additional (no broad-axis row)
    g2_strict = float((am.has_addl & am.any_broad).mean())
    # gate 3
    g = am.dropna(subset=["gap_pp"]).copy()
    g["cell"] = g["style"] + "|" + g.fye_month.astype(str)
    sizes = g.groupby("cell").SERIES_ID.transform("size")
    gg = g[sizes >= 5]
    resid = gg.gap_pp - gg.groupby("cell").gap_pp.transform("mean")
    spread = float(np.sqrt((resid ** 2).sum() / max(len(gg) - gg.cell.nunique(), 1)))
    within_style = g.gap_pp - g.groupby("style").gap_pp.transform("mean")
    # gate 4
    am = am.copy()
    fy = pd.to_datetime(am.report)
    fl = pd.to_datetime(am.filed)
    lag = (fl.dt.year - fy.dt.year) * 12 + (fl.dt.month - fy.dt.month)
    g4 = float(((lag - 2).abs() <= 1).mean())

    fil = pd.DataFrame([json.loads(f.read_text()) for f in files])[["acc", "cik"]] if files else pd.DataFrame()
    used = d[d.matched]
    out = {
        "script": "tsr/gates.py", "filings_parsed": len(files),
        "filing_registrants": int(fil.cik.astype(str).str.lstrip("0").nunique()) if len(fil) else 0,
        "etf_flag": {"target_series_name_rule": int(len(t_all)),
                     "targets_rows_without_series_id_dropped": int(pd.read_csv(CACHE / "targets.csv").SERIES_ID.isna().sum()), "flagged_etf": int(len(flagged)),
                     "by_rule": flagged.etf_rule.value_counts().to_dict(),
                     "flagged_active": int(flagged.active.sum()),
                     "flagged_with_mutual_fund_ticker_too": int(flagged.tickers.str.contains(r"\b[A-Z]{4}X\b").sum()),
                     "list": "results/tsr_etf_flags.csv"},
        "gate1_recheck": {"non_december_months_with_150_plus": int((g1 >= 150).sum()),
                          "non_december_months_with_150_plus_active": int((g1a >= 150).sum()),
                          "pass_needs": 6, "pass": bool((g1 >= 150).sum() >= 6),
                          "series_by_fye_month": t.fye_month.value_counts().sort_index().to_dict(),
                          "active_by_fye_month": t[t.active].fye_month.value_counts().sort_index().to_dict()},
        "universe": {"series": int(len(d)), "active": int(d.active.sum()),
                     "registrants": int(t.cik.nunique()),
                     "registrants_with_matched_series": int(used.cik.nunique()),
                     "registrants_with_matched_active_series": int(am.cik.nunique()),
                     "matched_active_by_fye_month": am.fye_month.value_counts().sort_index().to_dict(),
                     "matched_all": int(d.matched.sum()), "matched_active": int(len(am)),
                     "matched_share_active": float(len(am) / d.active.sum()),
                     "found_filing_but_no_index_rows": int((d.has_rows == False).sum())},  # noqa: E712
        "gate2_additional_index": {"share_active_with_additional_index": g2, "pass_threshold": 0.25, "pass": g2 >= 0.25,
                                   "series_all_indexes_tagged_additional_no_broad_row": int(len(nb)),
                                   "share_with_broad_row_and_additional_index": g2_strict,
                                   "by_fye_month": am.groupby("fye_month").has_addl.mean().round(3).to_dict()},
        "gate3_gap_spread_pp": {"series_with_gap": int(len(g)), "series_in_cells_of_5plus": int(len(gg)),
                                "cells": int(gg.cell.nunique()),
                                "sd_within_style_by_cohort": spread, "sd_within_style": float(within_style.std()),
                                "sd_raw": float(g.gap_pp.std()), "gap_quantiles": {str(q): float(g.gap_pp.quantile(q))
                                                                                    for q in (0.05, 0.25, 0.5, 0.75, 0.95)},
                                "pass_threshold": 3.0, "pass": spread >= 3.0,
                                "series_by_style": g["style"].value_counts().to_dict()},
        "gate4_filing_timing": {"share_within_one_month_of_fye_plus_2": g4, "pass_threshold": 0.8, "pass": g4 >= 0.8,
                                "lag_months_distribution": lag.value_counts().sort_index().to_dict()},
        "broad_index_names_top": am.broad_name.value_counts().head(20).to_dict(),
        "additional_index_names_top": am.addl_name.value_counts().head(20).to_dict(),
        "series_with_two_or_more_broad_1y": int((am.n_broad_1y >= 2).sum()),
    }
    (ROOT / "results" / "tsr_gates.json").write_text(json.dumps(out, indent=1, default=lambda x: x if not hasattr(x, "item") else x.item()))
    print(json.dumps({k: out[k] for k in ("universe", "gate2_additional_index", "gate4_filing_timing")}, indent=1, default=str))
    print(json.dumps({k: v for k, v in out["gate3_gap_spread_pp"].items() if k != "series_by_style"}, indent=1))


if __name__ == "__main__":
    main()
