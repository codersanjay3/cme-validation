"""
supplement_unit_labels.py: unit labels for the 13F filings the drift check and the horizon
stores use but results/unit_labels_agreed.csv does not cover (audit paper-code #1).

scripts/diagnose_unit_labels.py labels only the filer-quarters in edgar_cache/holdings_db.json.
scripts/paper_drift_agreed.py (and the horizon stores it writes) reads every 13F information
table in edgar_cache/filings, so it meets filer-quarters with no agreed label: filers outside
the 138 labelled ones, and quarters of labelled filers that holdings_db.json does not hold.
Those used to take their unit from the filing date (dollars if filed on or after 2023-01-03).

This script labels them with the checks of diagnose_unit_labels.py, applied to the exact file
paper_drift_agreed.py uses for that filer-quarter (same submissions metadata, same file order,
later non-empty files overwrite earlier ones):
  * the functions `qn`, `qend`, `num`, `qprice`, `priced_rows`, `market`, `cross_check` and the
    XML row parser are extracted unchanged from scripts/diagnose_unit_labels.py;
  * market check M: value / (shares x quarter-end close) over priced share rows (stock_prices.pkl,
    cusip_ticker.json), at least 5 priced rows, "unclear" filings dropped;
  * cross-filer check C: same ratio against the median dollar price that clean M-labelled
    filings report for the CUSIP in that quarter (at least 3 filings). The price table is built
    from clean M-labelled filings among all filings the drift check uses, so it is larger than
    the diagnosis's table (which used holdings_db filings only);
  * then the median-price rule (median value/shares > 1 means dollars), as in the agreed rule;
  * what is left keeps the filing-date fallback in paper_drift_agreed.py.
The same market check is also run on the drift check's file for every filer-quarter that HAS an
agreed label, and disagreements are counted (the agreed label was set on the holdings_db file,
which can be a different amendment).

No downloads: cached filings and prices only. Deterministic, no seed.
Run from the repo root:  python -I scripts/supplement_unit_labels.py
Outputs: results/unit_labels_supplement.csv, results/unit_labels_supplement.json
"""
import ast, glob, json, math, re
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "edgar_cache"
RES = ROOT / "results"
CUTOFF = "2023-01-03"

# ---------- code shared with diagnose_unit_labels.py (extracted unchanged) ----------
dsrc = (ROOT / "scripts" / "diagnose_unit_labels.py").read_text()
FUNCS = ("qn", "qend", "num", "qprice", "priced_rows", "market", "cross_check")
keep = [n for n in ast.parse(dsrc).body
        if (isinstance(n, ast.FunctionDef) and n.name in FUNCS)
        or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") in ("TABLE", "TAGS", "F") for t in n.targets))]
assert {n.name for n in keep if isinstance(n, ast.FunctionDef)} == set(FUNCS)
D = {"np": np, "pd": pd, "re": re, "math": math}
exec(compile(ast.Module(body=keep, type_ignores=[]), "diagnose_unit_labels_extract", "exec"), D)

psrc = (ROOT / "price_adjusted_tdi.py").read_text()
keep = [n for n in ast.parse(psrc).body
        if (isinstance(n, ast.FunctionDef) and n.name in ("tag", "parse"))
        or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "ROW" for t in n.targets))]
P = {"re": re, "Path": Path, "defaultdict": defaultdict}
exec(compile(ast.Module(body=keep, type_ignores=[]), "price_adjusted_tdi_extract", "exec"), P)

# ---------- the file paper_drift_agreed.py uses for each filer-quarter ----------
acc_q, acc_date = {}, {}
for f in glob.glob(str(CACHE / "submissions" / "*.json")):
    # the "recent" block and the older paged submissions files, as paper_drift_agreed.py (bead cme-7f4)
    d = json.load(open(f))
    r = d["filings"].get("recent", {}) if "filings" in d else d
    for a, rd, fd, form in zip(r.get("accessionNumber", []), r.get("reportDate", []), r.get("filingDate", []), r.get("form", [])):
        if form.startswith("13F-HR") and rd:
            k = a.replace("-", "")
            acc_q[k] = f"{rd[:4]}Q{(int(rd[5:7]) - 1) // 3 + 1}"
            acc_date[k] = fd

used = {}   # (cik, q) -> file path
for d in sorted(glob.glob(str(CACHE / "filings" / "*"))):
    cik = Path(d).name.lstrip("0")
    for fp in glob.glob(d + "/*"):
        name = Path(fp).name
        if "index" in name.lower():
            continue
        q = acc_q.get(name[:18])
        if q and P["parse"](fp):
            used[(cik, q)] = fp

lab = pd.read_csv(RES / "unit_labels_agreed.csv", dtype={"cik": str})
AG = {(r.cik.lstrip("0"), r.quarter): r.agreed for r in lab.itertuples()}
db = json.load(open(CACHE / "holdings_db.json"))
in_db = {(c.lstrip("0"), q) for c in db for q in db[c]}
labelled_ciks = {k[0] for k in AG}

