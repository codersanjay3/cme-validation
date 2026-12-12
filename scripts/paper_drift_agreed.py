"""
paper_drift_agreed.py: the paper's price-drift check (price_adjusted_tdi.py, Figure drift_check)
recomputed on the agreed 13F unit labels (results/unit_labels_agreed.csv, PR #20, issues #1, #5).

Why it can move: share-based turnover values every position at one price per CUSIP, v/s. If one
of the two filings in a quarter pair reports values in dollars and the other in thousands,
positions priced from different filings are off by 1000x. Value-weight turnover uses weights
within one filing, so the unit label cannot change it.

Rules:
  * `parse`, `rebase_splits`, `turnover_shares`, `turnover_weights`, `tdi` are extracted
    unchanged from price_adjusted_tdi.py; the same consecutive-quarter, amendment, t > 0.001 and
    >= 50 common institutions rules are applied.
  * Agreed label "dollars": values divided by 1000. "thousands": unchanged. "exclude": that
    institution-quarter is dropped. Institution-quarters with no agreed label fall back to the
    filing-date rule of scripts/check_share_tdi_unit_fix.py (filed on or after 2023-01-03 means
    dollars); their count is reported.
  * Before that fallback, institution-quarters with no agreed label take the supplementary label of
    scripts/supplement_unit_labels.py (results/unit_labels_supplement.csv: the market-price and
    cross-filer checks of diagnose_unit_labels.py run on the exact filing used here), if its
    accession matches. A sensitivity drops every institution-quarter whose tau uses a
    filing-date-fallback label in either quarter.
  * Split rule: the agreed-label "x" series rebases a split only when the filer's own price for
    the CUSIP confirms it (rebase_splits_price from scripts/check_split_rule_paper.py, bead
    cme-ekb, issue #12). The old share-ratio-only rule is kept as "x_agreed_oldsplit" for
    comparison; the as-stored series keep the old rule so they still reproduce the stored file.
  * Horizon stores: the agreed-label per-institution tau (w as stored, s and x on agreed labels,
    x with the price-confirmed split rule, plus x_oldsplit) are written to
    edgar_cache/tau_by_inst_quarter_agreed.json (gitignored), in the layout of
    tau_by_inst_quarter.json. scripts/paper_stock_level_numbers.py and
    scripts/placebo_seed_check.py read it, so the stock-level test uses the same horizons.
  * The paper's window and VIX: 2013Q3 to 2024Q3, VIX_avg from empirical_tdi_results.csv, as in
    make_drift_figure.py.
  * Inference: moving-block bootstrap of quarters (block length 4, 10,000 draws, seed 20261210)
    for r(TDI_s, VIX) and for r(TDI_w, VIX) - r(TDI_s, VIX). The paper's intervals have no
    stored script, so the same bootstrap is also run on the as-stored series for comparison.

Run from the repo root with edgar_cache/ in place:  python -I scripts/paper_drift_agreed.py
Outputs: results/paper_drift_agreed.csv, results/paper_drift_agreed.json,
         edgar_cache/tau_by_inst_quarter_agreed.json (gitignored data)
"""
import ast, glob, json, re, math
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "edgar_cache"
CUTOFF = "2023-01-03"
SEED, B, BLOCK = 20261210, 10000, 4

src = (ROOT / "price_adjusted_tdi.py").read_text()
keep = [n for n in ast.parse(src).body
        if (isinstance(n, ast.FunctionDef) and n.name in ("tag", "parse", "rebase_splits", "turnover_shares", "turnover_weights", "tdi"))
        or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") in ("ROW", "SPLITS") for t in n.targets))
        or (isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple)
            and any(getattr(e, "id", "") == "TAU_HI" for e in n.targets[0].elts))]
ns = {"np": np, "re": re, "math": math, "Path": Path, "defaultdict": defaultdict}
exec(compile(ast.Module(body=keep, type_ignores=[]), "price_adjusted_tdi_extract", "exec"), ns)
parse, turnover_shares, turnover_weights, tdi = ns["parse"], ns["turnover_shares"], ns["turnover_weights"], ns["tdi"]

