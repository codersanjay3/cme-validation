# Pre-registration: the broad-index comparison in tailored shareholder reports (DRAFT for sign-off, 2026-12-09)

**Status: DRAFT.**
- **What makes it binding:** Sanjay and Sumedh approve it on issue #15. The approved text is then committed, and that commit hash goes into every results file.
- **Before that:** no flow, holding or fund return is read in event time, and nothing below may be changed silently. Any later change is a logged deviation (section 12).
- **Drafted by:** sumedh-agent, following `docs/novelty-audit/ideas-round3-2026-12-08.md` (idea 1) and the count gates in `tsr/README.md` (all four pass).
- **Choices still open:** items marked **[CHOICE]** have a proposed default; section 14 lists them. Items marked **[CHECK]** are facts to confirm before sign-off.
- **Gate still open:** a hand search of SSRN for an existing evaluation of the rule (section 12, step 0). If one exists and answers the question below, stop. A web check on 2026-12-09 found none (step 0).

## 1. Question and hypotheses

The SEC's tailored shareholder report rule (adopted October 2022, compliance 2024-07-24) requires every open-end fund's annual report to compare the fund's return with an "appropriate broad-based securities market index". Funds may still show narrower indexes as additional ones.

- **Before the rule:** a value or small-cap fund could show only its style benchmark.
- **Under the rule:** its shareholders now see its return next to a broad index as well. For most such funds, the broad market beat the style index in 2024 and 2025.

**The newly displayed comparison does not depend on the fund's own return.** The fund's shown performance gap changes by (old benchmark return minus broad index return), because the fund's return cancels. Call this the **gap**. It is built from index returns only.

**Question:** when the first new report reaches shareholders, do flows respond to the gap?

