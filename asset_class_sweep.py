"""
Asset-class chronotype-composition sweep (paper Section 4.4, Figure 4).

Runs the paper's canonical model (cme_canonical.simulate_one_run: sigma_0 = 1.0,
500-step burn-in, fundamental term divided by p_t, observation-noise TMFI with
ddof=1, TL = 1/(sigma_r |ACF_1|), TDI with K=16) under three investor-type mixes.
The ONLY thing that differs between asset classes is the number of agents of each
of the four investor types (n = 80 in every class). The log-normal tau
parameters (TYPE_MU, TYPE_SIGMA) and bounds (TYPE_BOUNDS) are the canonical ones,
as in the earlier version of this sweep.

  bond   : [4, 8, 36, 32]   5% HFT, 10% hedge fund, 45% mutual fund, 40% pension
  equity : [12, 20, 32, 16] canonical cme_canonical.TYPE_COUNTS (headline model)
  fx     : [32, 28, 12, 8]  40% HFT, 35% hedge fund, 15% mutual fund, 10% pension

Design: 3 classes x 25 kappa_h values (linspace(0, 6, 25)) x 30 seeds (0..29)
= 2,250 runs. Seeds 0..29 are the seeds of the headline kappa_h sweep, so the
equity class at kappa_h = 0 and 6 reproduces the Section 4 headline numbers
(volatility 1.310x, TMFI 14.25x) exactly; the script checks this.

The investor-type mix is set by assigning cme_canonical.TYPE_COUNTS inside this
process (sample_tau reads that module global at call time). cme_canonical.py
itself is not modified, and the canonical default is restored after each class.

Outputs:
  asset_class_results.json            per-run rows (kh, seed, metrics) per class
  results/asset_class_key_stats.json  kappa_h=0 vs 6 ratios, paired t, p
  figures/asset_class_comparison.png  (also copied to overleaf_upload/figures/)

Run:          python asset_class_sweep.py            (about 4-5 minutes)
Re-plot only: python asset_class_sweep.py --plot-only
"""

import json
import os
import shutil
import sys
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from scipy import stats  # noqa: E402

import cme_canonical as cc  # noqa: E402

warnings.filterwarnings("ignore")

KH_VALUES = np.linspace(0.0, 6.0, 25)
SEEDS = list(range(30))           # same seeds as the headline kappa_h sweep
CANONICAL_COUNTS = list(cc.TYPE_COUNTS)

ASSET_CLASSES = {
    "bond": {
        "label": "Bond (long-horizon)",
        "counts": [4, 8, 36, 32],
        "color": "#1f77b4",
    },
    "equity": {
        "label": "Equity (baseline)",
        "counts": CANONICAL_COUNTS,       # [12, 20, 32, 16]
        "color": "#b8860b",
    },
    "fx": {
        "label": "FX/derivatives (short-horizon)",
        "counts": [32, 28, 12, 8],
        "color": "#d62728",
    },
}

RESULTS_JSON = HERE / "asset_class_results.json"
STATS_JSON = HERE / "results" / "asset_class_key_stats.json"
FIG_PATH = HERE / "figures" / "asset_class_comparison.png"
OVERLEAF_FIG = HERE / "overleaf_upload" / "figures" / "asset_class_comparison.png"

METRICS = ["volatility", "tmfi", "tl"]


def run_class(counts):
    """Run the canonical model for every (kh, seed) with the given type counts."""
    assert sum(counts) == cc.N_AGENTS, counts
    cc.TYPE_COUNTS = list(counts)
    rows = []
    try:
        for kh in KH_VALUES:
            for seed in SEEDS:
                r = cc.simulate_one_run(kh=float(kh), seed=seed)
                rows.append(dict(
                    kh=float(kh),
                    seed=int(seed),
                    volatility=float(r["volatility"]),
                    tmfi=float(r["tmfi"]),
                    tl=float(r["temporal_liquidity"]),
                    acf1=float(r["acf_lag1"]),
                    lambda2=float(r["lambda2"]),
                    assortativity=float(r["assortativity"]),
                    tdi=float(r["tdi"]),
                    d_tau_mean=float(r["d_tau_mean"]),
                ))
            print("    kh=%.2f done" % kh, flush=True)
    finally:
        cc.TYPE_COUNTS = list(CANONICAL_COUNTS)
    return rows


