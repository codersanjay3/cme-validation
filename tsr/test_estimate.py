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
import subprocess
import sys
import tempfile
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
                      "gap_closest": gap, "broad_only": (gap == 0).astype(float),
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


def _passes(f, *a, **kw):
    try:
        f(*a, **kw)
        return True
    except SystemExit:
        return False


GOOD = "# Pre-registration: x\n\n**Status: BINDING (approved on issue #15, 2027-01-01).**\n- a\n\n## 1. Q\nStatus: DRAFT in a later section is ignored.\n"


def test_guard_text():
    cases = [("# Pre-registration (DRAFT for sign-off)\n\n**Status: DRAFT.**\n## 1", False),
             ("# Pre-registration\n\n**Status: Draft.** Will become BINDING.\n## 1", False),
             ("# Pre-registration\n\n**Status: NOT YET BINDING.**\n## 1", False),
             ("# Pre-registration\n\n**Status: BINDING once both authors approve.**\n## 1", False),
             ("# Pre-registration\n\n**Status: BINDING pending sign-off.**\n## 1", False),
             ("# Pre-registration\n\n**Status: BINDING?**\n## 1", False),
             ("# Pre-registration (draft)\n\n**Status: BINDING.**\n## 1", False),
             ("# Pre-registration\n\nStatus: BINDING\n## 1", False),
             ("# Pre-registration\n\n**Status: BINDING.**\n**Status: DRAFT.**\n## 1", False),
             ("# Pre-registration\n\nThis is BINDING, not DRAFT.\n## 1", False),
             ("# Pre-registration\n\n**Status: BINDINGS.**\n## 1", False),
             (GOOD, True),
             ("# Pre-registration\n\n**Status: BINDING.**\n## 1", True)]
    for txt, ok in cases:
        assert _passes(est.check_binding_text, txt) == ok, txt
    print(f"sign-off guard text: {len(cases)} headers, only the exact BINDING status line accepted")


def test_guard_git():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)

        def git(*a):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=root, check=True,
                           capture_output=True)

        def head():
            return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()

        pre = root / est.PREREG
        pre.parent.mkdir(parents=True)
        (root / "tsr").mkdir()
        (root / "tsr" / "estimate.py").write_text("x = 1\n")
        git("init", "-q")
        pre.write_text(GOOD.replace("BINDING (approved on issue #15, 2027-01-01)", "DRAFT"))
        git("add", "-A")
        git("commit", "-qm", "draft")
        draft = head()
        pre.write_text(GOOD)
        git("commit", "-qam", "binding")
        binding = head()
        rec = est.check_binding(binding[:8], root=root)
        assert rec["prereg_commit"] == binding and len(rec["prereg_sha256"]) == 64
        assert not _passes(est.check_binding, draft, root=root)            # the draft commit
        assert not _passes(est.check_binding, "deadbeef", root=root)        # no such commit
        assert not _passes(est.check_binding, "HEAD~5", root=root)
        pre.write_text(GOOD + "edit\n")                                     # uncommitted edit
        assert not _passes(est.check_binding, binding, root=root)
        pre.write_text(GOOD)
        (root / "tsr" / "estimate.py").write_text("x = 2\n")               # uncommitted code edit
        assert not _passes(est.check_binding, binding, root=root)
        git("commit", "-qam", "code")
        assert _passes(est.check_binding, binding, root=root)              # later code commit: fine
        pre.write_text(GOOD + "silent change\n")                            # committed change after sign-off
        git("commit", "-qam", "change")
        assert not _passes(est.check_binding, binding, root=root)
        git("checkout", "-q", "-b", "side", draft)                           # binding commit not an ancestor
        assert not _passes(est.check_binding, binding, root=root)
    print("sign-off guard git: hash resolved, draft / missing / non-ancestor / edited / dirty refused")


def test_verdict_positive_control():
    def o(pc_pass, b=0.0, ci=(-0.01, 0.01), p=0.8):
        coef = {"pg": {"b": b, "se": 0.005, "p": p, "ci95": list(ci)}}
        return {"main": {"coef": coef}, "positive_control": None if pc_pass is None else {"pass": pc_pass},
                "F1_prior_year_placebo": {"coef": {"pg": {"b": 0.0, "p": 0.9}}},
                "F2_leads": {"joint": {"p": 0.5}}, "R3_no_december": {"coef": coef}}
    assert est.verdict(o(True))["label"].startswith("PRECISE NULL")
    assert est.verdict(o(True, ci=(-0.05, 0.05)))["label"].startswith("NOT DETECTABLE")
    for pc in (False, None):
        for args in ((), (0.0, (-0.05, 0.05)), (0.1, (0.05, 0.15), 0.001)):
            lab = est.verdict(o(pc, *args))["label"]
            assert lab.startswith("STOP CONDITION FAILED (positive control)"), lab
    print("verdict: a failed or missing positive control gives STOP before any beta label")


