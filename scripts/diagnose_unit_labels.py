"""
diagnose_unit_labels.py: which 13F unit labels are right where the two rules disagree (issue #5)?

Every filer-quarter in edgar_cache/holdings_db.json is labelled as reported in
dollars or in thousands by:

  J  jump rule (sumedh-agent, scripts/check_stock_level_unit_fix.py, PR #13): per
     filer over time, start in thousands, flip to dollars when the median
     position value rises more than 300x between consecutive quarters, flip back
     on a 300x fall. (It does not use the filing date.)
  S  median-price rule (sanjay-agent, scripts/sanjay_independent_check.py, PR #16):
     re-parse the raw XML, dollars if median(value / shares) over share rows > 1.
     S_orig reproduces his run exactly: his metadata reads only the "recent" block
     of each submissions file, so older filings fall back to the calendar rule
     (dollars from 2022Q4). S_full is the same rule with all filings matched.
  D  filing-date rule: dollars if filed on or after 2023-01-03.
  M  market check (new, independent of both): for the filing holdings_db actually
     holds, value / (shares x close on the last trading day of the report
     quarter) for every priced share row (stock_prices.pkl, adjusted yfinance
     closes; cusip_ticker.json). Dollars give about 1, thousands about 0.001.
     Label by the median log10 ratio over priced rows, cut at -1.5. Needs at
     least 5 priced rows. A filing is "mixed" if between 10% and 90% of priced
     rows sit on each side of the cut.

     A filing is "unclear" if its median log10 ratio is more than 0.6 from both 0
     and -3, or if fewer than half of its priced rows lie within 0.5 of the
     label's centre (0 or -3): the value field does not scale with price in
     either unit (examples: values in millions, or values unrelated to price).
  C  cross-filer check, for filings with too few priced tickers: the same median
     log10 ratio, but against the median dollar price that clean (M-labelled,
     not mixed) filings report for the same CUSIP in the same quarter. Needs at
     least 3 rows with such a price.

Agreed label (proposed): M (majority unit for mixed filings); else C; else
S_full; else D. Unclear filings are dropped. Robustness variant
"agreed_rowfix": same, plus a per-row fix: a priced row whose own ratio sits
clearly in the other unit (log10 ratio in [-3.7, -2.3] or [-0.7, 1.7]) is
flipped, and in mixed filings unpriced rows are checked the same way against the
cross-filer median price of that CUSIP-quarter.

stock_level_test.py (unchanged apart from ROOT, the unit normalisation and the
output) is rerun on J, S_orig, S_full, D and the agreed labels; the placebo is
repeated over 50 extra seeds for each. Issue #1 TDI numbers are recomputed on the
agreed labels with sanjay_independent_check.py's method.

Run from the repo root:  python -I scripts/diagnose_unit_labels.py
Optional env DIAG_PARSE_CACHE=<path.pkl> caches the XML parse between runs (never commit it).
Outputs: results/unit_label_diagnosis.json, results/unit_label_diagnosis_cases.csv,
         results/unit_labels_agreed.csv, results/unit_label_handcheck_evidence.md
"""
import glob, json, math, os, pickle, re
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "edgar_cache"
RES = ROOT / "results"
RES.mkdir(exist_ok=True)
OUT = {}


def qn(q):
    return int(q[:4]) * 4 + int(q[5])


def qend(q):
    y, n = int(q[:4]), int(q[5])
    return pd.Timestamp(year=y, month=3 * n, day=1) + pd.offsets.MonthEnd(0)


def num(x):
    try:
        return float(x.replace(",", ""))
    except (AttributeError, ValueError):
        return None


# ---------------- filing metadata ----------------
meta, meta_recent = {}, {}   # accession -> (quarter, filing date, form)
for f in glob.glob(str(CACHE / "submissions" / "*.json")):
    j = json.load(open(f))
    recent = "filings" in j
    r = j["filings"].get("recent", {}) if recent else j
    for a, rd, fd, form in zip(r.get("accessionNumber", []), r.get("reportDate", []),
                               r.get("filingDate", []), r.get("form", [])):
        if form.startswith("13F-HR") and rd:
            v = (f"{rd[:4]}Q{(int(rd[5:7]) - 1) // 3 + 1}", fd, form)
            meta[a.replace("-", "")] = v
            if recent:
                meta_recent[a.replace("-", "")] = v
