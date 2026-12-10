"""
paper_tdi_agreed.py: the paper's TDI-VIX statistics (empirical_tdi.py, raw dollar-value
turnover, n>=50 filter) recomputed on the agreed 13F unit labels (results/unit_labels_agreed.csv,
PR #20, issues #1 and #5). First reproduces the stored numbers with the as-stored units, then
reports the corrected ones. Like empirical_tdi.py, institutions with zero turnover are
skipped (the first version kept them at the tau cap, which is why it missed 18 stored
quarters by 1 to 3 institutions). Deterministic, no seed. Output: results/paper_tdi_agreed.json.
Run from the repo root with edgar_cache/ in place:  python -I scripts/paper_tdi_agreed.py
"""
import __future__, ast, json
from collections import defaultdict
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
db = json.load(open(ROOT / "edgar_cache" / "holdings_db.json"))
lab = pd.read_csv(ROOT / "results" / "unit_labels_agreed.csv", dtype={"cik": str})
AG = {(r.cik, r.quarter): r.agreed for r in lab.itertuples()}


def fn_from(path, names, consts=()):
    tree = ast.parse((ROOT / path).read_text())
    keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in names)
            or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") in consts for t in n.targets))]
    ns = {"np": np, "Path": Path, "defaultdict": defaultdict}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, "exec", flags=__future__.annotations.compiler_flag), ns)
    return ns


E = fn_from("empirical_tdi.py", ("compute_turnover", "turnover_to_tau", "compute_tdi"),
            ("TDI_K", "TAU_MIN", "TAU_MAX", "TAU_FLOOR", "TAU_CAP"))
emp = pd.read_csv(ROOT / "empirical_tdi_results.csv").set_index("label")


def convert(rule):
    out = {}
    for i, qs in db.items():
        out[i] = {}
        for q, hs in qs.items():
            u = rule(i, q)
            if u == "drop":
                continue
            out[i][q] = [{**h, "value_k": h["value_k"] / (1000.0 if u == "dollars" else 1.0)} for h in hs]
    return out


def series(data):
    taus = defaultdict(list)
    for qs in data.values():
        for q in qs:
            y, n = int(q[:4]), int(q[5])
            pq = f"{y-1}Q4" if n == 1 else f"{y}Q{n-1}"
            if pq in qs and qs[pq] and qs[q]:
                t = E["compute_turnover"](qs[pq], qs[q])
                if t is not None and t > 0:   # empirical_tdi.py line 557 skips zero turnover
                    taus[q].append(E["turnover_to_tau"](t))
    return {q: E["compute_tdi"](v) for q, v in taus.items()}, {q: len(v) for q, v in taus.items()}


def stats_for(s, cnt):
    qs = [q for q in emp.index if "2013Q3" <= q <= "2024Q3" and s.get(q) is not None and cnt.get(q, 0) >= 50]
    t = np.array([s[q] for q in qs]); v = emp.loc[qs, "VIX_avg"].to_numpy()
    r, p = stats.pearsonr(t, v)
    m = np.array([q != "2022Q4" for q in qs])
    rx, px = stats.pearsonr(t[m], v[m])
    rf, pf = stats.pearsonr(t[:-1], v[1:])
    rr, pr = stats.pearsonr(v[:-1], t[1:])
    order = np.argsort(t)
    return {"n": len(qs), "r": round(float(r), 4), "p": float(p),
            "r_excl_2022Q4": round(float(rx), 4), "p_excl": float(px), "n_excl": int(m.sum()),
            "r_fwd_TDI_VIX_next": round(float(rf), 4), "p_fwd": float(pf), "n_fwd": len(qs) - 1,
            "r_rev_VIX_TDI_next": round(float(rr), 4), "p_rev": float(pr),
            "tdi_2022Q4": round(float(s["2022Q4"]), 3), "tdi_2020Q1": round(float(s["2020Q1"]), 3),
            "min": [(qs[i], round(float(t[i]), 3)) for i in order[:3]],
            "max": [(qs[i], round(float(t[i]), 3)) for i in order[::-1][:3]],
            "series": {q: round(float(s[q]), 4) for q in qs}}


OUT = {}
as_stored = lambda i, q: "thousands"       # holdings_db stores raw value as value_k in every quarter
OUT["as_stored"] = stats_for(*series(convert(as_stored)))
S_AG, N_AG = series(convert(lambda i, q: "drop" if AG.get((i, q)) not in ("dollars", "thousands") else AG[(i, q)]))
OUT["agreed"] = stats_for(S_AG, N_AG)
# The agreed series in the stored CSV's format, so the paper's downstream scripts
# (causal_identification.py, empirical_figures.py, outlier_sensitivity.py,
# empirical_tl.py) can be rerun on it unchanged. VIX_avg is copied from the stored CSV.
csv = emp.reset_index()[["year", "quarter", "label", "VIX_avg"]].copy()
csv["TDI"] = csv.label.map(lambda q: round(float(S_AG[q]), 5) if S_AG.get(q) is not None else float("nan"))
csv["n_institutions"] = csv.label.map(lambda q: N_AG.get(q, 0))
csv[["year", "quarter", "label", "TDI", "VIX_avg", "n_institutions"]].to_csv(
    ROOT / "results" / "empirical_tdi_results_agreed.csv", index=False)
for k in ("as_stored", "agreed"):
    print(k, {a: b for a, b in OUT[k].items() if a != "series"})
(ROOT / "results").mkdir(exist_ok=True)
json.dump(OUT, open(ROOT / "results" / "paper_tdi_agreed.json", "w"), indent=1)
