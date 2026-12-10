"""
test_estimate.py: tsr/estimate.py on synthetic panels with known effects
(docs/tsr/PREREGISTRATION.md section 12, step 2). No real data is read.

Synthetic world: registrants with several series each, 12 FYE cohorts, 4 styles, gaps
with the real spread (mean -3, sd 7.5 points, 30% of series at 0), flows with series and
cell-by-month effects, AR(1) noise (sd 4.4, rho 0.26), registrant-month shocks, and a
flow-performance slope for the positive control. Planted: beta on Post x Gap, optional
pre-trend, optional prior-year (placebo) effect.

Run from the repo root: python tsr/test_estimate.py   (seeded, deterministic)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import estimate as est  # noqa: E402


def synthetic(beta=0.0, pretrend=0.0, placebo=0.0, n_reg=300, per_reg=5, seed=3):
    rng = np.random.default_rng(seed)
    n = n_reg * per_reg
    reg = np.repeat([f"R{r:03d}" for r in range(n_reg)], per_reg)
    cohort = rng.integers(1, 13, n)
    style = rng.choice(["small_value", "allcap_blend", "large_growth", "sector"], n)
    gap = np.where(rng.random(n) < 0.3, 0.0, rng.normal(-3, 7.5, n))
    pgap = np.where(gap == 0, 0.0, rng.normal(-3, 7.5, n))
    # event: FYE + 2 or 3 months, first FYE on/after 2024-07-25
    fye = [pd.Period(year=2024 if c >= 7 else 2025, month=int(c), freq="M") for c in cohort]
    event = [f + int(rng.integers(2, 4)) for f in fye]
    S = pd.DataFrame({"SERIES_ID": [f"S{i:05d}" for i in range(n)], "registrant": reg, "cohort": cohort,
                      "style": style, "active": True, "etf": False, "gap": gap, "placebo_gap": pgap,
                      "event": event, "semi_exposed": rng.random(n) < 0.25})
    S["exposure"] = S.event
    months = pd.period_range("2019-08", "2026-07", freq="M")
    T = len(months)
    alpha = rng.normal(1.0, 2.0, n)
    cell = pd.factorize(S.cohort.astype(str) + S["style"])[0]
    gam = rng.normal(0, 1.0, (cell.max() + 1, T))
    regs = pd.factorize(reg)[0]
    shock = rng.normal(0, 4.4 * np.sqrt(0.21), (regs.max() + 1, T))
    e = np.zeros((n, T))
    eps = rng.normal(0, 4.4 * np.sqrt(0.79) * np.sqrt(1 - 0.26 ** 2), (n, T))
    e[:, 0] = eps[:, 0] / np.sqrt(1 - 0.26 ** 2)
    for t in range(1, T):
        e[:, t] = 0.26 * e[:, t - 1] + eps[:, t]
    ret12 = rng.normal(10, 15, (n, T))
    y = alpha[:, None] + gam[cell] + shock[regs] + e + 0.05 * ret12
    ev_idx = np.array([months.get_loc(p) for p in event])
    for i in range(n):
        y[i, ev_idx[i]: ev_idx[i] + 6] += beta * gap[i]
        y[i, ev_idx[i] - 3: ev_idx[i]] += pretrend * gap[i]
        y[i, ev_idx[i] - 12: ev_idx[i] - 6] += placebo * pgap[i]
    F = pd.DataFrame({"series_id": np.repeat(S.SERIES_ID, T).to_numpy(), "month": np.tile(months, n),
                      "flow": y.ravel(), "prev_na": 1e8})
    R = pd.DataFrame({"series_id": F.series_id, "month": F.month, "ret12": ret12.ravel()})
    return est.Data(S, F, R)


def test_recovers_beta():
    o = est.full_analysis(synthetic(beta=0.10), B=499)
    b = o["main"]["coef"]["pg"]
    print("effect panel: beta", round(b["b"], 4), "se", round(b["se"], 4), "boot p", b["p_wild_bootstrap"],
          "| placebo", round(o["F1_prior_year_placebo"]["coef"]["pg"]["b"], 4), "| leads p",
          round(o["F2_leads"]["joint"]["p"], 3), "| control", o["positive_control"]["pass"], "|", o["verdict"]["label"])
    assert abs(b["b"] - 0.10) < 4 * b["se"] and b["p"] < 0.05 and b["p_wild_bootstrap"] < 0.05
    assert o["verdict"]["label"] == "CLEAR EFFECT", o["verdict"]


def test_null():
    o = est.full_analysis(synthetic(seed=4), B=499)
    b = o["main"]["coef"]["pg"]
    print("null panel: beta", round(b["b"], 4), "p", round(b["p"], 3), "boot p", b["p_wild_bootstrap"], "|",
          o["verdict"]["label"])
    assert abs(b["b"]) < 4 * b["se"] and o["verdict"]["label"] != "CLEAR EFFECT"
    assert abs(b["p"] - b["p_wild_bootstrap"]) < 0.15


def test_pretrend_detected():
    o = est.full_analysis(synthetic(beta=0.10, pretrend=0.10, seed=5), B=0)
    print("pre-trend panel: leads joint p", round(o["F2_leads"]["joint"]["p"], 5), "|", o["verdict"]["label"])
    assert o["F2_leads"]["joint"]["p"] < 0.01 and not o["verdict"]["conditions"]["4_leads_joint_p_ge_0.05"]


def test_placebo_detected():
    o = est.full_analysis(synthetic(beta=0.10, placebo=0.10, seed=6), B=0)
    pl = o["F1_prior_year_placebo"]["coef"]["pg"]
    print("placebo panel: placebo beta", round(pl["b"], 4), "p", round(pl["p"], 5), "|", o["verdict"]["label"])
    assert pl["p"] < 0.05 and not o["verdict"]["conditions"]["3_placebo_p_ge_0.10_and_under_half_beta"]


def test_size_synthetic(runs=40):
    d = synthetic(seed=7)
    out = est.size_check(d, runs)
    print(f"synthetic size check, {runs} runs: rejection {out['rejection_5pct']:.3f}, beta sd {out['beta_sd']:.4f}, "
          f"mean se {out['mean_se']:.4f}")
    assert out["rejection_5pct"] <= 0.125


def test_guard():
    for txt, ok in [("# Pre-registration (DRAFT for sign-off)\n\n**Status: DRAFT.**", False),
                    ("# Pre-registration\n\n**Status: BINDING (approved 2027-01-01).**", True)]:
        try:
            est.check_binding(txt)
            passed = True
        except SystemExit:
            passed = False
        assert passed == ok
    print("sign-off guard: refuses DRAFT, accepts BINDING")


if __name__ == "__main__":
    test_guard()
    test_recovers_beta()
    test_null()
    test_pretrend_detected()
    test_placebo_detected()
    test_size_synthetic()
    print("all tests passed")