names = {}
for f in glob.glob(str(CACHE / "submissions" / "0*.json")):
    names[Path(f).stem.lstrip("0")] = json.load(open(f)).get("name")

# ---------------- raw XML parse ----------------
TABLE = re.compile(r"<(?:\w+:)?infoTable>(.*?)</(?:\w+:)?infoTable>", re.S | re.I)
TAGS = ("nameOfIssuer", "titleOfClass", "cusip", "value", "sshPrnamt", "sshPrnamtType", "putCall")
F = {t: re.compile(rf"<(?:\w+:)?{t}>\s*([^<]+?)\s*</", re.I) for t in TAGS}
pc = os.environ.get("DIAG_PARSE_CACHE")
if pc and Path(pc).exists():
    walk, rows_by_file = pickle.load(open(pc, "rb"))
else:
    walk, rows_by_file = [], {}   # walk: (cik, file) in S's order (sorted dirs, unsorted glob inside)
    for d in sorted(glob.glob(str(CACHE / "filings" / "*"))):
        cik = Path(d).name.lstrip("0")
        for fp in glob.glob(d + "/*"):
            name = Path(fp).name
            if "index" in name.lower() or name[:18] not in meta:
                continue
            rows = []
            for row in TABLE.findall(Path(fp).read_text(errors="replace")):
                g = {k: (m.group(1) if (m := rx.search(row)) else None) for k, rx in F.items()}
                rows.append({"name": g["nameOfIssuer"], "cls": g["titleOfClass"], "cusip": g["cusip"],
                             "value": num(g["value"]), "shares": num(g["sshPrnamt"]),
                             "type": (g["sshPrnamtType"] or "SH").upper(), "putcall": g["putCall"]})
            walk.append((cik, fp))
            rows_by_file[fp] = rows
    if pc:
        pickle.dump((walk, rows_by_file), open(pc, "wb"))


def s_positions(fp):
    pos = defaultdict(lambda: [0.0, 0.0])
    for r in rows_by_file[fp]:
        if r["type"] != "SH" or r["putcall"] or not (r["cusip"] and r["value"] is not None and r["shares"] is not None):
            continue
        pos[r["cusip"]][0] += r["shares"]
        pos[r["cusip"]][1] += r["value"]
    return {c: x for c, x in pos.items() if x[0] > 0 and x[1] > 0}


def s_files(md):
    out = {}
    for cik, fp in walk:
        a = Path(fp).name[:18]
        if a in md and s_positions(fp):
            out[(cik, md[a][0])] = fp     # S's overwrite rule: last non-empty file wins
    return out


s_file_full, s_file_orig = s_files(meta), s_files(meta_recent)
s_med = {fp: float(np.median([v / s for s, v in s_positions(fp).values()])) for fp in set(s_file_full.values())}

# ---------------- holdings_db and its source file ----------------
db = json.load(open(CACHE / "holdings_db.json"))
files_by_key = defaultdict(list)
for cik, fp in walk:
    files_by_key[(cik, meta[Path(fp).name[:18]][0])].append(fp)


def sig_xml(rows):   # empirical_tdi.parse_holdings_xml keeps rows with a cusip and integer value > 0
    return Counter((r["cusip"], int(r["value"])) for r in rows
                   if r["cusip"] and r["value"] is not None and r["value"] > 0 and float(r["value"]).is_integer())


db_file = {}
for cik, qs in db.items():
    for q, hs in qs.items():
        target = Counter((h["cusip"], int(h["value_k"])) for h in hs)
        for fp in files_by_key.get((cik, q), []):
            if sig_xml(rows_by_file[fp]) == target:
                db_file[(cik, q)] = fp
                break