# price-confirmed split rule, extracted unchanged from scripts/check_split_rule_paper.py
src2 = (ROOT / "scripts" / "check_split_rule_paper.py").read_text()
keep2 = [n for n in ast.parse(src2).body
         if isinstance(n, ast.FunctionDef) and n.name in ("rebase_splits_price", "turnover_shares_price")]
assert len(keep2) == 2
ns2 = {"np": np, "SPLITS": ns["SPLITS"], "turnover_shares": turnover_shares, "COUNT": Counter()}
exec(compile(ast.Module(body=keep2, type_ignores=[]), "check_split_rule_paper_extract", "exec"), ns2)
turnover_shares_price = ns2["turnover_shares_price"]

lab = pd.read_csv(ROOT / "results" / "unit_labels_agreed.csv", dtype={"cik": str})
AG = {(r.cik.lstrip("0"), r.quarter): r.agreed for r in lab.itertuples()}
sup = pd.read_csv(ROOT / "results" / "unit_labels_supplement.csv", dtype={"cik": str, "accession": str})
SUP = {(r.cik.lstrip("0"), r.quarter): (r.accession, r.label) for r in sup.itertuples()}

# accession -> report quarter. acc_q reads only the "recent" block of each submissions file, as
# price_adjusted_tdi.py does, so the as-stored series still reproduce the stored file. acc_q_all also
# reads the older paged submissions files (CIK..-submissions-NNN.json, cached next to them), which
# hold 13F filings that dropped out of "recent" (bead cme-7f4); the agreed series use acc_q_all.
acc_q, acc_q_all, acc_date = {}, {}, {}
for f in glob.glob(str(CACHE / "submissions" / "*.json")):
    d = json.load(open(f))
    recent = "filings" in d
    r = d["filings"].get("recent", {}) if recent else d
    for a, rd, fd, form in zip(r.get("accessionNumber", []), r.get("reportDate", []), r.get("filingDate", []), r.get("form", [])):
        if form.startswith("13F-HR") and rd:
            k = a.replace("-", "")
            acc_q_all[k] = f"{rd[:4]}Q{(int(rd[5:7]) - 1) // 3 + 1}"
            acc_date[k] = fd
            if recent:
                acc_q[k] = acc_q_all[k]
# 2024Q4 filings fetched on 2026-12-12 (bead cme-4ul, scripts/fetch_13f_2024q4.py) were not in the
# cache when price_adjusted_tdi_results.csv was made, so the as-stored series leave them out.
FETCHED_LATER = set(pd.read_csv(ROOT / "results" / "fetch_13f_2024q4.csv", dtype=str).accession)


def scale(pos, unit):
    return {c: (s, v / 1000.0) for c, (s, v) in pos.items()} if unit == "dollars" else pos


