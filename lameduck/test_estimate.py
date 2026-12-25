"""
test_estimate.py: checks lameduck/estimate.py on synthetic panels with known effects
(PREREGISTRATION.md section 12, step 1), plus the blindness and sign-off guards.
No real outcome is read; the blindness check only compares series ids.

Run from the repo root: python lameduck/test_estimate.py   (seeded, deterministic)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import estimate as est  # noqa: E402


def synthetic(beta=0.0, delta=0.0, pretrend=0.0, n_reg=500, per_reg=5, n_ann=200, sd=0.6, seed=7):
    rng = np.random.default_rng(seed)
    q_ends = pd.date_range("2019-09-30", "2026-09-30", freq="QE")
    rows, info = [], []
    sids = [f"S{r:04d}{j}" for r in range(n_reg) for j in range(per_reg)]
    cik = pd.Series({s: f"C{s[1:5]}" for s in sids})
    alpha = dict(zip(sids, rng.normal(-2.7, 0.8, len(sids))))
    for s in sids:
        off = int(rng.integers(0, 3))
        d = (q_ends - pd.offsets.MonthEnd(off)).to_numpy()
        rows.append(pd.DataFrame({"series_id": s, "report_date": d[1:], "prev_report_date": d[:-1]}))
        info.append(pd.DataFrame({"series_id": s, "report_date": d, "is_eq": True}))
    rows = pd.concat(rows, ignore_index=True)
    info = pd.concat(info, ignore_index=True)
    gamma = dict(zip(pd.PeriodIndex(q_ends, freq="Q").astype(str), rng.normal(0, 0.2, len(q_ends))))
    ev = []
    regs = rng.choice(n_reg, size=n_ann, replace=False)
    for i, r in enumerate(regs):
        A = pd.Timestamp("2021-01-01") + pd.Timedelta(days=int(rng.integers(0, 4 * 365)))
        E = A + pd.Timedelta(days=int(rng.integers(150, 450)))
        k = int(rng.integers(1, 4))
        for j in range(k):
            ev.append({"series_id": f"S{r:04d}{j}", "adsh": f"0000000000-21-{i:06d}", "ann": A, "end": E,
                       "end_source": "stated"})
    events = pd.DataFrame(ev)
    y = rows.series_id.map(alpha) + pd.PeriodIndex(rows.report_date, freq="Q").astype(str).map(gamma) \
        + rng.normal(0, sd, len(rows))
    for e in events.itertuples():
        m = rows.series_id == e.series_id
        rd = rows.report_date
        y[m & (rd >= e.ann) & (rd <= e.end)] += beta
        y[m & (rd > e.end)] += delta
        pre = rows.index[m & (rd < e.ann)][-2:]
        y[pre] += pretrend
    out = pd.DataFrame({"series_id": rows.series_id, "report_date": rows.report_date, "y_min": y,
                        "y_split": y + 0.1, "flow": rng.normal(0, 0.05, len(rows))})
    dep = pd.DataFrame({"series_id": pd.Series(dtype=str), "filed": pd.Series(dtype="datetime64[ns]")})
    return est.build_data(rows, info, cik, events, dep, out)


def test_demean_matches_dummies():
    rng = np.random.default_rng(1)
    n = 400
    df = pd.DataFrame({"stack": rng.integers(0, 3, n), "series_id": rng.integers(0, 15, n).astype(str),
                       "q": rng.integers(0, 6, n).astype(str), "cik": rng.integers(0, 12, n).astype(str),
                       "w": rng.uniform(0.2, 1, n), "treated": 0.0})
    df["lame"] = rng.integers(0, 2, n).astype(float)
    df["post"] = rng.integers(0, 2, n).astype(float)
    df["y"] = 0.5 * df.lame - 0.3 * df.post + rng.normal(0, 1, n)
    r = est.fit(df, "y", ["lame", "post"])
    D = pd.get_dummies(df["stack"].astype(str) + "|" + df.series_id).astype(float)
    Q = pd.get_dummies(df["stack"].astype(str) + "|" + df.q, drop_first=True).astype(float)
    X = np.column_stack([df.lame, df.post, D, Q])
    sw = np.sqrt(df.w.to_numpy())
    b = np.linalg.lstsq(X * sw[:, None], df.y.to_numpy() * sw, rcond=None)[0]
    assert abs(r["coef"]["lame"]["b"] - b[0]) < 1e-7 and abs(r["coef"]["post"]["b"] - b[1]) < 1e-7
    print("demean matches dummy regression:", round(b[0], 6), round(b[1], 6))


def test_recovers_effects():
    data = synthetic(beta=-0.2, delta=0.3)
    o = est.full_analysis(data, B=499)
    b, d = o["main"]["coef"]["lame"], o["main"]["coef"]["post"]
    print("effect panel: beta", round(b["b"], 3), "se", round(b["se"], 3), "delta", round(d["b"], 3),
          "| verdict", o["verdict"]["label"])
    assert abs(b["b"] + 0.2) < 4 * b["se"] and b["p"] < 0.05
    assert abs(d["b"] - 0.3) < 4 * d["se"] and d["p"] < 0.05
    assert o["main"]["coef"]["lame"]["p_wild_bootstrap"] < 0.05
    assert o["F1_fake_date"]["coef"]["lame"]["p"] > 0.01
    assert o["F2_leads"]["joint"]["p"] > 0.01
    assert abs(o["F3_same_family"]["coef"]["lame"]["b"]) < 4 * o["F3_same_family"]["coef"]["lame"]["se"]
    assert o["verdict"]["label"] == "CLEAR EFFECT"


def test_null_panel():
    data = synthetic()
    o = est.full_analysis(data, B=499)
    b = o["main"]["coef"]["lame"]
    print("null panel: beta", round(b["b"], 3), "p", round(b["p"], 3), "boot p", b["p_wild_bootstrap"],
          "| verdict", o["verdict"]["label"])
    assert abs(b["b"]) < 4 * b["se"]
    assert abs(b["p"] - b["p_wild_bootstrap"]) < 0.15
    assert o["verdict"]["label"] != "CLEAR EFFECT"


def test_pretrend_detected():
    data = synthetic(beta=-0.2, delta=0.3, pretrend=0.4)
    o = est.full_analysis(data, B=0)
    print("pre-trend panel: leads joint p", round(o["F2_leads"]["joint"]["p"], 5), "| verdict",
          o["verdict"]["label"])
    assert o["F2_leads"]["joint"]["p"] < 0.01
    assert not o["verdict"]["conditions"]["4_leads_joint_p_ge_0.05"]


def _verdict_input(lame_p, lame_ci, delta_b, delta_p):
    c = lambda b, p, ci=(-0.05, 0.05): {"b": b, "p": p, "ci95": list(ci)}
    return {"main": {"coef": {"lame": c(0.01, lame_p, lame_ci), "post": c(delta_b, delta_p)}},
            "F1_fake_date": {"coef": {"lame": c(0.0, 0.9)}}, "F2_leads": {"joint": {"p": 0.5}},
            "R1_at_most_5_series": {"coef": {"lame": c(0.01, 0.5)}}}


def test_verdict_positive_control():
    """Section 7: a failed positive control means beta is not interpreted, whatever beta's interval."""
    failed = "STOP CONDITION FAILED (positive control); beta not interpreted; idea dropped"
    for d_b, d_p in ((0.07, 0.30), (-0.07, 0.001), (0.0, 1.0)):
        for p, ci in ((0.5, (-0.05, 0.05)), (0.5, (-0.2, 0.2)), (0.01, (0.002, 0.018))):
            assert est.verdict(_verdict_input(p, ci, d_b, d_p))["label"] == failed
    # Control passes: the old labels are unchanged (the binding run's case is the first one).
    assert est.verdict(_verdict_input(0.136, (-0.009, 0.070), 0.069, 0.001))["label"] == \
        "PRECISE NULL (bound); idea dropped as a headline"
    assert est.verdict(_verdict_input(0.5, (-0.2, 0.2), 0.069, 0.001))["label"] == \
        "NOT DETECTABLE AT THIS SIZE; idea dropped"
    assert est.verdict(_verdict_input(0.01, (0.002, 0.018), 0.069, 0.001))["label"] == "CLEAR EFFECT"
    print("verdict: failed positive control -> beta not interpreted")


