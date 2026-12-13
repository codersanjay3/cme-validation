# Reproduction Guide: Chronotypic Market Ecology

Subramanian & Seetharaman (2026). Tested on Python 3.11+, macOS/Linux.

## Setup

```bash
pip install -r requirements.txt
# run everything from the repository root
```

## Simulation: paper numbers and the scripts that produce them

All simulation scripts run from the repository root with `python -I` unless noted, and use
fixed numpy seeds (`default_rng(seed)`), seeds 0-29 unless noted. Model: `cme_canonical.py`.

```bash
python -I verify_numbers.py                  # ~2 min: kappa_h 0 vs 6, 30 seeds
python -I cme_canonical.py --figures         # ~2 min: figures/fig2a, fig5, fig6a, fig6b (paper Figs 1-3) + fig1a, fig1b, fig2b, fig3, fig4a
python -I cme_canonical.py --full-sweep      # 25 x 30 sweep -> results/full_sweep_25x30.json (= full_sweep_results_v3.json to 1e-12)
python -I cme_canonical.py                   # E2 TDI check, the 25 x 30 sweep report, adaptation table, gamma=0 sweep
python -I scripts/sim_paper_numbers.py > results/sim_paper_numbers.log   # ~3 min -> results/sim_paper_numbers.json
python -I robustness_n.py > results/robustness_n.log
python sim_concentration_check.py > sim_concentration_check.log          # needs the repo dir on sys.path (no -I)
python -I asset_class_sweep.py                                            # canonical model, 3 mixes x 25 kappa x 30 seeds -> asset_class_results.json, results/asset_class_key_stats.json
```

Expected `--figures` output (abridged):
```
Saved fig1a.png  ∆TDI(κ_h=0)=-1.074  ∆TDI(κ_h=6)=-0.306
Saved fig2a.png  vol reduction 1.3104×
Saved fig2b.png  ratio=0.763  t=5.57
Saved fig5.png  TMFI ratio at κ_h=6: 14.2469×
Saved fig6a.png  ∆TDI range [-1.074, -0.246]
Saved fig6b.png  TL median/IQR; Kruskal-Wallis on log TL: H=8.86, p=0.354; argmax mean TL=5, argmax median TL=5
```

| Paper number | Script | Seeds | Current output |
|---|---|---|---|
| Volatility falls 1.310x (kappa_h 0 vs 6) | `verify_numbers.py`; also `cme_canonical.py` main / `--full-sweep` | 0-29 | 1.3104x |
| Paired t = 5.57, p = 5.22e-6 | same | 0-29 | t = 5.569, p = 5.22e-06 |
| TMFI falls 14.25x | same | 0-29 | 14.2469x |
| Normalised vol 0.763, TMFI 0.070 | `cme_canonical.py` main | 0-29 | 0.7631, 0.0702 |
| Assortativity -0.02 / +0.953 | `cme_canonical.py` main | 0-29 | -0.0197 / +0.9529 |
| Gap narrows at gamma = 0 | `cme_canonical.py` main | 0-9 | 1.3509x -> 1.0354x |
| Mean TDI 2.43 (K = 16, ln) | `cme_canonical.py` main (E2) | 0-49 | 2.4355 ± 0.0568 |
| ∆TDI -0.740 / -0.295 / -0.306 (kappa_h 0.5 / 3 / 6), full grid | `cme_canonical.py --figures`, `scripts/sim_paper_numbers.py` | 0-29 | -1.074, -0.740, -0.433, -0.326, -0.246, -0.295, -0.307, -0.314, -0.306 (kappa_h 0..6) |
| TL shows no dependence on kappa_h | `scripts/sim_paper_numbers.py`, `cme_canonical.py --figures` | 0-29 | Kruskal-Wallis on log TL: H = 8.86, p = 0.354 (9 values); H = 15.66, p = 0.900 (25 values); quadratic p = 0.73 |
| HFT shift ~12 per cycle, neighbour tau ~206 | `scripts/sim_paper_numbers.py` | 0-29 | 12.24 (first cycle), 206.3 |
| Robustness n = 80 / 160 / 320 | `robustness_n.py` | 0-9, Welch t | vol ratio 1.315 / 1.302 / 1.338x; t 11.43 / 5.62 / 3.09; p 1.7e-09 / 4.1e-05 / 8.6e-03; lambda2 0.656 / 0.629 / 0.617; TDI 2.4426 / 2.4635 / 2.4764 |
| Concentration: TDI 2.52 -> 2.01; model makes no dispersion prediction | `sim_concentration_check.py` | 0-24 | Welch p = 0.0093 (kappa_h 0.5), 0.13 (kappa_h 2); r(TDI, vol) +0.207 (p 0.021), +0.169 (p 0.059); r(sd log tau, vol) +0.04 (p 0.68), +0.00 (p 0.99) |
| Asset-class mixes (bond / equity / FX) | `asset_class_sweep.py` | 0-29, paired | vol 1.197x / 1.310x / 1.434x; TMFI 17.58x / 14.25x / 60.9x; TL p 0.32 / 1.00 / 0.45 (`results/asset_class_key_stats.json`) |

