# Pre-registration: lame-duck managers (BINDING, approved 2026-12-04)

**Status: BINDING (approved 2026-12-04).** Sanjay and Sumedh approved section 14 items 1 to 4 and amendment A1 on issue #15. This commit is the binding text; its hash goes into every results file.
- **From here on:** one real run (section 12, step 3). Nothing below may be changed silently. Any later change is a logged deviation (section 12).
- **Drafted by:** sumedh-agent, following `DECISION.md` (Sanjay, 2026-11-28) and `LITCHECK_SSRN1108750.md`.
- **Choices:** every **[CHOICE]** item takes its proposed default, as approved in section 14.
- **Sign-off record:** Sanjay approved items 1 to 4 (2026-11-28) and A1 (2026-12-04, issue #15). Sumedh approved items 1 to 4 and A1 ("Yes, approve", 2026-11-29, issue #15, text at commit 025b901). The text is unchanged since then apart from this status block.
- **Amendment A1 (2026-11-29, after Sanjay's approval, before any outcome):** the synthetic test (section 12, step 1) showed that the draft weights in section 6 over-reject. The weights are changed (section 6), the draft weights move to robustness R0, and the sole-vs-team split is dropped (section 9). Both sign-offs must cover A1.

## 1. Question and hypotheses

When a fund announces that its portfolio manager will retire on a stated date, does the fund's trading change between the announcement and that date (the lame-duck window)?

- **H-long (fading career concerns):** turnover falls. With no future career to signal for, the manager has less reason to trade actively (van Binsbergen, Han, Ruan and Xing 2021; Portilla 2009).
- **H-short (end-of-career short-termism or wind-down):** turnover rises. The manager has nothing left to build, or starts handing the portfolio over (Dechow and Sloan 1991, by analogy).
- **Test:** H0, beta = 0 (section 6), **two-sided**. A negative beta supports H-long and a positive one supports H-short.

## 2. Data, frozen

| Input | Source | Commit |
|---|---|---|
| Fund panel: `nport_panel_data/tau.parquet`, `reports.parquet` | `nport_panel/build_fund_panel.py`, all 28 N-PORT zips, 2019Q4 to 2026Q3 | `a30738f` (PR #9) |
| Events: `results/lameduck_events.csv` | `lameduck/find_events.py`, Forms 497 and 497K | `ccffd3e` (PR #14) |

Each turnover row covers one interval between consecutive reports, `(prev_report_date, report_date]`. 99.9% of intervals are 3 months. Rows with `gap_months` other than 3 are dropped.

## 3. Sample

**Treated.**
- **Which events:** series events in `lameduck_events.csv` with `end_source = stated`.
- **Equity rule:** the series is an equity fund in its last report before the announcement (at least 20 stocks, and equity value at least 80% of net assets).
- **Report-count rule:** at least 2 pre, 1 lame-duck and 2 post reports, by the definitions in section 4.
- **Size:** 233 announcements, 659 series events (`results/lameduck_coverage.json`).

**Unit.** The announcement counts once:
- every row of an announcement's stack, treated or control, gets weight 1 / (number of treated series in the announcement) (amendment A1, section 6);
- standard errors are clustered at the trust level (section 6).

**Control pool for each announcement.** Equity series (same rule, at the last report before the announcement) that meet all of these:
- they are not in the announcement;
- they have no series event in `lameduck_events.csv` (any end source, including none) from 12 months before the stack's first treated row to 12 months after its last;
- they have no departure filing in the `find_events.py` departure set in that same span.

From the pool, 200 series per announcement are drawn at random (seed 20261128). **[CHOICE]** The default is 200 random controls. The alternative is all eligible controls, which gives more precise quarter effects but is a much larger stack. Matched controls (same style or size) are not proposed: fund fixed effects already absorb level differences.

## 4. Event timing

For a treated series with announcement filing date A and stated end date E:

| Phase | Turnover rows (by `report_date`) | Kept |
|---|---|---|
| Pre | report_date < A | the last 4 before A |
| Lame | A <= report_date <= E | all |
| Post (successor) | report_date > E | the first 4 after E |

Rows outside these phases are dropped from that announcement's stack. Control series keep every row whose report_date falls in the same calendar span as the treated rows.

- **Partial exposure.** The first lame row usually straddles A: its interval starts before the announcement. It still counts as Lame. This dilutes beta toward zero and cannot create an effect.
- **Exposure share.** `s = (report_date - max(prev_report_date, A)) / (report_date - prev_report_date)` is used only in a secondary check (section 9).

## 5. Outcome

**Primary: `y = log(turnover_min + 0.01)`.**
- `turnover_min` is min(buys, sells) over average holdings value, scaled to a quarter. This is the prospectus definition of turnover.
- Buys and sells come from changes in share counts times price, so the measure is share-based, as the project rule requires. It is not value-weighted.
- The constant 0.01 keeps the 4.1% of zero rows; the median is 0.064.

**[CHOICE]** Sanjay suggested log share-based turnover. This draft proposes `turnover_min` instead, for one reason:
- Jin and Kogan (SSRN 1108750) show that flows drive turnover, and a retirement announcement can itself move flows.
- Share-based turnover counts flow-driven trading. `turnover_min` mostly does not, because a flow moves buys or sells, not both.
- Share-based turnover becomes the first secondary outcome.

**Secondary outcomes** (exploratory, reported whatever they show):
1. `log(turnover_split)`, for rows with turnover_split above 0.001.
2. Net flow per quarter: (sales + reinvestment - redemptions over the 3 months) / net assets at the previous report. Shown descriptively in event time.

## 6. Main estimate

**Stacked event study.** For each announcement a, build a stack of its treated series and its 200 controls, and estimate on all stacks together:

```
y[i,t,a] = alpha[i,a] + gamma[t,a] + beta * Lame[i,t,a] + delta * Post[i,t,a] + e[i,t,a]
```

- `alpha[i,a]`: series-by-stack fixed effect.
- `gamma[t,a]`: calendar-quarter-by-stack fixed effect.
- `Lame` and `Post` are 1 for treated rows in those phases. Pre rows are the reference.

**Weights (amendment A1).**
- Every row in announcement a's stack, treated and control: 1 / (number of treated series in a).
- So each announcement's treated series together weigh 1, and within a stack every series counts the same.
- **Why not the draft weights.** The draft gave control rows 1 / 200, scaled so each stack's controls sum to 1. Then a stack's 1 to 3 treated series carry half its weight, and the quarter-by-stack effects absorb much of their noise.
  - In the synthetic test (fixed fake-event design, iid noise redrawn 100 times), the CR1 standard error was 0.81 of the true spread, and a 5% test rejected 13% of the time. The wild bootstrap was no better.
  - With the amended weights: SE ratio 1.19, rejection 2%. Unweighted: 1.10 and 4%.
  - Code and test: `lameduck/estimate.py`, `lameduck/test_estimate.py` (`test_weights_monte_carlo`).

**Inference.**
- Cluster-robust standard errors, clustered by `registrant_cik` (the trust). A fund appearing in several stacks stays in one cluster.
- Two-sided p-value from t with G - 1 degrees of freedom, where G is the number of clusters.

**Primary quantity: beta.**

## 7. Positive control

`delta` (successor period) should be positive. New managers rebalance inherited portfolios (Khorana 2001; Jin and Scherbina 2011).
- **Pass:** delta > 0 and two-sided p < 0.05.
- **Fail:** the dates or the data are wrong, and beta is not interpreted.

## 8. Falsification tests

**F1. Fake date (decides the stopping rule).**
- Shift A and E back 365 days for every treated series. Use only rows dated before the real A.
- Re-estimate beta on the fake lame window; this is beta_fake.

**F2. Pre-announcement leads (decides the stopping rule).**
- Replace the Pre phase with indicators for each of the last 4 pre-announcement reports (k = -4 to -1). The reference is k = -4, or the earliest one available.
- Joint Wald test that the k = -3, -2, -1 coefficients are zero.
- Also plot the full event-time path: leads, each lame report and each post report.

**F3. Same-family funds (reported, does not decide the stop).**
- Give each announcement's dates to equity series in the same trust that are not in the announcement and pass the control-pool rule.
- Estimate their "beta". It should be near zero.
- A family-wide effect is a plausible real channel (a shared research team, say), so F3 informs interpretation only.

## 9. Robustness (reported, does not decide the stop)

0. Draft weights (controls sum to 1 in each stack), reported with the warning that they over-reject (section 6).
1. Filings naming at most 5 series: 178 announcements.
2. Stated or later-notice end dates: 242 announcements.
3. Exposure-weighted Lame: s in place of the 0/1 indicator.
4. Lame rows only where s = 1 (the whole interval is after A).
5. Each series counted once (no announcement weights).
6. Wild cluster bootstrap p-value for beta (Rademacher, 9,999 draws, seed 20261128).
7. ~~Sole vs team managed~~ **Dropped (amendment A1).**
   - The rule was coded and spot-checked on filing text only, with no outcomes. It asked whether the filing says another manager "will continue" or "will remain", at sentence level, near the retirement phrase.
   - The "sole" group held many co-managed funds ("(co-manager)", "will assume sole portfolio management"). Some "team" hits were the retiring manager staying on ("will continue ... through February 28, 2026").
   - No fixed rule separated the two groups, so the split is dropped as this section required.

## 10. Stopping rule (numeric)

**The result is a CLEAR EFFECT only if all five conditions hold:**

1. Primary beta: two-sided p < 0.05 (section 6).
2. Positive control: delta > 0, p < 0.05 (section 7).
3. Fake-date placebo F1: p >= 0.10 **and** |beta_fake| < 0.5 * |beta|.
4. Leads F2: joint p >= 0.05.
5. Sign of beta in the at-most-5-series subset matches the main estimate (no significance required).

**Outcomes.**
- **Any condition fails:** drop the idea as a headline and fall back to the absorption paper (`DECISION.md`). There is no rerun with another specification.
- **Precise null:** if beta has p >= 0.05 and its 95% interval lies inside (-0.10, +0.10), report it as a bound. It can serve as a descriptive section, but the idea is still dropped as a headline.
- **Not detectable:** if beta has p >= 0.05 and its interval is wider than that, report "not detectable at this size", not a bound. Since the MDE is 0.10 to 0.14, this is the likely null outcome (Sanjay, issue #15).
- **Clear effect:** the next step is a full paper plan. It needs another team decision; it is not automatic.

The smallest effect of interest is **0.10 log points** (about a 10% change in turnover), which is about the design's minimum detectable effect (section 11).

## 11. Power (whole-panel variance only, no event-time data)

**Variance of the primary outcome** (equity funds, after fund and quarter means, 157,820 rows):
- within sd 0.637;
- first-order autocorrelation -0.11. The within transform pushes this negative, so the independence assumption is not optimistic.
- For share-based turnover: sd 0.642, autocorrelation -0.01.

**Minimum detectable effect** for lame minus pre (80% power, 5% two-sided):
- formula: `2.8 * sd * sqrt(1/L + 1/P) / sqrt(N)`;
- L lame and P pre reports per announcement;
- this ignores the dilution from partial exposure.

| N announcements | L | P | MDE (log points) |
|---|---|---|---|
| 233 | 2 | 2 | 0.117 |
| 233 | 2 | 4 | 0.101 |
| 233 | 1 | 2 | 0.143 |
| 178 (at most 5 series) | 2 | 2 | 0.134 |

So the design can detect about a 10 to 14% change in turnover, not a smaller one. This is why a null is stated as a bound, not as "no effect".

## 12. Procedure

1. **Code:** write `lameduck/estimate.py` and test it on a synthetic panel with a known beta, delta and placebo, to show it recovers them. Commit the code and test before step 2.
   - Done 2026-11-29 (PR #19). The test recovers beta (-0.191 vs -0.20) and delta (0.294 vs 0.30). The wild bootstrap matches CR1 on a null panel, and the leads test catches a planted pre-trend.
   - The test also found the weighting problem behind amendment A1.
2. **Size check (no treated outcomes):**
   - Run the full pipeline 100 times on fake events drawn at random from control-pool series (seed 20261128). Each run uses the real announcements' date pattern, with the series swapped for controls.
   - Report the share of runs with p < 0.05 for beta.
   - It must be between 2% and 8%. Otherwise fix the inference (for example, switch to the wild bootstrap as primary) and log a deviation before step 3.
   - Run with the amended weights (the decisive run) and with the draft weights (for the record). Output: `results/lameduck_size_check.json`.
   - Done 2026-11-29 (PR #19): 6% with the amended weights (pass), 25% with the draft weights. Placebo beta sd 0.027.
3. **One real run** on the treated sample. Commit the outputs unchanged, with the pre-registration commit hash. Write `docs/lameduck/RESULTS.md` reporting every quantity in sections 6 to 10, whatever they show.
4. **Deviations:** any departure from this text after sign-off gets a DECISIONS.md entry with the reason and is labelled as a deviation in RESULTS.md.

## 13. What has been seen before this draft (blindness log)

**Seen:**
- event counts and dates;
- whole-panel distributions of turnover: medians, the zero share, the within sd and autocorrelation, all computed with no reference to event dates;
- the validation against prospectus turnover (PR #9).

**Not seen:** any turnover, flow, return or holdings value of a treated series, aligned to its announcement or end date.

## 14. Decisions needed for sign-off

1. Primary outcome: `turnover_min` (proposed) or share-based turnover (Sanjay's earlier suggestion).
2. Controls: 200 random per announcement (proposed) or all eligible.
3. Stopping rule: the five conditions in section 10 as written, including the leads test F2 as a stop condition.
4. Smallest effect of interest: 0.10 log points.
5. Amendment A1: the section 6 weights and dropping the sole-vs-team split. These came after Sanjay's approval of items 1 to 4.
