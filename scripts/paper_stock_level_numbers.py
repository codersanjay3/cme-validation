"""
paper_stock_level_numbers.py: every number in the paper's stock-level paragraph, from
one run, on one set of unit labels.

Loads the agreed unit labels (results/unit_labels_agreed.csv, from
scripts/diagnose_unit_labels.py; unclear filer-quarters dropped) for the ownership
weights, and the holder horizons recomputed on the same labels
(edgar_cache/tau_by_inst_quarter_agreed.json, from scripts/paper_drift_agreed.py; x uses the
price-confirmed split rule), runs stock_level_test.py once on them (unchanged apart from
ROOT, the unit normalisation, the horizon file and the output, exactly as
scripts/placebo_seed_check.py does), and stores for the
share-based (x) and value-weight (w) horizons: sample size, stocks and quarters, the
Fama-MacBeth, pooled and within-stock (stock + quarter FE) slopes with t and
two-sided p. It adds the placebo distribution from results/placebo_seed_check.json
(same labels) so the paragraph's placebo sentence can be checked against it.

Run from the repo root:  python -I scripts/paper_stock_level_numbers.py
Needs edgar_cache/holdings_db.json, edgar_cache/tau_by_inst_quarter_agreed.json,
stock_prices.pkl, cusip_ticker.json (gitignored data). Run order: paper_drift_agreed.py,
placebo_seed_check.py, then this script.
Output: results/paper_stock_level_numbers.json. Seed 7, as stock_level_test.py.
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
lab = {(str(r.cik), r.quarter): r.agreed
       for r in pd.read_csv(ROOT / "results" / "unit_labels_agreed.csv", dtype={"cik": str}).itertuples()}


def fix(d):
    return {i: {q: [{**h, "value_k": h["value_k"] * (1.0 if lab[(i, q)] == "dollars" else 1000.0)} for h in hs]
                for q, hs in qs.items() if lab[(i, q)] != "exclude"} for i, qs in d.items()}


src = (ROOT / "stock_level_test.py").read_text()
ROOT_LINE = "ROOT = Path(__file__).resolve().parent"   # stock_level_test.py finds its folder; exec has no __file__
assert src.count(ROOT_LINE) == 1, "stock_level_test.py ROOT line changed; update this script"
src = src.replace(ROOT_LINE, f"ROOT = Path({str(ROOT)!r})")
load = 'db = json.load(open(ROOT / "edgar_cache" / "holdings_db.json"))'
dump = 'json.dump(results, open(ROOT / "stock_level_results.json", "w"), indent=1)'
taus_line = 'taus = json.load(open(ROOT / "tau_by_inst_quarter.json"))'
assert load in src and dump in src and taus_line in src
src = src.replace(load, load + "\ndb = __fix__(db)").replace(dump, "RESULTS_OUT.update(results)")
# horizons on the same agreed labels (written by scripts/paper_drift_agreed.py)
src = src.replace(taus_line, 'taus = json.load(open(ROOT / "edgar_cache" / "tau_by_inst_quarter_agreed.json"))')
script_out = {}
ns = {"__name__": "__paper_numbers__", "RESULTS_OUT": script_out, "__fix__": fix}
exec(compile(src, "stock_level_test_paper_numbers", "exec"), ns)

res = {"labels": "agreed (results/unit_labels_agreed.csv; unclear filer-quarters dropped)",
       "horizons": "edgar_cache/tau_by_inst_quarter_agreed.json (agreed labels; x price-confirmed split rule)"}
for kind in ("x", "w"):
    df = ns["build"](kind)
    b, t, p, nq, n = ns["fama_macbeth"](df, "lrv_next")
    bf, tf, pf = ns["pooled_fe"](df, "lrv_next")
    bt, tt, pt = ns["twoway_fe"](df, "lrv_next")
    res[kind] = {"stock_quarters": int(len(df)), "stocks": int(df.ticker.nunique()), "quarters": int(df.quarter.nunique()),
                 "fama_macbeth": {"beta": b, "t": t, "p": p, "quarters": nq, "n": n},
                 "pooled_quarter_fe": {"beta": bf, "t": tf, "p": pf},
                 "stock_and_quarter_fe": {"beta": bt, "t": tt, "p": pt}}
    for y in ("min_next", "skew_next"):   # secondary outcomes, for the "not robust" sentence
        b2, t2, p2, _, _ = ns["fama_macbeth"](df, y)
        bf2, tf2, pf2 = ns["pooled_fe"](df, y)
        res[kind][y] = {"fama_macbeth": {"beta": b2, "t": t2, "p": p2}, "pooled_quarter_fe": {"beta": bf2, "t": tf2, "p": pf2}}
    # same numbers as the script's own results dict, as a consistency check
    assert abs(script_out[f"{kind}:twoway"]["beta"] - bt) < 1e-12
    assert abs(script_out[f"{kind}:lrv_next"]["fm_beta"] - b) < 1e-12
# sensitivity: x with the old share-ratio-only split rule (same agreed labels)
df = ns["build"]("x_oldsplit")
b, t, p, nq, n = ns["fama_macbeth"](df, "lrv_next")
bf, tf, pf = ns["pooled_fe"](df, "lrv_next")
bt, tt, pt = ns["twoway_fe"](df, "lrv_next")
res["x_old_split_rule"] = {"stock_quarters": int(len(df)), "fama_macbeth": {"beta": b, "t": t, "p": p},
                           "pooled_quarter_fe": {"beta": bf, "t": tf, "p": pf},
                           "stock_and_quarter_fe": {"beta": bt, "t": tt, "p": pt}}
pl = json.loads((ROOT / "results" / "placebo_seed_check.json").read_text())
assert abs(pl["x_twoway_beta"] - res["x"]["stock_and_quarter_fe"]["beta"]) < 1e-9, "placebo file is on other labels"
res["placebo"] = {"seed7_fm_t": script_out["placebo"]["fm_t"], "seeds": pl["seeds"], "mean_t": pl["mean"], "sd_t": pl["sd"],
                  "q025_t": pl["quantiles"]["0.025"], "share_abs_t_above_1.96": pl["share_abs_t_above_1.96"],
                  "real_fm_t_below_q025": bool(res["x"]["fama_macbeth"]["t"] < pl["quantiles"]["0.025"]),
                  "share_placebo_t_at_or_below_real_fm_t": pl.get("share_t_at_or_below_real_fm_t")}
assert abs(pl["real_fm_t"] - res["x"]["fama_macbeth"]["t"]) < 1e-9, "placebo file is on other horizons"
(ROOT / "results" / "paper_stock_level_numbers.json").write_text(json.dumps(res, indent=1, default=float))
print(json.dumps(res, indent=1, default=float))