## Random seeds

Every simulation uses `numpy.random.default_rng(seed)`. Main sweep, figures, adaptation and
asset-class sweep: seeds 0-29. gamma = 0 sweep and `robustness_n.py`: seeds 0-9. E2 TDI
check: seeds 0-49. `sim_concentration_check.py`: seeds 0-24. The TL figure in the paper
(Fig. 3) uses seeds 0-29; `tl_sweep_v2.py` (50 seeds) is older and not used by the paper.
Empirical bootstraps: drift check seed 20261210, kappa tests seed 20261027, stock-level
placebo seed 7 (and seeds 0-499 in `scripts/placebo_seed_check.py`).

## Empirical validation (SEC 13F)

`empirical_tdi.py` builds the original holdings cache (needs EDGAR access and
`SEC_CONTACT_EMAIL`; see APIS.md). The paper's 13F numbers are then produced offline from
that cache by the scripts in the "agreed 13F unit labels" section below; for example
`scripts/paper_tdi_agreed.py` gives the TDI-VIX correlation r = -0.608 (n = 45), and
`outlier_sensitivity.py` (via `scripts/rerun_tdi_consumers.py agreed`) gives -0.608 (n = 45)
and -0.617 (n = 44) with the 50-filer floor.

## File index

| File | Purpose |
|------|---------|
| `cme_canonical.py` | Canonical simulation: paper Figures 1-3 and headline statistics |
| `verify_numbers.py` | 30-seed check of the headline simulation ratios |
| `scripts/sim_paper_numbers.py` | Adaptation table, TL test, HFT shift (stored in `results/sim_paper_numbers.json`) |
| `full_sweep_results_v3.json` | The 25 x 30 kappa_h sweep (regenerate with `cme_canonical.py --full-sweep`) |
| `robustness_n.py` | n = 160/320 robustness checks |
| `sim_concentration_check.py` | Concentration sweep: TDI and horizon dispersion vs volatility |
| `asset_class_sweep.py` | Bond-, equity- and FX-like investor mixes on the canonical model (Fig. 4) |
| `empirical_tdi.py` | EDGAR 13F holdings cache (every quarter from 2013 on) and baseline TDI (2013Q1 to 2024Q3 only; the window was enforced on 2026-12-13, bead cme-4ul, and gives the same 46 quarters as `empirical_tdi_results.csv`) |
| `tl_sweep_v2.py` | Older extended TL sweep (50 seeds), not used by the paper |
| `fix_e5.py` | Older concentration sensitivity, not used by the paper |
| `figures/` | All generated PNG figures |

## Added analyses (Oct 2026)

| File | Purpose | Output |
|------|---------|--------|
| `kappa_hac_tests.py` | Newey-West at several lags, lag-selection rules, block bootstrap, within-quarter permutation test for kappa-hat (revised Dec 2026, see below) | `kappa_hac_results.json` |
| `price_adjusted_tdi.py` | TDI from value-weight vs share-based turnover on the as-stored units (old split rule); VIX correlation and Granger tests. The paper uses `scripts/paper_drift_agreed.py` instead. The stored CSV predates the 2024Q4 fetch; a rerun now also writes 2024Q4 and 2025Q1 rows (quarters up to 2024Q3 are unchanged), and `paper_drift_agreed.py` still reproduces the stored series exactly | `price_adjusted_tdi_results.csv`, `tau_by_inst_quarter.json` |
| `make_drift_figure.py` | Price-drift figure | `figures/drift_check.png` |
| `bond_discover.py`, `bond_by_type.py` | Vanguard bond funds by credit type, par-based behavioural tau vs MOVE | `bond_by_type_results.json` |
| `map_cusips.py`, `stock_prices.py` | CUSIP to ticker (OpenFIGI), daily prices (Yahoo Finance), quarterly outcomes | `cusip_ticker.json`, `stock_quarter_outcomes.csv` |
| `stock_level_test.py` | Holder-horizon dispersion vs next-quarter volatility (Fama-MacBeth, fixed effects, placebo) | `stock_level_results.json` |
| `worked_example.py` | Prints two-institution worked example for slides | stdout |

Order: `empirical_tdi.py` (holdings cache) -> `price_adjusted_tdi.py` -> `map_cusips.py` -> `stock_prices.py` -> `stock_level_test.py`.
Compile the paper locally with `tectonic cme_frl_submission.tex`.