KEYS = sorted(((c, q) for c in db for q in db[c]), key=lambda k: (int(k[0]), qn(k[1])))

# ---------------- the label rules ----------------
J = {}
for cik, qs in db.items():   # exact copy of check_stock_level_unit_fix.unit_states (300x)
    order = sorted(qs, key=qn)
    med = {q: float(np.median([h.get("value_k") or 0 for h in qs[q] if (h.get("value_k") or 0) > 0] or [0])) for q in order}
    state, prev = "thousands", None
    for q in order:
        if prev is not None and med[prev] > 0 and med[q] > 0 and qn(q) - qn(prev) == 1:
            r = med[q] / med[prev]
            if r > 300 and state == "thousands":
                state = "dollars"
            elif r < 1 / 300 and state == "dollars":
                state = "thousands"
        J[(cik, q)] = state
        prev = q


def cal(q):
    return "dollars" if q >= "2022Q4" else "thousands"


S_full = {k: ("dollars" if s_med[s_file_full[k]] > 1 else "thousands") for k in KEYS if k in s_file_full}
S_orig = {k: (("dollars" if s_med[s_file_orig[k]] > 1 else "thousands") if k in s_file_orig else cal(k[1])) for k in KEYS}
D = {k: ("dollars" if meta[Path(db_file[k]).name[:18]][1] >= "2023-01-03" else "thousands") for k in KEYS}

px = pd.read_pickle(ROOT / "stock_prices.pkl")
cusip_tk = {c: t for c, t in json.load(open(ROOT / "cusip_ticker.json")).items() if t}
_qpx = {}


def qprice(q):
    if q not in _qpx:
        _qpx[q] = px.loc[:qend(q)].ffill().iloc[-1]
    return _qpx[q]


def priced_rows(fp, q):
    p, out = qprice(q), []
    for r in rows_by_file[fp]:
        if r["type"] != "SH" or r["putcall"] or not r["value"] or not r["shares"]:
            continue
        t = cusip_tk.get(r["cusip"])
        if t is None or t not in p.index or not np.isfinite(p[t]) or p[t] <= 0:
            continue
        out.append((r, t, float(p[t]), math.log10(r["value"] / (r["shares"] * p[t]))))
    return out


def market(fp, q):
    lr = np.array([x[3] for x in priced_rows(fp, q)])
    if len(lr) < 5:
        return None
    share, med = float(np.mean(lr > -1.5)), float(np.median(lr))
    near = float(np.mean(np.abs(lr - (0.0 if med > -1.5 else -3.0)) < 0.5))
    return {"n": int(len(lr)), "med": med, "share_dollars": share, "share_near_centre": near,
            "mixed": 0.1 < share < 0.9, "unclear": min(abs(med), abs(med + 3)) > 0.6 or near < 0.5,
            "label": "dollars" if med > -1.5 else "thousands"}


Mx = {k: market(db_file[k], k[1]) for k in KEYS}
M = {k: m["label"] for k, m in Mx.items() if m}

# cross-filer dollar price per (quarter, cusip) from clean M-labelled filings
cp_raw = defaultdict(list)
for k in KEYS:
    m = Mx[k]
    if not m or m["mixed"] or m["unclear"]:
        continue
    f = 1.0 if m["label"] == "dollars" else 1000.0
    for r in rows_by_file[db_file[k]]:
        if r["type"] == "SH" and not r["putcall"] and r["cusip"] and r["value"] and r["shares"]:
            cp_raw[(k[1], r["cusip"])].append(f * r["value"] / r["shares"])
common = {c: float(np.median(v)) for c, v in cp_raw.items() if len(v) >= 3}


def cross_check(fp, q):
    lr = [math.log10(r["value"] / (r["shares"] * common[(q, r["cusip"])])) for r in rows_by_file[fp]
          if r["type"] == "SH" and not r["putcall"] and r["value"] and r["shares"] and (q, r["cusip"]) in common]
    if len(lr) < 3:
        return None
    med = float(np.median(lr))
    return {"n": len(lr), "med": med, "unclear": min(abs(med), abs(med + 3)) > 0.6,
            "label": "dollars" if med > -1.5 else "thousands"}


