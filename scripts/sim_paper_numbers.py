"""
sim_paper_numbers.py: stored output for the simulation numbers quoted in the paper text
that no other script writes.

  (a) Delta TDI after 10 adaptation cycles for every kappa_h on the fig6a grid
      {0, 0.5, 1, 1.5, 2, 3, 4, 5, 6}, seeds 0-29 (the call generate_figures uses),
      mean and cross-seed sd (np.std, ddof=0, as quoted in the paper; ddof=1 also stored).
  (b) Does Temporal Liquidity vary with kappa_h?  Kruskal-Wallis on log TL across the
      9-point figure grid and across the 25-point main grid (linspace(0, 6, 25)),
      30 seeds each; per-kappa_h median and mean; argmax of mean and median TL for
      seed subsets (0-9, 10-19, 20-29, 0-29) to show the argmax is not stable; and a
      quadratic test for an inverted U (log TL on kappa_h and kappa_h^2, seed-demeaned).
      The same sweep also gives the headline kappa_h = 0 vs 6 statistics as a check.
  (c) robustness_n.py statistics (n = 80, 160, 320; 10 seeds; Welch t).
  (d) First-cycle (and per-cycle) mean HFT tau shift and mean neighbour tau at
      kappa_h = 0, from the adaptation rule of cme_canonical.adaptation_sweep with the
      same seeding (seeds 0-29); the replicated TDI series is checked against
      adaptation_sweep itself.

All seeds fixed: simulate_one_run(kh, seed) and adaptation_sweep use numpy
default_rng(seed) with seed in 0..29.  Model code is cme_canonical.py, unchanged.

Run from anywhere:  python -I scripts/sim_paper_numbers.py
Output: results/sim_paper_numbers.json (stdout is also saved by the caller as
results/sim_paper_numbers.log).  Runtime about 3 minutes.
"""
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import cme_canonical as cc  # noqa: E402

SEEDS = 30
KH9 = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0]
KH25 = [float(k) for k in np.linspace(0, 6, 25)]
OUT = ROOT / "results" / "sim_paper_numbers.json"
res = {"seeds": "0-29", "model": "cme_canonical.py (unchanged)"}

# ── (a) adaptation sweep table ───────────────────────────────────────────────
print("(a) Delta TDI after 10 adaptation cycles, eta = 0.06, seeds 0-29")
ad = cc.adaptation_sweep(kh_values=tuple(KH9), n_steps=10, adapt_rate=0.06,
                         seed=0, n_seeds=SEEDS, return_all=True)
tab = []
for kh in KH9:
    d = ad[kh][:, -1] - ad[kh][:, 0]
    row = dict(kh=kh, mean=float(d.mean()), sd=float(d.std()), sd_ddof1=float(d.std(ddof=1)),
               min=float(d.min()), max=float(d.max()), n_negative=int((d < 0).sum()),
               tdi_start=float(ad[kh][:, 0].mean()), tdi_end=float(ad[kh][:, -1].mean()))
    tab.append(row)
    print(f"  kappa_h={kh:3.1f}  Delta TDI = {row['mean']:+.3f} (sd {row['sd']:.3f})  "
          f"negative in {row['n_negative']}/30 seeds")
means = [r["mean"] for r in tab]
steps = np.diff(means)
res["adaptation"] = dict(
    grid=KH9, n_steps=10, eta=0.06, table=tab,
    strongest_kh=KH9[int(np.argmin(means))], weakest_kh=KH9[int(np.argmax(means))],
    monotone_in_kh=bool(np.all(steps > 0)),
    plateau_3_to_6=[min(means[5:]), max(means[5:])],
)
print(f"  strongest compression at kappa_h={res['adaptation']['strongest_kh']}, weakest at "
      f"kappa_h={res['adaptation']['weakest_kh']}; monotone: {res['adaptation']['monotone_in_kh']}")

# ── (b) Temporal Liquidity vs kappa_h ────────────────────────────────────────
print("\n(b) Temporal Liquidity, kh_sweep on linspace(0, 6, 25) x seeds 0-29 (750 runs)")
with redirect_stdout(io.StringIO()):
    sweep = cc.kh_sweep(kh_values=np.array(KH25), n_seeds=SEEDS)
with redirect_stdout(io.StringIO()):
    head = cc.report_kh_sweep(sweep)