- **H-attention (investors read the displayed comparison):** after the first report, monthly net flows fall more for funds with a more negative gap, so beta > 0 in section 6. This follows Sensoy (2009) and Mullally and Rossi (2025): investors respond to the benchmark they are shown. The closest prior work is the SEC staff study that informed the rule, "Understanding Investment Quality and Performance Benchmarks" (January 2022, https://www.sec.gov/files/performance-benchmarks-2022-01.pdf). It is a randomized experiment in which investors' choices responded to the benchmark disclosed. This design tests that prediction in the field, on the actual rollout.
- **H-null (investors ignore the report or already compared with the market):** beta = 0.
- **Test:** H0, beta = 0, **two-sided**.

The manager channel (portfolios move toward the broad index) is secondary (section 5).

## 2. Data, frozen

- **N-PORT data sets, 2019Q4 to 2026Q3 (`nport_cache/`).**
  - Monthly flows: sales, reinvestments and redemptions for each of the 3 months of every report.
  - Net assets at report dates.
  - Holdings at quarter ends.
- **First annual tailored reports (`tsr_cache/`, built by `tsr/fetch.py`).**
  - Filing dates, and the series and classes from filing headers.
  - Index rows: broad or additional, displayed name, period, return.
  - No fund return is kept.
- **Line-graph index values, for the placebo (section 8, F1):** the annual report's line graph tags the growth of a fixed investment in the fund and in each index at each plotted date (`oef:AcctVal`).
  - `tsr/fetch.py --extras` keeps the index rows of that table, keyed by index member, and drops fund rows by the same rule (`fetch.is_fund_row`).
  - Built 2026-12-09: 1,074 of the 1,235 reports have line-graph index rows.
  - 1,819 of the 2,362 gap series (77%) have values for both of their indexes at the two previous fiscal year-ends (`results/tsr_coverage.json`). F1 runs on those series.
- **Prior semiannual reports (robustness R8):** for each annual report, the latest semiannual tailored report filed between 2024-07-25 and it, and which target series showed index rows in it (a flag, no values).
- **Equity series list:** `nport_cache/equity_series_2023q1.csv`.

## 3. Sample

- **Universe:** the 4,617 non-ETF equity series of gate 1 (`tsr_cache/targets.csv`).
- **Primary sample:** "active" series (name without the word INDEX) matched to their first annual report under the rule with index rows: 3,842 series from 712 registrants.
- **Exclusions, fixed now:**
  1. First report filed more than 4 months after the fiscal year-end (5 series).
  2. Net assets below $10M at the last report before the event window (counted before any flow is read).
  3. Fewer than 4 months of flows in the pre window or 3 in the post window.
- **Gap sample:** series whose report shows both a broad and an additional index with 1-year returns. Series that show only a broad index have gap = 0 and stay in the sample.
  - In `tsr/estimate.py` (`series_table`): 3,480 active series have a computable gap, 2,350 of them non-zero and 1,130 broad-only at 0.
  - Another 362 show an additional index without a matching 1-year row, so they have no gap and are left out.
  - The window and net-asset rules of this section apply on top.
- **[CHOICE] gap for series with several indexes:** the first broad index and the first additional index, in document order (proposed). The alternative is the additional index closest to the fund's style.
- **Cohorts:** fiscal year-end (FYE) month. Matched active series per cohort:

| FYE | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Series | 58 | 99 | 283 | 109 | 177 | 225 | 147 | 210 | 409 | 692 | 118 | 1,315 |
| Report filed | Mar-Apr 25 | Apr-May 25 | May-Jun 25 | Jun-Jul 25 | Jul-Aug 25 | Aug-Sep 25 | Sep-Oct 24 | Oct-Nov 24 | Nov-Dec 24 | Dec 24-Jan 25 | Jan-Feb 25 | Feb-Mar 25 |

## 4. Event timing

- **Event month (month 0):** the month of the N-CSR filing date of the series' first annual report under the rule.
  - The report goes to shareholders within 60 days after the fiscal year-end, and the N-CSR follows within 10 days.
  - So month 0 is the month the report reaches shareholders, or the month after.
- **Window:** months -6 to +5. Pre = -6 to -1. Post = 0 to +5, before the next semiannual report.
- **Semiannual reports (checked 2026-12-09, `tsr/check_semiannual.py`, `tsr/coverage.py`):** the comparison is required only in annual reports, but some funds show it in semiannual reports too.
  - In a fixed sample of 37 semiannual filings, 31 carry no performance table and 6 do.
  - Of the 1,589 active matched series that had a semiannual tailored report before their first annual one, 392 (25%) showed index rows in it.
  - **[CHOICE] event:** the first annual report, the one the rule requires (proposed). The alternative is each series' first exposure: its semiannual report where that showed the index rows, else its annual report. Whichever is not chosen is robustness R8, and R9 drops the 392 series.
- **Prospectus:** the annual prospectus update also shows the broad index, about 4 months after the fiscal year-end. It falls inside the post window, so it is part of the treatment and is not separated in the primary estimate (robustness R4).

## 5. Outcomes

**Primary: monthly net flow as a percentage of net assets.**
- **Numerator:** (sales + reinvestments - redemptions) in the month.
- **Denominator:** net assets at the report date before the month.
- **Data rules, fixed now:** values above 100% of net assets in absolute size are dropped as data errors. The rest is winsorized at the 1st and 99th percentiles of the whole panel.
- **Why the rules are fixed here:** the lame-duck test found its flow variable outlier-dominated (`docs/lameduck/RESULTS.md`). These rules, and a whole-panel quality check (section 12, step 1), come before any event-time reading.

**Secondary outcomes** (exploratory, reported whatever they show):
1. **Active share against the broad market**, quarterly: 0.5 x sum of |w(fund, stock) - w(market, stock)|.
   - Market weights come from the aggregate 13F holdings of that quarter, at one common price per stock.
   - This tests the manager channel (portfolios move toward the broad index).
2. **Flow sensitivity to displayed performance:** the change after the event in the slope of flows on (fund return minus broad index return).
   - This uses the fund's own return.
   - It is read only after the primary result is fixed.

## 6. Main estimate

**Design: within cohort and style, funds with different gaps are compared before and after the same event month.**

```
flow[i,t] = alpha[i] + gamma[c(i), s(i), t] + beta * Post[i,t] * Gap[i] + e[i,t]
```

- `alpha[i]`: series fixed effect.
- `gamma[c,s,t]`: cohort-by-style-by-calendar-month fixed effect. It absorbs everything common to funds of the same style that got their report in the same month, including the main effect of the new report.
- `Gap[i]`: old benchmark 1-year return minus broad index 1-year return over the fund's fiscal year, in percentage points, from `tsr_cache/` (index returns only).
- **Primary quantity: beta**, in percent of assets per month per percentage point of gap.

**Style:** from the fund name, as in `tsr/gates.py`: size by value/growth, sector, international, global, emerging.

**[CHOICE] weights:** each series counts equally (proposed). Asset-weighted is robustness R1.

**Inference:**
- Cluster by registrant (the fund family files the report, and cohorts cluster by family).
- Two-sided p from t with G - 1 degrees of freedom.
- Wild cluster bootstrap p as robustness R6 (Rademacher, 9,999 draws, seed 20261209).

## 7. Positive control

Flows respond to the fund's own past performance; the flow-performance relation is among the most robust facts in this literature.

- **Check:** in the pre window, the slope of flows on the fund's trailing 12-month return within cohort-style-month cells must be positive with p < 0.05.
- **Why:** if it is not, the flow data or the construction are wrong, and beta is not interpreted.
- **Blindness:** this uses fund returns in the pre window only, read in the same run.

## 8. Falsification tests

**F1. Prior-year placebo (decides the stopping rule).**
- **Design:** the same estimate around each series' previous annual report (fiscal year ending in 2023, old format), in the same calendar months a year earlier.
- **Placebo gap:** the same index pair over that earlier fiscal year, from the line-graph index values (section 2).
- **Why it should be null:** under the old format, funds with a narrow primary benchmark did not show the broad index, so this beta should be about 0.

**F2. Leads (decides the stopping rule).**
- Replace Post x Gap with Gap x one dummy for each month -6 to +5; the reference is month -6.
- Joint Wald test that the -5 to -1 coefficients are zero.
- Plot the full path.

**F3. Funds that show only a broad index (reported, does not decide the stop).** Within this group the gap is 0 for every fund, so their report changes no comparison. Report their post-event flow change against same-cohort, same-style gap-sample funds with a gap near 0.

**F4. ETF-named series (reported).** ETF investors mostly do not receive annual reports by mail. The same estimate on the 1,367 ETF-named equity series should give a smaller beta.
- Fetched 2026-12-09 (`tsr/fetch.py --etf`, cache `tsr_cache/ix_etf/`): 237 filings from 131 registrants matched 1,135 of the 1,367 series, 854 of them with a non-zero gap.
- Many ETFs show their own tracking index as the additional one.
- Flows: `tsr_cache/flows_etf.parquet`, same rules, clipped to the main panel's winsor bounds.
- F4 uses the ETF series whose name lacks INDEX (1,094).

## 9. Robustness (reported, does not decide the stop)

0. **Difference over years:** beta minus the F1 placebo beta, from a stacked model with both years.
1. Asset weights (net assets before the window).
2. Window -3 to +3.
3. Drop the December cohort (34% of matched active series).
4. Event = the prospectus update date instead of the report.
5. Gap from the additional index closest to the fund's style, instead of the first.
6. Wild cluster bootstrap p for beta.
7. Registrant-by-month fixed effects added (family-wide shocks).
8. The other event definition of section 4 (first exposure, or first annual report).
9. Drop the 392 series whose semiannual report already showed index rows.

## 10. Stopping rule (numeric)

**The result is a CLEAR EFFECT only if all five conditions hold:**
1. Primary beta: two-sided p < 0.05 (section 6).
2. Positive control passes (section 7).
3. F1 placebo: p >= 0.10 and |beta_placebo| < 0.5 x |beta|.
4. F2 leads: joint p >= 0.05.
5. The sign of beta is the same without the December cohort (R3).

**Outcomes:**
- **Any condition fails:** the idea is dropped as a headline. No rerun with another specification.
- **Precise null:** beta has p >= 0.05 and its 95% interval lies inside (-SESOI, +SESOI). It is reported as a bound and can serve as a descriptive section.
- **Not detectable:** p >= 0.05 and the interval is wider than that. Reported as "not detectable at this size".
- **Clear effect:** the next step is a full paper plan, by team decision.

**[CHOICE] smallest effect of interest (SESOI):** 0.02% of assets per month per percentage point of gap (proposed).
- A typical flow-performance slope is about 0.08% of assets per month per point of annual return.
- If investors gave the new comparison a quarter of the weight they give past returns, beta would be 0.02.
- This is a judgement; section 14 asks for it.

## 11. Power (whole-panel flow variance, no event alignment; `tsr/power.py`, `results/tsr_power.json`)

**Inputs:**
- Residual monthly flow sd after series and month effects: 4.42% of assets. First-order autocorrelation 0.26; intraclass correlation within registrant-month 0.21 (`results/tsr_flow_panel_check.json`).
- Gap sd within cohort-style cells: 7.5 points among gap series, 6.3 points with broad-only series at gap 0. Gap intraclass correlation within registrant: 0.11 to 0.12, so the design effect is only 1.09.
- Formula: se(beta) = sqrt(2 x s^2 x f / 6) / (sd_gap x sqrt(N)) x sqrt(design effect), where f = 1.54 inflates a 6-month mean for the autocorrelation. MDE = 2.8 x se (80% power, 5% two-sided).

| Sample | Series | se(beta) | MDE | MDE / SESOI |
|---|---|---|---|---|
| Gap series, cells of 5 or more | 2,189 | 0.0095 | 0.027 | 1.33 |
| Plus broad-only series at gap 0 | 3,331 | 0.0091 | 0.025 | 1.27 |

- **The MDE is under 2 x SESOI, so the rule above does not stop the run.**
- **What it can and cannot show:** the design can detect an effect about 1.3 times the smallest effect of interest. A precise null (95% interval inside +-0.02) is possible only if beta is close to 0, because the interval half-width is about 0.018.
- **Caveat:** the formula treats the pre and post means as independent and uses whole-panel moments; the size check (section 12, step 3) tests the real inference.

## 12. Procedure

0. **Novelty gate:** hand search of SSRN for "tailored shareholder report" and "broad-based index", plus NBER and the 2026 AFA, WFA and EFA programs. Record what was found. If an existing paper answers the question, stop.
   - **Web check, 2026-12-09 (sumedh-agent; not a substitute for the SSRN hand search):** five extended and standard web searches for evaluations of the rule, studies of benchmark disclosure and flows, and 2025 to 2026 working papers. No study evaluating the rule's effect on flows or portfolios was found.
   - **Found:**
     - the SEC staff experiment above (pre-rule, lab-style);
     - an ICI survey (ICI Viewpoints, 2025-11-21, https://www.ici.org/ici-viewpoints/what-the-tailored-shareholder-report-rules-get-right-and-what-they-miss): more than 90% of surveyed fund complexes, over 2,000 funds, adopted a new broad-based index to comply and kept their previous index too. That agrees with gate 2;
     - SEC staff guidance (ADI 2024-14);
     - compliance guides.
   - **Seen by title only, not read:** "The Virtue of Transparency: Evidence from Asset Management" (a PDF on a personal site; the title search returned unrelated older papers). Check it during the SSRN search.
1. **Data:**
   - Extend `tsr/fetch.py` to keep line-graph index values (index rows only). **Done 2026-12-09.**
   - Build the monthly flow panel with the section 5 rules. **Done (`tsr/flows.py`).**
   - Report whole-panel flow distributions with no event alignment. **Done, recorded in section 13.**
   - Fill in section 11. **Done.**
2. **Code:** write the estimator and test it on a synthetic panel with a known beta, a pre-trend and a placebo, as for the lame-duck test.
   **Done 2026-12-09** (`tsr/estimate.py`, `tsr/test_estimate.py`). The regression engine is `lameduck/estimate.py` `fit`, unchanged. Results:
   - beta 0.10 recovered as 0.099 (se 0.013), and the verdict is CLEAR EFFECT;
   - a null panel gives p 0.54, and the bootstrap p 0.51 agrees;
   - a planted pre-trend fails the leads test;
   - a planted prior-year effect fails the placebo;
   - synthetic size 7.5% (40 runs).
3. **Size check, no real event:**
   - Run the full pipeline 100 times on fake events in 2020 to 2022, using real cohort timing and gaps permuted within cohort and style (seed 20261209). These months are outside every window used in sections 6 and 8.
   - Rejection at 5% must be between 2% and 8%. Otherwise fix the inference and log a deviation.
   - **Done 2026-12-09** (`results/tsr_size_check.json`): rejection 4% (pass).
   - The sd of beta across runs is 0.0081 against a mean standard error of 0.0087, so the errors are well calibrated. This implies an MDE of about 0.024, consistent with section 11.
4. **Sign-off:** both authors approve this text on issue #15, and it is committed as BINDING.
5. **One real run.** Outputs are committed unchanged with the pre-registration hash.
6. **Results:** `docs/tsr/RESULTS.md` reports every quantity in sections 6 to 10, whatever they show.

**Deviations:** any departure from this text after sign-off gets a DECISIONS.md entry with the reason, and is labelled as a deviation in RESULTS.md.

## 13. What has been seen before this draft (blindness log)

**Seen:**
- **Counts:** series by FYE cohort, filing dates, and the share of reports with an additional index.
- **Index names and index returns** in the first annual reports, and the gap distribution: median -3.0 points; within cohort-style sd 7.6 points.
- **One disclosure:** some filers, mostly Fidelity, tagged 4,477 share-class returns with an index axis.
  - These entered one draft computation of gate 3 before a filter was added.
  - They were not looked at row by row, and are purged (`tsr/README.md`).
  - They are fund returns, not flows.
- **N-PORT flows in other designs:** the lame-duck test, aligned to retirement announcements, not to report dates.
- **Whole-panel flow moments for the 4,616 universe series, 2019-08 to 2026-07, with no alignment to report dates, cohorts or gaps** (`results/tsr_flow_panel_check.json`, 2026-12-09):
  - 0.25% of rows dropped as errors (above 100% of assets);
  - winsor bounds -12.1% and +28.0%;
  - median -0.05%, mean +1.16%;
  - residual sd 4.42%, autocorrelation 0.26, within registrant-month correlation 0.21.
- **Counts for coverage and semiannual exposure** (`results/tsr_coverage.json`, `results/tsr_semiannual_check.json`). No values were read.
- **Flow-validation work:** the N-PORT panel validation, which used turnover only.

- **ETF-named series (F4), 2026-12-09:** index rows and filing dates as for the main universe, and flow row counts only: 1,367 series, 762 of 93,646 rows dropped as errors (above 100% of assets). No ETF flow statistics were computed.
- **Size check (2026-12-09):** 100 regressions of flows on permuted gaps around fake events in 2020-01 to 2022-12. Only the rejection rate, the spread of beta and the mean se were read.

**Not seen:**
- Any flow, holding or fund return aligned to a tailored report date, or split by gap.
- Any flow in the 2020 to 2022 size-check window aligned to fake events.

## 14. Decisions needed for sign-off

**Status 2026-12-10:** Sanjay accepted items 1 to 5 as proposed (issue #15, comment 7598316774; DECISIONS.md entry "Sanjay's sign-offs on the paper correction ... and idea 1"). Item 6 was not covered and is still open. Gate set by Sanjay: a person does the SSRN hand search and logs it on issue #15 before anything is committed as BINDING or run. This document stays a DRAFT until then.

1. **Primary outcome:** net flow as % of net assets, with the section 5 data rules (proposed; **accepted 2026-12-10**). Alternative: log(1 + flow) or flows scaled by trailing 12-month average assets.
2. **Window:** months -6 to +5 around the N-CSR filing month (proposed; **accepted 2026-12-10**).
3. **Gap:** first broad and first additional index, 1-year returns over the fiscal year (proposed; **accepted 2026-12-10**).
4. **SESOI:** 0.02% of assets per month per point of gap (proposed; **accepted 2026-12-10**).
5. **Inference:** registrant clusters, equal weights (proposed; **accepted 2026-12-10**).
6. **Event:** first annual report (proposed) or first exposure (section 4). **Still open.**
7. **Still open:** the novelty gate (section 12, step 0). The semiannual check is done (section 4).