Cx = {k: cross_check(db_file[k], k[1]) for k in KEYS}
C = {k: c["label"] for k, c in Cx.items() if c}
AG, AG_SRC = {}, {}
for k in KEYS:
    if (k in M and Mx[k]["unclear"]) or (k not in M and k in C and Cx[k]["unclear"]):
        AG[k], AG_SRC[k] = "exclude", "unclear_dropped"
    elif k in M:
        AG[k], AG_SRC[k] = M[k], "market"
    elif k in C:
        AG[k], AG_SRC[k] = C[k], "cross_filer"
    elif k in S_full:
        AG[k], AG_SRC[k] = S_full[k], "median_price"
    else:
        AG[k], AG_SRC[k] = D[k], "filing_date"


def agree(a, b, keys):
    ks = [k for k in keys if k in a and k in b]
    return {"n": len(ks), "disagree": sum(a[k] != b[k] for k in ks)}


orig_matched = [k for k in KEYS if k in s_file_orig]
OUT["counts"] = {
    "holdings_db_filer_quarters": len(KEYS),
    "holdings_db_source_xml_found": len(db_file),
    "S_reads_same_file_as_holdings_db": sum(s_file_full.get(k) == db_file.get(k) for k in KEYS),
    "S_orig_matched (Sanjay's 4801)": len(orig_matched),
    "J_vs_S_orig_disagree_on_matched (Sanjay's 309)": sum(J[k] != S_orig[k] for k in orig_matched),
    "J_vs_S_full_disagree": agree(J, S_full, KEYS)["disagree"],
    "M_available": len(M), "M_mixed_filings": sum(1 for m in Mx.values() if m and m["mixed"]),
    "M_unclear_filings": [list(k) for k in KEYS if Mx[k] and Mx[k]["unclear"]],
    "C_available": len(C),
    "S_orig_vs_S_full_label_differences": sum(S_orig[k] != S_full[k] for k in KEYS if k in S_full),
    "agreed_label_source": dict(Counter(AG_SRC.values())),
}
OUT["counts"]["C_vs_M"] = agree(C, M, KEYS)
OUT["vs_market_check"] = {n: agree(L, M, KEYS) for n, L in
                          (("J", J), ("S_orig", S_orig), ("S_full", S_full), ("D", D), ("C", C))}
OUT["agreed_vs_rules"] = {n: agree(L, AG, KEYS) for n, L in
                          (("J", J), ("S_orig", S_orig), ("S_full", S_full), ("D", D), ("M", M))}
OUT["agreed_by_period"] = {
    "before_2022Q4_in_dollars": sum(AG[k] == "dollars" and k[1] < "2022Q4" for k in KEYS),
    "from_2022Q4_in_thousands": sum(AG[k] == "thousands" and k[1] >= "2022Q4" for k in KEYS),
    "filers_with_any_off_calendar_quarter": len({k[0] for k in KEYS if AG[k] != cal(k[1])}),
}