res["headline_check"] = dict(vol_ratio=head["vol_ratio"], t=head["t_stat"], p=head["p_val"],
                             tmfi_ratio=head["tmfi_ratio"], n_paired=head["n_paired"])
print(f"  headline check (kappa_h 0 vs 6): vol ratio {head['vol_ratio']:.4f}, paired t "
      f"{head['t_stat']:.3f}, p {head['p_val']:.3g}, TMFI ratio {head['tmfi_ratio']:.4f}")


def tl_block(grid, seeds):
    rec = [r for r in sweep if any(np.isclose(r["kh"], g) for g in grid) and r["seed"] in seeds]
    out = cc.tl_kruskal(rec)
    out["median"] = {f"{k:g}": v for k, v in out["median"].items()}
    out["mean"] = {f"{k:g}": v for k, v in out["mean"].items()}
    return out


tl = {}
for name, grid in [("grid9", KH9), ("grid25", KH25)]:
    full = tl_block(grid, set(range(SEEDS)))
    sub = {}
    for lab, ss in [("seeds0-9", range(0, 10)), ("seeds10-19", range(10, 20)),
                    ("seeds20-29", range(20, 30))]:
        b = tl_block(grid, set(ss))
        sub[lab] = dict(argmax_mean=b["argmax_mean"], argmax_median=b["argmax_median"],
                        H=b["H"], p=b["p"])
    full["argmax_by_seed_subset"] = sub
    tl[name] = full
    print(f"  {name}: Kruskal-Wallis on log TL H = {full['H']:.2f}, p = {full['p']:.3f}; "
          f"argmax mean {full['argmax_mean']:g}, argmax median {full['argmax_median']:g}; "
          f"subset argmax(mean): " + ", ".join(f"{k} {v['argmax_mean']:g}" for k, v in sub.items()))
    print("    median TL: " + ", ".join(f"{k}:{v:.3g}" for k, v in full["median"].items()))

# largest single-seed TL
big = max((r for r in sweep if np.isfinite(r["temporal_liquidity"])),
          key=lambda r: r["temporal_liquidity"])
tl["largest_single_run"] = dict(kh=big["kh"], seed=big["seed"], tl=big["temporal_liquidity"])
print(f"  largest single-run TL {big['temporal_liquidity']:.3g} at kappa_h={big['kh']:g}, seed {big['seed']}")

# inverted-U test: seed-demeaned log TL on kh and kh^2 (25-point grid)
kh = np.array([r["kh"] for r in sweep])
sd = np.array([r["seed"] for r in sweep])
tlv = np.array([r["temporal_liquidity"] for r in sweep])
assert np.all(np.isfinite(tlv) & (tlv > 0)), "non-finite TL in sweep"
y = np.log(tlv)
for s in range(SEEDS):
    y[sd == s] -= y[sd == s].mean()
X = np.column_stack([kh - kh.mean(), kh ** 2 - (kh ** 2).mean()])
beta, *_ = np.linalg.lstsq(X, y, rcond=None)
resid = y - X @ beta
dof = len(y) - X.shape[1] - SEEDS
cov = resid @ resid / dof * np.linalg.inv(X.T @ X)
tq = beta / np.sqrt(np.diag(cov))
pq = 2 * stats.t.sf(np.abs(tq), dof)
tl["quadratic_seed_fe"] = dict(b_kh=float(beta[0]), t_kh=float(tq[0]), p_kh=float(pq[0]),
                               b_kh2=float(beta[1]), t_kh2=float(tq[1]), p_kh2=float(pq[1]), dof=int(dof))
print(f"  log TL = b1 kh + b2 kh^2 + seed FE: b2 = {beta[1]:+.4f} (t {tq[1]:.2f}, p {pq[1]:.3f}); "
      f"b1 t {tq[0]:.2f}, p {pq[0]:.3f}")
res["temporal_liquidity"] = tl

# ── (c) robustness_n.py ──────────────────────────────────────────────────────
print("\n(c) robustness_n.py (n = 80, 160, 320; kh in {0, 3, 6}; seeds 0-9; Welch t)")
import robustness_n  # noqa: E402
with redirect_stdout(io.StringIO()):
    rs = robustness_n.main()
