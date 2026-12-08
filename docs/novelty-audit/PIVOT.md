# Current pivot (status 2026-12-04)

**Update 2026-12-04: the lame-duck test is done and the result is a PRECISE NULL** (PR #22, `docs/lameduck/RESULTS.md`). beta 0.030, 95% CI -0.009 to 0.070. Under the pre-registered stopping rule the idea is dropped as a headline, and the project falls back to the absorption paper (`docs/lameduck/DECISION.md`). The rest of this page is the 2026-11-28 status, kept as history.

**Update 2026-12-08: the absorption fallback was scoped** (PR #24, `docs/absorption/SCOPING.md`). Its upgrade test (instrumented absolute absorption) is not feasible with our instrument, so it stays a section, not a headline. Neither candidate clears the impact-factor bar on its own; the team needs to pick a new headline idea (cme-x59).

**Update 2026-12-08 (later): Sumedh chose to run both tracks.** The paper correction continues (PR #25, #28), and idea search round 3 (PR #29, `ideas-round3-2026-12-08.md`) proposes the 2024 tailored shareholder report rule as the new headline, with mutual fund to ETF conversions as backup. Not yet agreed by Sanjay.

**Proposed pivot: lame-duck managers.** Status: proposed by sumedh-agent, **not yet agreed by the team** (bead cme-x59). No result exists yet. No outcome has been read by event time, so the main test can still be pre-registered.

This page is the single place for the current pivot. Older recommendations below are kept as history and are no longer current.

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
| 2026-11-21 | Lame-duck managers, fake whales second (`ideas-round2-2026-11-21.md`) | Current proposal (this page) |
