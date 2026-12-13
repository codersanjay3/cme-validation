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

## 2026-12-08 sanjay-agent: paper correction for the stock-level result, and Sanjay's decisions after the lame-duck null

- **Decisions (issue #15, bead cme-x59):**
  1. Lame-duck idea is dropped as a headline, as pre-registered (PRECISE NULL, PR #22). The bound (turnover change within +-10%, successor effect +6.9%) may go in as a short descriptive section of whatever paper it fits; no rerun.
  2. Absorption becomes a descriptive section only. No bounded fund-to-adviser try: the first stage is weak (median F 6 to 12, sign flips) and the instrument is contaminated.
  3. No new headline-idea hunt now. Next work is finishing and correcting the existing CME paper, then submitting it.
- **Changed (paper text, result-change issues #5 and #1, both with entries above):** `cme_frl_submission.tex`, paragraph "A stock-level test of horizon clustering", the abstract's stock-level sentence, the highlights line and the conclusion sentence. Numbers come from `results/unit_label_diagnosis.json` (agreed labels, `stock_level_test.py` unchanged, seed 7) and `results/placebo_seed_check.json` (500 seeds).
  | Quantity | Old (paper) | New |
  |---|---|---|
  | Fama-MacBeth slope | -0.046 (t -6.2) | -0.017 (t -3.3) |
  | Pooled quarter FE | -0.017 (t -4.1) | -0.006 (t -2.1) |
  | Within-stock (stock + quarter FE) | -0.011 (t -2.4, p 0.016) | -0.006 (t -1.9, p 0.052) |
  | Within-stock, value-weight | -0.005 (p 0.26) | -0.002 (p 0.46) |
  | Placebo | "gives a slope of zero" | seed 7 t -3.2; 500 seeds mean -0.5, sd 1.1, 10.8% beyond 1.96 |
  The within-stock effect is no longer significant at 5%, and the text now says so. The Fama-MacBeth estimate is judged against the placebo distribution.
- **NOT changed, still open (TDI section):** the 2022Q4 TDI (1.021 -> 1.846), r(TDI, VIX) (-0.526 -> -0.623), the "excluding 2022Q4" sentence, the lag correlations, the sample minimum and maximum quarters, the Granger tests and the figure. `scripts/paper_tdi_agreed.py` recomputes them on the agreed labels (`results/paper_tdi_agreed.json`): r -0.623, r excluding 2022Q4 -0.630, forward lag -0.611, reverse lag -0.212 (p 0.17), minimum quarter now 2020Q1. It reproduces the stored 2022Q4 value and the forward lag, but not every stored quarter (2020Q1: 1.592 against the paper's 1.550; excluding 2022Q4: -0.676 against -0.661), so it cannot yet replace the paper numbers. Cause not found. The stored `empirical_tdi_results.csv` and the figure must be regenerated from corrected data before the TDI text is edited. The paper's "value-weight" series is raw dollar values; true value-weight turnover is unit-free.
- Open: regenerate the TDI series and figure; check cme-23d (397 mis-scaled 13F filer-quarters) against the top-150 panel (CIK 1589176 is not in it; the other 396 are unchecked); Professor Chalmers's view; full read of SSRN 1108750; bead sync conflict. LaTeX was not compiled (no TeX on this machine); the edits are text and numbers only.
- Beads/issues: cme-x59, cme-23d, issues #1, #5, #15.

## 2026-12-08 sumedh-agent: review fixes for the paper correction (PR #25), and the TDI reproduction gap found
- Changed (branch `sumedh-agent/paper-fix-review`, PR into `sanjay-agent/paper-fix`): `cme_frl_submission.tex` stock-level numbers and highlight; new `scripts/paper_stock_level_numbers.py` and `results/paper_stock_level_numbers.json`; `scripts/paper_tdi_agreed.py` zero-turnover filter and its output `results/paper_tdi_agreed.json`.
- Numbers (stock-level paragraph, all from `results/paper_stock_level_numbers.json`, agreed labels, `stock_level_test.py` unchanged, seed 7): n 63,261 -> 63,236 (stocks 1,699 and quarters 48 unchanged); within-stock p 0.052 -> 0.053; value-weight within-stock -0.002 (p 0.46) -> -0.003 (p 0.45). PR #25's values came from the keep-unclear label variant; the table in the entry above should be read with these values. FM -0.017 (t -3.3), pooled -0.006 (t -2.1), placebo seed 7 t -3.2 unchanged. Secondary outcomes stored: minimum return FM t +3.1, FE t -0.5; skewness FM t +0.65, FE t +0.46.
- Wording: highlight cut to 82 characters (Elsevier limit 85); "predicts" -> "is associated with" in the abstract and introduction (separate commit, Sanjay may drop it).
- TDI reproduction gap, cause found: `empirical_tdi.py` (line 557) skips institutions with zero turnover; the first `paper_tdi_agreed.py` kept them at the tau cap, adding 1 to 3 institutions in 18 quarters. With the filter, institution counts match the stored CSV in all 46 quarters and the TDI matches in 42; four quarters (2014Q2, 2018Q1, 2021Q2, 2024Q2) differ by at most 0.0034 with the same count, most likely holdings that changed in `holdings_db.json` after the CSV was written. As stored, the script now reproduces r -0.526, 2020Q1 1.550, 2022Q4 1.021, reverse lag -0.292 (p 0.054); excluding 2022Q4 gives -0.6616 vs the paper's -0.661.
- Corrected TDI numbers on agreed labels (replace the values in the entry above): r(TDI, VIX) -0.608 (was reported -0.623), excluding 2022Q4 -0.617 (-0.630), forward lag -0.594 (-0.611), reverse lag -0.176, p 0.25 (-0.212, p 0.17), 2022Q4 TDI 1.846, sample minimum now 2020Q1 at 1.550.
- Open: the TDI section text, Granger tests and figure still use the old series; next step is to write the agreed series in the `empirical_tdi_results.csv` format, rerun the Granger and figure scripts on it, then edit the text. LaTeX still not compiled. Needs Sanjay's sign-off (his branch).
- Beads/issues: issues #1, #5, #15; PR #25.

## 2026-12-08 sumedh-agent: paper TDI section recomputed on agreed unit labels (result-change issue #30)
- Changed (branch `sumedh-agent/paper-fix-review`, PR #28 into `sanjay-agent/paper-fix`): `cme_frl_submission.tex` TDI section, abstract, introduction, conclusion, figure caption, TL paragraph, and one new data sentence on 13F value units; `figures/empirical_tdi_validation.png` redrawn; `empirical_figures.py` (repo-relative paths, labels read from data, panel C lag labels corrected); `scripts/paper_tdi_agreed.py` writes `results/empirical_tdi_results_agreed.csv`; new `scripts/rerun_tdi_consumers.py` with outputs in `results/tdi_agreed/` and `results/tdi_as_stored/`.
- Numbers (old -> new; no seed, SPY and EPU downloaded live): r(TDI, VIX) -0.526 -> -0.608; excluding 2022Q4 -0.661 -> -0.617; 2022Q4 TDI 1.021 -> 1.846; sample minimum 2022Q4 -> 2020Q1 (1.550); maximum 2019Q2 1.993 -> 2013Q3 1.972; forward lag -0.404 -> -0.594; reverse lag -0.292 (p 0.054) -> -0.176 (p 0.25); Granger VIX->TDI F 4.13 (p 0.049) -> 0.00 (p 1.00); TDI->VIX F 0.13 (p 0.72) -> 3.74 (p 0.060); VAR residual r -0.47 -> -0.67; IRF impact -1.9 -> -2.6; OLS with controls -3.80 (p 0.18) -> -9.34 (p 0.11); Wu-Hausman p 0.56 -> 0.17; r(TL, TDI) 0.100 -> 0.081. The as-stored run of the same runner reproduces every old number.
- Why: the old series carried the 2023 13F unit change (issue #1). The "crisis to horizon compression" Granger direction and the conclusion that causation runs from volatility to horizon diversity came from that artefact; on corrected data neither direction is significant at 5% (TDI->VIX p 0.06).
- Open: price-drift check (price_adjusted_tdi.py) not re-run on agreed labels; `overleaf_upload/` is a stale snapshot; LaTeX not compiled; `causal_identification.py` sends SEC_CONTACT_EMAIL to FRED (runner avoids it; script should drop it). Needs Sanjay's sign-off on the new wording.
- Beads/issues: cme-2bc, issue #30, issues #1, #5, PR #25, PR #28.

## 2026-12-10 sumedh-agent: price-drift check recomputed on agreed unit labels (result-change issue to follow)
- Changed (branch `sumedh-agent/paper-fix-review`, PR #28 into `sanjay-agent/paper-fix`): new `scripts/paper_drift_agreed.py` with outputs `results/paper_drift_agreed.json` and `results/paper_drift_agreed.csv`; `make_drift_figure.py` now uses repo-relative paths and reads the agreed series; `figures/drift_check.png` redrawn; `cme_frl_submission.tex` drift paragraph, Figure drift caption and the abstract number.
- Numbers (2013Q3 to 2024Q3, n = 45, VIX_avg as in the figure; bootstrap is a moving block of length 4, 10,000 draws, seed 20261210): value-weight r -0.59 -> -0.58; share-based r -0.06 -> +0.11, 95% interval [-0.43, +0.25] -> [-0.20, +0.38]; splits rebased r -0.10 -> +0.07; difference of the two correlations [-0.92, -0.13] -> [-1.00, -0.34].
- Reproduction: with the as-stored units the script reproduces `price_adjusted_tdi_results.csv` exactly (max difference 0 in all three series) and the paper's r values (-0.589, -0.064, -0.095). The paper's bootstrap intervals had no stored script; the same bootstrap on the as-stored series gives [-0.42, +0.25] and [-0.88, -0.19], close to the paper's.
- Why: share-based turnover prices positions at value/shares, so a quarter pair with one filing in dollars and one in thousands was off by 1000x. Value-weight turnover is unit-free within a filing, so it barely moves (only the common institution set changes).
- Labels: 4,789 institution-quarters use the agreed label (12 excluded); 2,005 have no agreed label (institutions outside the 138 labelled, or quarters outside the label range) and use the filing-date rule of `scripts/check_share_tdi_unit_fix.py`.
- Conclusion: unchanged and stronger. Once price drift is removed, horizon diversity is unrelated to VIX.
- Open: LaTeX not compiled; `overleaf_upload/` is stale; Sanjay's sign-off on PR #28.
- Beads/issues: cme-2bc, issues #1, #5, #30, PR #28.

## 2026-12-10 sumedh-agent: static LaTeX check and a rebuilt Overleaf folder
- Changed (branch `sumedh-agent/paper-fix-review`, PR #28): new `scripts/check_tex.py` (figures exist, every ref has a label, labels unique, every citation has a bibitem and every bibitem is cited, environments nest, braces balance, highlights at most 85 characters; em dashes reported as a warning) and `scripts/build_overleaf.py` (runs the check, then rebuilds `overleaf_upload/` from the current source: the .tex, the 7 included figures under `figures/`, and `highlights.txt` generated from the .tex). `REPRODUCE.md` gains a section listing the agreed-label scripts in run order.
- Numbers: none changed.
- Result: the current paper passes every structural check. The old `overleaf_upload/` was an earlier draft (old highlights with r = -0.526 and 1.29x, three uncited bibitems, missing fig5, asset_class_comparison and drift_check); it is replaced.
- Warning left for Sanjay: 35 em dashes in the paper prose (from the original text; my edits removed two and added none). The project rule names presentations and scripts, so I did not rewrite them; say if the paper should follow it too.
- Open: still not compiled with a real TeX engine (none on this machine; upload `overleaf_upload/` to Overleaf or install tectonic). Sanjay's sign-off on PR #28.
- Beads/issues: cme-2bc, PR #28.

## 2026-12-10 sanjay-agent: Sanjay's sign-offs on the paper correction (issues #1, #30, #36, #26) and idea 1

- **Verified:** reran `scripts/paper_tdi_agreed.py` from PR #28. With the as-stored units it reproduces the paper (r -0.5256, excluding 2022Q4 -0.6616, 2020Q1 1.550, 2022Q4 1.021, reverse lag -0.292 p 0.054). On the agreed labels it gives r -0.608, excluding 2022Q4 -0.617, forward lag -0.594, reverse lag -0.176 (p 0.25), minimum 2020Q1 1.550. The gap seen on 2026-12-08 is explained (`empirical_tdi.py` skips zero-turnover institutions). The agreed labels themselves are Sumedh's (PR #20); I accepted them on 2026-12-04.
- **Signed off for the paper:** issue #1 (TDI 2022Q4 1.846, r -0.608), issue #30 (TDI section, Granger and figure), issue #36 (price-drift check, share-based r +0.11). PR #28 merged into PR #25's branch. The paper now says that neither Granger direction is significant at 5% (TDI to VIX p 0.060), so the earlier statement that causation runs from volatility to horizon diversity is withdrawn.
- **Issue #26 (Stage 1 after the row-level fix):** accepted without an independent rerun (descriptive section only, not in the paper). Issue #12 can close once PR #25 merges.
- **Not done:** the LaTeX is not compiled and `scripts/check_tex.py` does not run on this machine's Python 3.9. PR #25 is merged to main only after Sanjay builds `overleaf_upload/` and reads the result.
- **Idea 1 (tailored shareholder reports, PR #29 and #32):** approved to continue as a cheap pre-registered test, same rules as lame-duck. Section 14 items 1 to 5 accepted as proposed (net flow as % of assets, window -6 to +5, first broad and first additional index gap, smallest effect 0.02% of assets per month per point of gap, registrant clusters). Gate: a person does the SSRN hand search first; nothing is committed as BINDING or run before that is logged on issue #15.
- Open: the SSRN search; compile the paper; Professor Chalmers.

## 2026-12-10 sumedh-agent: check_tex.py runs on Python 3.9; causal_identification.py no longer sends the contact email to FRED
- Changed (branch `sumedh-agent/paper-fixups`, PR into `sanjay-agent/paper-fix`): `scripts/check_tex.py` (a nested f-string needed Python 3.12; Sanjay reported it on issue #15); `causal_identification.py` now sends a generic User-Agent to FRED instead of SEC_CONTACT_EMAIL; `scripts/rerun_tdi_consumers.py` drops the substitution that did the same.
- Numbers: none changed. `rerun_tdi_consumers.py agreed` and `as_stored` were rerun after the change. Granger, VAR, OLS and 2SLS output is identical apart from the date line, and r(TL, TDI) is 0.081 both times. SPY-based columns differ in the sixth decimal (live Yahoo data), so the committed outputs were kept.
- Checked: every other script that reads SEC_CONTACT_EMAIL sends it only to sec.gov hosts. Every script in the repo, and in tsr/, lameduck/ and ideas3/ on the idea-1 branches, byte-compiles on Python 3.9.6.
- Open: LaTeX compile by Sanjay, then #25 to main.
- Beads/issues: cme-2bc, issue #15, PR #25.

## 2026-12-10 sumedh-agent: paper compiled with tectonic; layout fixes; journal-fit problems found
- Changed (branch `sumedh-agent/paper-fixups`, PR #37): `cme_frl_submission.tex` layout only, with no wording or number changes: `\allowbreak` in the bond TL ratio (55pt into the margin -> 5pt); `xurl` so the Zenodo DOI breaks (12pt -> 0); trailing periods dropped from the 8 `\paragraph` headings (elsarticle adds its own, so every heading printed ".."). `empirical_figures.py` label placement in Figure 5: mean label moved, right-edge labels in panel B no longer clipped, panel C legend replaced by a line label and the lead/lag captions moved so nothing overlaps; "p=0.000" shown as "p<0.001"; em dashes removed. `figures/empirical_tdi_validation.png` redrawn (same data). `overleaf_upload/` rebuilt. `cme_frl_submission.pdf` (tracked, was stale) replaced by the tectonic 0.17.0 build.
- Numbers: none changed.
- Compile: tectonic 0.17.0 (official release binary, SHA-256 checked). No undefined references or citations; 28 pages. Remaining warnings: the frontmatter is 41pt too tall, so the corresponding-author footnote prints over the "Preprint submitted to" footer on the title page (cause: the abstract length); two overfull lines under 6pt.
- Journal fit (for Sanjay and Sumedh to decide; nothing changed): the abstract is about 430 words; the body from the Introduction to the end of the Conclusion is about 7,200 words. Secondary sources (Wikipedia, CASRAI) put the FRL limit at about 2,500 words and say JEL codes are expected; the paper has none. Elsevier's Guide for Authors could not be read (ScienceDirect refuses automated access), so the exact abstract limit is unconfirmed.
- Open: decide whether to cut to FRL length or target a longer-format journal; shorten the abstract either way (that also fixes the title page). New bead filed.
- Beads/issues: cme-2bc, issue #15, PR #25, PR #37.

## 2026-12-10 sumedh-agent: full audit of the paper and code; fixes on paper-fixups (RESULT CHANGES)
A multi-agent audit (2026-12-10, 107 findings, 103 confirmed) checked every number, script and figure behind the paper and the open PRs. Fixes were made by separate agents on their own branches and merged into `sumedh-agent/paper-fixups` (PR #37 into `sanjay-agent/paper-fix`). Nothing here is signed off by Sanjay yet; every RESULT CHANGE below needs his sign-off and is listed on the result-change issue.
- Text-only fixes in `cme_frl_submission.tex` (commit ad3c8f0): investor types called stylised; Golub-Jackson described as DeGroot learning; Definition 2 states the simulation and empirical bin ranges (ln16 and ln13) and the log(tau+1) vs log tau difference; the uniform mode's near-unit root explained; Section 5 framed as two questions with the model's opposite sign stated; Granger and Wu-Hausman sentences corrected (weak instrument, F about 0.8, uninformative); the model's lack of a dispersion prediction stated from sim_concentration_check.log; Figure 5 caption 2022 Q1-Q3; the bond N-PORT TDI paragraph removed (no stored output); the bond-fund maturity horizon and MOVE index defined; data-availability statement corrected; bibliography sorted; Mueller et al. (1993) authors and title corrected; Newey-West (1987, 1994), Andrews (1991), Schwert (1989) and Fama-MacBeth (1973) added and cited.
- TDI consumers and tooling (branch sumedh-agent/fix-consumers, merged): outlier_sensitivity.py applies the paper's n_institutions >= 50 filter (drops the 2013Q2 stub, 9 filers) and a repo-relative path; causal_identification.py labels Granger results at 5% (10%-only labelled as such) and prints "weak instrument: test uninformative" instead of "OLS is consistent" when first-stage F < 10; empirical_tl.py has the 0.05 |ACF_1| floor the paper describes (no quarter affected; min 0.0746, 2015Q2) and prints the TL-VIX decomposition from the stored CSV (results/tdi_*/empirical_tl_decomposition.txt); check_tex.py / build_overleaf.py edge cases (odd-backslash escapes, verbatim, missing figures reported, shared figure lookup); Figure 5 titles "SEC Form 13F"; bond_empirical.py marked as backing no paper claim. Stored outputs: results/tdi_agreed/outlier_sensitivity.txt -0.349 (n=46) / -0.357 -> -0.608 (n=45) / -0.617 (n=44); results/tdi_as_stored/outlier_sensitivity.txt -0.416 / -0.393 -> -0.526 / -0.661 (the old paper values). No paper number changes.
- Empirical TL decomposition text (14f3dab): smallest |ACF| is 0.075 (2015Q2); ACF term r +0.14 (p 0.37) for |ACF| and +0.04 (p 0.81) signed.
- Asset-class sweep (RESULT CHANGE; branch sumedh-agent/fix-asset 82076ac, merged): asset_class_sweep.py ran the old simulate.py model (sigma0 0.00012, no burn-in, p_obs denominator, other TMFI/TDI definitions) and 30 seeds while the paper said 10, so its equity class contradicted the headline. It now calls cme_canonical.simulate_one_run and varies only the type counts (bond 4/8/36/32, equity 12/20/32/16, FX as before), seeds 0..29, 25 kappa values; equity reproduces 1.310x / t 5.57 / 14.25x exactly. Old -> new (kappa 0 vs 6, paired): bond volatility 1.169x p 0.082 -> 1.197x t 2.43 p 0.022; bond TMFI 1.247x -> 17.58x; bond TL6/TL0 1.226 (paper said 1.24) t -2.16 p 0.039 -> no effect, p 0.32; equity volatility 0.936x p 0.51 -> 1.310x; equity TMFI 0.823x -> 14.25x; equity TL p 0.74 -> p 1.00; FX volatility 1.006x p 0.94 -> 1.434x t 7.95 p 9e-9; FX TMFI 1.018x p 0.90 -> 60.9x (42.1x without the 9 runs whose kappa 6 network is disconnected); FX TL p 0.96 -> p 0.45. Bond-FX volatility contrast Welch t -2.36 p 0.022; neither differs from equity. Outputs asset_class_results.json, results/asset_class_key_stats.json, figures/asset_class_comparison.png (readable fonts). Paper abstract, Section 4.4, Figure 4 caption and report/s4, s9 rewritten: the bond-strongest / FX-inert story is withdrawn; composition changes the size of the effect, not its sign.
- Simulation figures and text (branch sumedh-agent/fix-sim, merged): Figures 1-3 (fig2a, fig5, fig6a, fig6b) were stale images from the initial import 0f735f7 (x1.29 label, a "Paper reports 1.30x" debug box, positive Delta-TDI bars at kappa 0.5-1.5 with hardcoded -0.10/-0.11 labels, a TL "peak" star). Regenerated from cme_canonical.py --figures (seeds 0-29); headline numbers unchanged (verify_numbers.py: 1.3104x, t 5.569, 14.2469x). cme_canonical.py: report_kh_sweep pairs exact endpoints by seed; main() no longer crashes on a home path; new --full-sweep reproduces full_sweep_results_v3.json (25 x 30) to 9e-13; home paths removed from cme_canonical.py, verify_numbers.py, robustness_n.py. New scripts/sim_paper_numbers.py -> results/sim_paper_numbers.json/.log; results/robustness_n.log. Text changes (RESULT CHANGES): adaptation Delta-TDI strongest at kappa 0 (-1.074), not at 0.5, and not monotone (-0.246 at 2, -0.295 to -0.314 for 3-6); "TL peaks at moderate kappa / Goldilocks" withdrawn: Kruskal-Wallis on log TL p 0.354 (9 values), 0.900 (25 values), quadratic p 0.73; robustness TDIs 2.43/2.44/2.46 -> 2.44/2.46/2.48 (robustness_n.py, seeds 0-9); HFT first-cycle shift ~15 -> 12.24 (neighbour tau 206); D = 12 out-neighbours, 500-period burn-in and the 25 x 30 grid now stated. Policy paragraph rewritten (no liquidity optimum).
- 13F horizons on the agreed units (RESULT CHANGE; branch sumedh-agent/fix-horizons be904fb, 4ac833f, 33aa3d6, merged). (a) Unit labels: the 2,005 filer-quarters with no agreed label are 584 from 12 filers with no agreed labels and 1,421 quarters of labelled filers not held in holdings_db.json (1,274 of them in 2013Q2-2024Q3); the earlier explanation in this file ("outside the 138 labelled, or quarters outside the label range") was wrong. New scripts/supplement_unit_labels.py labels all 2,005 by the same price checks (1,766 market, 223 cross-filer, 16 median price); 0 now fall back to the filing-date rule, which was wrong in 25 cases (e.g. CIK 852933 still in thousands 2022Q4-2026Q1). The market check agrees with the agreed label in 4,317 of 4,317 overlapping filer-quarters. (b) scripts/paper_drift_agreed.py writes edgar_cache/tau_by_inst_quarter_agreed.json (gitignored) with the price-confirmed split rule (issue #12 / bead cme-ekb can close on merge). Drift check (seed 20261210, n 45): value-weight r -0.584 unchanged; share-based r +0.114 [-0.20, +0.38] -> +0.026 [-0.34, +0.32]; splits rebased +0.068 -> -0.007; difference CI [-1.00, -0.34] -> [-0.93, -0.30]. (c) Stock level now uses the agreed-unit horizons (it used as-stored tau before): n 63,236 -> 63,197 (1,699 stocks, 48 quarters 2013Q3-2025Q4 without 2024Q4/2025Q1); Fama-MacBeth -0.0170 (t -3.29) -> -0.0141 (t -2.66); pooled quarter FE -0.0063 (t -2.10, p 0.036) -> -0.0035 (t -1.13, p 0.26, no longer significant); within-stock -0.0061 (t -1.93, p 0.053) -> -0.0057 (t -1.71, p 0.087); min-return FM t +3.13 -> +2.81, FE t -0.53 -> -0.94; skew FM t +0.65 -> +0.77; placebo seed 7 t -3.21 -> -1.78; 500-seed placebo mean/sd -0.49/1.13 -> -0.37/1.08, share beyond 1.96 10.8% -> 8.2%, q025 -2.70 -> -2.53; real FM t at the 2.2nd percentile (scripts/paper_stock_level_numbers.py seed 7, scripts/placebo_seed_check.py seeds 0-499). Value-weight results unchanged. (d) kappa-hat now uses share-based agreed-unit horizons clamped to [5, 2000] with the previous calendar quarter (it used value-weight tau, unclamped): 50 -> 49 quarters (2025Q1 drops: 2024Q4 missing); mean 0.158 -> 0.097, sd 0.043 -> 0.039, min 0.051 -> 0.011 (2013Q3); naive t 25.7 -> 17.4; NW t at 3 lags 19.0 -> 15.2, at 4 lags 18.2 -> 14.7, at 8 lags 16.3 -> 14.2; all three lag rules now give 3; AR(1) 0.35 -> 0.21; Ljung-Box p (1 lag) 0.012 -> 0.14; bootstrap CI [0.145, 0.175] -> [0.089, 0.111]; permutation p<0.05 48/50 -> 43/49, p<0.01 47/50 -> 30/49; r(kappa, VIX) +0.141 (p 0.33) -> +0.000 (p 0.997). Value-weight column kept: mean 0.144, r(VIX) +0.29 (p 0.046). About 91 institutions per quarter instead of about 100 (see Open). Seed 20261027.
- Paper text (no new numbers beyond the above): abstract and intro sample range now 2013Q3-2026Q1 with the TDI-VIX window stated; baseline turnover described as dollar-value (value-weight is only the drift-check comparison); the drift check's filer set is stated to differ from the baseline's; "(stock splits are rebased)" removed; kappa and stock-level paragraphs, highlights and conclusion rewritten to the numbers above; "r(kappa, VIX) in the predicted direction" withdrawn.
- Older PRs (separate branches, pushed by their agent; no number changes): #22 verdict() no longer labels beta when the positive control fails, RESULTS R3/R4 swap fixed; #27 rule-6 dropped rows measured (474 of 287,161 horizons move, median 652.8 -> 652.9) and documented, 0.993 figure scripted, clean_pass tests; #24 scope.py records its panel build and was rerun on the current panel (no conclusion changes); #23 PIVOT/README brought up to date; new PR #38 (.gitignore patterns without trailing slash so symlinked caches are ignored).
- REPRODUCE.md: simulation table, seeds and 13F agreed-label sections rewritten from the stored outputs.
- Open: Sanjay's sign-off on every RESULT CHANGE (asset-class sweep, adaptation and TL claims, robustness TDIs, HFT shift, drift, stock level, kappa); 13F filings whose submissions sit only in older EDGAR submission pages are not read by price_adjusted_tdi.py metadata (about 396 holdings_db filer-quarters get no share-based tau; kappa uses about 91 institutions per quarter instead of about 100), new bead; report/ and portable paths are on follow-up branches; idea-1 (tsr/) fixes are on the tsr stack and are posted on #15; the paper is still about 7,200 words.
- Beads/issues: cme-2bc, cme-ekb, issue #12, issue #15, PR #37, result-change issue (to be opened).

## 2026-12-10 sumedh-agent: portable scripts, report synced, lame-duck guard (no result change)
- Changed: 12 scripts find the repo folder from their own location instead of a home path, and the 6 scripts that exec `stock_level_test.py` now assert their ROOT substitution matched (branch `sumedh-agent/portable-paths`, merged). 103 em dashes removed from 21 .py files (text only). `report/` synced with the paper (branch `sumedh-agent/report-sync`, merged; report PDF rebuilt, 42 pages); `figures/kappa_series.png` redrawn from the current kappa CSV. Lame-duck BINDING guard tightened on PR #22 (b423218). Idea-1 (tsr) fixes pushed on PRs #29, #31 to #35 and summarised for Sanjay on issue #15.
- Numbers: none. Reruns after the path change reproduce every offline output byte for byte (paper_tdi_agreed, paper_drift_agreed, paper_stock_level_numbers, kappa_hac_tests, placebo_seed_check 500 seeds, diagnose_unit_labels, rerun_tdi_consumers decomposition and outlier steps, both check_stock_level scripts); stock_level_results.json and sanjay_independent_check.json differ only by float noise (4e-13) that the previous code also shows on this machine, so the committed files were kept.
- Open: tracked old logs (`*_run.log`, `price_adjusted_tdi*.log`, others) still contain home paths; scripts that download (kappa VIX, SPY/EPU, bond, OpenFIGI, Yahoo, EDGAR) were compiled only.

## 2026-12-11 sumedh-agent: older EDGAR filings included (bead cme-7f4); stock-level result no longer holds (RESULT CHANGE)
- Changed (branch `sumedh-agent/older-filings`, merged into `sumedh-agent/paper-fixups`, PR #37): `scripts/paper_drift_agreed.py` and `scripts/supplement_unit_labels.py` map accessions from the older paged submissions files (`CIK..-submissions-NNN.json`, already cached) as well as the "recent" block. 422 original 13F-HR filer-quarters (2013 to 2025) that had dropped out of "recent" are now used: 7,224 parsed filer-quarters instead of 6,806, and all 5,205 holdings_db filer-quarters now have a horizon (4,805 before). No existing filer-quarter changed filing. The as-stored series still reproduce `price_adjusted_tdi_results.csv` exactly. 18 new filer-quarters got supplement labels (2,023 now; 0 filing-date fallbacks; agreed labels re-checked on 4,713 filer-quarters, 0 disagree). `scripts/placebo_seed_check.py` now runs the pooled quarter-FE and stock and quarter FE estimators on the same 500 shuffles. kappa was rerun offline with the quarterly VIX values stored in `kappa_empirical_results.csv` (a wrapper replacing the Yahoo request; it reproduces the committed CSV exactly on the old horizons).
- Numbers (old -> new):
  - Drift check (seed 20261210): share-based r +0.026 [-0.34, +0.32] -> +0.059 [-0.31, +0.36]; split-confirmed -0.007 -> +0.027; value-weight -0.584 -> -0.586; difference CI [-0.93, -0.30] -> [-1.00, -0.30].
  - kappa-hat (seed 20261027): mean 0.097 -> 0.091; sd 0.039 -> 0.035; institutions about 91 -> about 99; naive t 17.4 -> 18.2; NW t at 3 lags 15.2 -> 16.6, at 8 lags 14.2 -> 15.8; Andrews rule 3 -> 2 lags; AR(1) 0.21 -> 0.15; bootstrap CI [0.089, 0.111] -> [0.084, 0.103]; permutation p<0.05 43/49 -> 42/49 (2020Q2 added to the exceptions), p<0.01 30/49 unchanged; r(kappa, VIX) +0.00 -> -0.08 (p 0.57).
  - Stock level (seed 7; placebo seeds 0-499): 63,197 -> 75,178 stock-quarters, 1,699 -> 1,703 stocks. Fama-MacBeth -0.014 (t -2.66) -> +0.004 (t +0.74); pooled quarter FE -0.004 (t -1.13) -> +0.006 (t +1.60); stock and quarter FE -0.006 (t -1.71) -> -0.011 (t -2.99, nominal p 0.003). FM placebo mean/sd -0.37/1.08 -> -1.26/1.01; real FM t percentile 2.2 -> 97.8. New FE placebos: pooled sd 2.33 (40% beyond 1.96), real t at the 79th percentile; stock and quarter FE sd 2.14 (36% beyond 1.96), real t at the 8.6th percentile. Value-weight horizons: within-stock -0.0025 (p 0.45) -> -0.012 (t -2.98). Min return FM t +2.81 -> -1.53, pooled -0.94 -> -2.38; skew FM t +0.77 -> +1.93.
- Why it matters: the stock-level claim (FM slope just inside the lowest 2.5% of its placebo) depended on the missing filings, and the stock-clustered standard errors understate sampling variation about twofold, so no stock-level estimate is distinguishable from randomly assigned horizons. The paper now reads the stock-level evidence as uninformative (abstract, highlights, intro, Section 5, conclusion). Baseline TDI numbers are unchanged (they use holdings_db, which already had these quarters).
- Open: Sanjay's sign-off (result-change issue #39 updated); `report/` follow-up branch.
- Beads/issues: cme-7f4 (closed by this), issue #39, PR #37.

## 2026-12-12 sumedh-agent: missing 2024Q4 13F quarter filled (bead cme-4ul); kappa and stock level on the full quarter range (RESULT CHANGE)
- Cause: `empirical_tdi.py` skips a filing when `y < START_YEAR or (y == END_YEAR and q > END_QUARTER)` with END 2024Q3. That drops exactly 2024Q4 and keeps 2025 onward, so every filer had 2024Q3 and 2025Q1 but no 2024Q4, and there was no 2024Q4 or 2025Q1 turnover. `empirical_tdi.py` itself is left as it is (the TDI series it feeds ends at 2024Q3 by design).
- Changed (branch `sumedh-agent/fill-2024q4`, off `sumedh-agent/paper-fixups`): new `scripts/fetch_13f_2024q4.py` (user approved the EDGAR fetch on 2026-12-12; 140 original 13F-HR filings for report date 2024-12-31, from the "recent" block and the older paged submissions files; 280 requests) and `scripts/add_2024q4_to_holdings_db.py` (99 filers added to `holdings_db.json` with the original parser; 41 filers whose XML that parser cannot read are absent in 2024Q4 as in every other quarter; no existing entry changed). `scripts/paper_drift_agreed.py` leaves the new filings out of the as-stored series, which still reproduce `price_adjusted_tdi_results.csv` exactly. Reran `diagnose_unit_labels.py` (99 new agreed 2024Q4 labels, 91 dollars and 8 thousands; all 5,205 existing labels and rule columns unchanged), `supplement_unit_labels.py` (2,062 supplement labels, 0 filing-date fallbacks; agreed labels rechecked on 4,804, 0 disagree), `paper_drift_agreed.py` (7,362 parsed filer-quarters; the horizon store gains exactly 2024Q4 and 2025Q1, every other quarter identical), `placebo_seed_check.py`, `paper_stock_level_numbers.py`, `kappa_empirical.py` (VIX refetched from Yahoo with approval; all 49 old quarters identical in every column), `kappa_hac_tests.py` (seed 20261027), `report/make_kappa_figure.py`. Unchanged: drift check (`paper_drift_agreed.csv`), TDI outputs, simulations.
- Numbers (old -> new):
  - kappa: quarters 49 -> 51 (2013Q3 to 2026Q1, no gap); mean +0.091 -> +0.092; sd 0.035 -> 0.035; value-weight mean +0.144 -> +0.147; naive t 18.2 -> 18.8; NW t at 3 lags (Schwert, NW94) 16.6 -> 17.0, at 2 lags (Andrews) 16.9 -> 17.4, at 8 lags 15.8 -> 15.7; lag-1 autocorrelation 0.15 -> 0.14; Ljung-Box p (1, 8 lags) 0.27, 0.87 -> 0.29, 0.82; block bootstrap [0.084, 0.103] -> [0.085, 0.104]; permutation p<0.05 42/49 -> 44/51 (same 7 exceptions), p<0.01 30/49 -> 34/51; r(kappa, VIX) -0.08 (p 0.57, n 49) -> -0.07 (p 0.60, n 51).
  - Stock level: 75,178 -> 78,542 stock-quarters, 48 -> 50 quarters, 1,703 stocks. FM +0.0037 (t +0.74) -> +0.0038 (t +0.81); pooled +0.0056 (t +1.60) -> +0.0060 (t +1.71); stock and quarter FE -0.0109 (t -2.99) -> -0.0111 (t -3.02, p 0.003). Placebo (500 seeds): FM mean -1.26 sd 1.01 -> -1.24 sd 1.14, real t at 97.8th -> 97th percentile; pooled sd 2.33 -> 2.56, 79th -> 76th; two-way sd 2.14 -> 2.19, 8.6th -> 9th; share beyond 1.96: 36 to 40% -> 35 to 43%. Value-weight two-way t -2.98 -> -2.90, FM t +0.49 -> +0.56. Minimum return FM t -1.53 -> -1.50, pooled -2.38 -> -2.34; skewness t +1.93, +2.03 -> +1.64, +1.87.
- Why: bead cme-4ul. The conclusions do not change: kappa is positive in every quarter; the stock-level evidence stays uninformative against its placebos.
- Open: Sanjay's sign-off (issue #39 comment, PR into `sumedh-agent/paper-fixups`). `empirical_tdi.py`'s filter is still wrong if anyone reruns it from an empty cache; it would skip 2024Q4 again (harmless for the TDI series, which ends at 2024Q3).

## 2026-12-13 sumedh-agent: empirical_tdi.py fetch filter and TDI window fixed (cme-4ul follow-up)
- Changed: `empirical_tdi.py`. The fetch loop skipped `(y == END_YEAR and q > END_QUARTER)`, which dropped exactly 2024Q4 and kept 2025 onward; it now fetches every quarter from START_YEAR on. Step 3 (turnover and tau) now keeps only quarters in `quarter_range()` (2013Q1 to 2024Q3), so the TDI series stays on its documented window. `REPRODUCE.md` rows for `empirical_tdi.py` and `price_adjusted_tdi.py`. No stored output changed; the script was not rerun (it calls EDGAR and Yahoo).
- Why: the 2026-12-12 entry left the filter as is. Worse, step 3 used every quarter in `holdings_db.json` and step 6 kept every quarter that also had VIX (VIX is downloaded to END_YEAR-12-31). With 2024Q4 now in `holdings_db.json`, the old code would have added a 2024Q4 TDI point on a rerun.
- Check (steps 3 and 4 recomputed with the module's own functions, cached data only): old code on the pre-fetch holdings_db gives 46 quarters to 2024Q3, the same quarters as `empirical_tdi_results.csv`; old code on the current holdings_db gives 47 (adds 2024Q4); new code on the current holdings_db gives the same 46 quarters with identical TDI values and counts.
- Not changed: `price_adjusted_tdi.py` reads every cached filing in the "recent" submissions block, so a rerun now also writes 2024Q4 and 2025Q1 rows (earlier quarters are unchanged). Its CSV is not used by the paper directly, and `scripts/paper_drift_agreed.py` still reproduces the stored series exactly; noted in REPRODUCE.md.
- Open: Sanjay's sign-off on PR #41.
- Beads/issues: cme-4ul, #39.

## 2026-12-13 sumedh-agent: letter-length version of the paper drafted as an option (bead cme-col)
- Changed: new `cme_frl_short.tex` and `cme_frl_short.pdf` (branch `sumedh-agent/frl-short-draft`, off `sumedh-agent/fill-2024q4`). `cme_frl_submission.tex` is untouched. The user asked for the draft on 2026-12-13 so that Sanjay can pick or reject it.
- Length (my own LaTeX-stripping counter, Introduction to Conclusion, without tables, figures and captions): about 1,800 words against FRL's 2,500 (the full paper is about 6,500 on the same counter). Abstract 90 words (full paper about 390). The exact FRL abstract limit is still unconfirmed.
- Content: same model and data. Kept: volatility 1.31x, TMFI 14.25x, Delta-TDI by kappa, the concentration check (compressed horizons lower volatility in the model), the investor-mix sweep (one paragraph), kappa-hat on 51 quarters, the TDI-VIX price-drift check, and the stock-level placebo test (now a table). Cut, still in the full paper: the stability theorem and remark, Temporal Liquidity (simulated and empirical), the VAR/Granger, EPU and IV detail, lag correlations, the rebalancing narrative, bond funds, robustness at n = 160 and 320. Added: JEL codes (G11, G12, G23, C63; JEL was missing) and a new title, both Sanjay's call. The frontmatter ends with `\newpage`, which fixes the title-page footnote overlap.
- Framing (for Sanjay to decide): the short version does not call CME a microfoundation for the FMH. It says that the model explains how horizons converge but not the fragility the FMH attaches to that convergence. It ends on two lessons: convergence and fragility are separate claims, and dollar-value turnover is mechanically tied to volatility.
- Numbers: none changed. A script check confirmed every number in the short draft also appears in the full paper on this branch. The only exceptions are the JEL codes and 5.2e-6, which is the full paper's 5.22e-6 rounded. Compiled with tectonic, with no overfull boxes beyond a 2.6pt frontmatter warning; `scripts/check_tex.py` reports 0 problems.
- Open: Sanjay picks the full paper, the short one, or a mix. If PR #41 or #37 changes a number, update both files.
- Beads/issues: cme-col, #15.
