"""
kappa_empirical.py — Empirical κ_h proxy from SEC 13-F co-holding patterns.

Method (Chalmers suggestion):
  For each quarter, measure the degree to which institutions with similar tau
  hold similar portfolios. If κ_h is high in reality, like-tau institutions
  should converge on similar holdings (temporal echo chambers forming).

  κ̂_h(t) = Pearson r between:
    - portfolio_similarity(i,j) = cosine similarity of weight vectors
    - tau_proximity(i,j)        = exp(-|log τ_i - log τ_j|)
  computed over all institution pairs (i,j) in quarter t.

  A positive and significant quarterly κ̂_h series means like-horizon
  institutions genuinely cluster together — the CME homophily mechanism
  exists in the data, not just the model.

Horizons (fixed Dec 2026, audit paper-empirical #4 and #6):
  tau_i is the share-based, split-rebased horizon on the agreed 13F unit labels
  (key "x" of edgar_cache/tau_by_inst_quarter_agreed.json, written by
  scripts/paper_drift_agreed.py: share changes valued at one price per CUSIP, so price
  drift cannot create turnover; splits rebased only when the filer's own price confirms
  them), clamped to [5, 2000] trading days as in the TDI and stock-level pipelines.
  That store pairs each quarter with the previous CALENDAR quarter, so 2025Q1 (no
  2024Q4 filings in the cache, bead cme-4ul) has no tau and drops out.
  Earlier versions used value-weight turnover from holdings_db.json, which mixes in
  price drift (CLAUDE.md rule), had no clamp, and paired each quarter with the previous
  AVAILABLE quarter (two-quarter turnover for 2025Q1). That value-weight measure, with
  prev_quarter() and the clamp, is kept as the robustness column kappa_hat_value_weight.
  Portfolio similarity still uses the holdings_db.json value weights of quarter t.

Output:
  - quarterly κ̂_h time series
  - Correlation of κ̂_h with VIX (does measured homophily predict volatility?)
  - Summary statistics printed and saved to kappa_empirical_results.csv
"""

import json, math, csv
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy import stats
import yfinance as yf

ROOT = Path(__file__).resolve().parent
CACHE_DIR = ROOT / "edgar_cache"
TAU_LO, TAU_HI = 5.0, 2000.0


# ─── load holdings database ──────────────────────────────────────────────────
print("Loading holdings database...")
with open(CACHE_DIR / "holdings_db.json") as f:
    db = json.load(f)

all_ciks   = list(db.keys())
all_qtrs   = sorted({q for cik_data in db.values() for q in cik_data.keys()})
print(f"  {len(all_ciks)} institutions, {len(all_qtrs)} quarters ({all_qtrs[0]}–{all_qtrs[-1]})")


# ─── helper functions ─────────────────────────────────────────────────────────
def portfolio_weights(holdings):
    """Return {cusip: weight} dict normalised to sum=1."""
    total = sum(h["value_k"] for h in holdings)
    if total == 0:
        return {}
    return {h["cusip"]: h["value_k"] / total for h in holdings}


def cosine_sim(w1, w2):
    """Cosine similarity between two sparse weight dicts."""
    common = set(w1) & set(w2)
    if not common:
        return 0.0
    dot   = sum(w1[c] * w2[c] for c in common)
    norm1 = math.sqrt(sum(v**2 for v in w1.values()))
    norm2 = math.sqrt(sum(v**2 for v in w2.values()))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)


def quarterly_turnover(cik, q_curr, q_prev):
    """Portfolio turnover between two quarters for one institution."""
    h_curr = db.get(cik, {}).get(q_curr)
    h_prev = db.get(cik, {}).get(q_prev)
    if not h_curr or not h_prev:
        return None
    w1 = portfolio_weights(h_prev)
    w2 = portfolio_weights(h_curr)
    all_cusips = set(w1) | set(w2)
    to = sum(abs(w1.get(c, 0) - w2.get(c, 0)) for c in all_cusips) / 2
    return to if to > 0.001 else None  # discard near-zero (inactive filers)


def prev_quarter(q):
    """Return the previous quarter string, e.g. '2023Q2' → '2023Q1'."""
    year, qn = int(q[:4]), int(q[5])
    if qn == 1:
        return f"{year-1}Q4"
    return f"{year}Q{qn-1}"


def clamp(t):
    return min(max(t, TAU_LO), TAU_HI)


# ─── step 1: tau per institution per quarter ─────────────────────────────────
# headline: share-based split-rebased tau on agreed unit labels (previous calendar quarter)
print("\nLoading share-based tau on agreed unit labels...")
store = json.load(open(CACHE_DIR / "tau_by_inst_quarter_agreed.json"))["x"]
tau_db = defaultdict(dict)   # tau_db[cik][quarter] = tau (trading days)
for q, byinst in store.items():
    for inst, t in byinst.items():
        cik = inst.lstrip("0")
        if cik in db and q in db[cik]:
            tau_db[cik][q] = clamp(t)

# robustness: value-weight tau from holdings_db, previous calendar quarter, clamped
tau_vw = defaultdict(dict)
for cik in all_ciks:
    for q in db[cik]:
        qp = prev_quarter(q)
        if qp not in db[cik]:
            continue
        to = quarterly_turnover(cik, q, qp)
        if to is not None:
            tau_vw[cik][q] = clamp(63.0 / to)

tau_counts = {q: sum(1 for cik in tau_db if q in tau_db[cik]) for q in all_qtrs}
qtrs_usable = [q for q in all_qtrs if tau_counts.get(q, 0) >= 10]
print(f"  {len(qtrs_usable)} quarters with ≥10 institutions having tau estimates")


