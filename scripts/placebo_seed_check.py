"""
placebo_seed_check.py: how unusual is the seed-7 placebo in stock_level_test.py?

Loads the agreed unit labels (results/unit_labels_agreed.csv, from
scripts/diagnose_unit_labels.py) and the holder horizons recomputed on agreed labels
(edgar_cache/tau_by_inst_quarter_agreed.json, from scripts/paper_drift_agreed.py; share-based
x with the price-confirmed split rule), runs stock_level_test.py once on them (unchanged
apart from ROOT, the unit normalisation, the horizon file and the output), then repeats only the
placebo (tau shuffled across institutions within quarter, Fama-MacBeth on log
next-quarter realized volatility) for seeds 0..N-1 (default 500), plus seed 7. The same
shuffles are also run through the pooled quarter-FE and the stock and quarter FE estimators.

Run from the repo root:  python -I scripts/placebo_seed_check.py [N]
Output: results/placebo_seed_check.json
"""
import json, re, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 500
lab = {(str(r.cik), r.quarter): r.agreed for r in pd.read_csv(ROOT / "results" / "unit_labels_agreed.csv", dtype={"cik": str}).itertuples()}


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
out = {}
ns = {"__name__": "__placebo__", "RESULTS_OUT": out, "__fix__": fix}
exec(compile(src, "stock_level_test_placebo", "exec"), ns)


def placebo_t(seed):
    ns["rng"] = np.random.default_rng(seed)
    return ns["fama_macbeth"](ns["build"]("x", shuffle=True), "lrv_next")[1]


def placebo_fe_t(seed):
    """Same shuffle (same rng draws as placebo_t), then the pooled quarter-FE and the stock and
    quarter FE estimators. Added 2026-12-11: the paper reports those slopes too."""
    ns["rng"] = np.random.default_rng(seed)
    df = ns["build"]("x", shuffle=True)
    return ns["pooled_fe"](df, "lrv_next")[1], ns["twoway_fe"](df, "lrv_next")[1]


def summary(ts, real):
    return {"mean": float(ts.mean()), "sd": float(ts.std()),
            "quantiles": {q: float(np.quantile(ts, q)) for q in (0.005, 0.025, 0.5, 0.975, 0.995)},
            "share_abs_t_above_1.96": float(np.mean(np.abs(ts) > 1.96)),
            "real_t": real, "share_t_at_or_below_real_t": float(np.mean(ts <= real))}


t7 = placebo_t(7)
ts = np.array([placebo_t(s) for s in range(N)])
fe = np.array([placebo_fe_t(s) for s in range(N)])
real_df = ns["build"]("x")
real_pooled_t = ns["pooled_fe"](real_df, "lrv_next")[1]
res = {"seeds": N, "seed7_fm_t": t7, "script_placebo_fm_t": out["placebo"]["fm_t"],
       "mean": float(ts.mean()), "sd": float(ts.std()), "quantiles": {q: float(np.quantile(ts, q)) for q in (0.005, 0.025, 0.5, 0.975, 0.995)},
       "share_abs_t_above_1.96": float(np.mean(np.abs(ts) > 1.96)),
       "share_t_at_or_below_seed7": float(np.mean(ts <= t7)),
       "real_fm_t": out["x:lrv_next"]["fm_t"],
       "share_t_at_or_below_real_fm_t": float(np.mean(ts <= out["x:lrv_next"]["fm_t"])),
       "horizons": "edgar_cache/tau_by_inst_quarter_agreed.json",
       "x_twoway_beta": out["x:twoway"]["beta"], "x_twoway_t": out["x:twoway"]["t"],
       "pooled_quarter_fe": summary(fe[:, 0], real_pooled_t),
       "stock_and_quarter_fe": summary(fe[:, 1], out["x:twoway"]["t"])}
(ROOT / "results").mkdir(exist_ok=True)
json.dump(res, open(ROOT / "results" / "placebo_seed_check.json", "w"), indent=1)
print(json.dumps(res, indent=1))