def run_asset_sweep():
    out = {}
    for key, cfg in ASSET_CLASSES.items():
        print("\n=== %s  counts=%s ===" % (cfg["label"], cfg["counts"]), flush=True)
        out[key] = run_class(cfg["counts"])
    return out


def _paired(rows, metric, kh_a=0.0, kh_b=6.0):
    """Seed-aligned values of metric at kh_a and kh_b (finite pairs only)."""
    a = {r["seed"]: r[metric] for r in rows if abs(r["kh"] - kh_a) < 1e-9}
    b = {r["seed"]: r[metric] for r in rows if abs(r["kh"] - kh_b) < 1e-9}
    seeds = sorted(s for s in a if s in b and np.isfinite(a[s]) and np.isfinite(b[s]))
    return seeds, np.array([a[s] for s in seeds]), np.array([b[s] for s in seeds])


def key_stats(all_results):
    stats_out = {
        "description": (
            "kappa_h=0 vs kappa_h=6 comparison per asset class, canonical model "
            "(cme_canonical.simulate_one_run), seeds 0..29 paired by seed. "
            "t and p: scipy.stats.ttest_rel(kh0, kh6), so t > 0 means the metric "
            "is higher at kappa_h=0. Ratios are ratios of seed means. "
            "Wilcoxon signed-rank p and medians are given as a check against "
            "heavy tails (TL). Log ratios drop pairs with a zero value."
        ),
        "seeds": SEEDS,
        "kh_values": [float(k) for k in KH_VALUES],
        "classes": {},
    }
    for key, cfg in ASSET_CLASSES.items():
        rows = all_results[key]
        cls = {"label": cfg["label"], "type_counts": list(cfg["counts"]),
               "mean_tdi": float(np.mean([r["tdi"] for r in rows if r["kh"] == 0.0]))}
        for m in METRICS:
            seeds, lo, hi = _paired(rows, m)
            t, p = stats.ttest_rel(lo, hi)
            try:
                w_p = float(stats.wilcoxon(lo, hi).pvalue)
            except ValueError:
                w_p = float("nan")
            pos = (lo > 0) & (hi > 0)
            logr = np.log(lo[pos] / hi[pos])
            cls[m] = dict(
                n_pairs=len(seeds),
                mean_kh0=float(lo.mean()),
                mean_kh6=float(hi.mean()),
                median_kh0=float(np.median(lo)),
                median_kh6=float(np.median(hi)),
                ratio_of_medians_kh0_over_kh6=float(np.median(lo) / np.median(hi)),
                ratio_kh0_over_kh6=float(lo.mean() / hi.mean()),
                ratio_kh6_over_kh0=float(hi.mean() / lo.mean()),
                t_paired=float(t),
                p_paired=float(p),
                p_wilcoxon=w_p,
                n_seeds_kh0_gt_kh6=int(np.sum(lo > hi)),
                mean_log_ratio_kh0_over_kh6=float(logr.mean()),
                n_log_ratio=int(pos.sum()),
            )
        # Disconnected networks: lambda2 = 0 gives c(lambda2) = 0, so every agent's
        # blended observation is the clearing price and TMFI is mechanically ~0.
        lam = {(r["kh"], r["seed"]): r["lambda2"] for r in rows}
        conn = [s for s in SEEDS if lam[(0.0, s)] > 1e-6 and lam[(6.0, s)] > 1e-6]
        cls["n_disconnected_kh6"] = int(sum(lam[(6.0, s)] <= 1e-6 for s in SEEDS))
        tm = {(r["kh"], r["seed"]): r["tmfi"] for r in rows}
        lo_c = np.array([tm[(0.0, s)] for s in conn])
        hi_c = np.array([tm[(6.0, s)] for s in conn])
        t_c, p_c = stats.ttest_rel(lo_c, hi_c)
        cls["tmfi_connected_only"] = dict(
            n_pairs=len(conn),
            ratio_kh0_over_kh6=float(lo_c.mean() / hi_c.mean()),
            t_paired=float(t_c), p_paired=float(p_c))
        stats_out["classes"][key] = cls

    # Between-class contrast: is the kappa_h effect (per-seed log ratio kh0/kh6)
    # different from the equity baseline? Welch t (tau samples differ by class,
    # so seeds are not paired across classes).
    contrasts = {}
    for m in METRICS:
        per = {}
        for key in ASSET_CLASSES:
            _, lo, hi = _paired(all_results[key], m)
            pos = (lo > 0) & (hi > 0)   # one FX run has TMFI = 0 at kh=6 (lambda2 = 0)
            per[key] = np.log(lo[pos] / hi[pos])
        for other in ("bond", "fx"):
            t, p = stats.ttest_ind(per[other], per["equity"], equal_var=False)
            contrasts["%s_vs_equity_%s" % (other, m)] = dict(
                mean_log_ratio_other=float(per[other].mean()),
                mean_log_ratio_equity=float(per["equity"].mean()),
                welch_t=float(t), p=float(p))
        t, p = stats.ttest_ind(per["bond"], per["fx"], equal_var=False)
        contrasts["bond_vs_fx_%s" % m] = dict(
            mean_log_ratio_bond=float(per["bond"].mean()),
            mean_log_ratio_fx=float(per["fx"].mean()),
            welch_t=float(t), p=float(p))
    stats_out["class_contrasts_log_ratio_kh0_over_kh6"] = contrasts
    return stats_out


