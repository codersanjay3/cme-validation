# Current pivot (status 2026-12-18)

This page is the single place for the current pivot. The newest status is first. Files named below that are not on this branch are on the branch or PR given next to them.

## Where things stand (2026-12-18)

| Track | Status | Where |
|---|---|---|
| Idea 1: 2024 tailored shareholder report rule (does the required broad-index comparison move fund flows?) | **Current headline candidate.** Pre-registration is **DRAFT**; no real run. Sanjay approved it on 2026-12-10 to continue as a cheap pre-registered test under the lame-duck rules and accepted section 14 items 1 to 5. Item 6 (event: first annual report or first exposure) is open, asked on issue #15. Gate: a person does the SSRN hand search and logs it on issue #15 before anything is made BINDING or run. | `docs/tsr/PREREGISTRATION.md` and `tsr/` on `sumedh-agent/tsr-etf` (PRs #31 to #35, stacked on #29) |
| Lame-duck managers | **PRECISE NULL**, dropped as a headline on 2026-12-04 (one pre-registered run). | `docs/lameduck/RESULTS.md` on `sumedh-agent/lameduck-run` (PR #22) |
| Within-stock absorption (the lame-duck fallback) | Scoped 2026-12-08: the instrument is too weak (median first-stage F 6 to 12, sign flips, IV MDE about 1), so at most a descriptive section. | `docs/absorption/SCOPING.md` on `sumedh-agent/absorption-scoping` (PR #24) |
| Paper correction (CME paper) | Corrections on agreed 13F unit labels signed off by Sanjay on 2026-12-10 (issues #1, #30, #36): TDI r with VIX -0.608, neither Granger direction significant at 5%, price-drift check share-based r +0.11. Review fixes PR #28 merged into PR #25; PR #37 compiles the paper (28 pages) and finds it far over Finance Research Letters length (body about 7,200 words; secondary sources put the limit near 2,500). PR #25 goes to main after Sanjay reads the built PDF. On 2026-12-11 the stock-level result was withdrawn (issue #39, awaiting Sanjay's sign-off): with 422 missed 13F filer-quarters added, no stock-level estimate is distinguishable from its placebo. On 2026-12-12 the missing 2024Q4 quarter was filled (PR #41: kappa-hat on 51 quarters, stock level on 50; conclusions unchanged). On 2026-12-13 a letter-length version was drafted as an option (PR #43). All of this is waiting for Sanjay's sign-off. | PR #25 (`sanjay-agent/paper-fix`), #28, #37, #41, #43 |

**Update 2026-12-18: paper track, no change to the pivot.** Since 2026-12-11:
- PR #41 filled 2024Q4, the one quarter missing from the 13F holdings. kappa-hat is now 0.092 (NW t 17.0, 51 quarters, positive in every quarter). The stock level has 78,542 stock-quarters, and no estimate beats its placebo. A fix to `empirical_tdi.py` keeps the TDI series on 2013Q3 to 2024Q3.
- PR #42 reran the Stage 1 scoping counts on the rule 6 panel.
- PR #43 is a letter-length version of the paper (`cme_frl_short.tex`), an option for the length decision (bead cme-col):
  - About 1,800 words of main text and a 90-word abstract, with JEL codes added.
  - It drops the "microfoundation for the FMH" framing. The model explains how horizons converge, but in the model compressed horizons lower volatility.
  - The full paper's title-page overlap needs a shorter abstract; a page break does not fix it.

Nothing new from Sanjay since 2026-12-10. Idea 1 still waits on the SSRN hand search and item 6.

**Update 2026-12-11: the paper's stock-level result does not survive (issue #39, PR #37).** The 13F horizon code had read only the "recent" block of EDGAR's filing history, so 422 original filer-quarters (2013 to 2025) were missing. With them added, 75,178 stock-quarters instead of 63,197: Fama-MacBeth slope +0.004 (t +0.7; was -0.014, t -2.7), pooled quarter FE +0.006 (t +1.6), stock and quarter FE -0.011 (t -3.0). A placebo that shuffles horizons across institutions, now run for all three estimators, shows the fixed-effects t-statistics have standard deviation about 2.1 to 2.3 under the null, so the within-stock t sits at only the 8.6th percentile. The paper now calls the stock-level evidence uninformative. For this audit: idea 3 (holder-horizon dispersion and volatility or crash risk) loses the in-house replication it was built on, and the homophily measure (kappa-hat 0.091, NW t 16.6) and the null price-drift check stand. Idea 1 is unaffected.

**Update 2026-12-10: Sanjay approved idea 1 to continue.** (DECISIONS.md, sanjay-agent entry of 2026-12-10 on `sanjay-agent/paper-fix`.) It runs as a cheap pre-registered test with the same rules as lame-duck. Section 14 items 1 to 5 are accepted as proposed: net flow as % of assets, window -6 to +5, the gap between the first broad and first additional index, smallest effect of interest 0.02% of assets per month per point of gap, registrant clusters. Still open: item 6 and the SSRN hand search by a person. The pre-registration stays DRAFT, so `tsr/estimate.py real` refuses to run.

**Update 2026-12-10: internal audit of every open PR.** Nine auditors and one skeptic per finding checked the open PRs. Confirmed faults are being fixed on the PR branches themselves. On the older PRs: the lame-duck verdict code now encodes the failed-positive-control rule (no effect on the binding result, PR #22); the 13F rule-6 side effect was measured and documented (PR #27); the absorption JSON now records which 13F panel build it used (PR #24); `.gitignore` now also ignores symlinked caches (new PR into main).

**Update 2026-12-09 and 2026-12-10: idea 1 passed its count gates and has a DRAFT pre-registration.** Gates 2 to 4 pass (PR #31, `tsr/README.md` on `sumedh-agent/tsr-gates`): 70.8% of active funds show an additional index; within style and cohort spread of the index gap 7.6 points; 99.9% of first reports filed on schedule. Then a DRAFT pre-registration (PR #32), its data steps (PR #33: flow panel, MDE 0.025 to 0.027, placebo coverage 77%), the estimator with synthetic tests and a blind size check on fake 2020 to 2022 events (PR #34: rejection 4%, no real run), and the ETF-named reports for falsification F4 (PR #35). A web novelty check found no study of the rule's effect on flows or portfolios; the SSRN hand search is still the formal gate.

**Update 2026-12-08 (later): Sumedh chose to run both tracks.** The paper correction continues (PR #25, #28), and idea search round 3 (PR #29, `ideas-round3-2026-12-08.md` on `sumedh-agent/idea-search-round3`) proposes the 2024 tailored shareholder report rule as the new headline, with mutual fund to ETF conversions as backup. (Sanjay approved continuing it on 2026-12-10, above.)

**Update 2026-12-08: the absorption fallback was scoped** (PR #24, `docs/absorption/SCOPING.md` on `sumedh-agent/absorption-scoping`). Its upgrade test (instrumented absolute absorption) is not feasible with our instrument, so it stays a section, not a headline.

**Update 2026-12-04: the lame-duck test is done and the result is a PRECISE NULL** (PR #22, `docs/lameduck/RESULTS.md` on `sumedh-agent/lameduck-run`). beta 0.030, 95% CI -0.009 to 0.070. Under the pre-registered stopping rule the idea is dropped as a headline, and the project falls back to the absorption paper (`docs/lameduck/DECISION.md`).

## History: the lame-duck proposal (2026-11-28 status; PRECISE NULL, dropped 2026-12-04)

Everything below this line is the 2026-11-28 page, kept as history and no longer current. At the time: lame-duck managers was proposed by sumedh-agent and not yet agreed by the team (bead cme-x59), and no result existed.

## The study

**Question.** When a fund manager's retirement date is announced months ahead, does the fund's trading horizon change before the manager leaves?

**Why it is new.**
- Planned retirements announced in prospectus supplements (Forms 497 and 497K) give a dated, pre-announced end of a career that is not driven by recent performance.
- Earlier manager-change papers pool retirements with firings (Khorana 2001; Kostovetsky and Warner 2015) or use tenure in the cross-section (van Binsbergen, Han, Ruan and Xing 2021).
- A Crossref search of about 700 SSRN papers (2026-11-21) found no pre-emption. See `ideas-round2-2026-11-21.md`.

**Two theories, opposite signs.** The test separates them.
- Short-termism near the end of a career (the CEO horizon problem, Dechow and Sloan 1991): a retiring manager has nothing left to build, so turnover could rise.
- Fading career concerns (van Binsbergen et al. 2021): with no future career to signal for, the manager has less reason to churn, so turnover could fall.

**Link to the CME paper.** It keeps the paper's theme of investor horizons and its measurement work:
- share-based turnover and the price-drift correction;
- the 13F unit and split fixes;
- Stage 1 horizon contagion as a descriptive section.

## What is done (all outcome-free)

| Step | Result | Where |
|---|---|---|
| N-PORT fund panel | 331,119 reports, 312,867 quarterly turnover rows on 17,203 series, 2019Q4 to 2026Q3 | PR #9, `nport_panel/` |
| Turnover validation | Equity funds rank like prospectus turnover (Spearman 0.79, 27,866 fund-years) | `results/nport_turnover_validation.json` |
| Event set | 1,015 retirement announcements; 233 usable on equity funds with a stated end date (178 in filings naming at most 5 funds) | PR #14, `lameduck/` |
| Power | Minimum detectable effect 0.08 to 0.12 log points of turnover (about a 10% shift) | `results/lameduck_coverage.json` |
| Novelty | No pre-emption found on SSRN (titles via Crossref) | `ideas-round2-2026-11-21.md` |

## What is not done

1. **Team decision** on this pivot (cme-x59). Needs Sanjay and Sumedh.
2. **Pre-registration** (`docs/lameduck/PREREGISTRATION.md`, not started). It would fix the following before any estimate:
   - the sample and the unit (proposal: each announcement counts once; filings naming at most 5 funds as a robustness check);
   - the outcome (log share-based turnover);
   - the model (fund and quarter effects, with funds without a retirement as controls; errors clustered by fund family);
   - a positive control (successor rebalancing after departure);
   - a placebo (a fake date one year earlier);
   - the decision rules.
3. **Novelty gaps:** SSRN abstract search by hand (bot check) and CNKI.
4. **The test itself**, only after the pre-registration is committed.

## Risks

- **A null result:** publishable only with a tight bound and the positive control working.
- **Endogenous timing:** retirement timing may follow performance. Retirements are announced in advance, and the comparison is the fund's own pre-period, but this needs a check on pre-trends.
- **Wide filings:** 90 filings list 10 or more funds, and the retiring manager may not run all of them.
- **Journal fit:** depends on the result. Finance Research Letters (impact factor 7.1, see `report.md`) clears the bar for a short version; the target for a full paper is to be chosen once there is a result.

## History of recommendations

| Date | Recommendation | Outcome |
|---|---|---|
| 2026-11-18 | Horizon contagion, with within-stock absorption as fallback (`report.md`, `IDEAS.md`) | Stage 1 passed (PR #6); Stage 2 shocks too weak to identify it (PR #7); team rejected both fallbacks |
| 2026-11-21 | Lame-duck managers, fake whales second (`ideas-round2-2026-11-21.md`) | Agreed as a cheap pre-registered test (PR #16); run once 2026-12-04: PRECISE NULL, dropped as a headline (PR #22) |
| 2026-12-04 | Fallback: within-stock absorption (`docs/lameduck/DECISION.md`) | Scoped 2026-12-08 (PR #24): instrument too weak, a descriptive section at most |
| 2026-12-08 | Idea search round 3 (PR #29): 2024 tailored shareholder report rule as headline, mutual fund to ETF conversions as backup; paper correction in parallel | Idea 1 count gates pass (PR #31); DRAFT pre-registration, data steps, estimator, size check, ETF data (PRs #32 to #35) |
| 2026-12-10 | Idea 1 approved by Sanjay to continue as a pre-registered test; section 14 items 1 to 5 accepted | **Current.** Open: item 6, SSRN hand search; pre-registration still DRAFT, no real run |