# ---------- parse rows with the diagnosis parser ----------
TABLE, F, num = D["TABLE"], D["F"], D["num"]
rows_by_file = {}
for fp in used.values():
    rows = []
    for row in TABLE.findall(Path(fp).read_text(errors="replace")):
        g = {k: (m.group(1) if (m := rx.search(row)) else None) for k, rx in F.items()}
        rows.append({"name": g["nameOfIssuer"], "cls": g["titleOfClass"], "cusip": g["cusip"],
                     "value": num(g["value"]), "shares": num(g["sshPrnamt"]),
                     "type": (g["sshPrnamtType"] or "SH").upper(), "putcall": g["putCall"]})
    rows_by_file[fp] = rows
D["rows_by_file"] = rows_by_file
D["px"] = pd.read_pickle(ROOT / "stock_prices.pkl")
D["cusip_tk"] = {c: t for c, t in json.load(open(ROOT / "cusip_ticker.json")).items() if t}
D["_qpx"] = {}

KEYS = sorted(used, key=lambda k: (int(k[0]), D["qn"](k[1])))
Mx = {k: D["market"](used[k], k[1]) for k in KEYS}

# cross-filer dollar price per (quarter, cusip) from clean M-labelled filings
cp_raw = defaultdict(list)
for k in KEYS:
    m = Mx[k]
    if not m or m["mixed"] or m["unclear"]:
        continue
    f = 1.0 if m["label"] == "dollars" else 1000.0
    for r in rows_by_file[used[k]]:
        if r["type"] == "SH" and not r["putcall"] and r["cusip"] and r["value"] and r["shares"]:
            cp_raw[(k[1], r["cusip"])].append(f * r["value"] / r["shares"])
D["common"] = {c: float(np.median(v)) for c, v in cp_raw.items() if len(v) >= 3}


def median_price(fp):
    pos = defaultdict(lambda: [0.0, 0.0])
    for r in rows_by_file[fp]:
        if r["type"] != "SH" or r["putcall"] or not (r["cusip"] and r["value"] is not None and r["shares"] is not None):
            continue
        pos[r["cusip"]][0] += r["shares"]
        pos[r["cusip"]][1] += r["value"]
    v = [x[1] / x[0] for x in pos.values() if x[0] > 0 and x[1] > 0]
    return float(np.median(v)) if v else None


rows, src = [], Counter()
check_agreed = Counter()
for k in KEYS:
    fp, acc = used[k], Path(used[k]).name[:18]
    m = Mx[k]
    if k in AG:
        if m and not m["unclear"] and AG[k] in ("dollars", "thousands"):
            check_agreed["market_checked"] += 1
            check_agreed["disagree"] += m["label"] != AG[k]
        continue
    c = D["cross_check"](fp, k[1]) if not m else None
    mp = median_price(fp)
    if m:
        label, how = ("exclude", "unclear_dropped") if m["unclear"] else (m["label"], "market")
    elif c:
        label, how = ("exclude", "unclear_dropped") if c["unclear"] else (c["label"], "cross_filer")
    elif mp is not None:
        label, how = ("dollars" if mp > 1 else "thousands"), "median_price"
    else:
        label, how = None, "none (filing-date fallback)"
    D_lab = "dollars" if (acc_date.get(acc) or "") >= CUTOFF else "thousands"
    src[how] += 1
    if label is None:
        continue
    rows.append({"cik": k[0], "quarter": k[1], "accession": acc, "label": label, "source": how,
                 "filing_date_rule": D_lab, "filed": acc_date.get(acc),
                 "M_n": m["n"] if m else 0, "M_med_log10": round(m["med"], 3) if m else None,
                 "M_share_dollars": round(m["share_dollars"], 3) if m else None,
                 "C_n": c["n"] if c else 0, "C_med_log10": round(c["med"], 3) if c else None,
                 "median_value_per_share": round(mp, 4) if mp is not None else None})

sup = pd.DataFrame(rows)
sup.to_csv(RES / "unit_labels_supplement.csv", index=False)
unl = [k for k in KEYS if k not in AG]
lab_q = [k for k in unl if k[0] in labelled_ciks]
out = {
    "script": "scripts/supplement_unit_labels.py",
    "drift_check_filer_quarters": len(KEYS),
    "with_agreed_label": len(KEYS) - len(unl),
    "without_agreed_label": len(unl),
    "without_agreed_label_breakdown": {
        "filers_not_in_agreed_labels": sum(k[0] not in labelled_ciks for k in unl),
        "n_such_filers": len({k[0] for k in unl if k[0] not in labelled_ciks}),
        "labelled_filers_quarter_not_in_holdings_db": sum(k not in in_db for k in lab_q),
        "of_which_2013Q2_to_2024Q3": sum(k not in in_db and "2013Q2" <= k[1] <= "2024Q3" for k in lab_q),
        "labelled_filers_quarter_in_holdings_db": sum(k in in_db for k in lab_q),
    },
    "supplement_label_source": dict(src),
    "supplement_labels": dict(Counter(sup.label)) if len(sup) else {},
    "supplement_vs_filing_date_rule_disagree": int((sup.label.isin(["dollars", "thousands"])
                                                     & (sup.label != sup.filing_date_rule)).sum()) if len(sup) else 0,
    "agreed_labels_rechecked_on_drift_file": dict(check_agreed),
}
json.dump(out, open(RES / "unit_labels_supplement.json", "w"), indent=1)
print(json.dumps(out, indent=1))
