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
