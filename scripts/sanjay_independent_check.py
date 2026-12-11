"""
sanjay_independent_check.py: independent check of result-change issues #1, #5, #12.

Does NOT reuse the unit detector of the checks under review. Unit of each filing is
read from its raw XML: median(value / shares) over positions is a share price, about
50 if values are in dollars and about 0.05 if in thousands (threshold 1).

1. Compare these labels with (a) the filing-date rule used for issue #1 and
   (b) the time-jump rule (300x) used for issue #5.
2. Issue #1: TDI 2022Q4 and r(TDI, VIX) with labels applied, for the original
   raw-value turnover in empirical_tdi.py and for the value-WEIGHT turnover the
   paper describes (unit-free by construction).
3. Issue #5: run stock_level_test.py with these labels.
4. Issue #12: share of old split-rule firings confirmed by the cross-filer price move.
5. Trace the paper's r = -0.59 / -0.06 / -0.10.

Deterministic apart from stock_level_test.py's own seed (7). Run from the repo root.
Output: results/sanjay_independent_check.json
"""
import ast, glob, json, re
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "edgar_cache"
OUT = {}


def fn_from(path, names, consts=()):
    tree = ast.parse((ROOT / path).read_text())
    keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in names)
            or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") in consts for t in n.targets))]
    ns = {"np": np, "Path": Path, "defaultdict": defaultdict}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, "exec"), ns)
    return ns


# ---- raw XML, own parser ----
meta = {}
for f in glob.glob(str(CACHE / "submissions" / "*.json")):
    r = json.load(open(f)).get("filings", {}).get("recent", {})
    for a, rd, fd, form in zip(r.get("accessionNumber", []), r.get("reportDate", []),
                               r.get("filingDate", []), r.get("form", [])):
        if form.startswith("13F-HR") and rd:
            meta[a.replace("-", "")] = (f"{rd[:4]}Q{(int(rd[5:7]) - 1) // 3 + 1}", fd)

TABLE = re.compile(r"<(?:\w+:)?infoTable>(.*?)</(?:\w+:)?infoTable>", re.S | re.I)
F = {t: re.compile(rf"<(?:\w+:)?{t}>\s*([^<]+?)\s*</", re.I)
     for t in ("cusip", "value", "sshPrnamt", "sshPrnamtType", "putCall")}

filings = {}  # (inst, quarter) -> (positions, filing_date)
for d in sorted(glob.glob(str(CACHE / "filings" / "*"))):
    for fp in glob.glob(d + "/*"):          # same file order and overwrite rule as the originals
        name = Path(fp).name
        if "index" in name.lower() or name[:18] not in meta:
            continue
        q, fd = meta[name[:18]]
        pos = defaultdict(lambda: [0.0, 0.0])
        for row in TABLE.findall(Path(fp).read_text(errors="replace")):
            g = {k: (m.group(1) if (m := rx.search(row)) else None) for k, rx in F.items()}
            if (g["sshPrnamtType"] or "SH").upper() != "SH" or g["putCall"] or not (g["cusip"] and g["value"] and g["sshPrnamt"]):
                continue
            try:
                s, v = float(g["sshPrnamt"].replace(",", "")), float(g["value"].replace(",", ""))
            except ValueError:
                continue
            pos[g["cusip"]][0] += s
            pos[g["cusip"]][1] += v
        pos = {c: tuple(x) for c, x in pos.items() if x[0] > 0 and x[1] > 0}
        if pos:
            filings[(Path(d).name.lstrip("0"), q)] = (pos, fd)

price_med = {k: float(np.median([v / s for s, v in p.values()])) for k, (p, _) in filings.items()}
label = {k: ("dollars" if m > 1 else "thousands") for k, m in price_med.items()}
amb = sum(0.3 < m < 3 for m in price_med.values())
by_date = {k: ("dollars" if fd >= "2023-01-03" else "thousands") for k, (_, fd) in filings.items()}
OUT["labels"] = {"filer_quarters": len(label), "ambiguous_median_price_0.3_to_3": amb,
                 "disagree_with_filing_date_rule": sum(label[k] != by_date[k] for k in label),
                 "after_cutoff_still_thousands": sum(label[k] == "thousands" and by_date[k] == "dollars" for k in label),
                 "before_cutoff_in_dollars": sum(label[k] == "dollars" and by_date[k] == "thousands" for k in label)}