res["robustness_n"] = {str(n): {k: float(v) for k, v in s.items()} for n, s in rs.items()}
for n, s in rs.items():
    print(f"  n={n}: lambda2(kh=0)={s['lam2_0']:.4f}  vol ratio={s['vol_ratio']:.3f}x  "
          f"t={s['t_stat']:.2f}  p={s['p_val']:.2e}  mean TDI={s['tdi_mean']:.4f}")

# ── (d) HFT tau shift under adaptation at kappa_h = 0 ────────────────────────
print("\n(d) HFT tau shift per adaptation cycle, kappa_h = 0, eta = 0.06, seeds 0-29")
n_hft = cc.TYPE_COUNTS[0]
KH_D, ETA, NSTEP = 0.0, 0.06, 10
shift = np.zeros((SEEDS, NSTEP))
nbr_tau_hft = np.zeros((SEEDS, NSTEP))
nbr_tau_all = np.zeros((SEEDS, NSTEP))
hft_tau0 = []
pop_tau0 = []
ref = cc.adaptation_sweep(kh_values=(KH_D,), n_steps=NSTEP, adapt_rate=ETA, seed=0,
                          n_seeds=SEEDS, return_all=True)[KH_D]
for s in range(SEEDS):
    # identical to cc.adaptation_sweep, with the per-agent quantities recorded
    rng = np.random.default_rng(s)
    tau = cc.sample_tau(n=cc.N_AGENTS, seed=s).astype(float)
    hft_tau0.append(tau[:n_hft].mean())
    pop_tau0.append(tau.mean())
    series = [cc.compute_tdi(np.round(tau).astype(int))]
    for c in range(NSTEP):
        adj = cc.build_network(np.round(tau).astype(int), kh=KH_D, rng=rng)
        new_tau = tau.copy()
        nb_mean = np.full(cc.N_AGENTS, np.nan)
        for i in range(cc.N_AGENTS):
            nbrs = np.where(adj[i] > 0)[0]
            if len(nbrs):
                nb_mean[i] = tau[nbrs].mean()
                new_tau[i] = (1 - ETA) * tau[i] + ETA * nb_mean[i]
        new_tau = np.clip(new_tau, 1.0, float(cc.TYPE_BOUNDS[-1][1]))
        shift[s, c] = (new_tau[:n_hft] - tau[:n_hft]).mean()
        nbr_tau_hft[s, c] = np.nanmean(nb_mean[:n_hft])
        nbr_tau_all[s, c] = np.nanmean(nb_mean)
        tau = new_tau
        series.append(cc.compute_tdi(np.round(tau).astype(int)))
    assert np.allclose(series, ref[s]), f"replication of adaptation_sweep failed at seed {s}"
res["hft_shift"] = dict(
    kh=KH_D, eta=ETA, n_hft=n_hft, replicates_adaptation_sweep=True,
    first_cycle_mean_shift=float(shift[:, 0].mean()),
    first_cycle_shift_sd=float(shift[:, 0].std()),
    per_cycle_mean_shift=[float(x) for x in shift.mean(axis=0)],
    first_cycle_mean_neighbour_tau_of_hft=float(nbr_tau_hft[:, 0].mean()),
    first_cycle_mean_neighbour_tau_all_agents=float(nbr_tau_all[:, 0].mean()),
    initial_mean_hft_tau=float(np.mean(hft_tau0)),
    initial_mean_population_tau=float(np.mean(pop_tau0)),
)
h = res["hft_shift"]
print(f"  first-cycle mean HFT shift = {h['first_cycle_mean_shift']:.2f} (cross-seed sd "
      f"{h['first_cycle_shift_sd']:.2f}); mean neighbour tau of HFT agents = "
      f"{h['first_cycle_mean_neighbour_tau_of_hft']:.1f} (all agents "
      f"{h['first_cycle_mean_neighbour_tau_all_agents']:.1f})")
print("  per-cycle mean HFT shift: " + ", ".join(f"{x:.2f}" for x in h["per_cycle_mean_shift"]))
print(f"  initial mean HFT tau = {h['initial_mean_hft_tau']:.2f}; initial population mean tau = "
      f"{h['initial_mean_population_tau']:.1f}")

OUT.write_text(json.dumps(res, indent=1))
print(f"\nwrote {OUT.relative_to(ROOT)}")