def test_weights_monte_carlo(reps=100):
    """Fixed fake-event design, iid noise redrawn per (series, date). Compares the true spread
    of beta with the mean CR1 standard error for each weighting scheme. This is what found
    that the draft weights (controls sum to 1) over-reject; the amended primary weights must
    not."""
    data = synthetic(seed=11)
    est._size_init(data)
    pattern = est._W["pattern"]
    allowed = set(data.dates) - set(data.events.series_id)
    rng = np.random.default_rng([est.SEED, 9, 0])
    picks = [[c[j] for j in sorted(rng.choice(len(c), size=min(n, len(c)), replace=False))]
             for (_, A, E, n, c) in pattern]
    res = {}
    for ws in ("stack", "announcement", "none"):
        st = [est.build_stack(data, i, A, [(s, A, E) for s in pk], [est.SEED, 10, 0, est.adsh_key(a)],
                              allowed=allowed, weight_scheme=ws)
              for i, ((a, A, E, n, c), pk) in enumerate(zip(pattern, picks))]
        res[ws] = (est.assemble(st, data, "y_min"), [])
    keys = res["none"][0][["series_id", "report_date"]].drop_duplicates().reset_index(drop=True)
    nr = np.random.default_rng(99)
    for _ in range(reps):
        keys["e"] = nr.normal(0, 0.6, len(keys))
        for ws, (s, acc) in res.items():
            s2 = s.drop(columns="y_min").merge(keys, on=["series_id", "report_date"]).rename(columns={"e": "y_min"})
            c = est.fit(s2, "y_min", ["lame", "post"], weighted=(ws != "none"))["coef"]["lame"]
            acc.append((c["b"], c["se"], c["p"]))
    summary = {}
    for ws, (_, acc) in res.items():
        v = np.array(acc)
        summary[ws] = (v[:, 1].mean() / v[:, 0].std(ddof=1), float(np.mean(v[:, 2] < 0.05)))
        print(f"weights {ws:12s}: mean se / sd(beta) {summary[ws][0]:.2f}, rejection at 5% {summary[ws][1]:.2f}")
    assert 0.9 <= summary["stack"][0] <= 1.4 and summary["stack"][1] <= 0.08
    return summary