db = json.load(open(CACHE / "holdings_db.json"))
matched = [(i, q) for i in db for q in db[i] if (i, q) in label]
OUT["labels"]["holdings_db_filer_quarters"] = sum(len(v) for v in db.values())
OUT["labels"]["matched_to_xml"] = len(matched)

# time-jump rule of issue #5, re-created here only to compare labels
def jump_states(db, flip=300.0):
    out = {}
    for c, qs in db.items():
        order = sorted(qs, key=lambda q: (int(q[:4]), int(q[5])))
        med = {q: float(np.median([h.get("value_k") or 0 for h in qs[q] if (h.get("value_k") or 0) > 0] or [0])) for q in order}
        state, prev = "thousands", None
        for q in order:
            if prev and med[prev] > 0 and med[q] > 0 and (int(q[:4]) * 4 + int(q[5])) - (int(prev[:4]) * 4 + int(prev[5])) == 1:
                r = med[q] / med[prev]
                if r > flip and state == "thousands": state = "dollars"
                elif r < 1 / flip and state == "dollars": state = "thousands"
            out[(c, q)] = state
            prev = q
    return out

jump = jump_states(db)
OUT["labels"]["disagree_with_jump_rule_issue5"] = sum(label[k] != jump[k] for k in matched)

# unmatched rows fall back to the filing-calendar rule
def unit_of(i, q):
    return label.get((i, q)) or ("dollars" if q >= "2022Q4" else "thousands")

def to_thousands(db, rule):
    return {i: {q: [{**h, "value_k": (h.get("value_k") or 0) / (1000.0 if rule(i, q) == "dollars" else 1.0)}
                    for h in hs] for q, hs in qs.items()} for i, qs in db.items()}

# ---- issue #1 ----
E = fn_from("empirical_tdi.py", ("compute_turnover", "turnover_to_tau", "compute_tdi"),
            ("TDI_K", "TAU_MIN", "TAU_MAX", "TAU_FLOOR", "TAU_CAP"))
emp = pd.read_csv(ROOT / "empirical_tdi_results.csv").set_index("label")

def weight_turnover(a, b):
    pa = defaultdict(float); pb = defaultdict(float)
    for h in a: pa[h["cusip"]] += h.get("value_k") or 0
    for h in b: pb[h["cusip"]] += h.get("value_k") or 0
    ta, tb = sum(pa.values()), sum(pb.values())
    if ta <= 0 or tb <= 0: return None
    return 0.5 * sum(abs(pb.get(c, 0) / tb - pa.get(c, 0) / ta) for c in set(pa) | set(pb))

def series(data, turn):
    taus = defaultdict(list)
    for qs in data.values():
        for q in qs:
            y, n = int(q[:4]), int(q[5])
            p = f"{y-1}Q4" if n == 1 else f"{y}Q{n-1}"
            if p in qs and qs[p] and qs[q]:
                t = turn(qs[p], qs[q])
                if t is not None:
                    taus[q].append(E["turnover_to_tau"](t))
    return {q: E["compute_tdi"](v) for q, v in taus.items()}

def vix_r(s):
    qs = [q for q in emp.index if "2013Q3" <= q <= "2024Q3" and s.get(q) is not None]
    r, p = stats.pearsonr([s[q] for q in qs], emp.loc[qs, "VIX_avg"])
    return {"tdi_2022Q4": round(s["2022Q4"], 3), "r_vix": round(float(r), 3), "p": float(p), "n": len(qs)}

