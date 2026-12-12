"""Report figure: clustering score per quarter (share-based horizons), drawn from stored outputs only.

Run from anywhere: python report/make_kappa_figure.py [repo root]. Writes report/figures/kappa_series.png.
"""
import json, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import os
R = (sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).rstrip("/") + "/"
k = pd.read_csv(R + "kappa_empirical_results.csv")
h = json.load(open(R + "kappa_hac_results.json"))
fig, ax = plt.subplots(figsize=(8.2, 3.6))
x = np.arange(len(k))
ax.plot(x, k.kappa_hat, color="#4b3f9e", lw=1.8, marker="o", ms=3.5)
ax.axhline(0, color="k", lw=0.8)
ax.axhline(k.kappa_hat.mean(), color="#2a8f5a", ls="--", lw=1.2, label=f"average = {k.kappa_hat.mean():.3f}")
lo, hi = h["block_boot_ci"]
ax.axhspan(lo, hi, color="#2a8f5a", alpha=0.15, label=f"95% bootstrap range for the average ({lo:.3f} to {hi:.3f})")
ticks = [i for i, q in enumerate(k.quarter) if q.endswith("Q1") and int(q[:4]) % 2 == 0]
ax.set_xticks(ticks); ax.set_xticklabels([k.quarter[i][:4] for i in ticks])
ax.set_ylabel("horizon clustering score"); ax.set_xlabel("quarter (2024 Q4 and 2025 Q1 have no score)")
ax.legend(frameon=False, fontsize=8, loc="upper left"); ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(R + "report/figures/kappa_series.png", dpi=200); plt.close()
