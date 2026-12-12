#!/usr/bin/env python3
"""
outlier_sensitivity.py: assess the influence of 2022 Q4 on the TDI-VIX correlation.

Loads empirical_tdi_results.csv (produced by empirical_tdi.py), keeps the paper's sample
(quarters with n_institutions >= 50, which drops the 2013Q2 stub with 9 filers), and computes:
  1. Pearson r(TDI, VIX) over all kept quarters (n = 45)
  2. Pearson r(TDI, VIX) with 2022 Q4 excluded (n = 44)
"""

from pathlib import Path

import pandas as pd
from scipy import stats

CSV_PATH = Path(__file__).resolve().parent / "empirical_tdi_results.csv"

df = pd.read_csv(CSV_PATH)
n_raw = len(df)
# Same sample filter as the main paper (causal_identification.py, empirical_tl.py,
# scripts/paper_tdi_agreed.py): drop quarters with fewer than 50 institutions.
df = df[df["n_institutions"] >= 50].dropna(subset=["TDI", "VIX_avg"]).copy()
print(f"Loaded {n_raw} quarters from {CSV_PATH.name}; "
      f"{len(df)} kept with n_institutions >= 50")

# Full-sample correlation
r_full, p_full = stats.pearsonr(df["TDI"], df["VIX_avg"])
n_full = len(df)
print(f"\nFull sample (n={n_full}):")
print(f"  r(TDI, VIX) = {r_full:.3f}  (p = {p_full:.4f})")

# Exclude 2022 Q4
mask = ~((df["year"] == 2022) & (df["quarter"] == 4))
df_excl = df[mask]
r_excl, p_excl = stats.pearsonr(df_excl["TDI"], df_excl["VIX_avg"])
n_excl = len(df_excl)
print(f"\nExcluding 2022 Q4 (n={n_excl}):")
print(f"  r(TDI, VIX) = {r_excl:.3f}  (p = {p_excl:.4f})")

print(f"\nChange in r: {r_full:.3f} -> {r_excl:.3f}  (delta = {r_excl - r_full:+.3f})")
