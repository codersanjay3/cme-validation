"""
cme23d_compare.py: old vs new numbers for the row-level implied-price fix (bead cme-23d).

Old: the stored outputs copied to panel_13f/pre_cme-23d/ before the rebuild
(build_report.json, stage1a_variance.json, stage1b_results.json,
validate_rebuild_vs_top150.json; these equal the results/ files on main).
New: the same files in results/ after
    python rebuild_13f/build_panel.py
    python rebuild_13f/validate_vs_top150.py
    python stage1/stage1a_variance.py
    python stage1/stage1b_peer_test.py      (shuffle seed 20261119)
Run from the repo root: python scoping/cme23d_compare.py
Output: results/cme23d_old_new.json. Deterministic.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "panel_13f" / "pre_cme-23d"
NEW = ROOT / "results"
ld = lambda p: json.load(open(p))


def pair(o, n, nd=4):
    r = lambda x: round(x, nd) if isinstance(x, float) else x
    return {"old": r(o), "new": r(n)}


def main():
    out = {}
    bo, bn = ld(OLD / "build_report.json"), ld(NEW / "rebuild_13f_build_report.json")
    out["panel"] = {k: pair(bo[k], bn[k], 1) for k in ("positions", "institutions", "tau_rows", "tau_median",
                                                     "tau_split_median")}
    out["panel"]["implied_price_check"] = {k: v for k, v in bn["implied_price_check"].items() if k != "by_period"}
    vo, vn = ld(OLD / "validate_rebuild_vs_top150.json"), ld(NEW / "validate_rebuild_vs_top150.json")
    out["validate_vs_top150"] = {k: pair(vo[k], vn[k], 3) for k in (
        "overlap_institution_quarters", "coverage_of_old", "spearman_all", "pearson_within_quarter",
        "median_abs_log_diff", "share_within_factor_1_5")}
    out["validate_vs_top150"]["worst_quarter"] = {"old": vo["worst_quarters"][0], "new": vn["worst_quarters"][0]}
    ao, an = ld(OLD / "stage1a_variance.json"), ld(NEW / "stage1a_variance.json")
    out["stage1a"] = {"share_left_after_" + k: pair(ao["share_of_variance_left_after"][k],
                                                    an["share_of_variance_left_after"][k])
                      for k in ao["share_of_variance_left_after"]}
    out["stage1a"].update({k: pair(ao[k], an[k]) for k in ("n_institution_quarters", "n_institutions",
                                                           "var_log_tau", "ar1_log_tau", "gate_1a_pass")})
    so, sn = ld(OLD / "stage1b_results.json"), ld(NEW / "stage1b_results.json")
    s1b = {}
    for spec, ro in so["results"].items():
        rn = sn["results"][spec]
        for var in [v for v in ro if not v.startswith("_") and v not in ("ltau", "laum", "lnpos")]:
            s1b[f"{spec}:{var}"] = {"b": pair(ro[var]["b"], rn[var]["b"]), "t": pair(ro[var]["t"], rn[var]["t"], 2),
                                   "n": pair(ro["_n"], rn["_n"])}
    out["stage1b"] = s1b
    out["stage1b_gate"] = pair(so["gate_1b"], sn["gate_1b"])
    json.dump(out, open(NEW / "cme23d_old_new.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