def kappa_for(q, tdb):
    """Pearson and Spearman correlation of tau proximity with portfolio similarity in quarter q."""
    inst_list, weights = [], {}
    for cik in all_ciks:
        if q in tdb[cik] and q in db.get(cik, {}):
            w = portfolio_weights(db[cik][q])
            if w:
                inst_list.append(cik)
                weights[cik] = w
    n = len(inst_list)
    if n < 8:
        return None
    sim_vals, prox_vals = [], []
    for i in range(n):
        for j in range(i + 1, n):
            ci, cj = inst_list[i], inst_list[j]
            sim_vals.append(cosine_sim(weights[ci], weights[cj]))
            prox_vals.append(math.exp(-abs(math.log(tdb[ci][q] + 1) - math.log(tdb[cj][q] + 1))))
    if len(sim_vals) < 20:
        return None
    r, p = stats.pearsonr(prox_vals, sim_vals)
    rho, p_s = stats.spearmanr(prox_vals, sim_vals)
    return r, rho, p, p_s, n, len(sim_vals)


# ─── step 2: compute κ̂_h per quarter ────────────────────────────────────────
print("\nComputing quarterly κ̂_h (tau-proximity ↔ portfolio-similarity correlation)...")

kappa_results = []

for q in qtrs_usable:
    res = kappa_for(q, tau_db)
    if res is None:
        continue
    r, rho, p, p_s, n, npairs = res
    vw = kappa_for(q, tau_vw)
    kappa_results.append({
        "quarter": q,
        "kappa_hat": r,
        "kappa_spearman": rho,
        "p_pearson": p,
        "p_spearman": p_s,
        "n_institutions": n,
        "n_pairs": npairs,
        "kappa_hat_value_weight": vw[0] if vw else "",
        "n_institutions_value_weight": vw[4] if vw else "",
    })
    print(f"  {q}: n={n:3d}  κ̂={r:+.3f}  p={p:.3f}  ρ={rho:+.3f}  (value-weight κ̂={vw[0] if vw else float('nan'):+.3f})")


# ─── step 3: correlate κ̂_h with VIX ─────────────────────────────────────────
print("\nFetching VIX...")
vix = yf.download("^VIX", start="2012-01-01", end="2027-01-01",
                  interval="1mo", progress=False, auto_adjust=True)
vix_close = vix["Close"]
if hasattr(vix_close.columns, "__iter__"):
    vix_close = vix_close.iloc[:, 0]

vix_qtr = defaultdict(list)
for idx, val in vix_close.dropna().items():
    from datetime import datetime
    dt = idx.date() if hasattr(idx, "date") else datetime.strptime(str(idx)[:10], "%Y-%m-%d").date()
    q_str = f"{dt.year}Q{(dt.month-1)//3+1}"
    vix_qtr[q_str].append(float(val))

vix_qmean = {q: np.mean(v) for q, v in vix_qtr.items()}

# Merge κ̂ with VIX
kappa_vals, vix_vals, quarters_used = [], [], []
for row in kappa_results:
    vix_v = vix_qmean.get(row["quarter"])
    if vix_v:
        kappa_vals.append(row["kappa_hat"])
        vix_vals.append(vix_v)
        quarters_used.append(row["quarter"])

print(f"\nMatched quarters: {len(kappa_vals)}")

if len(kappa_vals) >= 8:
    r_kv, p_kv = stats.pearsonr(kappa_vals, vix_vals)
    rho_kv, p_s_kv = stats.spearmanr(kappa_vals, vix_vals)
    print(f"\nr(κ̂_h, VIX) = {r_kv:+.3f}  p = {p_kv:.4f}  n={len(kappa_vals)}")
    print(f"ρ(κ̂_h, VIX) = {rho_kv:+.3f}  p = {p_s_kv:.4f}  (Spearman)")

    # Forward lag: does κ̂(t) predict VIX(t+1)?
    r_lag, p_lag = stats.pearsonr(kappa_vals[:-1], vix_vals[1:])
    print(f"r(κ̂_h(t), VIX(t+1)) = {r_lag:+.3f}  p = {p_lag:.4f}  n={len(kappa_vals)-1}  [forward lag]")

# ─── step 4: is κ̂_h itself significant? (t-test vs 0) ─────────────────────
kappa_arr = np.array(kappa_vals)
t_stat, p_ttest = stats.ttest_1samp(kappa_arr, 0.0)
print(f"\nMean κ̂_h = {kappa_arr.mean():+.4f} ± {kappa_arr.std():.4f}")
print(f"  t-test vs 0: t = {t_stat:.3f}, p = {p_ttest:.4f}")
if p_ttest < 0.05:
    print("  => κ̂_h is significantly positive: like-tau institutions DO co-hold more than chance")
else:
    print("  => κ̂_h not significantly different from 0")

# ─── step 5: save results ────────────────────────────────────────────────────
out_path = ROOT / "kappa_empirical_results.csv"
with open(out_path, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=[
        "quarter", "kappa_hat", "kappa_spearman", "p_pearson", "p_spearman",
        "n_institutions", "n_pairs", "kappa_hat_value_weight", "n_institutions_value_weight", "VIX"
    ])
    writer.writeheader()
    vix_lookup = dict(zip(quarters_used, vix_vals))
    for row in kappa_results:
        row2 = dict(row)
        row2["VIX"] = vix_lookup.get(row["quarter"], "")
        writer.writerow(row2)

print(f"\nResults saved to {out_path}")
print("\n--- Interpretation ---")
print("κ̂_h > 0 means: institutions with similar tau tend to hold similar stocks")
print("    (temporal echo chambers exist in real data)")
print("r(κ̂_h, VIX) > 0 means: quarters with higher observed homophily have higher vol")
print("    (CME long-run destabilising channel confirmed empirically)")
