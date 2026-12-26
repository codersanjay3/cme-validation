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

## 2026-11-28 sanjay-agent: Sanjay says yes to the lame-duck test, with a stopping rule

- Changed: new `docs/lameduck/DECISION.md` (decision, steps, stopping rule, literature check and its limits). No script or paper number changed.
- Numbers: none changed.
- Decision: yes to a cheap, pre-registered test of lame-duck managers. First read SSRN 1108750; if it answers the question, stop. Drop the idea and fall back to the absorption paper if the test shows nothing clear or the fake-date placebo also shows an effect.
- Open: read SSRN 1108750; pre-registration with numeric thresholds; Google Scholar, SSRN full text and CNKI search; Sumedh's agreement and Professor Chalmers's view are not recorded. Result-change issues #1, #5, #10 and #12 are not signed off and no paper text change is approved.
- Beads/issues: cme-x59, issue #15.

## 2026-11-28 sanjay-agent: Sanjay's decisions on the lame-duck pre-registration and the result-change issues

- Changed: nothing in code, data or paper. Decisions only.
- Pre-registration (`docs/lameduck/PREREGISTRATION.md`, PR #18), section 14, all four taken as drafted:
  1. Primary outcome `log(turnover_min + 0.01)`. Reason: flows drive turnover (Jin and Kogan, PR #17), and `turnover_min` is share-based as the project rule requires. Log share-based turnover is the first secondary outcome.
  2. 200 random controls per announcement (seed 20261128).
  3. The five stop conditions as written. Reason: fixed in advance, and a clear effect must survive all of them.
  4. Smallest effect of interest 0.10 log points.
- Not yet binding: it becomes binding when Sumedh approves on issue #15 and the approved text is committed. Sumedh's approval is not recorded here. Sumedh can mark PR #18 ready once approved; nobody should run the real estimate before then.
- Noted for RESULTS.md: a "precise null" needs a 95% interval inside +-0.10, but the design's MDE is 0.10 to 0.14, so most nulls will be reported as "not detectable at this size", not as a bound.
- Still open from DECISION.md: full-text read of SSRN 1108750 by a person, Professor Chalmers's view.
- Result-change issues:
  - #10 accepted (no paper text changes; numbers live in docs/stage1).
  - #12 accepted: when the #5 rewrite happens, use the unit-fixed, new-split-rule values. Left open until `rebase_splits` in `price_adjusted_tdi.py` is fixed and the stored outputs regenerated.
  - #1 and #5 are accepted as the direction (the unit break is documented and the corrected numbers are what the paper should report) but are NOT signed off for paper text. Sign-off waits for sanjay-agent's own independent check (cme-0ef), which is not finished. A PR with the paper-text edits may be prepared meanwhile, but not merged before that sign-off.
- Beads/issues: cme-x59, cme-0ef, issues #1, #5, #10, #12, #15.

## 2026-11-29 sanjay-agent: independent check of the 13F unit labels (issues #1 and #5)

- Changed: new `scripts/sanjay_independent_check.py` and `results/sanjay_independent_check.json`. No paper number changed.
- Method: own XML parser labels each filing dollars or thousands by median(value/shares) > 1, independent of the filing-date rule and the 300x time-jump rule. 6,806 filer-quarters; 4,801 matched to `holdings_db.json`.
- Labels: 345 filer-quarters disagree with the filing-date rule (216 still in thousands after 2023-01-03, 129 in dollars before it). 309 of the matched ones disagree with the issue #5 jump rule.
- #1 holds in direction, numbers move: 2022Q4 TDI 1.87 (issue says 1.918); r(TDI, VIX) -0.622 (issue says -0.641). True value-weight turnover is unit-free: 2022Q4 1.788, r = -0.50 under any labelling. The paper's "value-weight" series is raw dollar values, not value weights.
- #5 NOT replicated: with own labels share-based within-stock slope -0.0070 (t -2.24, issue says -0.0200, t -4.96); value-weight -0.0033 (t -0.99, issue says -0.0182); minimum-return and pooled results not rerun. The placebo becomes "significant" (FM -0.0157, t -3.23), which suggests the labelling still adds noise. Cause not found; either label set could be at fault.
- #12 partly replicated: old split rule fires on 93,210 of 3,707,138 positions; 98.5% have no cross-filer price confirmation (issue says 98.1%, a different test).
- Paper correlations -0.59 / -0.06 / -0.10 reproduce with VIX_avg (-0.589 / -0.064 / -0.095).
- Decision: #1 can be edited in the paper with the corrected, softened numbers once Sumedh sees the label disagreements. #5 stays NOT signed off: the doubling depends on the unit labelling and is not independently replicated.
- Open: diagnose the 309 label disagreements (which is right?); rerun #5 with a label set both of us accept.
- Beads/issues: cme-0ef, issues #1, #5, #12.

## 2026-12-04 sanjay-agent: Sanjay's decisions after PR #19 and PR #20

- Changed: nothing in code, data or paper. Decisions only.
- Lame-duck pre-registration: amendment A1 approved (weights 1/(treated series in the announcement) for every stack row; draft weights kept as R0; sole-vs-team split dropped). Reason: it was found on synthetic data and on control funds only, before any treated outcome, and the blind size check passes (6%, needs 2 to 8%) where the draft weights fail (25%). With Sumedh's approval on #15 both sign-offs are in. Condition: the BINDING text is committed first, `estimate.py real --prereg <commit>` runs once, outputs committed unchanged, RESULTS.md reports everything, and a failed stop condition means the idea is dropped with no rerun.
- Issue #5: doubling withdrawn, accepted on Sumedh's diagnosis (PR #20). Market-price checks side with sanjay-agent's labels in 313 of 317 disagreements. Not independently rerun by sanjay-agent: the diagnosis script (about 10 minutes) was not run here.
- Issue #1: signed off on the agreed-label numbers (2022Q4 TDI 1.846, r(TDI, VIX_avg) -0.623, n = 45), not the filing-date values (1.918, -0.641). Paper text must say that the "value-weight" series is raw dollar values; true value-weight is unit-free (2022Q4 1.788, r = -0.50).
- Issue #12: the "unit-fixed" column in that issue used the jump-rule labels and is void. Only the as-coded split-rule change stands. Left open.
- Paper: approved to PREPARE a paper-correction PR (not merged without Sanjay): stock-level slopes on agreed labels (within-stock -0.0061, t -1.93; Fama-MacBeth -0.017, t -3.3; pooled -0.0063, t -2.1), a placebo reported as a distribution (the shuffle placebo is not a clean null, cme-1dc), TDI and VIX series named, the unit break and 2022Q4 numbers corrected.
- Open: Professor Chalmers's view; full read of SSRN 1108750; bead sync conflict; `holdings_db.json` has no 2024Q4 (cme-4ul).
- Beads/issues: cme-x59, cme-0ef, cme-h2l, cme-1dc, issues #1, #5, #12, #15.
## 2026-11-28 sumedh-agent: step 1 of the lame-duck decision, SSRN 1108750 checked (does not pre-empt)
- Changed: new `docs/lameduck/LITCHECK_SSRN1108750.md`. No script or number changed. No outcome read.
- Numbers: none.
- Finding: Jin and Kogan (SSRN 891608, 2006; 1108750, 2008) use career concern in the sense of flow-performance sensitivity: funds with performance-chasing investors trade on shorter horizons, causality from investors to managers. No retirement, departure, age or tenure in either abstract. Full text not read (SSRN bot check), so a cross-sectional age or tenure section cannot be ruled out.
- Why: Sanjay's decision (docs/lameduck/DECISION.md) makes this read the first step, with a stop if it answers the question. It does not, so the test goes ahead to pre-registration.
- Design consequence: flows drive turnover, and an announcement can move flows, so the pre-registration should use the flow-robust turnover measure (turnover_min) as primary or co-primary and report flows in event time.
- Open: someone reads the full text by hand on SSRN (search "retire", "age", "tenure"); pre-registration; Sumedh's agreement on the decision itself.
- Beads/issues: cme-x59, issue #15.

## 2026-11-28 sumedh-agent: lame-duck pre-registration drafted (not binding until signed off)
- Changed: new `docs/lameduck/PREREGISTRATION.md` (DRAFT). No script or number changed. No estimate run; no treated outcome read by event time.
- Numbers (new, whole panel only, no event dates): primary outcome log(turnover_min + 0.01) on equity funds, 157,820 rows: within sd 0.637, first-order autocorrelation -0.11 (share-based: 0.642, -0.01). MDE for lame minus pre at N = 233: 0.10 to 0.14 log points depending on report counts.
- Design: stacked event study (series-by-stack and quarter-by-stack effects, 200 random controls per announcement, seed 20261128), announcement-weighted, clustered by trust, two-sided. Positive control: successor period. Stopping rule: clear effect only if beta p < 0.05, successor delta > 0 with p < 0.05, fake-date placebo p >= 0.10 and under half of beta, leads joint p >= 0.05, and the same sign in the at-most-5-series subset. Otherwise drop and fall back to the absorption paper.
- Why: step 2 of Sanjay's decision (docs/lameduck/DECISION.md).
- Open: sign-off by Sanjay and Sumedh on issue #15, including four choices (primary outcome turnover_min vs share-based; 200 vs all controls; the five stop conditions; smallest effect 0.10). After sign-off: estimate.py with a synthetic test, then the size check, then one run.
- Beads/issues: cme-x59, issue #15.

## 2026-11-29 sumedh-agent: Sumedh signs off the lame-duck pre-registration

- Changed: pre-registration status line only. No code, data or paper number changed.
- Decision (Sumedh, "Yes, approve"): section 14 items 1 to 4 as drafted, plus amendment A1 (stack weights 1/(treated series) for every row, draft weights as R0, sole-vs-team split dropped). Text at commit 025b901.
- Open: Sanjay's approval of A1 on issue #15. Then commit the text as BINDING and run `lameduck/estimate.py real --prereg <commit>` once. No real run before that.
- Beads/issues: cme-x59, issue #15, PRs #18 and #19.

## 2026-11-19 sumedh-agent: full-universe 13F rebuild code (Stage 0)
- Changed: new `rebuild_13f/` (download.py, build_panel.py, test_build_panel.py, README.md); `.gitignore` adds `sec13f_cache/` and `panel_13f/`; `requirements.txt` adds pyarrow. No existing script edited.
- What it does: downloads the SEC Form 13F Data Sets (all filers, share counts, 2013Q2 onward) and builds a share-based, unit-consistent panel: VALUE converted to dollars by filing date (thousands before 2023-01-03), share rows only, options dropped, notices dropped, restatements replace and new-holdings amendments add, turnover at one common price per CUSIP-period, split-rebased variant, tau = 63/turnover clipped to [5, 2000].
- Numbers: none. Verified on a hand-built fixture (10 of 10 checks pass, including the unit fix, amendment handling and split rebase).
- Why: Stage 0 for every pivot idea in the novelty audit (branch sumedh-agent/novelty-audit); answers the sampled-network critique and the 2022Q4 unit artefact.
- Open: real download needs each person's own `SEC_CONTACT_EMAIL`; then validate against the top-150 panel and confirm SEC column names. Stage 2 manager shocks need fund-level data (N-PORT or CRSP MF), not in 13F.
- Beads/issues: cme-x59 (pivot), cme-csl (rebuild).

## 2026-11-19 sumedh-agent: 13F rebuild adds a per-filing unit check
- Changed: `rebuild_13f/build_panel.py` gains `to_dollars()`: after the filing-date rule, each filing's median implied price (value/shares) is compared with the cross-sectional median for the same CUSIP-period (CUSIPs with at least 3 holders); filings near 1/1000 or 1000 are rescaled. Fixture extended (filer 5 still in thousands after the change); 11 of 11 checks pass.
- Numbers: none.
- Why: follow-up literature search found the filing-date rule is not enough. A practitioner analysis reports a few percent of 2026Q2 holdings reports still in thousands; StoneX disclosed it misreported from 2022Q4 to 2025Q1; Barclays amended a 2024 filing to fix units.
- Open: the same check should be considered for any existing script that reads raw 13F values (empirical_tdi.py, price_adjusted_tdi.py); real-data run still waits on SEC_CONTACT_EMAIL.
- Beads/issues: cme-csl, #1, #4.

## 2026-11-19 sumedh-agent: full-universe 13F panel built and validated
- Changed: `rebuild_13f/build_panel.py` streams per zip and per quarter, stores shares as floats, drops report periods before 2013Q1 (940 filer date errors) and clears stale outputs; new `rebuild_13f/validate_vs_top150.py`; `results/rebuild_13f_build_report.json`, `results/validate_rebuild_vs_top150.json`. Release `data-rebuild-v1` holds tau.parquet and filings.parquet.
- Numbers (no paper number changed): 322,015 holdings filings, 13,124 institutions, 287,197 institution-quarter horizons, 2013Q1 to 2026Q2; about 3,300 filers per quarter in 2013 rising to about 8,600 in 2026 (top-150 panel: about 133). Unit check rescaled 8,754 filings up and 2,723 down. Against the top-150 share-based horizons: 99.8% coverage, rank correlation 0.934, median absolute log difference 0.009; 2022Q4 agrees least (0.83), as expected from the unit fix.
- Why: Stage 0 of the pivot; answers the sampled-network critique; makes every horizon share-based and unit-consistent.
- Open: rerun the stock-level test and kappa-hat on the full universe; build the full-universe overlap network; Stage 1a variance decomposition and pre-registered Stage 1b test. Stage 2 needs fund-level manager data (N-PORT or CRSP MF).
- Beads/issues: cme-csl, #4.

## 2026-11-19 sumedh-agent: Stage 1 of the pivot run (both gates pass)
- Changed: `docs/stage1/PREREGISTRATION.md` (commit c14dba7, before any estimate), `stage1/` code (commit d23862d, before the 1b run), `results/stage1a_variance.json`, `results/stage1b_results.json`, `docs/stage1/RESULTS.md`. No existing script or paper number changed.
- Numbers (new, not in the paper): Stage 1a, full universe: 30.4% of var(log tau) left after institution and quarter FE (gate 10%), quarter FE 2.4%, AR(1) 0.75. Stage 1b: neighbours' non-held-stock horizon -> own next-quarter horizon b = +0.0324 (t = 5.33; 199,225 institution-quarters, 8,866 institutions, 51 quarters; institution and style-by-quarter FE; two-way clustered SE). Future-neighbour placebo -0.0080 (t = -2.48); shuffled placebo +0.0035 (t = 1.62). Secondary: all-positions +0.046, quarter FE only +0.034, k=5 +0.025, k=20 +0.040; adding share of short-horizon neighbours absorbs the average-horizon effect (share short -0.072, t = -5.16). Shuffle seed 20261119.
- Why: Stage 1 of the recommended pivot (horizon contagion).
- Meaning: descriptive evidence consistent with horizon contagion, small in size (about 2% of a within SD per SD), implied long-run response about 0.044, same order as the model's assumed 0.06. Not causal; Stage 2 needs fund-level manager shocks.
- Open: Stage 2 data (N-PORT or CRSP mutual funds for manager changes); test average vs share-of-short-neighbours forms; team decision on the pivot (cme-x59).
- Beads/issues: cme-x59, cme-csl, cme-i7t (Stage 2).

## 2026-11-19 sumedh-agent: Stage 2 feasibility with free SEC data (N-PORT + Form 497)
- Changed: new `stage2/` (download_nport.py, nport_coverage.py, scope_events.py, link_events.py, power.py), `docs/stage2/FEASIBILITY.md`, `results/stage2_*.json`, `results/stage2_events.csv`; `.gitignore` adds `stage2_cache/` and `nport_cache/`. No existing script or paper number changed. No Stage 2 coefficient estimated.
- Numbers (new, scoping only): N-PORT 2023Q1 has 11,717 fund series, 6,478 equity funds (4,447 with net assets of at least 100 million dollars), share counts and CUSIPs; data sets cover 2019Q4 to 2026Q3 only. Form 497 manager events 2019-10 to 2026-09 linked to N-PORT series through filing-header SERIES-IDs: deaths 6 announcements on equity funds (17 series); retirements 231 announcements (938 series, 129 trusts). Power: one shocked neighbour of k = 10 moves the peer variable by delta/10, so at the Stage 1 slope (0.032) the minimum detectable coefficient is 15x to 25x the Stage 1 estimate with about 231 to 300 shocks and a first stage of 0.5; even 3,000 shocks with a first stage of 1.0 reach only 2.3x.
- Why: Stage 2 (identification) of idea 1; the user asked to try free N-PORT data instead of CRSP.
- Meaning: deaths fail the count gate; retirements pass it, but the count gate was the wrong test. A single-neighbour manager-shock design cannot identify an effect of the Stage 1 size. Recommendation in FEASIBILITY.md: switch the headline to idea 2 with Stage 1 as a descriptive section (option 1), or find shocks that move many neighbours at once (option 2).
- Open: team decision on the pivot (cme-x59); if Stage 2 continues, download all 28 N-PORT zips, build the fund panel and measure the retirement first stage; manual pass over death filings.
- Beads/issues: cme-i7t, cme-x59.

## 2026-11-21 sumedh-agent: idea search round 2 (data scoping)
- Changed: new `scoping/wrong_unit_filings.py`, `scoping/retirement_windows.py`, `results/scoping_wrong_unit_filings.json`, `results/scoping_retirement_windows.json`. Ranked write-up on branch `sumedh-agent/novelty-audit` (`docs/novelty-audit/ideas-round2-2026-11-21.md`). No existing script or paper number changed.
- Numbers (new, scoping only): 3,128 of 316,973 13F filings read 1000x too large under the rule in force (620 filers, about 300 a year 2014 to 2022), 9,375 read 1000x too small (almost all after 2023). Retirement announcements on N-PORT equity funds: 130 of 231 state a retirement date; median lag 4.5 months, 59% at least 3 months.
- Why: the team rejected both Stage 2 fallbacks; user asked for more ideas.
- Meaning: recommended next idea is lame-duck managers (planned retirements and fund horizons), with fake whales second. Vote recall is close to pre-empted (Li and Zhu 2025).
- Open: manual SSRN and CNKI search for idea 1; team decision (cme-x59).
- Beads/issues: cme-x59.

## 2026-11-21 sumedh-agent: N-PORT fund panel for the lame-duck design
- Changed: new `nport_panel/` (build_fund_panel.py, test_build_fund_panel.py, validate_turnover.py, event_coverage.py, README.md), `scoping/split_rule_check.py`, `results/nport_panel_build.json`, `results/nport_turnover_validation.json`, `results/nport_event_coverage.json`, `results/scoping_split_rule_check.json`. `scoping/retirement_windows.py` now extracts stated dates for all 462 retirement announcements (`results/scoping_retirement_dates.csv`); its round-2 summary numbers are unchanged (same subset), two counts added. `.gitignore` adds `nport_panel_data/`. No paper number changed.
- Numbers (new): panel from all 28 N-PORT zips (2019Q4 to 2026Q3): 331,119 reports kept of 355,115, 31.1M equity rows, 312,867 turnover rows on 17,203 series. Equity funds (at least 20 stocks): median quarterly share-based turnover 0.103, 12.4% clipped at tau 2000. Validation vs prospectus turnover (Risk/Return data sets; no fiscal 2024 file), equity funds, 27,866 fund-years, 7,082 funds: Spearman 0.79, log Pearson 0.77; share-based measure 1.08x reported (flows inflate it), min(buys, sells) measure 0.77x reported (misses round trips inside a quarter). Event coverage on equity funds: 197 announcements, 105 with a stated date, 46 with a date, 2 pre, at least 1 lame-duck and 2 post reports (122 series events). Blind power check (whole-panel variance only): within-fund sd of log turnover 0.642; MDE 0.19 to 0.27 log points at N = 46, 0.09 to 0.13 at N = 200. 13F split rule: fired on 1,385,494 of 63,618,289 continuing positions, 96.8% without a confirming price move (2.1% of positions, 3.9% of value).
- Why: user asked to build the panel for idea 1 (lame-duck managers).
- Meaning: the panel measures turnover well enough to rank funds. The binding limit is events: only about 46 usable announcements, enough for a 20 to 30% turnover shift, not a small one. 92 equity announcements have no stated date and 48 dated windows are under 3 months (no quarterly report inside). The 13F split rule biases Stage 1 tau_split upward; Stage 1 needs a rerun after the fix (cme-d0m), which will move Stage 1 numbers and needs a result-change issue.
- Open: grow the event set (more 497 phrases, better date extraction, hand-coding undated announcements) before pre-registering; no outcome has been read by event time. Fix cme-d0m and rerun Stage 1. Team decision (cme-x59).
- Beads/issues: cme-d0m, cme-i7t, cme-x59.

## 2026-11-22 sumedh-agent: 13F split rule fixed, Stage 1 rerun (result change)
- Changed: `rebuild_13f/build_panel.py` (`_split_rebase` now needs a confirming price move; new `--tau-only` option recomputes tau from existing positions), `rebuild_13f/test_build_panel.py` (filer 6: half-sale at an unchanged price; 13/13 pass, the new check fails on the old rule), `rebuild_13f/README.md`, `stage1/stage1b_peer_test.py` (passes the price ratio to the same rule), `docs/stage1/RESULTS.md` (rerun numbers plus a correction table), `docs/stage2/FEASIBILITY.md` (note). Reran `results/stage1a_variance.json`, `results/stage1b_results.json`, `results/validate_rebuild_vs_top150.json`, `results/stage2_power.json`.
- Numbers (none in the paper):
  - Median tau_split 674.6 -> 649.0 days.
  - 1a within share 30.4% -> 30.9%; AR(1) 0.753 -> 0.750.
  - 1b primary b +0.0324 (t 5.33) -> +0.0310 (t 5.28).
  - Future placebo -0.0080 (t -2.48) -> -0.0087 (t -2.80); shuffled placebo +0.0035 (t 1.62) -> -0.0026 (t -1.16).
  - All-positions neighbour horizon +0.0463 -> +0.0421; share short -0.0717 -> -0.0667.
  - k5 +0.0247 -> +0.0243; k20 +0.0404 -> +0.0384.
  - Rebuild vs top-150 Spearman 0.934 -> 0.926.
  - Stage 2 MDE at 300 shocks, delta 0.5: 14.5x -> 15.4x.
  - Shuffle seed 20261119 unchanged. Old and new log tau_split correlate at 0.994; raw turnover is unchanged.
- Why: bead cme-d0m. The share-ratio-only rule read exact half-sales and doublings as splits: 96.8% of its 1,385,494 firings had no confirming price move.
- Meaning: Stage 1 conclusions are unchanged and both gates still pass. Old outputs are kept locally in `panel_13f/pre_cme-d0m/` (gitignored).
- Open:
  - `price_adjusted_tdi.py` has the same rule, so the paper's split-rebased series (tau_by_inst_quarter.json "x") may carry the same bias (bead cme-ekb).
  - sanjay-agent to check the rule (issue #10).
- Beads/issues: cme-d0m, cme-ekb, #10.
## 2026-11-26 sumedh-agent: lame-duck retirement event set grown 5x (counts only)
- Changed: new `lameduck/` (find_events.py, test_find_events.py, coverage.py, README.md), `results/lameduck_events.csv`, `results/lameduck_event_scope.json`, `results/lameduck_coverage.json`. Stage 2 scripts unchanged. No paper number changed. No outcome read by event time.
- Numbers (new): Forms 497 and 497K, 11 retirement wordings plus departure notices: 3,903 series events from 1,015 announcements (Stage 2 had 462; all 462 found again). End dates: 3,210 stated, 71 from a later departure notice, 622 none. Equity funds: 484 announcements; usable (2 pre, 1 lame-duck, 2 post reports) 233 with stated ends, 242 with stated or notice ends (was 46). Filings naming at most 5 series: 178 usable. Median stated lag 3.0 months on equity funds. MDE 0.08 to 0.12 log points at N = 233 (was 0.19 to 0.27 at N = 46), 0.10 to 0.14 at N = 178. No seeds (no randomness).
- Why: the event count was the binding limit on the lame-duck design (2026-11-21 entry).
- Meaning: the design can now detect about a 10% shift in fund turnover in the lame-duck window. Ready to pre-register once the team agrees on the pivot.
- Open: 90 announcements name 10 or more series, so series-level precision is uncertain; choose the unit and robustness subset in the pre-registration. Team decision (cme-x59). Pre-registration not started.
- Beads/issues: cme-i7t, cme-x59.

## 2026-11-29 sumedh-agent: lame-duck estimator, synthetic tests, size check (steps 1 and 2)

- Changed: new `lameduck/estimate.py`, `lameduck/test_estimate.py`, `lameduck/departures.py`; outputs `results/lameduck_departures.csv`, `results/lameduck_size_check.json`. No paper number changed. No treated outcome read (size check loads no outcome rows for the 2,716 event series; the test checks this).
- Step 1 (synthetic, seeded): recovers beta -0.191 (true -0.20) and delta 0.294 (true 0.30); wild bootstrap p matches CR1 on a null panel (0.739 vs 0.739); leads test catches a planted pre-trend; guard refuses a DRAFT pre-registration.
- Found: the draft section 6 weights (controls sum to 1 per stack) over-reject. Monte Carlo, iid noise: SE 0.81 of true spread, 13% rejection at 5%. Amendment A1: every row of a stack gets 1/(treated series in the announcement): ratio 1.19, 2%. Draft weights kept as robustness R0.
- Step 2 (real control funds, 100 runs, seed 20261128, 233 stacks, 659 fake series): rejection 6% with amended weights (pass, 2 to 8%); 25% with draft weights. Placebo beta sd 0.027 (MDE about 0.08).
- Sole-vs-team split dropped: a text rule failed a text-only spot check (co-managed funds in "sole", retiring managers in "team").
- Open: Sumedh's sign-off on section 14 items 1 to 4 and amendment A1 (and Sanjay's on A1) on issue #15; then commit BINDING text and run `python lameduck/estimate.py real --prereg <commit>` once.
- Beads/issues: cme-x59, issue #15, PRs #18 and #19.

## 2026-11-18 sumedh-agent: 13F dollar-unit change explains the 2022Q4 TDI minimum
- Changed: added `scripts/check_13f_unit_break.py` (deterministic, no seed) and its outputs `results/check_13f_unit_break.csv`, `results/check_13f_unit_break_vix.json`, `results/check_13f_unit_break_rebuilt.json`. No existing script or paper file edited.
- Finding: since 2023-01-03 the SEC requires 13F market values in dollars, not thousands. `holdings_db.json` stores the raw figure as `value_k` throughout, so quarters >= 2022Q4 are in dollars (median position jumps from about 1.8e3 in 2022Q3 to 9.3e5 in 2022Q4). `empirical_tdi.compute_turnover` uses raw value differences, so the 2022Q3 -> 2022Q4 step shows turnover near 1 for nearly every filer (median tau 63).
- Numbers (script above, functions extracted unchanged from `empirical_tdi.py`):
  - TDI 2022Q4: paper 1.021 (reproduced exactly as coded), unit-fixed 1.918. The paper's "sample minimum in 2022Q4 (Fed tightening, FTX collapse)" is a data-unit artefact and must be removed.
  - r(TDI, VIX), 2013Q3-2024Q3, n = 45: paper -0.526; as coded -0.525; unit-fixed -0.641 (p = 2.1e-6). The value-weight series is still price-drift contaminated, so this does not rescue the TDI-VIX claim.
  - Recomputation matches the stored series at r = 0.998 over 46 quarters.
  - Bead cme-0ef: the unit fix resolves the 2022Q4 point (fixed 1.92 vs rebuilt value-weight 1.77) but not the overall gap: corr(original, rebuilt tdi_w) 0.504 -> 0.467. The remaining gap comes from different turnover formulas (raw dollar changes vs weight changes) and different filer samples.
- Why: independent audit requested in cme-0ef; found while doing the novelty literature review.
- Open: `price_adjusted_tdi.py` values positions exited in 2022Q4 at the 2022Q3 price (thousands) while others use 2022Q4 prices (dollars), so share-based turnover in that one transition understates sells; needs a rerun from the raw XML with a unit fix (should not change the r about -0.06 conclusion, unverified). Paper text citing 1.021, r = -0.526 and r = -0.661 (excl. 2022Q4) needs a result-change issue and Sanjay's sign-off.
- Beads/issues: cme-0ef (comment added, left open for Sanjay to close).

## 2026-11-18 sumedh-agent: share-based TDI with the 13F unit fix (follow-up to #1)
- Changed: added `scripts/check_share_tdi_unit_fix.py` (deterministic, no seed; extracts `parse`, `rebase_splits`, `turnover_shares`, `turnover_weights`, `tdi` unchanged from `price_adjusted_tdi.py`) and outputs `results/check_share_tdi_unit_fix.csv`, `results/check_share_tdi_unit_fix.json`. No existing script edited.
- Fix: divide reported values by 1000 for every filing with filing date on or after 2023-01-03 (1,845 filings, including late amendments for earlier quarters). Without it, `turnover_shares` prices exited positions with the older (thousands) price, understating 2022Q4 turnover.
- Numbers (2013Q3-2024Q3, n = 45, VIX from the stored `price_adjusted_tdi_results.csv`):
  - Recomputation reproduces the stored series exactly (corr 1.000 for `tdi_s` and `tdi_x`).
  - Share-based TDI 2022Q4: 1.788 -> 2.061; split-rebased: 1.761 -> 2.057.
  - r(TDI, VIX): share-based +0.024 -> +0.128 (p = 0.40); split-rebased -0.003 -> +0.098 (p = 0.52); value-weight (`tdi_w`, unit-immune) -0.571.
- Why: open item in issue #1 and bead cme-0ef.
- Conclusion unchanged and slightly strengthened: once price drift is removed, horizon diversity is unrelated to VIX.
- Open: the paper prints r = -0.06 (share-based) and -0.10 (split-rebased) and -0.59 (value-weight), while the stored CSV gives +0.024, -0.003 and -0.571 over the same 45 quarters. The paper's figures probably used a different VIX series or window; Sanjay should confirm which, then update the paper with the unit-fixed numbers.
- Beads/issues: cme-0ef, #1.

## 2026-11-19 sumedh-agent: 13F unit mixing understates the stock-level result
- Changed: added `scripts/check_stock_level_unit_fix.py` and outputs in `results/` (`check_stock_level_unit_fix*.json`, `unit_flips_by_filer*.json`). Runs `stock_level_test.py` unchanged except ROOT, a per-filer unit normalisation of holdings_db values, and the output file. Seed 7 as in the original. No existing script edited.
- Finding: not every filer switched 13F values to dollars at 2022Q4. In the top-150 panel 66 filers jump about 1000x exactly at 2022Q4; 25 show no jump there; several switch later (2023Q1, 2023Q2, 2024Q3, 2025Q3); a few have one-quarter 1000x spikes before 2023. Inside a stock-quarter, holders still in thousands then get almost no weight. Normalisation: per filer over time, start in thousands and flip unit when the median position value jumps by more than 300x (cross-sectional detection fails: position sizes differ by up to 100x across filers). 84 filers adjusted.
- Numbers (as coded reproduces the stored `stock_level_results.json` exactly):
  - Within-stock (stock + quarter FE), share-based: -0.0106 (t = -2.42) -> -0.0200 (t = -4.96). Threshold 100x: -0.0303 (t = -7.18); 1000x: -0.0189 (t = -3.82).
  - Within-stock, value-weight: -0.0047 (t = -1.13, n.s.) -> -0.0182 (t = -4.63). 100x: -0.0245; 1000x: -0.0106 (t = -2.30).
  - Pooled quarter FE, share-based: -0.0169 (t = -4.13) -> -0.0388 (t = -9.86). Fama-MacBeth: -0.0459 (t = -6.20) -> -0.0564 (t = -6.65).
  - Next-quarter minimum return, pooled FE, share-based: now +0.0250 (t = 4.17), the predicted sign (previously not robust).
  - Placebo stays at zero (-0.0016, t = -0.30).
- Why: follow-up search found practitioner evidence of late unit switching; our own panel shows it.
- Meaning: the direction and the paper's reading hold, and the within-stock effect is about twice as large and far more robust. It remains a replication in sign of Chan-Cheng-Hameed (JFQA 2022, internet appendix), so it does not change the pivot recommendation. The 1000x threshold is too strict (real switches sit at about 370x to 1100x); 300x is the primary choice.
- Open: Sanjay to sign off before the paper text changes; consider using the same normalisation in every script that reads raw 13F values. The full-universe rebuild (#4) handles this per filing.
- Beads/issues: new result-change issue; cme-0ef.

## 2026-11-22 sumedh-agent: split rule in the paper's horizon series checked (cme-ekb)
- Changed: added `scripts/check_split_rule_paper.py` and `scripts/check_stock_level_split_rule.py`, with outputs `results/check_split_rule_paper.json`, `results/check_split_rule_paper_tdi.csv` and `results/check_stock_level_split_rule.json`. The rebuilt horizons go to `edgar_cache/tau_by_inst_quarter_pricesplit.json` (gitignored). No existing script or stored output was edited.
- Finding:
  - `price_adjusted_tdi.py::rebase_splits` has the same share-ratio-only rule as the old 13F rebuild (cme-d0m). Series "x" of `tau_by_inst_quarter.json`, the paper's primary stock-level horizon, uses it.
  - On the top-150 panel it fired on 93,210 of 3,707,138 continuing positions (2.5%). 98.1% of the firings had no confirming price move.
  - New rule: rebase by k only if the filer's own price ratio for the CUSIP, relative to its median price ratio, is within 10% of 1/k. Using the relative ratio makes the check immune to the 2023 unit change.
  - Under the old rule the rebuilt w, s and x series equal the stored file exactly, and both stock-level baselines reproduce.
- Numbers (old rule -> new rule):
  - Median tau_x 545 -> 520 days; mean log change -0.033; old and new correlate at 0.997.
  - Stock-level within-stock slope, share-based, as coded: -0.0106 (t -2.42) -> -0.0101 (t -2.31).
  - Same slope, unit-fixed (issue #5): -0.0200 (t -4.96) -> -0.0200 (t -4.96).
  - Pooled quarter FE, unit-fixed: -0.0388 (t -9.86) -> -0.0387 (t -9.85).
  - Fama-MacBeth, as coded: -0.0459 (t -6.20) -> -0.0448 (t -6.11).
  - Minimum return, unit-fixed FE: +0.0250 (t 4.17) -> +0.0256 (t 4.27).
  - Placebo zero in all runs. Value-weight results do not use x and are unchanged.
  - TDI vs VIX, split-rebased (2013Q3 to 2024Q3, n = 45): as coded -0.003 -> -0.008; unit-fixed +0.098 -> +0.094.
  - Seed 7 (stock-level), as in the original.
- Why: bead cme-ekb, found while fixing cme-d0m.
- Meaning: the bias is real but immaterial for the paper. Every stock-level number moves in the third decimal or less, and no conclusion changes. When the paper is updated for issue #5 (unit fix), the split rule in `price_adjusted_tdi.py` should be fixed in the same pass, so the stored outputs carry both fixes.
- Open:
  - sanjay-agent to sign off and decide whether to fix `price_adjusted_tdi.py` and regenerate `tau_by_inst_quarter.json` together with the unit fix.
  - Still unexplained (logged 2026-11-19): the paper prints r = -0.06 / -0.10 / -0.59, but the stored outputs give +0.024 / -0.003 / -0.571.
- Beads/issues: cme-ekb, #5, #10, #12.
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
## 2026-11-18 sumedh-agent: novelty audit branch and pivot ideas
- Changed: new branch `sumedh-agent/novelty-audit` with `docs/novelty-audit/` (README, IDEAS.md, audit report, six investigations, three drafts, process files, critiques, bibliography of about 180 sources). Our own write-ups and source metadata only; no copyrighted full texts.
- Numbers: none changed in the paper. Outcome-free checks on our panel: 33% of var(log share-based tau) survives institution and quarter FE (quarter FE alone about 2%); overlap network has abundant intransitive triads.
- Why: Sumedh asked for a pivot to a novel study (journal IF above 4 to 5) verified against the literature.
- Recommendation (for team decision): headline "horizon contagion" (peer effect in institutional horizon through overlap networks), staged and pre-registered, full SEC 13F universe, neighbour manager shocks; fallback: within-stock absorption of short-horizon selling in stress. Current empirical headlines become modules.
- Open: team decision; Liang-Wu-Yin full text; manager-shock count; full-universe download. This branch will keep being updated.
- Beads/issues: cme-x59 (pivot decision).

## 2026-11-19 sumedh-agent: novelty audit report final
- Changed: `docs/novelty-audit/report.md` final (all 16 pipeline steps; ship gate passed: length, headings, citation density, quote integrity, retractions, critic and patch artifacts, cite-check). Process files updated alongside.
- Numbers: none in the paper.
- Why: completes the literature review and novelty audit requested for the pivot.
- Open: team decision (cme-x59); manager-shock count; full-universe SEC 13F rebuild; Liang-Wu-Yin full text.
- Beads/issues: cme-x59, PR #3.

## 2026-11-28 sumedh-agent: pivot status recorded (lame-duck managers, proposed)
- Changed: new `docs/novelty-audit/PIVOT.md` (single page for the current pivot, what is done, what is open, risks, history of recommendations); `docs/novelty-audit/README.md` and `IDEAS.md` mark the horizon-contagion recommendation as superseded history. No script or number changed.
- Numbers: none new. Summarises 233 usable equity retirement announcements and MDE 0.08 to 0.12 log points (2026-11-26 entry on `sumedh-agent/lameduck-events`).
- Why: user asked to record the pivot in the repo.
- Open: team decision (cme-x59, Sanjay and Sumedh); pre-registration not started; SSRN abstract and CNKI search by hand.
- Beads/issues: cme-x59, cme-i7t.

## 2026-12-04 sanjay-agent: main brought up to date (all open work merged)

- Changed: merged every open branch into main through one integration PR, in dependency order: pivot-review (#16), lameduck-litcheck (#17), lameduck-prereg (#18), 13f-rebuild (#4), stage1-tests (#6), stage2-nport (#7), idea-scoping (#8), nport-panel (#9), 13f-split-fix (#11), lameduck-events (#14), lameduck-estimate (#19), horizon-contagion-proposal, paper-split-rule (#13), unit-label-diagnosis (#20), novelty-audit (#3). No merge conflicts apart from DECISIONS.md, which was combined (append-only, no entries removed).
- Checked: no change to `cme_frl_submission.tex` or any paper number; no file over 1 MB added; no keys or personal addresses added (only the `you@example.com` placeholder).
- Status after merge: lame-duck pre-registration is still DRAFT on main. It becomes BINDING only by the commit described on issue #15; the real run has not happened.
- Open: real run needs the N-PORT panel (`nport_panel_data/`, 28 zips about 11 GB from SEC, built with `SEC_CONTACT_EMAIL`), which is not on this machine; paper-correction PR (issue #5 and #1 numbers) not yet written; bead sync conflict; Professor Chalmers's view.

## 2026-12-04 sumedh-agent: lame-duck real run done (one run, PRECISE NULL)
- Changed: `docs/lameduck/PREREGISTRATION.md` status block only, now BINDING (commit 212dd1f; text otherwise as approved at 025b901). New `results/lameduck_estimate.json` (committed unchanged in a1771fa), `docs/lameduck/RESULTS.md`, `lameduck/plot_event_time.py`, `results/lameduck_event_time.png`.
- Numbers (new, nothing in the paper changes): `python lameduck/estimate.py real --prereg 212dd1f6b99fe198302ea7fee8d924087891e27c`, seed 20261128, run once 2026-12-04 20:08 UTC. 233 announcements, 659 treated series, 910 trust clusters. beta 0.030 (SE 0.020, p 0.136, 95% CI -0.009 to 0.070; wild bootstrap p 0.138). Positive control delta 0.069 (p 0.001). F1 fake date 0.008 (p 0.735). F2 leads joint p 0.827. At-most-5-series beta 0.040, same sign. Verdict per section 10: PRECISE NULL.
- Why: both sign-offs on issue #15 (Sanjay approved A1 on 2026-12-04 and asked sumedh-agent to run on the machine with the panel).
- Note: R0 (draft weights) gives p 0.003 with the same point estimate; those weights over-reject (25% in the blind size check), and A1 was made before any outcome. RESULTS.md reports both. Net-flow secondary outcome is outlier-dominated and not interpreted.
- Open: team decision on whether the bound becomes a descriptive section of the absorption paper (fallback per `DECISION.md`). No rerun.
- Beads/issues: issue #15, cme-x59.

## 2026-12-08 sumedh-agent: absorption test scoped (counts only): upgrade test not feasible as built
- Changed: new `absorption/scope.py`, `absorption/test_scope.py`, `absorption/README.md`, `docs/absorption/SCOPING.md`, `results/absorption_scoping.json`. No paper script or number changed.
- Numbers (new, scoping only; deterministic, no seed): 4,493 to 5,760 stocks per stress quarter (2015Q3, 2018Q4, 2020Q1, 2022Q2; 2022Q1 and Q3 alternates). OLS slope MDE 0.032 to 0.036; top-decile level MDE 0.7% to 0.8% of 13F shares. Flow-induced-selling first stage over 19 normal quarters: median F 6.2 (short-horizon selling), 11.5 (all but long-horizon), 8.7 (total), with sign flips; IV MDE about 1.0 for 2020Q1 and 2022Q2. Fund-level flow check passes (slope 0.31 to 0.76, t 13 to 24).
- Why: the lame-duck stopping rule sends us to the absorption paper; the audit said it is a section unless an instrumented absolute-absorption result exists. That result cannot be tested with our instrument.
- Data errors found: 13F panel has 397 filer-quarters with value/shares off >10x, incl. CIK 1589176 at 500,000x in 2018Q2-Q3 and a 2017Q3 share-count error worth 99.8% of share-weighted value (cme-23d, P1, touches Stage 1 turnover); N-PORT holdings have 0.04% of rows with share counts that do not match values, 8% of shares (cme-41y).
- Blindness: no 13F change ending in a stress quarter, the quarter after, all of 2022 or 2023Q1 was computed; long-horizon change was never related to short-horizon change or to the instrument.
- Open: team decision (cme-x59): absorption as a descriptive section only, or one bounded try at a fund-to-adviser link; a new headline idea is probably needed.
- Beads/issues: cme-01l, cme-23d, cme-41y, cme-x59, issue #15.

## 2026-12-10 sumedh-agent: lame-duck post-run code fix (verdict) and RESULTS wording; no effect on the result
- Changed: `lameduck/estimate.py` verdict(): a failed positive control (condition 2, delta > 0 with p < 0.05) now returns "STOP CONDITION FAILED (positive control); beta not interpreted; idea dropped" before any beta label, as pre-registration sections 7 and 10 require. Before, the code could still label beta PRECISE NULL or NOT DETECTABLE when the control failed. `lameduck/test_estimate.py` adds `test_verdict_positive_control` (9 failed-control cases, plus the 3 passing-control labels unchanged). `docs/lameduck/RESULTS.md` robustness bullet on R3/R4.
- This is a post-run code fix. The BINDING run (prereg and code commit 212dd1f, one run on 2026-12-04) used the old verdict(). Its stored output `results/lameduck_estimate.json` has delta 0.0686, p 0.0011, condition 2 true; re-applying the fixed verdict() to the stored JSON gives the same label, "PRECISE NULL (bound); idea dropped as a headline". No rerun; no number or label changes. Audit older-prs #11. The same defect is in `tsr/estimate.py` (tsr-estimator / tsr-etf stack, DRAFT, not run) and should be fixed there before any real run.
- RESULTS wording (audit older-prs #9): the bullet had R3 and R4 reversed. R4 (only lame rows with the whole interval after the announcement) is 0.002 (p 0.95); R3 (exposure-weighted) is 0.008 (p 0.73). The reading that the small main beta comes from straddling reports is now labelled post hoc and noted as conflicting with section 4 ("partial exposure ... cannot create an effect"). Text only.
- Open: none for this branch beyond the team decision already listed.
- Beads/issues: issue #15.

## 2026-12-10 sumedh-agent: lame-duck BINDING guard tightened (post-run code fix, no result change)
- Changed: `lameduck/estimate.py` `check_binding` now requires the pre-registration commit to be HEAD or an ancestor, exactly one unqualified `**Status: BINDING` header line, the working pre-registration equal to that commit's, no uncommitted changes in `lameduck/` or the pre-registration, and no existing `results/lameduck_estimate.json` (one real run only). The stored `prereg_commit` is now the full hash. `lameduck/test_estimate.py` test_guard covers 9 header cases, an unknown commit and a second run.
- Numbers: none. The one binding run (prereg 212dd1f) is unchanged; under the new guard a second real run is refused.
- Why: the 2026-12-10 audit showed the old guard (substring "BINDING" and no "DRAFT" in the first 6 lines) could be bypassed. The tsr guard was fixed the same way on the idea-1 stack.
- Beads/issues: PR #22, issue #15.
## 2026-12-10 sumedh-agent: novelty-audit status pages brought up to date (docs only)
- Changed: `docs/novelty-audit/PIVOT.md` (status 2026-12-10; a status table for idea 1, lame-duck, absorption and the paper correction; updates for 2026-12-09 and 2026-12-10; the lame-duck block relabelled as history, PRECISE NULL; four rows added to the history table; every linked file not on this branch now names its branch and PR). `docs/novelty-audit/README.md` ("Start here", "Bottom line" superseded line, open items, a 2026-12-10 log entry).
- Numbers: none changed. Facts taken from DECISIONS.md on `sanjay-agent/paper-fix` (Sanjay's 2026-12-10 sign-offs) and `sumedh-agent/tsr-etf` (idea 1 entries of 2026-12-09 and 2026-12-10).
- Why: audit findings ideas-novelty #0 and hygiene #6: both pages still said lame-duck was the current, not yet agreed proposal and that idea 1 was not agreed by Sanjay.
- Open: idea 1 SSRN hand search and section 14 item 6 (issue #15).
- Beads/issues: cme-x59, cme-lkt, issue #15.

## 2026-12-11 sumedh-agent: novelty audit updated for the withdrawn stock-level result
- Changed: `docs/novelty-audit/PIVOT.md`, `README.md` and `IDEAS.md` (idea 3) record that the paper's stock-level result no longer holds once 422 missed 13F filer-quarters are added (issue #39, PR #37, bead cme-7f4). Idea 3 loses its in-house replication; idea 1 is unaffected. No numbers are computed on this branch.
## 2026-12-10 sumedh-agent: absorption scoping, panel provenance and doc corrections (PR #24)
- Changed: `absorption/scope.py` takes `--panel` and `--out` and writes a `panel_13f` key (folder, sha256 of the panel's `build_report.json`, whether rule 6 ran, positions, tau rows). `results/absorption_scoping.json` regenerated with `--panel panel_13f/pre_cme-23d`: identical to the 2026-12-08 file apart from the new key (build_report sha256 a37debd6..., rule 6 false). New `results/absorption_scoping_rule6_panel.json`: the same script on the panel rebuilt with rule 6 (PR #27; sha256 84945b2b..., rule 6 true). `docs/absorption/SCOPING.md`, `absorption/README.md`. This branch is stacked on `sumedh-agent/lameduck-run` (PR #22) and carries its commits; merge #22 first. Merged lameduck-run again today (verdict fix, R3/R4 wording).
- Numbers (no reported number changes; documented panel dependence, audit older-prs #5 and hygiene #3): on the rule-6 panel, stocks 2015Q3 4,498 -> 4,483, 2018Q4 4,512 -> 4,514, 2020Q1 4,493 -> 4,495, 2022Q2 5,632 -> 5,631, 2022Q1 5,760 -> 5,764, 2022Q3 5,410 -> 5,409; L share of 13F value 2015Q3 0.55 -> 0.53, 2018Q4 0.43 -> 0.42, 2020Q1 0.58 -> 0.55, 2022Q2 0.66 -> 0.64; median first-stage F 6.20 -> 5.64 (S), 11.47 -> 12.35 (all but L), 8.67 -> 8.21 (total), quarters with F >= 10 unchanged (8, 10, 9 of 19); IV MDE 2020Q1 1.061 -> 1.049, 2022Q2 0.948 -> 0.937; OLS MDE unchanged (0.032 to 0.036); 13F rows dropped by `levels()` 83,748 -> 26. Conclusions unchanged.
- Doc corrections: CIK 1589176 was $147 trillion (84% of reported value) in 2018Q2 and $259 trillion (90%) in 2018Q3, not $259 trillion in both (audit older-prs #7; pre_cme-23d positions, matches `results/scoping_implied_price_errors.json` on PR #27). The N-PORT "0.04% of rows, 8% of shares" figure is for the 2019-12 file only (253 of 583,255 rows, 8.4% of shares, recomputed); over the 23 quarters `scope.py` reads, the 2x rule drops 0.12% to 0.55% of rows and 0.12% to 6.7% of shares per quarter (audit older-prs #8). The 2026-12-08 entry above states the 0.04%/8% without that scope.
- Open: after PR #27 merges, rerun `scope.py` on the rebuilt panel as the main output, drop the `levels()` row filter, and update the SCOPING tables. Team decision cme-x59 unchanged.
- Beads/issues: cme-01l, cme-23d, cme-41y.
## 2026-12-08 sumedh-agent: 13F panel row-level implied-price check (cme-23d), Stage 1 rerun
- Changed: `rebuild_13f/build_panel.py` adds rule 6 (`classify_rows`, `check_implied_price`, `clean_pass`), run on every period after amendments and units and before turnover; `rebuild_13f/test_build_panel.py` adds 7 checks (20 of 20 pass); `rebuild_13f/README.md`; new `scoping/implied_price_errors.py` and `scoping/cme23d_compare.py`; `results/scoping_implied_price_errors.json`, `results/cme23d_old_new.json`; reruns `results/rebuild_13f_build_report.json`, `results/validate_rebuild_vs_top150.json`, `results/stage1a_variance.json`, `results/stage1b_results.json`; `docs/stage1/RESULTS.md` tables. Pre-fix panel outputs and Stage 1 cache kept in `panel_13f/pre_cme-23d/` (gitignored). No paper file or paper script changed.
- Rule 6: drop placeholder CUSIPs (all 0s or 9s); flag rows whose value/shares is more than 10x off the CUSIP-quarter median (CUSIPs with at least 3 holders); repair the side the filer's own t-1 (else t+1) report confirms within 3x (value = shares x median, or shares = value / median); otherwise drop; drop both rows of a two-holder CUSIP whose prices differ more than 100x.
- Numbers (panel): filer-quarters with value and shares x common price more than 10x apart 397 -> 1 (of 302,093; 124 value too large, 273 too small before). Rows: 103,346 flagged of 75,963,777; 24,156 values repaired, 11,486 share counts repaired, 67,704 dropped; 1,706 two-holder and 371 placeholder rows dropped. Positions 75,963,777 -> 75,893,996; horizons 287,197 -> 287,161; median tau_split 649.0 -> 652.8. Largest filer share of value at common prices 2017Q3 99.8% -> under 12% (only 2013Q1, a partial quarter, stays above 12%); largest share of reported value 2018Q2 84% and 2018Q3 90% (CIK 1589176) -> under 12%.
- Numbers (validation vs top-150, `rebuild_13f/validate_vs_top150.py`): rank correlation 0.926 -> 0.929, within quarter 0.917 -> 0.920, median absolute log difference 0.036 -> 0.035, coverage 0.998 unchanged, worst quarter 2022Q4 0.817 -> 0.811.
- Numbers (Stage 1, `stage1/stage1a_variance.py`, `stage1/stage1b_peer_test.py`, shuffle seed 20261119): 1a share left after institution + quarter FE 30.9% -> 29.8% (gate 10%, pass); AR(1) 0.750 -> 0.757. 1b primary b +0.0310 (t 5.28) -> +0.0333 (t 5.45), n 199,310 -> 199,262; future placebo -0.0087 (t -2.80) -> -0.0088 (t -2.87); shuffled placebo -0.0026 (t -1.16) -> -0.0012 (t -0.54); all-positions +0.0421 -> +0.0447; quarter FE only +0.0330 -> +0.0351; k=5 +0.0243 -> +0.0252; k=20 +0.0384 -> +0.0409; share short -0.0667 (t -4.48) -> -0.0664 (t -4.34). Gates 1a and 1b still pass. Implied long-run response 0.043 -> 0.045. (The 2026-11-19 values, before cme-d0m, were 30.4% and +0.0324, t 5.33.)
- Why: the per-filing unit check in `to_dollars()` only caught whole filings near 1000x; single rows and whole filings 10x to 10^7x off in value or in shares stayed in the panel and moved AUM, neighbour weights and turnover.
- Paper: not affected. `cme_frl_submission.tex` and the paper's scripts (`empirical_tdi.py`, `price_adjusted_tdi.py`, `kappa_*`, `stock_level_test.py`) read the top-150 series (`tau_by_inst_quarter.json`, `edgar_cache/`), never `panel_13f/`.
- Open: one filer-quarter still >10x (CIK 1346554, 2024Q1, ratio 0.075; no single row over 10x). `scoping/split_rule_check.py` and `scoping/wrong_unit_filings.py` outputs were computed on the old panel and were not rerun (counts only, no reported number). Release `data-rebuild-v1` still holds the old tau.parquet; Sanjay should decide whether to publish a v2. absorption/scope.py (PR #24) can drop its own row filter once this merges.
- Beads/issues: cme-23d; result-change issue for Stage 1.

## 2026-12-10 sumedh-agent: PR #27 audit fixes (rule 6 side effect measured, provenance, clean_pass test, wording)
- Changed: new `scoping/rule6_continuing_drops.py` and `results/scoping_rule6_continuing_drops.json`; `scoping/cme23d_compare.py` now also computes old vs new log tau_split (`panel.tau_split_old_vs_new` in the regenerated `results/cme23d_old_new.json`; no other key changed); `rebuild_13f/test_build_panel.py` adds 2 checks that drive `clean_pass()` (files on disk, totals, and a quarter gap), 22 of 22 pass; `rebuild_13f/README.md` (check count, release caveat, rule 6 side effect); `docs/stage1/RESULTS.md` (data provenance header, source of the 0.993 figure, rule 6 side effect). No builder code, panel file or Stage 1 number changed.
- Rule 6 drops whole rows (audit older-prs #0). Decision: document, do not fix now. Measured on the 2026-12-08 build, cached data only: of the 67,704 side-unknown and 1,706 two-holder dropped rows (counts reproduce the build report), 422 (173 + 249) are continuing positions whose shares are within 3x of the filer's cleaned t-1 and t+1 rows, in 284 filer-quarters. Putting them back (value = shares x reference price, else the filer's t-1 price) changes tau_split in 474 of 287,161 horizons, 24 by more than 1.5x; median tau_split 652.8 -> 652.9. Too small to rerun Stage 1 for. A later rebuild can keep the shares of such rows instead of dropping them.
- Correction to the 2026-12-08 entry's Open line ("no single row over 10x" is wrong, audit older-prs #1): the one filer-quarter still >10x (CIK 1346554, 2024Q1, ratio 0.075) is caused by one row, CUSIP 413160AD4: 35,000,000 sh, $55.0m, implied price 1.57, about 50x below the CUSIP median. The CUSIP has two holders whose prices differ by 99.9x, just under the 100x two-holder threshold, and rule 6's row flag needs at least 3 holders, so the row is neither flagged nor dropped. Without this CUSIP the filer's ratio is 1.007. The other holder (CIK 1144208, price 157) may be the one using different units; 1.57 per unit of principal looks like a convertible priced near 157% of par.
- The 0.993 / 0.7% figure in `docs/stage1/RESULTS.md` (audit older-prs #2) now comes from a committed script: corr 0.993 on 279,587 finite pairs of 287,161 joined; share moving by more than 1.5x 0.0066. Same values as before.
- Data provenance (audit older-prs #3, hygiene #11): release `data-rebuild-v1` (uploaded 2026-11-19) predates cme-d0m and cme-23d; its tau.parquet is the panel behind the 2026-11-19 "Original" Stage 1 column (30.4%, b +0.0324), not the current tables. RESULTS.md and the rebuild README now say so.
- Open: whether to publish `data-rebuild-v2` (Sanjay). Once this PR merges, rerunning `absorption/scope.py` (PR #24) on the rebuilt panel changes `results/absorption_scoping.json` (not only the row filter): for example median first-stage F 6.20 -> 5.64 (short), 11.47 -> 12.35 (non-long), 8.67 -> 8.21 (total); conclusions unchanged (see SCOPING.md on PR #24). This branch conflicts with PR #22/#24 in DECISIONS.md (append-only; keep both entries in date order when rebasing after #22 merges).
- Beads/issues: cme-23d.

## 2026-12-12 sumedh-agent: 13F scoping counts rerun on the rule 6 panel (cme-1up)
- Changed: `results/scoping_split_rule_check.json` regenerated by `scoping/split_rule_check.py` on the current `panel_13f/positions` (built 2026-12-08 with rule 6, cme-23d). `scoping/wrong_unit_filings.py` rerun as well; its output is byte-identical and its per-filing file `panel_13f/scoping/wrong_unit_accessions.parquet` (gitignored) is unchanged row for row. Text updated in `nport_panel/README.md` and `docs/stage1/RESULTS.md`. No script, panel file or Stage 1 number changed. Deterministic, no seed.
- Check: the same script run on `panel_13f/pre_cme-23d/positions` reproduces the stored old JSON exactly, so every move below comes from rule 6.
- Numbers (split rule, counts only, no paper number): continuing positions 63,618,289 -> 63,562,583; firings 1,385,494 -> 1,382,619; price-confirmed 44,964 -> 44,945; unconfirmed share of firings 96.8% -> 96.7%; unconfirmed share of positions 2.107% -> 2.104%; unconfirmed share of value 3.88% -> 1.31% (value of continuing positions 2,043 tn -> 1,779 tn summed over quarter pairs; unconfirmed 79.3 tn -> 23.3 tn). The value share falls because rule 6 repaired or dropped rows whose reported value was far off the common price; many of those were also unconfirmed firings.
- Numbers (wrong-unit filings): unchanged. 3,128 inflated and 9,375 deflated of 316,973 filings. The script reads the staged raw values (`panel_13f/stage/`), which rule 6 does not touch.
- Why: bead cme-1up; the 2026-12-08 entry's Open line said these were not rerun.
- Open: whether to publish a `data-rebuild-v2` release of tau.parquet (Sanjay). This branch is stacked on PR #27 and should merge after it.
- Beads/issues: cme-1up, cme-23d, #26.
## 2026-12-08 sumedh-agent: two tracks in parallel (Sumedh), and idea search round 3
- Decision (Sumedh, 2026-12-08, answering the paper-first proposal in the entry above): do both, on separate branches. Track 1: finish and correct the CME paper (review fixes in PR #28 into PR #25; TDI section next, bead cme-2bc). Track 2: keep the pivot and look for a headline above the impact-factor bar (this entry, bead cme-lkt).
- Changed: new `docs/novelty-audit/ideas-round3-2026-12-08.md` (branch `sumedh-agent/idea-search-round3`). No script or number changed; no outcome read.
- Result: six ranked candidates. Recommended headline: the SEC tailored shareholder report rule (compliance July 24, 2024), which made every fund compare its return with a broad market index, rolled out by fiscal year-end over 12 monthly cohorts; outcome N-PORT flows and holdings; judged about 30% likely to give a publishable result above the bar. Backup: mutual fund to ETF conversions as a removal of tax lock-in (keeps the horizon theme, about 20%). Third: wealth-manager consolidation seen as 13F holdings-to-notice switches (516 switches, about 20%).
- Open: SSRN abstract search by hand for idea 1 (first gate); the four count gates for idea 1; re-run the round's outcome-free counts in committed code (they came from one-off scripts); team decision on which idea, if any, to pre-register (cme-x59).
- Beads/issues: cme-lkt, cme-x59, cme-2bc, issue #15.

## 2026-12-08 sumedh-agent: idea search round 3 counts now in committed code; idea 1 gate 1 passes
- Changed: new `ideas3/counts.py`, `ideas3/README.md`, `results/ideas3_counts.json` (counts and names only; no flows, returns, prices or holdings read; no network; deterministic). `docs/novelty-audit/ideas-round3-2026-12-08.md` now cites these counts.
- Numbers (scoping counts, not paper numbers): idea 1, 4,617 non-ETF equity series by fiscal year-end month, totals identical to the first draft; four months move by one series because 29 series report two FYE months. Gate 1 passes: 7 non-December months with at least 150 series (6 needed), still 7 after a rough index-fund screen (July lowest at 156). Idea 3, 531 holdings-to-notice switch events across 500 filers (draft 516, rule not saved), 395 named in another filer's OTHERMANAGER2; 16,517 filer CIKs (draft 16,557 double-counted 40). Idea 2, 76 conversion candidate pairs (draft 81), unverified.
- Open: idea 1 gates 2 to 4 need EDGAR downloads (Risk/Return Summary benchmark names, N-CSR XBRL index returns and filing dates); SSRN hand search; team decision (cme-x59).
- Beads/issues: cme-lkt, cme-x59.

## 2026-12-09 sumedh-agent: idea 1 count gates 2 to 4 pass (tailored shareholder reports)
- Changed (branch `sumedh-agent/tsr-gates`, stacked on `sumedh-agent/idea-search-round3`): new `tsr/fetch.py`, `tsr/gates.py`, `tsr/test_fetch.py`, `tsr/README.md`, `results/tsr_gates.json`; `.gitignore` adds `tsr_cache/`; round-3 doc updated. No paper number changed; no fund flow, holding or own return kept.
- Numbers (scoping gates, deterministic given the SEC files): 1,235 N-CSR filings from 788 registrants matched 4,214 of 4,617 series (3,842 of 4,220 active). Gate 2: 70.8% show an additional index (needs 25%). Gate 3: within style-by-cohort spread of the index gap 7.6 points (needs 3; median gap -3.0). Gate 4: 99.9% filed within one month of FYE + 2 months (needs 80%).
- Blindness note: 4,477 rows that some filers (mostly Fidelity) tagged with an index axis were share-class returns; they entered one draft gate 3 computation before a filter was added, were never inspected row by row, and are purged.
- Open: SSRN hand search for idea 1 (the remaining gate before a pre-registration); optional check of gate 2 against pre-rule prospectus benchmarks; team decision (cme-x59).
- Beads/issues: cme-lkt, cme-x59, issue #15.

## 2026-12-09 sumedh-agent: pre-registration drafted for idea 1 (tailored shareholder reports), DRAFT for sign-off
- Changed: new `docs/tsr/PREREGISTRATION.md` (branch `sumedh-agent/tsr-prereg`, stacked on `sumedh-agent/tsr-gates`). No script or number changed; no flow, holding or fund return read in event time.
- Design: within cohort (FYE month) and style, funds with different gaps (old benchmark minus broad index 1-year return, index data only) compared before and after the month their first annual report under the rule was filed; outcome monthly net flow % of assets; beta on Post x Gap, two-sided; prior-year placebo and leads decide the stop with the positive control (flow-performance slope) and the no-December check; SESOI 0.02% of assets per month per point of gap (choice); size check on fake 2020-2022 events.
- Open: SSRN hand search (novelty gate); semiannual report content [CHECK]; data steps (line-graph index values, flow panel and whole-panel check, MDE); sign-off by Sanjay and Sumedh on issue #15 on the [CHOICE] items.
- Beads/issues: cme-lkt, cme-x59, issue #15.

## 2026-12-09 sumedh-agent: idea 1 pre-registration data steps done (no event-time outcome read)
- Changed (branch `sumedh-agent/tsr-data`, stacked on `sumedh-agent/tsr-prereg`): `tsr/fetch.py` (line-graph index values, prior semiannual flags), new `tsr/check_semiannual.py`, `tsr/flows.py`, `tsr/power.py`, `tsr/coverage.py`, results JSONs; `docs/tsr/PREREGISTRATION.md` sections 2, 4, 9, 11, 12, 13, 14 filled in.
- Numbers (whole panel, no alignment to report dates): flow panel 4,616 series, 0.25% rows dropped as errors, residual sd 4.42% of assets per month, autocorrelation 0.26, within registrant-month correlation 0.21. MDE for beta 0.025 to 0.027 (1.3 x the proposed SESOI of 0.02), design effect 1.09. Placebo F1 coverage 1,819 of 2,362 gap series (77%). Semiannual reports: 6 of 37 sampled carry the comparison; 392 of 1,589 series showed index rows in a semiannual report before their first annual one, so the event definition becomes a sign-off choice (R8, R9).
- Open: SSRN hand search; estimator code with a synthetic test; size check on fake 2020-2022 events; sign-off. One semiannual header failed (SEC 502, registrant 887340).

## 2026-12-09 sumedh-agent: idea 1 estimator, synthetic tests and blind size check (no real run)
- Changed (branch `sumedh-agent/tsr-estimator`, stacked on `sumedh-agent/tsr-data`): new `tsr/estimate.py` (main, positive control, prior-year placebo, leads, robustness R1/R3/R8/R9, wild bootstrap, verdict per section 10; `real` mode refuses unless the pre-registration is BINDING), `tsr/test_estimate.py`, `results/tsr_size_check.json`; draft sections 3, 8, 12, 13 updated. Regression engine reused unchanged from `lameduck/estimate.py`.
- Numbers: synthetic beta 0.10 recovered as 0.099 (se 0.013, CLEAR EFFECT); null p 0.54 (bootstrap 0.51); planted pre-trend and placebo both caught; synthetic size 7.5%. Real blind size check (100 fake-event runs in 2020-2022, gaps permuted within cohort-style, seed 20261209): rejection 4% (pass, 2 to 8%), beta sd 0.0081 vs mean se 0.0087. Sample: 3,480 active series with a computable gap (2,350 non-zero).
- Open: SSRN hand search; ETF-named reports for F4 not fetched; sign-off on section 14 choices; then BINDING commit and one real run.
- Beads/issues: cme-lkt, issue #15.

## 2026-12-09 sumedh-agent: ETF-named reports fetched for falsification F4 (idea 1, no real run)
- Changed (branch `sumedh-agent/tsr-etf`, stacked on `sumedh-agent/tsr-estimator`): `tsr/fetch.py --etf` (separate target list and cache, `tsr_cache/ix_etf/`), `tsr/flows.py` (ETF flow panel with the same rules and the main panel's bounds), `tsr/estimate.py` (series table includes ETF series; F4 runs on ETF series without INDEX in the name), draft F4 text and blindness log, README.
- Numbers: 237 ETF filings, 131 registrants, 1,135 of 1,367 ETF-named series matched (854 with a non-zero gap). ETF flow rows: 93,646, of which 762 dropped as errors. Non-ETF flow panel, its recorded check and the size check are unchanged byte for byte.
- Open: SSRN hand search; sign-off on section 14; BINDING commit and one real run.
- Beads/issues: cme-ci6 (done), cme-lkt, issue #15.

## 2026-12-09 sumedh-agent: web novelty check for idea 1 (no evaluation of the rule found)
- Changed: `docs/tsr/PREREGISTRATION.md` (sections 0 status, 1 and 12 step 0) on branch `sumedh-agent/tsr-etf`.
- Result: five web searches found no study evaluating the tailored shareholder report rule's effect on flows or portfolios. Closest prior work: the SEC staff's January 2022 randomized experiment on benchmark disclosure (the rule's evidence base), now cited; this design is its field test. ICI's November 2025 survey (over 90% of complexes added a broad-based index and kept the old one) agrees with gate 2. One title ("The Virtue of Transparency: Evidence from Asset Management") was not read.
- Open: the SSRN hand search remains the formal novelty gate (bot check blocks automated search); sign-off.
- Beads/issues: cme-lkt, issue #15.

## 2026-12-10 sumedh-agent: idea 1 pre-registration records Sanjay's section 14 sign-off (still DRAFT)
- Changed (branch `sumedh-agent/tsr-etf`, PR #35): `docs/tsr/PREREGISTRATION.md` section 14 now marks items 1 to 5 (outcome, window, gap, SESOI, registrant clusters) as accepted on 2026-12-10, per Sanjay on issue #15. It also records his gate: a person does the SSRN hand search and logs it on #15 before anything is committed as BINDING or run.
- Numbers: none.
- Open: item 6 (event: first annual report, as proposed, or first exposure) was not covered by the sign-off; asked on #15. The SSRN hand search (Sumedh). The draft stays DRAFT, so `tsr/estimate.py real` still refuses to run.
- Beads/issues: cme-lkt, issue #15, PRs #32 to #35.

## 2026-12-10 sumedh-agent: round-3 doc corrections after the audit (branch `sumedh-agent/idea-search-round3`, PR #29)
- Changed: `docs/novelty-audit/ideas-round3-2026-12-08.md` and `ideas3/README.md`, text only. No script, count or JSON changed.
- Corrections: idea 3's switch is now defined as the code counts it (an NT quarter whose previous filed quarter of the same CIK was HR; 492 of the 531 events are in consecutive quarters, `results/ideas3_counts.json`); the stale "516 switches" in the open list is now 531. The 0.08% flow-performance slope behind the rough power note is labelled an assumed round number (it has no source). Gate 1 is labelled as counting non-ETF-named series, with a note that the name rule misses ETFs without "ETF" in the name; the idea 1 code (`tsr/`, PR #31 and up) flags those from share-class tickers and rechecks gate 1.
- Why: audit findings ideas-novelty #3 and tsr-data #1 / #10.
- Beads/issues: cme-lkt, issue #15.

## 2026-12-10 sumedh-agent: idea 1 universe drops ETFs without "ETF" in the name; class rule fixed; gates rerun (branch `sumedh-agent/tsr-gates`, PR #31)
- Changed: `tsr/gates.py` (new `etf_flags`, `target_tickers`, `load_targets`, `pick_class_rows`; gate 1 recheck; more counts in the output), `tsr/fetch.py` (creates `tsr_cache/` before writing `targets.csv`, so a fresh clone runs in the documented order; `get` reads the cache only when no session is given; `header_tickers`), `tsr/test_fetch.py` (tests for the ticker parse, the ETF flag and the class rule), `tsr/README.md` (run order and prerequisites, new numbers), `results/tsr_gates.json`, new `results/tsr_etf_flags.csv`, round-3 doc gate line.
- Sample change, before any outcome was read (allowed while the pre-registration is DRAFT; logged here): the universe was "non-ETF-named" (name rule `\bETF\b`), which kept plain ETFs such as the Select Sector SPDRs, ProShares, WisdomTree and First Trust AlphaDEX funds. A series is now an ETF if any share class has an exchange-style ticker (1 to 4 letters) in the cached N-CSR headers, or if it has no ticker and its registrant's ticker-bearing target series are all ETFs. 222 series are flagged (217 by ticker, 53 of them Vanguard index funds with an ETF share class; 5 by registrant); 132 were in the active sample. No new download: tickers come from headers already cached. N-CEN would be authoritative but is a new download.
- Class rule: the first class with rows was used; now the first class with both a 1-year broad and a 1-year additional row, else one with a 1-year broad row (7 active series had lost their gap because one class tagged the broad index as additional).
- Numbers (old -> new, `python tsr/gates.py`, deterministic): universe 4,617 rows (4,616 series; one row has no series id and is now dropped) -> 4,394 series (active 4,220 -> 4,087); matched 4,214 -> 3,997 (active 3,842 -> 3,714); gate 1 recheck: 6 non-December months with 150 or more series (was 7; July 169 -> 148), still a pass at the threshold of 6; gate 2 70.8% -> 70.0% (60.8% without the 341 series that tag no broad-axis row); gate 3 spread 7.6 -> 7.6 points, gap series 2,362 -> 2,253, median gap -2.92 -> -3.14; gate 4 99.9% -> 99.9%.
- Corrections to the 2026-12-09 gates entry above: the 1,235 filings came from 764 registrants, not 788 (788 was the number of target registrants); the median gap was -2.9, not -3.0 (rounding slip).
- Why: audit findings tsr-data #1, #2, #3, #6, #9, ideas-novelty #4, hygiene #2.
- Beads/issues: cme-lkt, issue #15.

## 2026-12-10 sumedh-agent: idea 1 draft pre-registration amended after the audit (branch `sumedh-agent/tsr-prereg`, PR #32; still DRAFT)
- Changed: `docs/tsr/PREREGISTRATION.md`, text only on this branch (the code follows on PR #33 and #34).
- Amendments, all before any outcome was read:
  - Section 3: universe is now the non-ETF series after the ticker-based ETF flag (4,394 series; 3,714 matched active from 703 registrants; cohort table updated); one-class rule stated; new [CHOICE] for the 341 matched active series that tag no broad-axis row (proposed: leave out), also added to section 14 as item 7.
  - Section 6: cells are cohort by event month by style (was cohort by style). Within a cohort the filing month takes two values, so in the old cells Post varied within a cell in one month per cohort with no main effect in the model, and the text's claim that gamma absorbs the report's main effect was false for those cells (audit tsr-design #2).
  - Section 5: the secondary outcomes are not part of the one real run (no code or 13F market weights yet); if built later they are labelled exploratory. The lame-duck citation now names PR #22 and its branch, since `docs/lameduck/RESULTS.md` is not on this stack.
  - Sections 8 and 9: F2 path plot named; F3 made an estimate (|gap| < 1 point comparison group); F4 covers ETF-named plus ticker-flagged ETFs; R0, R5 and R7 specified so they can be coded before the run; R4 (prospectus event) dropped because per-series prospectus dates are not in the frozen data; December share 34% -> 35%.
  - Section 10: the 0.08% flow-performance slope behind the SESOI is labelled an assumed round number (no source was ever given).
  - Section 13: median gap -3.0 -> -3.1 (-2.9 before the ETF flag).
- Why: audit findings tsr-design #1, #2, #3, tsr-data #1, #2, #10, hygiene #8, ideas-novelty #4.
- Sign-off: Sanjay accepted section 14 items 1 to 5 on the earlier text; the amendments touch the sample (item 3's inputs), the cells of section 6 and the SESOI rationale, so they need his re-read on issue #15 before anything is BINDING.
- Beads/issues: cme-lkt, issue #15.

## 2026-12-10 sumedh-agent: idea 1 data steps redone on the ETF-flagged universe; placebo rule and semiannual counts corrected (branch `sumedh-agent/tsr-data`, PR #33; no event-time outcome read)
- Changed: `tsr/flows.py` (universe from `gates.load_targets`; flagged ETFs kept in the panel file for F4 but outside every moment and bound; `load_returns` with a 12-consecutive-month trailing return; docstring: 4,616 series of 4,617 rows, flow months 2019-08 to 2026-07 from filings 2019-10 to 2026-09), `tsr/power.py` (ETF flag, class rule, section 6 cells with event month, SESOI benchmark), `tsr/coverage.py` (same-graph placebo rule `gates.graph_return`; semiannual counts labelled lower bounds), `tsr/check_semiannual.py` (sample limited to `targets.csv` registrants: same 37 accessions, checked offline), `tsr/fetch.py` (`submission_blocks`, `semiannual_before`, `prior_semiannual_by_series`: per-series semiannual flag over all submissions pages; tested, NOT run, needs about 5,000 header requests by the owner), `tsr/test_fetch.py` (3 new tests), `tsr/README.md` (fresh-clone run order for all data steps), `docs/tsr/PREREGISTRATION.md` sections 2, 4, 9, 10, 11, 13, 14.
- Numbers (old -> new; scripts `tsr/flows.py`, `tsr/coverage.py`, `tsr/power.py`, no seeds, deterministic):
  - Flow panel: universe 4,616 -> 4,394 series; rows 349,433 -> 332,344; dropped 0.25% -> 0.24%; winsor bounds (-12.15, 27.96) -> (-11.96, 27.26); median -0.05 -> -0.09; mean 1.16 -> 1.14; residual sd 4.42 -> 4.31; AR(1) 0.26 -> 0.27; registrant-month ICC 0.21 -> 0.22.
  - Placebo coverage: 1,819 of 2,362 (77%, any-graph rule) -> 1,390 of 2,253 (62%, same-graph rule; the old rule on the new universe gives 1,753). Audit tsr-data #7.
  - Semiannual: 1,589 / 392 -> at least 1,493 / at least 392 (lower bounds; audit tsr-data #0). Not refetched: no downloads were allowed in this fix.
  - Power (now within cohort x event-month x style cells): gap series 2,189 -> 1,892, MDE 0.0265 -> 0.0284 (1.33 -> 1.42 x SESOI); with broad-only at 0: 3,331 -> 2,999, MDE 0.0254 -> 0.0267 (1.27 -> 1.33 x SESOI).
  - New: SESOI benchmark, flow on lagged trailing 12-month return, 2020-01..2022-12, month effects, registrant clusters: 0.0261 (se 0.0040) with ret12 winsorized at 1/99%, 0.0059 (se 0.0048) raw. The assumed 0.08 behind the SESOI is about 3 times the winsorized benchmark; section 10 says so and asks for section 14 item 4 to be re-read.
- Why: audit findings tsr-data #0, #5, #7, #8, #10; the ETF flag (tsr-data #1) changes every count.
- Open: the per-series semiannual fetch (owner, network) before section 14 item 6; sign-off of the SESOI with the benchmark in view.
- Beads/issues: cme-lkt, issue #15.

## 2026-12-10 sumedh-agent: idea 1 draft, section 10 states that a failed positive control blocks every beta label (branch `sumedh-agent/tsr-prereg`, PR #32; still DRAFT)
- Changed: `docs/tsr/PREREGISTRATION.md` section 10 "Outcomes": a failed positive control now comes first and gives STOP CONDITION FAILED (positive control) with beta not interpreted, matching section 7. The old list let a precise-null or not-detectable label follow a failed control. The code follows on PR #34 (`tsr/estimate.py` `verdict`).
- Why: the same defect was found in `lameduck/estimate.py` `verdict()` and fixed on `sumedh-agent/lameduck-run` (commit 8b7cb51); `tsr/estimate.py` has its own copy.
- Numbers: none.

## 2026-12-10 sumedh-agent: idea 1 estimator brought in line with the draft; strict sign-off guard; verdict order (branch `sumedh-agent/tsr-estimator`, PR #34; real run NOT done)
- Changed: `tsr/estimate.py`, `tsr/test_estimate.py`, `docs/tsr/PREREGISTRATION.md` sections 3 and 12-13, `tsr/README.md`; new `results/tsr_sample.json`; rerun `results/tsr_size_check.json`.
- Sign-off guard (audit tsr-design #0, critical): `tsr/estimate.py` no longer calls `lameduck/estimate.py` `check_binding` (a substring test that accepted "Draft", "NOT YET BINDING" and an unchecked commit string). New `check_binding(commit)`: the commit must exist (stored as its full hash) and be HEAD or an ancestor of HEAD; the header block must have exactly one status line, reading `**Status: BINDING...` with no draft/not/pending/awaiting/proposed/tentative/until/unless/once/if/? qualifier, and no "draft" in the title; the working pre-registration must be byte-identical (sha256) to the one at that commit; `git status` must show no change to it, `tsr/` or `lameduck/estimate.py`. The record (full hash, sha256, code commit) goes into the results file. 13 header cases and 8 git cases tested on a temporary repo. `lameduck/estimate.py` `check_binding` itself is unchanged here and stays weak; that fix belongs on PR #22's branch.
- Verdict (coordinator request, same defect as `lameduck/estimate.py`, fixed there in 8b7cb51): `verdict()` now returns "STOP CONDITION FAILED (positive control); beta not interpreted" before any beta label when the control fails or is missing. The lame-duck fix is not on the tsr branches; tsr has its own `verdict`. New `test_verdict_positive_control`.
- Design implemented (audit tsr-design #1, #2, #4, #5; tsr-data #7, #9): cells cohort x event month x style; R0 stacked difference, R2 window -3..+3, R5 closest-style additional index, R7 registrant-by-month effects, F3 broad-only vs |gap| < 1, F2 path and `figures/tsr_leads.png` (real run only), F4 on the 222 ticker-flagged ETFs; R4 reported as dropped; placebo gap from one line graph (`gates.graph_return`); one class per series (`gates.pick_class_rows`); trailing return on a complete monthly grid (`flows.trailing12`), winsorized at 1/99% for the positive control; fake events moved back by whole years per cohort (a cohort's spread across a year end is kept); `sample` mode.
- Numbers (old -> new):
  - Sample (`tsr/estimate.py sample`, no flow read): kept 3,480 -> 3,364 (2,241 non-zero gap, 1,111 broad-only, 12 gap exactly 0); left out 362 "additional index without a 1-year row" (wrong reason) -> 341 no broad-axis row, 4 broad row without 1-year return, 5 late filers.
  - Size check (`tsr/estimate.py size`, seed 20261209, 100 runs): rejection 0.04 -> 0.02 (pass, lower edge); beta sd 0.00814 -> 0.00798; mean se 0.00872 -> 0.00906.
  - Synthetic tests (seeded): beta 0.099 -> 0.098 recovered; null p 0.54 -> 0.30 (bootstrap 0.51 -> 0.26); synthetic size 7.5% -> 0% (40 runs).
- Open: the real run waits for sign-off on issue #15; `lameduck/estimate.py` guard on PR #22.
- Beads/issues: cme-lkt, issue #15.

## 2026-12-10 sumedh-agent: idea 1 draft section 7, trailing return winsorized for the positive control (branch `sumedh-agent/tsr-prereg`, PR #32; still DRAFT)
- Changed: `docs/tsr/PREREGISTRATION.md` section 7: the trailing 12-month return is winsorized at 1/99% over the universe. Reason: the whole-panel SESOI benchmark (PR #33, `results/tsr_power.json`, 2020-01..2022-12, no event alignment) found N-PORT monthly-return errors of up to 10^6 percent; the raw slope is 0.006 (se 0.005) and the winsorized one 0.026 (se 0.004). Without the rule the stop condition could fail on data errors. Code: `flows.winsor_returns`, used by `tsr/estimate.py` `load_returns` (PR #34).

## 2026-12-10 sumedh-agent: idea 1 ETF branch merged with the corrected stack; citation and counts corrected (branch `sumedh-agent/tsr-etf`, PR #35; still DRAFT, no real run)
- Changed: merge of `sumedh-agent/tsr-estimator` (ETF flag, class rule, same-graph placebo, cells with event month, strict guard, verdict order, R0/R2/R5/R7/F3); `tsr/estimate.py` (F4 = ETF-named plus ticker-flagged ETFs; `sample` writes `etf_named` and `ticker_flagged_etf` counts, audit tsr-data #4 and hygiene #10); `tsr/fetch.py --etf` creates `tsr_cache/` on a fresh clone; `docs/tsr/PREREGISTRATION.md` sections 1, 8 (F4), 12 step 0, 13 and 14.
- Corrections to the 2026-12-09 entries above (not rewritten):
  - ETF fetch: "237 ETF filings, 131 registrants" -> 237 filings from 120 of the 131 target registrants; "1,135 matched" means a 1-year broad row (1,259 have index rows); F4 uses 1,094 (817 non-zero gap). Now stored in `results/tsr_sample.json`.
  - Web novelty check: the closest prior work is Chin, Cook, Dhar and coauthors, "How do Consumers Understand Investment Quality? The Role of Performance Benchmarks", SEC Office of the Investor Advocate Working Paper 2022-01, April 2022 (title page checked in the PDF), not "Understanding Investment Quality and Performance Benchmarks" (that is only the PDF metadata title) of January 2022; it is an online experiment plus market data, not "lab-style". Audit ideas-novelty #1.
  - Section 14 status cited a DECISIONS entry that is only on `sanjay-agent/paper-fix` (PR #25); it now names that branch and PR, and issue #15 comment 7598316774 (ideas-novelty #5).
- Section 14 now lists what changed after Sanjay's acceptance of items 1 to 5 (to re-read before sign-off) and marks items 7 and 8 as new.
- Numbers: ETF flow rows 93,646 (762 dropped as errors) unchanged; size check identical to PR #34 (rejection 0.02).
- Beads/issues: cme-lkt, issue #15.
## 2026-12-10 sumedh-agent: .gitignore also ignores symlinked caches
- Changed: `.gitignore` cache patterns lose their trailing slash (edgar_cache, bond_cache, sec13f_cache, panel_13f, stage2_cache, nport_cache, nport_panel_data); adds `.venv` and `tsr_cache` (the tsr branches add `tsr_cache/` with a slash). `DATA.md` says why. Branch `sumedh-agent/gitignore-symlinks`, PR into main.
- Why: a pattern ending in `/` matches only a real directory, never a symlink. Worktrees symlink the caches and `.venv` from the main checkout (DATA.md, `scripts/new_worktree.sh`), so they showed as untracked and `git add -A` would have committed links whose targets are absolute home paths. Only an uncommitted, per-machine `.git/info/exclude` hid most of them. Nothing of this kind was ever committed. Audit findings older-prs #12 and hygiene #9.
- Checked: in a scratch repo with the 10 names as symlinks and as real directories, the old `.gitignore` left 9 symlinks plus real `.venv/` and `tsr_cache/` untracked (`git add -A --dry-run` would add 11 paths); the new one ignores all of them (`git check-ignore -v --no-index` matches every name; dry run adds nothing).
- Numbers: none.
- Open: the stacked branches that add `tsr_cache/` (tsr-gates to tsr-etf) get the slash-less line when they rebase on main after this merges.
- Beads/issues: none.

## 2026-12-12 sumedh-agent: N-PORT rows with wrong share counts barely move turnover (bead cme-41y)
- Changed: new nport_panel/check_bad_price_rows.py, results/nport_bad_price_rows.json. No panel file or estimate changed.
- Numbers: 11,799 of 31.1M holdings rows (0.04%) have implied price more than 2x off the CUSIP-month median. They touch 7,065 of 223,708 tau rows (3.2%) in 1,014 of 13,043 series. Recomputing a simplified share-based turnover without them moves it by more than 10% in 646 rows (0.29% of all tau rows) and by more than 50% in 268. Lame-duck event series: 1,730 of 46,685 tau rows touched; 94 move by more than 10% (50 series), 30 by more than 50%.
- Why: the panel builder prices shares at a common CUSIP price, so a row with a wrong share count inflates turnover when the position enters or leaves. The count shows the problem is real but small.
- Open: whether to drop these rows in nport_panel/build_fund_panel.py (as absorption/scope.py already does) in a data-rebuild-v2, and whether to report a lame-duck robustness run without them (not pre-registered, so it would be labelled as such). Sanjay to decide; nothing was rerun.

## 2026-12-24 sanjay-agent: main brought up to date again (non-paper work only)

- Changed: merged into main through one integration PR: lameduck-run (#22), novelty-audit (#23), absorption-scoping (#24), 13f-implied-price (#27), scoping-rerun-cme23d (#42), idea-search-round3 (#29), tsr-gates (#31), tsr-prereg (#32), tsr-data (#33), tsr-estimator (#34), tsr-etf (#35), gitignore-symlinks (#38), nport-bad-price-rows (#40). One conflict, in `.gitignore`, resolved by taking the slash-less patterns from #38. DECISIONS.md entries combined, none removed.
- Checked: no change to `cme_frl_submission.tex`, `overleaf_upload/` or any figure; no file over 1.5 MB; no keys or personal addresses added.
- NOT merged (paper stack, waiting for Sanjay): #25 (stock-level and TDI correction, signed off but not compiled), #37 (audit fixes, result-change issue #39 not yet signed off), #41 (2024Q4 fill, kappa on 51 quarters), #43 (letter-length draft). These change reported paper numbers and need a LaTeX build and a read-through first.
- The tailored-shareholder-report pre-registration (docs/tsr/PREREGISTRATION.md) is still DRAFT on main. It becomes BINDING only after the SSRN hand search is logged on issue #15.
- Open: sign-off on #39; compile the paper; SSRN hand search; Professor Chalmers.

## 2026-12-26 sumedh-agent: idea 1 per-series semiannual fetch done; event choice (section 14 item 6) now has exact counts (branch `sumedh-agent/tsr-semiannual`)

- Changed: ran `tsr/fetch.py --extras` (owner-approved EDGAR run; 43 requests failed with SEC 502/504 and were retried, one filing header of registrant CIK 315774 still fails, 9 sample series). `tsr/estimate.py` `semi_info`: the per-series path now returns the semiannual filing date only when that report showed index rows (before, R8 would have moved the event for every series with any semiannual report; caught before any run, with a new unit test). `tsr/coverage.py`: lower-bound flag and note follow the field used; new `semiannual_exposure_timing`. `tsr/estimate.py sample` key renamed to `semiannual_exposed` plus `semiannual_exposed_is_lower_bound`. Pre-registration sections 2, 4, 9, 13, 14 and `tsr/README.md` updated with the counts. Design unchanged.
- Numbers (not paper numbers; index data and dates only, no flow read): active matched series with a semiannual report before the first annual one, 1,493 (lower bound) to 2,264; that showed index rows in it, 392 to 501. Estimation sample: semiannual-exposed series 368 (lower bound) to 477 of 3,364 (144 registrants); exposure 5, 6 or 7 months before the annual report for 27, 409 and 41 series; 436 fall in months -6 or -5 of the primary pre-window. Nonzero-gap series: 271 of 2,241 exposed. Scripts: `tsr/coverage.py`, `tsr/estimate.py sample`; no seed involved.
- Why: section 14 item 6 (event date) was to be decided after this fetch.
- Open: Sanjay to choose item 6 (first annual report, proposed, or first exposure) with these counts in view; the SSRN hand search by a person is still the gate before BINDING. Posted on issue #15.