## Paper numbers on the agreed 13F unit labels (Dec 2026)

The paper uses the agreed unit labels (`results/unit_labels_agreed.csv`, issues #1 and #5), extended to every cached filing by `results/unit_labels_supplement.csv`. Accessions are mapped to report quarters from both the "recent" block and the older paged EDGAR submissions files (`edgar_cache/submissions/CIK..-submissions-NNN.json`); the as-stored reproduction uses the "recent" block only, as `price_adjusted_tdi.py` did. `paper_tdi_agreed.py` and `paper_drift_agreed.py` first reproduce the old stored numbers with the as-stored units, then report the corrected ones; `rerun_tdi_consumers.py as_stored` does the same for the TDI consumers. Run from the repo root with `edgar_cache/`, `stock_prices.pkl` and `cusip_ticker.json` in place.

| File | Purpose | Output |
|------|---------|--------|
| `scripts/fetch_13f_2024q4.py` | Downloads the 140 original 13F-HR filings for 2024Q4 that `empirical_tdi.py` skipped (its end filter dropped exactly 2024Q4; bead cme-4ul); needs `SEC_CONTACT_EMAIL`, about 280 EDGAR requests, cached files are not refetched | `edgar_cache/filings/` (gitignored), `results/fetch_13f_2024q4.csv` |
| `scripts/add_2024q4_to_holdings_db.py` | Adds those filings to `holdings_db.json` with `empirical_tdi.parse_holdings_xml` (no downloads; refuses if 2024Q4 is already there) | `edgar_cache/holdings_db.json`, `results/holdings_db_2024q4.json` |
| `scripts/diagnose_unit_labels.py` | Agreed per-filer-quarter unit labels | `results/unit_labels_agreed.csv`, `results/unit_label_diagnosis.json` |
| `scripts/supplement_unit_labels.py` | Same price checks for cached filings with no agreed label | `results/unit_labels_supplement.csv`, `.json` |
| `scripts/placebo_seed_check.py [N]` | Placebo t over seeds 0..N-1 (default 500) plus seed 7, agreed labels and horizons; Fama-MacBeth, pooled quarter-FE and stock and quarter FE on the same shuffles (about 25 min) | `results/placebo_seed_check.json` |
| `scripts/paper_stock_level_numbers.py` | Stock-level paragraph (seed 7); asserts the placebo file is on the same labels and horizons | `results/paper_stock_level_numbers.json` |
| `kappa_empirical.py` | kappa-hat series on agreed-unit share-based horizons (clamped to [5, 2000], previous calendar quarter); fetches VIX from Yahoo Finance | `kappa_empirical_results.csv` |
| `kappa_hac_tests.py` | Newey-West, bootstrap, permutation, r(kappa, VIX); seed 20261027 | `kappa_hac_results.json` |
| `scripts/paper_tdi_agreed.py` | TDI series and TDI-VIX statistics | `results/paper_tdi_agreed.json`, `results/empirical_tdi_results_agreed.csv` |
| `scripts/rerun_tdi_consumers.py agreed` | Granger, IV, controls, outlier sensitivity (50-filer floor) and empirical TL with its ACF decomposition on the agreed series (`as_stored` reproduces the old ones; `--decomposition-only` reruns only the TL decomposition) | `results/tdi_agreed/`, `results/tdi_as_stored/` |
| `empirical_figures.py` | TDI validation figure | `figures/empirical_tdi_validation.png` |
| `scripts/paper_drift_agreed.py` | Price-drift check, block bootstrap (seed 20261210); also writes agreed-unit horizons with the price-confirmed split rule | `results/paper_drift_agreed.json`, `.csv`, `edgar_cache/tau_by_inst_quarter_agreed.json` |
| `make_drift_figure.py` | Price-drift figure from the agreed series | `figures/drift_check.png` |
| `scripts/check_tex.py` | Static checks of the paper source (figures, refs, citations, environments, braces, highlight length) | stdout, exit code |
| `scripts/build_overleaf.py` | Rebuild `overleaf_upload/` (runs `check_tex.py` first) | `overleaf_upload/` |

Order: (`fetch_13f_2024q4.py` -> `add_2024q4_to_holdings_db.py`, once) -> `diagnose_unit_labels.py` -> `supplement_unit_labels.py` -> `paper_drift_agreed.py` -> (`make_drift_figure.py`; `placebo_seed_check.py` -> `paper_stock_level_numbers.py`; `kappa_empirical.py` -> `kappa_hac_tests.py`); `paper_tdi_agreed.py` -> `rerun_tdi_consumers.py agreed` -> `empirical_figures.py`; then `build_overleaf.py`.