OUT["issue1"] = {}
for name, data in (("as_stored_units", db),
                   ("filing_date_rule", to_thousands(db, lambda i, q: "dollars" if q >= "2022Q4" else "thousands")),
                   ("per_filing_xml_units", to_thousands(db, unit_of))):
    OUT["issue1"][f"raw_value_turnover|{name}"] = vix_r(series(data, E["compute_turnover"]))
    OUT["issue1"][f"weight_turnover|{name}"] = vix_r(series(data, weight_turnover))
print(json.dumps({"labels": OUT["labels"], "issue1": OUT["issue1"]}, indent=1), flush=True)

# ---- issue #5 ----
src = (ROOT / "stock_level_test.py").read_text()
ROOT_LINE = "ROOT = Path(__file__).resolve().parent"   # stock_level_test.py finds its folder; exec has no __file__
assert src.count(ROOT_LINE) == 1, "stock_level_test.py ROOT line changed; update this script"
src = src.replace(ROOT_LINE, f"ROOT = Path({str(ROOT)!r})")
load = 'db = json.load(open(ROOT / "edgar_cache" / "holdings_db.json"))'
dump = 'json.dump(results, open(ROOT / "stock_level_results.json", "w"), indent=1)'
assert load in src and dump in src
RES = {}
src = src.replace(load, load + "\ndb = __fix__(db)").replace(dump, "RES.update(results)")
exec(compile(src, "stock_level_test_independent_units", "exec"),
     {"__name__": "__chk__", "RES": RES, "__fix__": lambda d: to_thousands(d, unit_of)})
OUT["issue5_independent_units"] = {k: RES[k] for k in ("x:twoway", "w:twoway", "x:lrv_next", "w:lrv_next", "placebo") if k in RES}

# ---- issue #12: split rule, cross-filer price confirmation ----
SPLITS = (2, 3, 4, 5, 6, 8, 10, 20)
cp = defaultdict(list)
for (i, q), (pos, _) in filings.items():
    k = 1.0 if label[(i, q)] == "dollars" else 1000.0
    for c, (s, v) in pos.items():
        cp[(q, c)].append(k * v / s)
common = {k: float(np.median(v)) for k, v in cp.items()}
n = fires = confirmed = 0
for (i, b), (cur, _) in filings.items():
    y, m = int(b[:4]), int(b[5])
    a = f"{y-1}Q4" if m == 1 else f"{y}Q{m-1}"
    if (i, a) not in filings:
        continue
    for c, (s, _) in filings[(i, a)][0].items():
        if c not in cur:
            continue
        n += 1
        r = cur[c][0] / s
        for k in SPLITS:
            if abs(r - k) / k < 0.02 or abs(r - 1 / k) * k < 0.02:
                fires += 1
                f = k if abs(r - k) / k < 0.02 else 1 / k
                pr = common[(b, c)] / common[(a, c)]
                confirmed += abs(pr * f - 1) < 0.10
                break
OUT["issue12"] = {"continuing_positions": n, "old_rule_fires": fires, "price_confirmed": int(confirmed),
                  "unconfirmed_share": round(1 - confirmed / fires, 4)}

# ---- paper correlations ----
pa = pd.read_csv(ROOT / "price_adjusted_tdi_results.csv")
pa = pa[pa.quarter <= "2024Q3"]
vx = emp.loc[pa.quarter, "VIX_avg"].values
OUT["paper_correlations"] = {c: {"vs_vix_column_in_price_adjusted_csv": round(float(stats.pearsonr(pa[c], pa["vix"])[0]), 3),
                                 "vs_VIX_avg_in_empirical_csv": round(float(stats.pearsonr(pa[c], vx)[0]), 3),
                                 "n": len(pa)} for c in ("tdi_w", "tdi_s", "tdi_x")}
(ROOT / "results").mkdir(exist_ok=True)
json.dump(OUT, open(ROOT / "results" / "sanjay_independent_check.json", "w"), indent=1)
print(json.dumps({k: OUT[k] for k in ("issue5_independent_units", "issue12", "paper_correlations")}, indent=1))