split = lambda p, c: turnover_shares(p, c, True)
price_split = lambda p, c: turnover_shares_price(p, c, False)
stores = {k: defaultdict(dict) for k in ("w", "s_stored", "x_stored", "w_all", "s_agreed", "x_agreed", "x_agreed_oldsplit")}
n_fq_recent, n_fq_all = 0, 0
label_src = Counter()
fallback_pairs = set()     # (quarter, inst) whose tau uses a filing-date-fallback label in q or q-1
for d in sorted(glob.glob(str(CACHE / "filings" / "*"))):
    inst = Path(d).name
    cik = inst.lstrip("0")
    series, series_all = {}, {}
    for fp in glob.glob(d + "/*"):
        name = Path(fp).name
        if "index" in name.lower():
            continue
        acc = name[:18]
        q = acc_q_all.get(acc)
        if q:
            pos = parse(fp)
            if pos:
                series_all[q] = (pos, acc)      # later amendments overwrite, as in the original
                if acc in acc_q and acc not in FETCHED_LATER:
                    series[q] = (pos, acc)
    n_fq_recent += len(series)
    n_fq_all += len(series_all)
    unit, fb = {}, set()
    for q, (_, acc) in series_all.items():
        if (cik, q) in AG:
            unit[q] = AG[(cik, q)]
            label_src["agreed_" + unit[q]] += 1
        elif (cik, q) in SUP and SUP[(cik, q)][0] == acc:
            unit[q] = SUP[(cik, q)][1]
            label_src["supplement_" + unit[q]] += 1
        else:
            unit[q] = "dollars" if (acc_date.get(acc) or "") >= CUTOFF else "thousands"
            label_src["fallback_" + unit[q]] += 1
            fb.add(q)
    def pairs(ser):
        qs = sorted(ser)
        for i in range(1, len(qs)):
            a, b = qs[i - 1], qs[i]
            if (int(b[:4]) * 4 + int(b[5])) - (int(a[:4]) * 4 + int(a[5])) == 1:
                yield a, b, ser[a][0], ser[b][0]
    for a, b, pa, pb in pairs(series):           # as stored: recent submissions block only
        for key, fn, p_, c_ in [("w", turnover_weights, pa, pb), ("s_stored", turnover_shares, pa, pb),
                                ("x_stored", split, pa, pb)]:
            t = fn(p_, c_)
            if t and t > 0.001:
                stores[key][b][inst] = 63.0 / t
    for a, b, pa, pb in pairs(series_all):       # agreed: every cached 13F filing
        todo = [("w_all", turnover_weights, pa, pb)]
        if "exclude" not in (unit[a], unit[b]):
            sa, sb = scale(pa, unit[a]), scale(pb, unit[b])
            todo += [("s_agreed", turnover_shares, sa, sb), ("x_agreed", price_split, sa, sb),
                     ("x_agreed_oldsplit", split, sa, sb)]
            if a in fb or b in fb:
                fallback_pairs.add((b, inst))
        for key, fn, p_, c_ in todo:
            t = fn(p_, c_)
            if t and t > 0.001:
                stores[key][b][inst] = 63.0 / t


json.dump({"w": stores["w_all"], "s": stores["s_agreed"], "x": stores["x_agreed"], "x_oldsplit": stores["x_agreed_oldsplit"]},
          open(CACHE / "tau_by_inst_quarter_agreed.json", "w"))


def build(keys, drop=frozenset()):
    rows = []
    for q in sorted(set.intersection(*[set(stores[k]) for k in keys])):
        common = set.intersection(*[set(stores[k][q]) for k in keys]) - {i for (b, i) in drop if b == q}
        if len(common) < 50:
            continue
        row = {"quarter": q, "n": len(common)}
        for k in keys:
            row[f"tdi_{k}"] = tdi(np.array([stores[k][q][c] for c in common]))
        rows.append(row)
    return pd.DataFrame(rows)


emp = pd.read_csv(ROOT / "empirical_tdi_results.csv")
emp = emp[emp.n_institutions >= 50]
emp["quarter"] = emp.year.astype(str) + "Q" + emp.quarter.astype(str)
stored = pd.read_csv(ROOT / "price_adjusted_tdi_results.csv")[["quarter", "n", "tdi_w", "tdi_s", "tdi_x"]]


def window(df):
    df = df.merge(emp[["quarter", "VIX_avg"]], on="quarter")
    return df[(df.quarter >= "2013Q3") & (df.quarter <= "2024Q3")].dropna().reset_index(drop=True)


old = window(build(["w", "s_stored", "x_stored"]))          # as stored: same common set rule as the paper
new = window(build(["w_all", "s_agreed", "x_agreed"]))          # agreed labels: common set of w and agreed series
new_old = window(build(["w_all", "s_agreed", "x_agreed_oldsplit"]))   # same, old share-ratio-only split rule
new_nofb = window(build(["w_all", "s_agreed", "x_agreed"], frozenset(fallback_pairs)))   # no filing-date fallback
chk = old.merge(stored, on="quarter", suffixes=("", "_file"))
repro = {"n_quarters_matched": int(len(chk)),
         "max_abs_diff_tdi_s": float((chk.tdi_s_stored - chk.tdi_s).abs().max()),
         "max_abs_diff_tdi_x": float((chk.tdi_x_stored - chk.tdi_x).abs().max()),
         "max_abs_diff_tdi_w": float((chk.tdi_w - chk.tdi_w_file).abs().max())}