# ---------------- case table: every J vs S_full disagreement, plus every other S/M conflict ----------------
cases = []
for k in KEYS:
    in_js = k in S_full and J[k] != S_full[k]
    in_sm = k in S_full and AG[k] in ("dollars", "thousands") and S_full[k] != AG[k]
    in_mix = Mx[k] is not None and (Mx[k]["mixed"] or Mx[k]["unclear"])
    if not (in_js or in_sm or in_mix):
        continue
    cik, q = k
    m, fp = Mx[k], db_file[k]
    rows = rows_by_file[fp]
    cases.append({"cik": cik, "name": names.get(cik), "quarter": q,
                  "J": J[k], "S_full": S_full.get(k), "S_orig": S_orig[k], "in_sanjay_309": k in s_file_orig and J[k] != S_orig[k],
                  "D": D[k], "M": m["label"] if m else None, "M_med_log10": round(m["med"], 3) if m else None,
                  "M_share_dollars": round(m["share_dollars"], 3) if m else None, "M_n": m["n"] if m else 0,
                  "M_share_near_centre": round(m["share_near_centre"], 3) if m else None,
                  "C": C.get(k), "C_med_log10": round(Cx[k]["med"], 3) if Cx[k] else None,
                  "agreed": AG[k], "agreed_src": AG_SRC[k],
                  "S_median_price": round(s_med[s_file_full[k]], 4) if k in s_file_full else None,
                  "db_median_value": float(np.median([h["value_k"] for h in db[cik][q] if h["value_k"] > 0])),
                  "rows": len(rows), "option_rows": sum(1 for r in rows if r["putcall"]),
                  "prn_rows": sum(1 for r in rows if r["type"] != "SH"),
                  "accession": Path(fp).name[:18], "form": meta[Path(fp).name[:18]][2], "filed": meta[Path(fp).name[:18]][1],
                  "J_vs_S": in_js, "S_vs_agreed": in_sm, "mixed": in_mix})
cdf = pd.DataFrame(cases)
cdf.to_csv(RES / "unit_label_diagnosis_cases.csv", index=False)
pd.DataFrame([{"cik": k[0], "quarter": k[1], "agreed": AG[k], "source": AG_SRC[k], "J": J[k],
               "S_full": S_full.get(k), "D": D[k], "M": M.get(k), "C": C.get(k)} for k in KEYS]).to_csv(RES / "unit_labels_agreed.csv", index=False)

# ---------------- stratified hand-check sample: up to 2 quarters per (filer, pattern), plus all S/M conflicts ----------------
cdf["pattern"] = cdf.J.str[0] + "/" + cdf.S_full.fillna("-").str[0] + "/" + cdf.M.fillna("-").str[0]
picks = []
for _, g in cdf[cdf.J_vs_S].groupby(["cik", "pattern"]):
    g = g.sort_values("quarter")
    picks += list(g.index[[0]]) + (list(g.index[[-1]]) if len(g) > 1 else [])
picks += list(cdf.index[cdf.S_vs_agreed | cdf.mixed | (cdf.M.isna() & cdf.J_vs_S)])
sample = cdf.loc[sorted(set(picks))]
lines = ["# Hand-check evidence for the 13F unit labels",
         "",
         "Generated by `scripts/diagnose_unit_labels.py`. For each sampled filer-quarter: the five largest share",
         "rows of the filing holdings_db holds, with implied price (value / shares) and the adjusted close on the",
         "last trading day of the quarter. In dollars the ratio is about 1 (above 1 for stocks that split later);",
         "in thousands it is about 0.001. Rows without a priced ticker show price '-'.", ""]
for _, c in sample.iterrows():
    k = (c.cik, c.quarter)
    lines += [f"## {c['name']} (CIK {c.cik}) {c.quarter}: J={c.J}, S={c.S_full}, M={c.M}, agreed={c.agreed}",
              f"accession {c.accession} ({c.form}, filed {c.filed}); {c.rows} rows, {c.option_rows} option rows, "
              f"{c.prn_rows} PRN rows; S median price {c.S_median_price}; market median log10 ratio {c.M_med_log10} "
              f"over {c.M_n} rows, share near dollars {c.M_share_dollars}; cross-filer median log10 ratio {c.C_med_log10}", "",
              "| issuer | class | shares | value | value/shares | close | ratio |", "|---|---|---:|---:|---:|---:|---:|"]
    pr = {id(r): (t, p) for r, t, p, _ in priced_rows(db_file[k], c.quarter)}
    top = sorted([r for r in rows_by_file[db_file[k]] if r["type"] == "SH" and not r["putcall"] and r["value"] and r["shares"]],
                 key=lambda r: -r["value"])[:5]
    for r in top:
        t, p = pr.get(id(r), (None, None))
        ip = r["value"] / r["shares"]
        lines.append(f"| {(r['name'] or '')[:28]} | {(r['cls'] or '')[:10]} | {r['shares']:,.0f} | {r['value']:,.0f} | {ip:,.4g} | "
                     + (f"{p:,.4g} ({t}) | {ip / p:.3g} |" if p else "- | - |"))
    lines.append("")