def print_key_stats(s):
    print("\n=== Key statistics: kappa_h=0 vs kappa_h=6 (paired over seeds) ===")
    for key, cls in s["classes"].items():
        for m in METRICS:
            d = cls[m]
            print("  %-32s %-10s kh0 %.6g | kh6 %.6g | kh0/kh6 %.3fx | kh6/kh0 %.3fx"
                  " | t=%.2f p=%.4g | wilcoxon p=%.3g | n=%d"
                  % (cls["label"], m, d["mean_kh0"], d["mean_kh6"],
                     d["ratio_kh0_over_kh6"], d["ratio_kh6_over_kh0"],
                     d["t_paired"], d["p_paired"], d["p_wilcoxon"], d["n_pairs"]))
    print("\n  Class contrasts (Welch t on per-seed log(kh0/kh6)):")
    for k, d in s["class_contrasts_log_ratio_kh0_over_kh6"].items():
        print("    %-28s t=%.2f p=%.3g" % (k, d["welch_t"], d["p"]))


def check_equity_matches_headline(s):
    eq = s["classes"]["equity"]
    v = eq["volatility"]["ratio_kh0_over_kh6"]
    tm = eq["tmfi"]["ratio_kh0_over_kh6"]
    print("\n  Equity = canonical headline check: vol %.3fx (paper 1.310x), "
          "t=%.2f (paper 5.57), TMFI %.2fx (paper 14.25x)"
          % (v, eq["volatility"]["t_paired"], tm))
    if abs(v - 1.310) > 0.005 or abs(tm - 14.25) > 0.05:
        print("  WARNING: equity class does not reproduce the headline numbers.")


def summarise(rows, metric, robust=False):
    """Per-kh centre and band: mean +- 1 sd, or (robust) median and IQR."""
    khs = sorted(set(r["kh"] for r in rows))
    mid, lo, hi = [], [], []
    for kh in khs:
        vals = np.array([r[metric] for r in rows if r["kh"] == kh])
        vals = vals[np.isfinite(vals)]
        if robust:
            q25, q50, q75 = np.percentile(vals, [25, 50, 75])
            mid.append(q50)
            lo.append(q25)
            hi.append(q75)
        else:
            m, sd = vals.mean(), vals.std()
            mid.append(m)
            lo.append(m - sd)
            hi.append(m + sd)
    return np.array(khs), np.array(mid), np.array(lo), np.array(hi)


