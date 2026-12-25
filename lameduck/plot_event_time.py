"""
plot_event_time.py: the event-time path asked for in PREREGISTRATION.md section 8 (F2),
drawn from the committed results/lameduck_estimate.json. It re-estimates nothing.

Run from the repo root: python lameduck/plot_event_time.py
Output: results/lameduck_event_time.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def path_points(coef):
    """(x position, tick label, b, lo, hi) for each report, with the reference report at 0."""
    pts = [(-4, "pre -4\n(ref)", 0.0, 0.0, 0.0)]
    for k in (3, 2, 1):
        c = coef[f"lead-{k}"]
        pts.append((-k, f"pre -{k}", c["b"], *c["ci95"]))
    x = 0
    for j in range(10):
        c = coef.get(f"lame_{j}")
        if c is None:
            break
        pts.append((x, f"lame {j}", c["b"], *c["ci95"]))
        x += 1
    x += 0.5
    for j in range(1, 10):
        c = coef.get(f"post_{j}")
        if c is None:
            break
        pts.append((x, f"post {j}", c["b"], *c["ci95"]))
        x += 1
    return pts


def main():
    o = json.loads((ROOT / "results" / "lameduck_estimate.json").read_text())
    pts = path_points(o["event_time_path"]["coef"])
    xs, labels, b, lo, hi = zip(*pts)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.axhline(0, color="0.6", lw=0.8)
    ax.axhspan(-0.10, 0.10, color="0.92", zorder=0)
    ax.errorbar(xs, b, yerr=[[bi - l for bi, l in zip(b, lo)], [h - bi for bi, h in zip(b, hi)]],
                fmt="o", color="#2b5d8a", ecolor="#7fa3c4", capsize=3, ms=5)
    ax.axvline(-0.5, color="0.4", ls="--", lw=0.8)
    ax.text(-0.45, ax.get_ylim()[1] * 0.92, "announcement", fontsize=8, color="0.3")
    ax.set_xticks(xs)
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("log(turnover_min + 0.01), vs pre -4")
    m = o["main"]["coef"]["lame"]
    ax.set_title(f"Lame-duck event-time path (233 announcements). Pooled beta {m['b']:.3f}, "
                 f"95% CI [{m['ci95'][0]:.3f}, {m['ci95'][1]:.3f}]", fontsize=9)
    ax.text(0.01, 0.02, "Shaded: smallest effect of interest, +/-0.10. Bars: 95% CI, CR1 by trust. "
            "Late lame reports rest on few funds.", transform=ax.transAxes, fontsize=7, color="0.35")
    fig.tight_layout()
    fig.savefig(ROOT / "results" / "lameduck_event_time.png", dpi=150)


if __name__ == "__main__":
    main()