def test_size_check_synthetic(runs=40):
    data = synthetic(seed=11)
    est._size_init(data)
    res = [est.size_one(r) for r in range(runs)]
    rej = np.mean([r["p_beta"] < 0.05 for r in res])
    print(f"synthetic size check, {runs} runs, primary weights: rejection {rej:.3f}")
    assert rej <= 0.125  # 5 or fewer of 40


def test_guard():
    cases = [("# Pre-registration (DRAFT for sign-off)\n\n**Status: DRAFT.**", False),
             ("# Pre-registration\n\n**Status: BINDING (approved 2026-12-01).**", True),
             ("# Pre-registration\n\nno status", False),
             ("# Pre-registration\n\n**Status: DRAFT. Becomes BINDING once signed.**", False),
             ("# Pre-registration\n\n**Status: BINDING once Sanjay signs.**", False),
             ("# Pre-registration\n\n**Status: BINDING?**", False),
             ("# Pre-registration (draft)\n\n**Status: BINDING.**", False),
             ("# Pre-registration\n\n**Status: BINDING.**\n**Status: DRAFT.**", False),
             ("# Pre-registration\n\nBINDING in prose only", False)]
    for txt, ok in cases:
        try:
            est.check_binding_text(txt)
            passed = True
        except SystemExit:
            passed = False
        assert passed == ok, txt
    # the binding commit's text passes; an unknown commit, and (after the one run) a second run, are refused
    for commit in ("0000000000000000000000000000000000000000", "212dd1f"):
        try:
            est.check_binding(commit)
            refused = False
        except SystemExit:
            refused = True
        assert refused, commit
    print("sign-off guard: refuses DRAFT, qualified and duplicate status lines, unknown commits and a second run")


def test_blind_loader():
    """Real files: outcome rows must exist for no series in lameduck_events.csv. Ids only."""
    if not (est.D / "tau.parquet").exists():
        print("blind loader: skipped (no panel)")
        return
    ev = set(est.load_events().series_id)
    data = est.load_real_data(exclude_outcomes=frozenset(ev))
    assert not (set(data.out.series_id) & ev)
    print("blind loader: 0 outcome rows for", len(ev), "event series")


if __name__ == "__main__":
    test_demean_matches_dummies()
    test_verdict_positive_control()
    test_guard()
    test_recovers_effects()
    test_null_panel()
    test_pretrend_detected()
    test_weights_monte_carlo()
    test_size_check_synthetic()
    test_blind_loader()
    print("all tests passed")