def make_figure(all_results):
    # Printed at \linewidth (about 5.4 in), so sizes print at about 0.54x:
    # 11 pt ticks print near 6 pt.
    plt.rcParams.update({
        "font.family": "serif",
        "font.size": 12,
        "axes.titlesize": 12,
        "axes.labelsize": 12,
        "xtick.labelsize": 11,
        "ytick.labelsize": 11,
        "legend.fontsize": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.6))
    # Volatility: mean +- 1 sd (as in Figure 1). TMFI and TL are on log axes as
    # median and interquartile range: TL is heavy-tailed (runs with |ACF_1| near 0
    # give TL > 1e6) and one FX run has TMFI = 0 at kh = 6 (lambda2 = 0).
    panels = [
        ("volatility", r"$\sigma_r$ (mean $\pm$ sd)", "Volatility", False),
        ("tmfi", "TMFI (median, IQR)", "TMFI", True),
        ("tl", "TL (median, IQR)", "Temporal Liquidity", True),
    ]
    handles = []
    for ax, (metric, ylabel, title, logy) in zip(axes, panels):
        for key, cfg in ASSET_CLASSES.items():
            khs, mid, lo, hi = summarise(all_results[key], metric, robust=logy)
            h, = ax.plot(khs, mid, color=cfg["color"], linewidth=1.8, label=cfg["label"])
            if metric == "volatility":
                handles.append(h)
            ax.fill_between(khs, lo, hi, color=cfg["color"], alpha=0.15, linewidth=0)
        if logy:
            ax.set_yscale("log")
        if metric == "tmfi":
            # FX runs with a disconnected network (lambda2 = 0) have TMFI ~ 0
            # and fall below this limit (see results/asset_class_key_stats.json).
            ax.set_ylim(1e-6, 1e-3)
        ax.set_xlabel(r"Homophily $\kappa_h$")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.set_xlim(0, 6)
        ax.set_xticks([0, 2, 4, 6])
        ax.grid(True, alpha=0.3)
    axes[0].ticklabel_format(axis="y", style="sci", scilimits=(-3, -3))
    fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 1.07))
    plt.tight_layout()
    FIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(FIG_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("Saved: %s" % FIG_PATH.relative_to(HERE))
    if OVERLEAF_FIG.parent.is_dir():
        shutil.copyfile(FIG_PATH, OVERLEAF_FIG)
        print("Copied to: %s" % OVERLEAF_FIG.relative_to(HERE))


def main():
    plot_only = "--plot-only" in sys.argv[1:]
    if plot_only:
        with open(RESULTS_JSON) as f:
            all_results = json.load(f)["results"]
    else:
        print("Asset-class sweep, canonical model: 3 classes x %d kappa_h x %d seeds "
              "(seeds %d..%d) = %d runs"
              % (len(KH_VALUES), len(SEEDS), SEEDS[0], SEEDS[-1],
                 3 * len(KH_VALUES) * len(SEEDS)))
        all_results = run_asset_sweep()
        payload = {
            "model": "cme_canonical.simulate_one_run (canonical parameters)",
            "varied": "cme_canonical.TYPE_COUNTS per asset class",
            "type_counts": {k: list(v["counts"]) for k, v in ASSET_CLASSES.items()},
            "kh_values": [float(k) for k in KH_VALUES],
            "seeds": SEEDS,
            "results": all_results,
        }
        with open(RESULTS_JSON, "w") as f:
            json.dump(payload, f, indent=1)
        print("Saved: %s" % RESULTS_JSON.name)

    s = key_stats(all_results)
    STATS_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(STATS_JSON, "w") as f:
        json.dump(s, f, indent=2)
    print("Saved: %s" % STATS_JSON.relative_to(HERE))
    print_key_stats(s)
    check_equity_matches_headline(s)
    make_figure(all_results)
    print("\nDone.")


if __name__ == "__main__":
    main()
