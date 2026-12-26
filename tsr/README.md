# Tailored shareholder reports: count gates for idea 1

Idea 1 of `docs/novelty-audit/ideas-round3-2026-12-08.md` asks whether the SEC's tailored
shareholder report rule changed fund flows and portfolios. The rule had a compliance date of
2024-07-24, and it made every fund compare its return with a broad-based market index.
Before any pre-registration, four count gates must pass. Gate 1 (cohort sizes) is in
`ideas3/counts.py` (on ETF-named exclusion only); this folder runs gates 2 to 4, removes the
ETFs whose names lack the word ETF, and rechecks gate 1 on what is left.

| Script | What it does | Output |
|---|---|---|
| `fetch.py` | For each of the 4,617 non-ETF-named equity series, finds the N-CSR with its first annual report under the rule and parses the Inline XBRL index rows | `tsr_cache/` (gitignored) |
| `gates.py` | ETF flag from share-class tickers, gate 1 recheck, gates 2 to 4 from the cached index rows and filing dates (no network) | `results/tsr_gates.json`, `results/tsr_etf_flags.csv` |
| `test_fetch.py` | Synthetic checks of the parser, the header tickers, the ETF flag and the class rule (no network) | stdout |
| `fetch.py --etf` | Same for the 1,367 ETF-named equity series (falsification F4) | `tsr_cache/targets_etf.csv`, `tsr_cache/ix_etf/` |
| `fetch.py --extras` | Adds line-graph index values and prior semiannual flags to each cached report (the per-series semiannual field, added 2026-12-10, has not been fetched yet) | `tsr_cache/ix/` |
| `check_semiannual.py` | Whether semiannual reports carry the comparison (37 filings, counts only) | `results/tsr_semiannual_check.json` |
| `flows.py` | Monthly flow panel with the pre-registered data rules, and a whole-panel check with no event alignment | `tsr_cache/flows.parquet`, `results/tsr_flow_panel_check.json` |
| `power.py` | Minimum detectable beta for `docs/tsr/PREREGISTRATION.md` section 11 | `results/tsr_power.json` |
| `coverage.py` | Placebo line-graph coverage (both values from one graph) and semiannual exposure counts and timing | `results/tsr_coverage.json` |
| `estimate.py` | Pre-registered estimates: `sample` counts the sample by exclusion reason (no flow read); `size` runs the blind size check; `real --prereg <commit>` refuses unless the strict sign-off guard passes (see its docstring) | `results/tsr_sample.json`, `results/tsr_size_check.json`, `results/tsr_estimate.json`, `figures/tsr_leads.png` |
| `test_estimate.py` | Synthetic panels with a known beta, null, pre-trend, placebo, every robustness estimate, the verdict order, size, and the sign-off guard on a temporary git repo (about 15 s) | stdout |

Run from the repo root, in this order. `fetch.py` and `check_semiannual.py` need
`SEC_CONTACT_EMAIL` (see `APIS.md`; about 6 SEC requests a second, resumable); `fetch.py`
creates `tsr_cache/` on a fresh clone and needs the N-PORT data set zips in `nport_cache/`
(see `DATA.md`). `flows.py` needs `nport_panel_data/reports.parquet` (the N-PORT panel; see
`DATA.md`). The other steps read the cache only.

```bash
python tsr/test_fetch.py            # no network
python tsr/fetch.py                 # network
python tsr/gates.py                 # writes results/tsr_gates.json, results/tsr_etf_flags.csv
python tsr/fetch.py --extras        # network: line graphs, prior semiannual reports
python tsr/check_semiannual.py      # network: 37 semiannual filings
python tsr/flows.py                 # tsr_cache/flows.parquet, results/tsr_flow_panel_check.json
python tsr/coverage.py              # results/tsr_coverage.json
python tsr/power.py                 # results/tsr_power.json (needs flows.parquet)
python tsr/test_estimate.py         # synthetic, no real data
python tsr/estimate.py sample       # results/tsr_sample.json
python tsr/estimate.py size         # results/tsr_size_check.json (seed 20261209)
```
`python tsr/estimate.py real --prereg <commit>` is the one real run; it must not be run
before the pre-registration is BINDING (the guard refuses).

## Blindness

The study's outcomes are fund flows, and the fund's own holdings and returns. This folder
keeps none of them.
- `fetch.py` skips every fact whose context has `oef:ClassAxis` (the fund's own
  figures) and does not store the HTML.
- What it keeps: filing date, report period, series and class ids from the filing
  header, and index rows (broad or additional, the name shown, period, return).
- Index returns are public market data.

The gate rules are in the docstring of `gates.py`, fixed before the counts were looked at.
The ETF flag and the class rule were added on 2026-12-10, after an audit, before any
outcome was read (`DECISIONS.md`).

## Result (2026-12-09, recomputed 2026-12-10 after the ETF flag): gates 1 to 4 pass