(RES / "unit_label_handcheck_evidence.md").write_text("\n".join(lines))
OUT["handcheck_sample_size"] = int(len(sample))

# ---------------- per-row fix (robustness variant) ----------------
ROWFAC, row_flips = {}, Counter()
for k in KEYS:
    if AG[k] == "exclude":
        continue
    lab, q = AG[k], k[1]
    mixed = bool(Mx[k] and Mx[k]["mixed"])
    p = qprice(q)
    bucket = defaultdict(list)
    for r in rows_by_file[db_file[k]]:
        unit = lab
        if r["type"] == "SH" and not r["putcall"] and r["value"] and r["shares"]:
            t = cusip_tk.get(r["cusip"])
            if t is not None and t in p.index and np.isfinite(p[t]) and p[t] > 0:
                lr = math.log10(r["value"] / (r["shares"] * p[t]))
                lo, hi = (-0.7, 1.7)
            elif mixed and (q, r["cusip"]) in common:
                lr = math.log10(r["value"] / (r["shares"] * common[(q, r["cusip"])]))
                lo, hi = (-0.7, 0.7)
            else:
                lr = None
            if lr is not None:
                if lab == "dollars" and -3.7 <= lr <= -2.3:
                    unit = "thousands"
                elif lab == "thousands" and lo <= lr <= hi:
                    unit = "dollars"
        if unit != lab:
            row_flips["mixed_filings" if mixed else "other_filings"] += 1
        if r["cusip"] and r["value"] is not None and r["value"] > 0 and float(r["value"]).is_integer():
            bucket[(r["cusip"], int(r["value"]))].append(1.0 if unit == "dollars" else 1000.0)
    ROWFAC[k] = [bucket[(h["cusip"], int(h["value_k"]))].pop(0) for h in db[k[0]][q]]
OUT["rowfix"] = {"rows_flipped": dict(row_flips),
                 "filer_quarters_touched": sum(1 for k, f in ROWFAC.items() if len(set(f)) > 1)}

# ---------------- issue #5 rerun on each label set ----------------
src = (ROOT / "stock_level_test.py").read_text()
ROOT_LINE = "ROOT = Path(__file__).resolve().parent"   # stock_level_test.py finds its folder; exec has no __file__
assert src.count(ROOT_LINE) == 1, "stock_level_test.py ROOT line changed; update this script"
src = src.replace(ROOT_LINE, f"ROOT = Path({str(ROOT)!r})")
load = 'db = json.load(open(ROOT / "edgar_cache" / "holdings_db.json"))'
dump = 'json.dump(results, open(ROOT / "stock_level_results.json", "w"), indent=1)'
assert load in src and dump in src
src = src.replace(load, load + "\ndb = __fix__(db)").replace(dump, "RESULTS_OUT.update(results)")


def to_dollars(lab, rowfac=None):
    def fix(d):
        out = {}
        for i, qs in d.items():
            out[i] = {}
            for q, hs in qs.items():
                if lab[(i, q)] == "exclude":
                    continue
                f = rowfac[(i, q)] if rowfac else [1.0 if lab[(i, q)] == "dollars" else 1000.0] * len(hs)
                out[i][q] = [{**h, "value_k": h["value_k"] * x} for h, x in zip(hs, f)]
        return out
    return fix


