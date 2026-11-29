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