From `results/tsr_gates.json`:
- **ETF flag:** 222 of the 4,617 non-ETF-named series are ETFs after all
  (`results/tsr_etf_flags.csv`): 217 have a share class with an exchange-style ticker (1 to 4
  letters; 53 of them are Vanguard index funds with an ETF share class), and 5 have no ticker
  but sit in an ETF-only trust (WisdomTree, FlexShares). 132 of the 222 are active by the
  name screen (Select Sector SPDRs, ProShares, WisdomTree, First Trust AlphaDEX and others).
  The universe is the other 4,394 series (one row of `targets.csv` has no series id and is
  dropped).
- **Gate 1 recheck:** 6 non-December FYE months still have at least 150 series (Mar, May,
  Jun, Aug, Sep, Oct), also among active series; 6 are needed. July falls to 148 (136
  active), so the gate now passes with no margin.
- **Coverage:** 3,997 of the 4,394 series (91%), and 3,714 of the 4,087 active ones, were
  matched to their first annual report under the rule with index rows. The 1,235 N-CSR
  filings parsed come from 764 registrants (of 788 target registrants before the ETF flag;
  770 after it); the matched series come from 721 of them.

| Gate | Value | Needed |
|---|---|---|
| 2. Active series whose first report shows at least one index tagged as additional | 70.0% | at least 25% |
| 3. Spread of (additional minus broad index 1-year return), within style and FYE cohort | 7.6 points | at least 3 |
| 4. First reports filed within one month of FYE plus 2 months | 99.9% | at least 80% |

- **Gate 2:** the share is 60% to 83% in every FYE month. 341 of the counted series tag
  every index, the broad one included, as additional (no broad-axis row). Without them the
  share is 60.8%, still above 25%.
- **Gate 3:** 2,253 series have both a 1-year broad and a 1-year additional index row. The
  median gap is -3.1 points: the narrower index trailed the broad one, as expected in 2024
  and 2025.
- **Gate 4:** almost all reports were filed 2 or 3 months after the fiscal year-end.
- **Before the ETF flag** (2026-12-09 numbers, kept for the record): 4,214 of 4,617 series
  matched (3,842 of 4,220 active); gate 2 70.8%; gate 3 7.6 points with 2,362 gap series
  and median -2.9 (an earlier text said -3.0, a rounding slip); gate 4 99.9%.

**Limits:**
- Gate 2 is a proxy. A fund that dropped its old narrow benchmark entirely is missed, and
  a fund that already showed both indexes is counted. The pre-rule prospectus benchmark
  (SEC Risk/Return Summary data) would settle it but was not used.
- Style comes from fund names.
- The ETF flag needs a ticker. Series with no ticker in any cached header and no ETF-only
  registrant are kept as non-ETF; an authoritative flag (Form N-CEN, item C.3.a) would
  settle it but is a new download.

**Blindness note:** some filers, mostly Fidelity, tag a share class's own return with an
index axis (members like `C000016598_NoLoadClassMember_1YRMember`).
- The first fetch kept 4,477 such rows. They entered one draft computation of gate 3
  (7.7 points) before `fetch.is_fund_row` was added.
- No value was looked at row by row.
- They were purged from the cache (`fetch.py --purge`), and the parser now drops them.

## Data steps (2026-12-09, recomputed 2026-12-10 on the ETF-flagged universe)

- **Flow panel** (`results/tsr_flow_panel_check.json`): 4,394 universe series, flow months
  2019-08 to 2026-07. 0.24% of rows dropped (above 100% of assets); winsor bounds -12.0% and
  +27.3%; residual sd 4.31%, autocorrelation 0.27, within registrant-month correlation 0.22.
  The panel file also holds the 222 flagged ETFs (same rules, the universe's bounds) for F4.
- **Placebo coverage** (`results/tsr_coverage.json`): of 2,253 gap series, 1,390 (62%) have a
  previous-year return for both indexes from one line graph (rule in `gates.graph_return`).
  The 2026-12-09 rule (values at each date from any graph of the filing) gave 1,753 here and
  1,819 of 2,362 before the ETF flag; it could mix graphs with different starting amounts.
- **Semiannual exposure** (per-series field, fetched 2026-12-26): 2,264 of the 3,714 active
  matched series had a semiannual tailored report before their first annual one, and 501
  showed index rows in it (the 2026-12-09 lower bounds were 1,493 and 392). In the
  estimation sample, 477 of 3,364 series showed them 5 to 7 months before the annual report,
  436 of them inside the primary pre-window (`semiannual_exposure_timing`).
- **Power** (`results/tsr_power.json`, section 6 cells): MDE 0.028 (gap series, 1,892) and
  0.027 (with broad-only series at gap 0, 2,999); SESOI 0.02.
- **SESOI benchmark** (`results/tsr_power.json`, 2020-01 to 2022-12, month effects, registrant
  clusters): flow on the lagged trailing 12-month return, 0.026% of assets per point
  (se 0.004) with the return winsorized at 1% and 99%; 0.006 (se 0.005) raw, where a few
  N-PORT return errors dominate.
- **ETF series for F4** (`results/tsr_sample.json`): ETF-named, 237 filings from 120 of the 131
  target registrants, 1,135 of 1,367 series with a 1-year broad row, 1,094 without INDEX in the
  name (817 with a non-zero gap); ticker-flagged, 123 kept without INDEX (116 non-zero gap).