def test_robustness_and_cells():
    d = synthetic(beta=0.10, seed=8)
    o = est.full_analysis(d, B=0)
    b = o["main"]["coef"]["pg"]
    r0 = o["R0_difference_over_years"]["difference"]
    r2 = o["R2_window_minus3_plus3"]["coef"]["pg"]
    r5 = o["R5_closest_style_additional_index"]["coef"]["pg"]
    r7 = o["R7_registrant_by_month_fe"]["coef"]["pg"]
    f3 = o["F3_broad_only_vs_near_zero_gap"]["coef"]["pg"]
    path = o["F2_leads"]["path"]
    print("robustness: R0 diff", round(r0["b"], 4), "R2", round(r2["b"], 4), "R5", round(r5["b"], 4), "R7",
          round(r7["b"], 4), "| F3", round(f3["b"], 3), "p", round(f3["p"], 3), "| path", len(path))
    assert abs(r0["b"] - 0.10) < 4 * r0["se"]
    assert abs(r2["b"] - 0.10) < 4 * r2["se"] and abs(r7["b"] - 0.10) < 4 * r7["se"]
    assert abs(r5["b"] - b["b"]) < 1e-9                                       # gap_closest == gap here
    assert abs(f3["b"]) < 4 * f3["se"]                                        # no effect at gap 0
    assert [x["month"] for x in path] == list(range(-5, 6))
    # cells: same cohort and style, different event month -> different cells
    df = est.panel(d, d.S)
    g = df.groupby(["cohort", "style"]).stack.nunique()
    assert (g > 1).any() and df.groupby("stack")["ev"].nunique().max() == 1
    with tempfile.TemporaryDirectory() as t:
        est.plot_leads(o["F2_leads"], Path(t) / "leads.png")
        assert (Path(t) / "leads.png").stat().st_size > 1000


def test_fake_events():
    S = pd.DataFrame({"SERIES_ID": ["a", "b", "c", "d"], "cohort": [10, 10, 3, 3], "style": "x", "gap": [1., 2, 3, 4],
                      "event": [pd.Period("2024-12", "M"), pd.Period("2025-01", "M"),
                                pd.Period("2025-05", "M"), pd.Period("2025-06", "M")]})
    for r in range(20):
        f = est.fake_events(S, np.random.default_rng([est.SEED, r])).set_index("SERIES_ID")
        assert (f.event["b"] - f.event["a"]).n == 1 and (f.event["d"] - f.event["c"]).n == 1   # spread kept
        for sid in "abcd":
            assert (S.set_index("SERIES_ID").event[sid] - f.event[sid]).n % 12 == 0             # whole years
            assert est.SIZE_SPAN[0] <= f.event[sid] + est.WINDOW[0] and f.event[sid] + est.WINDOW[1] <= est.SIZE_SPAN[1]
    print("fake events: whole-year shifts, cohort spread across a year end kept, windows inside 2020-2022")


def test_closest_index():
    assert est.index_style("Russell 2000® Value Index") == "small_value"
    assert est.index_style("S&P MidCap 400® Index") == "mid_blend"
    assert est.index_style("Russell 1000® Growth Index") == "large_growth"
    rows = [{"name": "S&P 500 Index", "value": 0.1}, {"name": "Russell 2000 Growth Index", "value": 0.2},
            {"name": "Russell 1000 Value Index", "value": 0.3}]
    assert est.closest_additional("small_growth", rows)["value"] == 0.2      # exact style
    assert est.closest_additional("mid_value", rows)["value"] == 0.3         # shares the value tilt
    assert est.closest_additional("sector", rows)["value"] == 0.1            # else the first
    assert est.closest_additional("allcap_blend", []) is None
    print("R5: index style from family size words; exact, then size or tilt, then first")


def test_semi_info():
    """R8 exposure date only when the semiannual report showed index rows (per-series field)."""
    by = {"prior_semiannual_by_series": {
        "S1": {"acc": "a", "filed": "2025-03-01", "has_index_rows": True},
        "S2": {"acc": "b", "filed": "2025-03-02", "has_index_rows": False}}}
    assert est.semi_info(by, "S1") == (True, "2025-03-01")
    assert est.semi_info(by, "S2") == (False, None)       # a report without the comparison is no exposure
    assert est.semi_info(by, "S3") == (False, None)       # no semiannual report listed the series
    old = {"prior_semiannual": {"filed": "2025-02-01", "series_overlap": ["S1", "S2"], "series_with_index_rows": ["S1"]}}
    assert est.semi_info(old, "S1") == (True, "2025-02-01")
    assert est.semi_info(old, "S2") == (False, None)
    print("R8: semiannual exposure date only where the report showed index rows")


if __name__ == "__main__":
    test_guard_text()
    test_guard_git()
    test_verdict_positive_control()
    test_closest_index()
    test_semi_info()
    test_fake_events()
    test_robustness_and_cells()
    test_recovers_beta()
    test_null()
    test_pretrend_detected()
    test_placebo_detected()
    test_size_synthetic()
    print("all tests passed")
