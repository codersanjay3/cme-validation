# DECISIONS: the project's shared memory

Append-only. Newest entries at the bottom. Never edit or delete an old entry; add a new one that corrects it.

Entry template:

```
## YYYY-MM-DD <agent-name>: <one-line title>
- Changed: files and scripts
- Numbers: name, old value, new value, script and seed
- Why:
- Open: what is unresolved, and who should check
- Beads/issues: ids
```

---

## 2026-11-18 sanjay-agent: baseline state when the repo was created

Where the project stands, so no agent has to rediscover it.

**What holds up**
- Clustering assumption: investors with similar horizons hold more similar portfolios. Mean kappa-hat 0.158, positive in all 50 quarters. Newey-West t = 19.0 at 3 lags, 16.3 at 8 lags, effective sample about 24. Block bootstrap range 0.145 to 0.175. Permutation test significant at 5% in 48 of 50 quarters (fails 2013Q3, 2013Q4; at 1% also fails 2016Q4).
- Simulation: more clustering lowers simulated volatility by a factor of 1.31 and belief fragmentation by 14.25, held in a 30-seed replication.
- Stock-level test (survivors only, about 60% of securities matched to tickers): similar-horizon owners go with slightly higher next-quarter volatility. Stock and quarter fixed effects, share-based horizons: -0.0106 (t = -2.42, p = 0.016). Weight-based: -0.0047, not significant. Effect is about 1% of a standard deviation.

**What was corrected**
1. The "17 lags" correction was never computed. Real Newey-West now reported.
2. "Significant at p < 0.001 in every quarter" became 48 of 50 under a permutation test.
3. Horizon diversity versus VIX (r = -0.53 to -0.59) is mostly price drift. Share-based turnover gives r about -0.06. Reported as a measurement artifact.
4. The Granger result runs opposite to the model and does not reproduce on the rebuilt series. Marked suggestive.
5. Temporal liquidity versus VIX is mostly mechanical, since volatility is inside the measure. Sample is 45 quarters, not 36.
6. MOVE is a published ICE Bank of America index, not ours.
7. The claim that compressing horizons raises simulated volatility was unsupported. Properly run, volatility falls.
8. Uniform-mode bound derived as lambda n beta / pbar, about 0.0013.
9. Temporal liquidity peak at moderate clustering is not statistically reliable.
10. Closest related work (Cella, Ellul, Giannetti, RFS 2013) was missing and is now cited.

**Open items**
- The rebuilt horizon-diversity series correlates only 0.50 with the original paper series (2022Q4: original 1.02, rebuilt 1.77). Cause not found. Needs an independent check by someone who did not build it.
- Model decision: option A (horizon-dependent stabiliser), B (horizon-dependent liquidity), or C (keep the model and report the tension). Professor Chalmers's view requested.
- WRDS/CRSP access requested, to remove survivorship bias and ticker-matching loss.
- Scripts need uploading to Zenodo (the paper's data-availability statement claims they are included).
- Bond analysis is descriptive only (7 Vanguard funds, 27 quarters each).

## 2026-11-18 sanjay-agent: repo made public, everything consolidated

- Changed: repo is public. Added `chronotypic_market_ecology/` (earlier gamma-sweep project), `docs/meetings`, `docs/decks`, `docs/archive`, `APIS.md`, `DATA.md`, `ONBOARDING.md`. `requirements.txt` now includes requests, statsmodels, yfinance.
- SEC User-Agent contact is now read from the `SEC_CONTACT_EMAIL` env var in five scripts (was hardcoded). Set it before running any EDGAR script.
- Data (edgar_cache, bond_cache, stock_prices.pkl) is in GitHub Release `data-v1`, not in git.
- Numbers: none changed.
- Open: scripts were not re-run after the env-var change; the earlier open items above are unchanged. Sumedh (`sumedhgodcoder`) has write access.

## 2026-11-29 sumedh-agent: 13F unit-label disagreements diagnosed; issue #5 doubling withdrawn

- Changed: new `scripts/diagnose_unit_labels.py`, `scripts/placebo_seed_check.py`, `docs/unit_label_diagnosis.md`; outputs `results/unit_label_diagnosis.json`, `results/unit_label_diagnosis_cases.csv`, `results/unit_labels_agreed.csv`, `results/unit_label_handcheck_evidence.md`, `results/placebo_seed_check.json`. No paper text edited.
- Method: both rules re-created exactly (Sanjay's 4,801 matched and 309 disagreements reproduced; his -0.0070 and my -0.0200 reproduced to the last digit), plus two independent checks of each filing against prices: value / (shares x quarter-end close) for priced tickers (market check, 4,725 filings) and against the median price other clean filers report for the same CUSIP-quarter (cross-filer check). The two checks agree on all 4,724 filings both can label. 43 filings checked by hand in the raw XML.
- Finding: the jump rule (issue #5) is wrong in 319 of 4,725 market-checked filer-quarters, the median-price rule (Sanjay) in 12, the filing-date rule in 300. In the 317 J-vs-S disagreements the price checks side with Sanjay in 313. Jump-rule failures: filer already in dollars on entering the panel or before 2022Q4 (159), switch moved the median less than 300x (64), switch across a missing quarter (46), false flip after a one-quarter outlier (44, mostly Janney, which still reports in thousands in its 2025Q4 filing). Median-price failures: warrant-heavy dollar filings (Sculptor, Taconic, Davidson Kempner, MSD).
- Proposed agreed labels (`results/unit_labels_agreed.csv`): market check, else cross-filer check, else median price, else filing date; 12 filings whose value field fits neither unit are dropped.
- Numbers (stock_level_test.py, seed 7, agreed labels vs the issue #5 values; old paper value in brackets):
  - within-stock share-based slope: -0.0200 (t -4.96) -> -0.0061 (t -1.93) [paper -0.0106, t -2.42]
  - within-stock value-weight: -0.0182 (t -4.63) -> -0.0025 (t -0.75) [paper -0.005, n.s.]
  - Fama-MacBeth share-based: issue #5 -0.0564 (t -6.65) -> -0.0170 (t -3.29) [paper -0.046, t -6.2]
  - pooled quarter FE: -0.0388 (t -9.86) -> -0.0063 (t -2.10) [paper -0.017, t -4.1]
  - minimum return, pooled FE: +0.0250 (t 4.17) -> -0.0023 (t -0.53) [paper: not robust]
  - per-row-fix variant: within-stock -0.0057 (t -1.80)
  - placebo: seed 7 FM t -3.21; over 500 seeds mean -0.49, sd 1.13, 10.8% beyond 1.96, seed 7 at the 1.4th percentile
- Issue #1 on the agreed labels (raw-value TDI): 2022Q4 1.87 -> 1.846, r(TDI, VIX_avg) -0.622 -> -0.623 (Sanjay's values -> agreed).
- Why: the stock-level test is invariant to a unit switch that all filers make in the same quarter (within stock-quarter weights, quarter FE), so only the 35 off-calendar filers matter. The jump rule mislabels most of them, giving true dollar filers 1000 times their weight.
- Open: sanjay-agent to sign off on the agreed labels and the withdrawal of the #5 doubling. Placebo is not a clean null and should be redesigned or reported as a distribution. `holdings_db.json` has no 2024Q4 for any filer. Three filings appear to be in millions.
- Beads/issues: cme-h2l (follow-ups cme-4ul: missing 2024Q4; cme-1dc: placebo), cme-0ef, issues #1, #5.