rng = np.random.default_rng(SEED)


def block_idx(n):
    starts = rng.integers(0, n - BLOCK + 1, size=math.ceil(n / BLOCK))
    return np.concatenate([np.arange(s, s + BLOCK) for s in starts])[:n]


def summarize(df, s, x):
    v = df.VIX_avg.to_numpy()
    out = {"n": int(len(df)), "quarters": f"{df.quarter.iloc[0]} to {df.quarter.iloc[-1]}"}
    for col, lab_ in (("tdi_w" if "tdi_w" in df else "tdi_w_all", "value_weight"), (s, "share"), (x, "share_splits_rebased")):
        r, p = stats.pearsonr(df[col], v)
        out[f"r_{lab_}"] = {"r": round(float(r), 3), "p": float(f"{p:.3g}")}
    rs, dif = [], []
    wcol = "tdi_w" if "tdi_w" in df else "tdi_w_all"
    W, S = df[wcol].to_numpy(), df[s].to_numpy()
    for _ in range(B):
        i = block_idx(len(df))
        a, b = np.corrcoef(W[i], v[i])[0, 1], np.corrcoef(S[i], v[i])[0, 1]
        rs.append(b); dif.append(a - b)
    out["share_r_ci95"] = [round(float(np.nanpercentile(rs, 2.5)), 2), round(float(np.nanpercentile(rs, 97.5)), 2)]
    out["diff_w_minus_s_ci95"] = [round(float(np.nanpercentile(dif, 2.5)), 2), round(float(np.nanpercentile(dif, 97.5)), 2)]
    return out


res = {"script": "scripts/paper_drift_agreed.py", "seed": SEED, "bootstrap": f"moving block, length {BLOCK}, {B} draws",
       "paper_text": {"r_value_weight": -0.59, "r_share": -0.06, "share_ci95": [-0.43, 0.25], "r_share_splits": -0.10,
                      "diff_ci95": [-0.92, -0.13], "n": 45},
       "reproduction_of_stored_csv": repro,
       "label_sources_institution_quarters": dict(label_src),
       "filer_quarters_parsed": {"recent_submissions_only": n_fq_recent, "all_submissions_pages": n_fq_all},
       "as_stored": summarize(old, "tdi_s_stored", "tdi_x_stored"),
       "agreed": summarize(new, "tdi_s_agreed", "tdi_x_agreed"),
       "split_rule": "agreed x: price-confirmed (rebase_splits_price, check_split_rule_paper.py); as-stored x: old rule",
       "agreed_old_split_rule": summarize(new_old, "tdi_s_agreed", "tdi_x_agreed_oldsplit"),
       "agreed_without_fallback_labels": {**summarize(new_nofb, "tdi_s_agreed", "tdi_x_agreed"),
                                          "institution_quarters_dropped": len(fallback_pairs),
                                          "min_institutions_per_quarter": int(new_nofb.n.min()) if len(new_nofb) else 0},
       "horizon_store": "edgar_cache/tau_by_inst_quarter_agreed.json (keys w, s, x, x_oldsplit)"}
(ROOT / "results").mkdir(exist_ok=True)
old.rename(columns={"tdi_w": "tdi_w_stored_set"}).merge(
    new.rename(columns={"tdi_w_all": "tdi_w_agreed_set"}), on="quarter", how="outer",
    suffixes=("_stored_set", "_agreed_set")).to_csv(
    ROOT / "results" / "paper_drift_agreed.csv", index=False)
json.dump(res, open(ROOT / "results" / "paper_drift_agreed.json", "w"), indent=1)
print(json.dumps(res, indent=1))