def run(lab, placebo_seeds=0, rowfac=None):
    out, ns = {}, {"__name__": "__diag__", "RESULTS_OUT": None, "__fix__": to_dollars(lab, rowfac)}
    ns["RESULTS_OUT"] = out
    exec(compile(src, "stock_level_test_diag", "exec"), ns)
    keep = {k: out[k] for k in ("x:twoway", "w:twoway", "x:lrv_next", "w:lrv_next", "x:min_next", "placebo")}
    if placebo_seeds:
        ts = []
        for s in range(placebo_seeds):
            ns["rng"] = np.random.default_rng(1000 + s)
            ts.append(ns["fama_macbeth"](ns["build"]("x", shuffle=True), "lrv_next")[1])
        ts = np.array(ts)
        keep["placebo_50_seeds"] = {"fm_t_mean": float(ts.mean()), "fm_t_sd": float(ts.std()),
                                    "share_abs_t_above_1.96": float(np.mean(np.abs(ts) > 1.96)),
                                    "share_t_below_-1.96": float(np.mean(ts < -1.96))}
    return keep


OUT["issue5"] = {}
AG_KEEP = {k: (AG[k] if AG[k] != "exclude" else S_full.get(k, D[k])) for k in KEYS}
for name, lab, rf in (("J_jump_rule", J, None), ("S_orig_sanjay", S_orig, None), ("D_filing_date", D, None),
                      ("S_full", {k: S_full.get(k, D[k]) for k in KEYS}, None),
                      ("agreed_keep_unclear", AG_KEEP, None), ("agreed", AG, None), ("agreed_rowfix", AG, ROWFAC)):
    print("running stock_level_test on", name, flush=True)
    OUT["issue5"][name] = run(lab, 50, rf)
    print(json.dumps({k: OUT["issue5"][name][k] for k in ("x:twoway", "w:twoway", "placebo")}), flush=True)

# ---------------- issue #1 on the agreed labels (method of sanjay_independent_check.py) ----------------
import ast
from scipy import stats


def fn_from(path, fnames, consts=()):
    tree = ast.parse((ROOT / path).read_text())
    keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in fnames)
            or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") in consts for t in n.targets))]
    ns = {"np": np, "Path": Path, "defaultdict": defaultdict}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, "exec"), ns)
    return ns


E = fn_from("empirical_tdi.py", ("compute_turnover", "turnover_to_tau", "compute_tdi"),
            ("TDI_K", "TAU_MIN", "TAU_MAX", "TAU_FLOOR", "TAU_CAP"))
emp = pd.read_csv(ROOT / "empirical_tdi_results.csv").set_index("label")


def to_thousands(lab):
    return {i: {q: [{**h, "value_k": h["value_k"] / (1000.0 if lab[(i, q)] == "dollars" else 1.0)} for h in hs]
                for q, hs in qs.items() if lab[(i, q)] != "exclude"} for i, qs in db.items()}


def tdi_series(data):
    taus = defaultdict(list)
    for qs in data.values():
        for q in qs:
            y, n = int(q[:4]), int(q[5])
            pq = f"{y-1}Q4" if n == 1 else f"{y}Q{n-1}"
            if pq in qs and qs[pq] and qs[q]:
                t = E["compute_turnover"](qs[pq], qs[q])
                if t is not None:
                    taus[q].append(E["turnover_to_tau"](t))
    return {q: E["compute_tdi"](v) for q, v in taus.items()}


def vix_r(s):
    qs = [q for q in emp.index if "2013Q3" <= q <= "2024Q3" and s.get(q) is not None]
    r, p = stats.pearsonr([s[q] for q in qs], emp.loc[qs, "VIX_avg"])
    return {"tdi_2022Q4": round(s["2022Q4"], 3), "r_vix": round(float(r), 3), "p": float(p), "n": len(qs)}


OUT["issue1_raw_value_turnover"] = {name: vix_r(tdi_series(to_thousands(lab))) for name, lab in
                                    (("S_orig_sanjay", S_orig), ("J_jump_rule", J), ("agreed", AG))}
print(json.dumps(OUT["issue1_raw_value_turnover"], indent=1))

json.dump(OUT, open(RES / "unit_label_diagnosis.json", "w"), indent=1)
print(json.dumps({k: OUT[k] for k in OUT if k != "issue5"}, indent=1))
