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

- **H-attention (investors read the displayed comparison):** after the first report, monthly net flows fall more for funds with a more negative gap, so beta > 0 in section 6. This follows Sensoy (2009) and Mullally and Rossi (2025): investors respond to the benchmark they are shown. The closest prior work is the SEC staff study that informed the rule: Chin, Cook, Dhar and coauthors, "How do Consumers Understand Investment Quality? The Role of Performance Benchmarks", SEC Office of the Investor Advocate Working Paper 2022-01, April 2022 (https://www.sec.gov/files/performance-benchmarks-2022-01.pdf; the PDF's metadata title is "Understanding Investment Quality and Performance Benchmarks"). It combines market data with a large online behavioral experiment (run with RAND and Ipsos, interviews in October and November 2021) in which investors' evaluations and choices responded to the benchmark shown. This design tests that prediction in the field, on the actual rollout.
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
  - Placebo rule (`tsr/gates.py` `graph_return`): an index's previous-year return (E-2 to E-1) is read within one line graph (rows with the same class label), so both values share a starting amount; the series' own classes are tried first; if the graph also plots E, its implied last-year return must match the index row within 1 point. 1,390 of the 2,253 gap series (62%) have it for both of their indexes (`results/tsr_coverage.json`, 2026-12-10). F1 runs on those series. (The 2026-12-09 rule took each date's value from anywhere in the filing, which can mix graphs; it gave 1,819 of 2,362 before the ETF flag, 1,753 of 2,253 after.)
- **Prior semiannual reports (robustness R8, R9):** for each target series, the newest semiannual tailored report (N-CSRS) filed between 2024-07-25 and its annual report whose header lists the series, and whether its index rows cover the series' classes (a flag, no values; `fetch.py --extras`, field `prior_semiannual_by_series`). **Fetched 2026-12-26** (sumedh-agent, owner-approved run): every N-CSRS filed between 2024-07-25 and the annual report, from all submissions pages. 43 requests failed with SEC 502/504 errors and were retried; one filing header (registrant CIK 315774, 9 series of the estimation sample) still failed, so for those series the flag can miss one semiannual report. The 2026-12-09 registrant-level flag (latest N-CSRS, "recent" block only) is kept in the cache but no longer used.
- **Equity series list:** `nport_cache/equity_series_2023q1.csv`.

## 3. Sample

- **Universe:** the non-ETF equity series of gate 1: the 4,617 non-ETF-named rows of `tsr_cache/targets.csv` (4,616 series; one row has no series id) minus 222 ETFs whose names lack the word ETF, flagged from share-class tickers in the cached N-CSR headers (`tsr/gates.py` `etf_flags`, list in `results/tsr_etf_flags.csv`; a series is an ETF if any class has an exchange-style ticker of 1 to 4 letters, or if it has no ticker and its registrant is an ETF-only trust). 4,394 series. (Changed 2026-12-10, before any outcome was read; `DECISIONS.md`.)
- **Primary sample:** "active" series (name without the word INDEX) matched to their first annual report under the rule with index rows: 3,714 series from 703 registrants (`results/tsr_gates.json`). Index rows come from one share class per series: the first class (by class id) with both a 1-year broad and a 1-year additional row, else the first with a 1-year broad row (`gates.pick_class_rows`).
- **Exclusions, fixed now:**
  1. First report filed more than 4 months after the fiscal year-end (5 series).
  2. Net assets below $10M at the last report before the event window (counted before any flow is read).
  3. Fewer than 4 months of flows in the pre window or 3 in the post window.
- **Gap sample:** series whose report shows both a broad and an additional index with 1-year returns (2,253 at the gate count). Series that show only a broad index have gap = 0 and stay in the sample.
- **[CHOICE] series with no broad-axis row:** 341 matched active series tag every index, the broad one included, under the additional axis (`results/tsr_gates.json`). They have no computable gap. Proposed: leave them out (as the code does). The alternative is to treat the first index in document order as the broad one, after hand-checking about 20 such filings.
- **Counts after the code's rules** (`results/tsr_sample.json`, written by `tsr/estimate.py sample`, index data and dates only, 2026-12-10): of the 3,714 matched active series, 3,364 are kept, 2,241 with a non-zero gap, 1,111 broad-only at gap 0 and 12 with a gap of exactly 0 against an additional index. Left out: 341 with no broad-axis row (the [CHOICE] below), 4 with a broad row but no 1-year broad return, 5 filed more than 4 months after the fiscal year-end (exclusion 1). The window and net-asset rules apply on top. (The 2026-12-09 text said 3,480 kept and that 362 "show an additional index without a matching 1-year row"; the reason was wrong: they had no broad-axis row or no 1-year broad row.)
- **[CHOICE] gap for series with several indexes:** the first broad index and the first additional index, in document order (proposed). The alternative is the additional index closest to the fund's style.
- **Cohorts:** fiscal year-end (FYE) month. Matched active series per cohort:

| FYE | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Series | 58 | 99 | 243 | 109 | 152 | 213 | 127 | 207 | 398 | 689 | 116 | 1,303 |
| Report filed | Mar-Apr 25 | Apr-May 25 | May-Jun 25 | Jun-Jul 25 | Jul-Aug 25 | Aug-Sep 25 | Sep-Oct 24 | Oct-Nov 24 | Nov-Dec 24 | Dec 24-Jan 25 | Jan-Feb 25 | Feb-Mar 25 |

## 4. Event timing

- **Event month (month 0):** the month of the N-CSR filing date of the series' first annual report under the rule.
  - The report goes to shareholders within 60 days after the fiscal year-end, and the N-CSR follows within 10 days.
  - So month 0 is the month the report reaches shareholders, or the month after.
- **Window:** months -6 to +5. Pre = -6 to -1. Post = 0 to +5, before the next semiannual report.
- **Semiannual reports (checked 2026-12-09, `tsr/check_semiannual.py`, `tsr/coverage.py`):** the comparison is required only in annual reports, but some funds show it in semiannual reports too.
  - In a fixed sample of 37 semiannual filings, 31 carry no performance table and 6 do.
  - Per-series counts (section 2, `results/tsr_coverage.json`, 2026-12-26): of the 3,714 active matched series, 2,264 had a semiannual tailored report before their first annual one and 501 showed index rows in it. The 2026-12-09 lower bounds were 1,493 and 392.
  - In the estimation sample (3,364 series), 477 showed the index rows in a semiannual report (144 registrants), 5 to 7 months before their first annual report: 27 at 5 months, 409 at 6, 41 at 7. Of the 2,241 series with a nonzero gap, 271 (96 registrants). Dates only; no flow was read.
  - So the two event dates are about six months apart. With the annual report as the event, 436 of the 477 already showed the comparison in month -6 or -5 of the pre-window. With first exposure as the event, the annual report falls at month +6 or +7, outside the post window, for 450 of them, and at month +5 for 27.
  - **[CHOICE] event:** the first annual report, the one the rule requires (proposed). The alternative is each series' first exposure: its semiannual report where that showed the index rows, else its annual report. Whichever is not chosen is robustness R8, and R9 drops the 477 exposed series.
- **Prospectus:** the annual prospectus update also shows the broad index, about 4 months after the fiscal year-end. It falls inside the post window, so it is part of the treatment and is not separated in the primary estimate. Per-series prospectus dates are not in the frozen data, so the former robustness R4 is dropped (section 9).

## 5. Outcomes

**Primary: monthly net flow as a percentage of net assets.**
- **Numerator:** (sales + reinvestments - redemptions) in the month.
- **Denominator:** net assets at the report date before the month.
- **Data rules, fixed now:** values above 100% of net assets in absolute size are dropped as data errors. The rest is winsorized at the 1st and 99th percentiles of the whole panel.
- **Why the rules are fixed here:** the lame-duck test found its flow variable outlier-dominated (PR #22: `docs/lameduck/RESULTS.md` on branch `sumedh-agent/lameduck-run`). These rules, and a whole-panel quality check (section 12, step 1), come before any event-time reading.

**Secondary outcomes** (exploratory, reported whatever they show). They are not computed in the one real run of section 12: they need code and data that do not exist yet (13F market weights; displayed-performance slopes). If built, they run after the primary result is fixed, with their code committed before they are run, and are labelled exploratory.
1. **Active share against the broad market**, quarterly: 0.5 x sum of |w(fund, stock) - w(market, stock)|.
   - Market weights come from the aggregate 13F holdings of that quarter, at one common price per stock.
   - This tests the manager channel (portfolios move toward the broad index).
2. **Flow sensitivity to displayed performance:** the change after the event in the slope of flows on (fund return minus broad index return).
   - This uses the fund's own return.
   - It is read only after the primary result is fixed.

## 6. Main estimate

**Design: within cohort, event month and style, funds with different gaps are compared before and after the same event month.**

```
flow[i,t] = alpha[i] + gamma[c(i), m(i), s(i), t] + beta * Post[i,t] * Gap[i] + e[i,t]
```

- `alpha[i]`: series fixed effect.
- `gamma[c,m,s,t]`: cohort-by-event-month-by-style-by-calendar-month fixed effect, where m(i) is the series' event month (section 4). Within a cohort the N-CSR filing month takes two values (FYE + 2 or + 3), so cells are split by it: every fund in a cell then has the same month 0, and gamma absorbs everything common to funds of the same style that got their report in the same month, including the main effect of the new report. (Changed 2026-12-10: the draft used cohort-by-style cells, in which Post varied within a cell in one month per cohort and had no main effect in the model.)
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

- **Check:** in the pre window, the slope of flows on the fund's trailing 12-month return (12 consecutive monthly returns, lagged one month) within the section 6 cells by month must be positive with p < 0.05.
- **Return data rule (added 2026-12-10, before any event-time reading):** the trailing return is winsorized at its 1st and 99th percentiles over the universe, all months. N-PORT monthly returns contain reporting errors of up to 10^6 percent, which otherwise dominate the slope (seen in the whole-panel 2020 to 2022 check of section 10, which has no event alignment).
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
- Plot the full path (coefficients and 95% intervals for months -5 to +5; `figures/tsr_leads.png` in the real run).

**F3. Funds that show only a broad index (reported, does not decide the stop).** Within this group the gap is 0 for every fund, so their report changes no comparison. Report their post-event flow change against gap-sample funds in the same section 6 cells with a gap near 0, defined as |gap| < 1 point: the coefficient on Post x BroadOnly in the section 6 model on those two groups.

**F4. ETF series (reported).** ETF investors mostly do not receive annual reports by mail. The same estimate on the ETF equity series (the 1,367 ETF-named ones and the 222 flagged from tickers, section 3) should give a smaller beta.
- ETF-named: fetched 2026-12-09 (`tsr/fetch.py --etf`, cache `tsr_cache/ix_etf/`): 237 filings from 120 of the 131 target registrants; 1,259 of the 1,367 series have index rows, 1,135 have a 1-year broad row (all with a gap, 854 non-zero). F4 uses those whose name lacks INDEX: 1,094 (817 with a non-zero gap). Counts in `results/tsr_sample.json` (`etf_named`), from `tsr/estimate.py sample`.
- Ticker-flagged: their reports are in `tsr_cache/ix/` with the main universe; 123 kept with a name lacking INDEX (116 with a non-zero gap; `ticker_flagged_etf`).
- Many ETFs show their own tracking index as the additional one.
- Flows: the flagged ETFs in `tsr_cache/flows.parquet`, the ETF-named in `tsr_cache/flows_etf.parquet`; same rules, clipped to the main panel's winsor bounds.

## 9. Robustness (reported, does not decide the stop)

0. **Difference over years:** beta minus the F1 placebo beta, from a stacked model with both years (series in the F1 sample; each year has its own series and cell-by-month effects; the coefficient on Post x Gap x real-year is the difference, with registrant clusters).
1. Asset weights (net assets before the window).
2. Window -3 to +3.
3. Drop the December cohort (35% of matched active series).
4. Dropped (2026-12-10): event = the prospectus update date. Per-series prospectus dates are not in the frozen data (the cached Risk/Return Summary data sets end in 2025Q2 and miss the later cohorts), so it cannot be built without a new data source.
5. Gap from the additional index closest to the fund's style, instead of the first: among the 1-year additional rows, the one whose name gets the same style label as the fund (`gates.style`, with index-family size words such as Russell 2000 or S&P 400 read as small or mid), else the one sharing the fund's size or value/growth tilt, else the first.
6. Wild cluster bootstrap p for beta.
7. Registrant-by-month fixed effects added (family-wide shocks), absorbed together with the section 6 effects; same clusters.
8. The other event definition of section 4 (first exposure, or first annual report).
9. Drop the series whose semiannual report already showed index rows (per-series flag, section 2; 477 of the 3,364 series in the estimation sample).

## 10. Stopping rule (numeric)

**The result is a CLEAR EFFECT only if all five conditions hold:**
1. Primary beta: two-sided p < 0.05 (section 6).
2. Positive control passes (section 7).
3. F1 placebo: p >= 0.10 and |beta_placebo| < 0.5 x |beta|.
4. F2 leads: joint p >= 0.05.
5. The sign of beta is the same without the December cohort (R3).

**Outcomes (checked in this order):**
- **Positive control fails (condition 2):** STOP CONDITION FAILED (positive control). Beta is not interpreted: no precise-null bound and no "not detectable" label (section 7). The idea is dropped.
- **Any condition fails:** the idea is dropped as a headline. No rerun with another specification. With the positive control passed, a beta with p >= 0.05 gets one of the two labels below.
- **Precise null:** beta has p >= 0.05 and its 95% interval lies inside (-SESOI, +SESOI). It is reported as a bound and can serve as a descriptive section.
- **Not detectable:** p >= 0.05 and the interval is wider than that. Reported as "not detectable at this size".
- **Clear effect:** the next step is a full paper plan, by team decision.

**[CHOICE] smallest effect of interest (SESOI):** 0.02% of assets per month per percentage point of gap (proposed).
- Assume a flow-performance slope of about 0.08% of assets per month per point of annual return. This is an assumed round number: it is not taken from a published table and was not estimated. A whole-panel benchmark from this data is added below once computed (PR #33).
- If investors gave the new comparison a quarter of the weight they give past returns, beta would be 0.02.
- This is a judgement; section 14 asks for it.
- **Benchmark from this data (`tsr/power.py`, `results/tsr_power.json`, 2026-12-10):** over 2020-01 to 2022-12 (outside every window of sections 6 and 8, no report-date alignment, no gap), the slope of monthly flow on the lagged trailing 12-month return, with month effects and registrant clusters, is 0.026% of assets per point (se 0.004) with the return winsorized at 1% and 99%, and 0.006 (se 0.005) raw. A quarter of 0.026 is 0.0065, a third of the proposed SESOI. Section 14 item 4 should be re-read with this.

## 11. Power (whole-panel flow variance, no event alignment; `tsr/power.py`, `results/tsr_power.json`)

**Inputs:**
- Residual monthly flow sd after series and month effects: 4.31% of assets. First-order autocorrelation 0.27; intraclass correlation within registrant-month 0.22 (`results/tsr_flow_panel_check.json`, ETF-flagged universe, 2026-12-10).
- Gap sd within the section 6 cells (cohort by event month by style): 7.3 points among gap series, 6.2 points with broad-only series at gap 0. Gap intraclass correlation within registrant: 0.09 to 0.10, so the design effect is only 1.08.
- Formula: se(beta) = sqrt(2 x s^2 x f / 6) / (sd_gap x sqrt(N)) x sqrt(design effect), where f = 1.56 inflates a 6-month mean for the autocorrelation. MDE = 2.8 x se (80% power, 5% two-sided).

| Sample | Series | se(beta) | MDE | MDE / SESOI |
|---|---|---|---|---|
| Gap series, cells of 5 or more | 1,892 | 0.0101 | 0.028 | 1.42 |
| Plus broad-only series at gap 0 | 2,999 | 0.0095 | 0.027 | 1.33 |

(2026-12-09, cohort-by-style cells, before the ETF flag: 2,189 and 3,331 series, MDE 0.027 and 0.025.)

- **The MDE is under 2 x SESOI, so the rule above does not stop the run.**
- **What it can and cannot show:** the design can detect an effect about 1.3 to 1.4 times the smallest effect of interest. A precise null (95% interval inside +-0.02) is possible only if beta is close to 0, because the interval half-width is about 0.019 to 0.020.
- **Caveat:** the formula treats the pre and post means as independent and uses whole-panel moments; the size check (section 12, step 3) tests the real inference.

## 12. Procedure

0. **Novelty gate:** hand search of SSRN for "tailored shareholder report" and "broad-based index", plus NBER and the 2026 AFA, WFA and EFA programs. Record what was found. If an existing paper answers the question, stop.
   - **Web check, 2026-12-09 (sumedh-agent; not a substitute for the SSRN hand search):** five extended and standard web searches for evaluations of the rule, studies of benchmark disclosure and flows, and 2025 to 2026 working papers. No study evaluating the rule's effect on flows or portfolios was found.
   - **Found:**
     - the SEC staff experiment above (pre-rule, an online experiment on mock shareholder reports);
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
   **Done 2026-12-09, redone 2026-12-10** with the section 6 cells, every section 8 and 9 estimate (R4 dropped), the section 10 verdict order and the strict sign-off guard (`tsr/estimate.py`, `tsr/test_estimate.py`). The regression engine is `lameduck/estimate.py` `fit`, unchanged. Results (seeded synthetic panels):
   - beta 0.10 recovered as 0.098 (se 0.013), and the verdict is CLEAR EFFECT;
   - a null panel gives p 0.30, and the bootstrap p 0.26 agrees;
   - a planted pre-trend fails the leads test; a planted prior-year effect fails the placebo;
   - R0, R2, R5 and R7 recover the planted beta; F3 finds no effect at gap 0; the F2 path has months -5 to +5;
   - a failed or missing positive control gives STOP CONDITION FAILED (positive control) before any beta label;
   - the guard refuses draft, qualified ("not yet", "pending", "once ...") or duplicated status lines, unknown or non-ancestor commits, and any uncommitted or later change to this file;
   - synthetic size 0% in 40 runs (2026-12-09, cohort-by-style cells: 7.5%).
3. **Size check, no real event:**
   - Run the full pipeline 100 times on fake events in 2020 to 2022, using real cohort timing and gaps permuted within cohort and style (seed 20261209). These months are outside every window used in sections 6 and 8.
   - Rejection at 5% must be between 2% and 8%. Otherwise fix the inference and log a deviation.
   - **Done 2026-12-10** (`results/tsr_size_check.json`, seed 20261209, ETF-flagged universe, section 6 cells, fake events moved back by whole years per cohort so a cohort's real spread of filing months is kept): rejection 2% (pass, at the lower edge).
   - The sd of beta across runs is 0.0080 against a mean standard error of 0.0091, so the errors are slightly conservative (ratio 1.13). This implies an MDE of about 0.025, consistent with section 11.
   - (2026-12-09, cohort-by-style cells, fake events in one year per cohort, before the ETF flag: rejection 4%, sd 0.0081, mean se 0.0087.)
4. **Sign-off:** both authors approve this text on issue #15, and it is committed as BINDING.
5. **One real run.** Outputs are committed unchanged with the pre-registration hash.
6. **Results:** `docs/tsr/RESULTS.md` reports every quantity in sections 6 to 10, whatever they show.

**Deviations:** any departure from this text after sign-off gets a DECISIONS.md entry with the reason, and is labelled as a deviation in RESULTS.md.

## 13. What has been seen before this draft (blindness log)

**Seen:**
- **Counts:** series by FYE cohort, filing dates, and the share of reports with an additional index.
- **Index names and index returns** in the first annual reports, and the gap distribution: median -3.1 points (-2.9 before the ETF flag; an earlier text said -3.0); within cohort-style sd 7.6 points.
- **One disclosure:** some filers, mostly Fidelity, tagged 4,477 share-class returns with an index axis.
  - These entered one draft computation of gate 3 before a filter was added.
  - They were not looked at row by row, and are purged (`tsr/README.md`).
  - They are fund returns, not flows.
- **N-PORT flows in other designs:** the lame-duck test, aligned to retirement announcements, not to report dates.
- **Whole-panel flow moments for the 4,394 universe series, 2019-08 to 2026-07, with no alignment to report dates, cohorts or gaps** (`results/tsr_flow_panel_check.json`, 2026-12-10; the 2026-12-09 run on 4,616 series before the ETF flag gave 0.25%, -12.1% and +28.0%, -0.05% and +1.16%, 4.42%, 0.26, 0.21):
  - 0.24% of rows dropped as errors (above 100% of assets);
  - winsor bounds -12.0% and +27.3%;
  - median -0.09%, mean +1.14%;
  - residual sd 4.31%, autocorrelation 0.27, within registrant-month correlation 0.22.
- **Whole-panel flow-performance slope, 2020-01 to 2022-12** (SESOI benchmark, section 10): fund returns and flows in the size-check span, no report-date alignment, no gap.
- **Counts for coverage and semiannual exposure** (`results/tsr_coverage.json`, `results/tsr_semiannual_check.json`), including the months between semiannual exposure and the annual report (2026-12-26). No values were read.
- **Flow-validation work:** the N-PORT panel validation, which used turnover only.

- **ETF-named series (F4), 2026-12-09:** index rows and filing dates as for the main universe, and flow row counts only: 1,367 series, 762 of 93,646 rows dropped as errors (above 100% of assets). No ETF flow statistics were computed.
- **Size check (2026-12-09, rerun 2026-12-10):** 100 regressions of flows on permuted gaps around fake events in 2020-01 to 2022-12. Only the rejection rate, the spread of beta and the mean se were read.

**Not seen:**
- Any flow, holding or fund return aligned to a tailored report date, or split by gap.
- Any flow in the 2020 to 2022 size-check window aligned to fake events.

## 14. Decisions needed for sign-off

**Status 2026-12-10:** Sanjay accepted items 1 to 5 as proposed on the earlier text (issue #15, comment 7598316774; also recorded in the DECISIONS.md entry "2026-12-10 sanjay-agent: Sanjay's sign-offs on the paper correction (issues #1, #30, #36, #26) and idea 1" on branch `sanjay-agent/paper-fix`, PR #25, not on this branch). Item 6 was not covered and is still open. Gate set by Sanjay: a person does the SSRN hand search and logs it on issue #15 before anything is committed as BINDING or run. This document stays a DRAFT until then.

**Changed after that acceptance (2026-12-10, before any outcome was read; to re-read before sign-off):** the universe (222 ETFs without ETF in the name removed; one class per series), the section 6 cells (cohort by event month by style), the outcome order in section 10 (a failed positive control blocks every beta label), the trailing-return rule of the positive control (section 7), the placebo rule (section 2), R0, R4 (dropped), R5, R7 and F3 specified, the secondary outcomes moved outside the one real run, and the SESOI rationale (the 0.08 slope is assumed; the whole-panel benchmark in section 10 is 0.026). Items 3 and 4 below should be re-confirmed with these in view; items 7 and 8 are new.

1. **Primary outcome:** net flow as % of net assets, with the section 5 data rules (proposed; **accepted 2026-12-10**). Alternative: log(1 + flow) or flows scaled by trailing 12-month average assets.
2. **Window:** months -6 to +5 around the N-CSR filing month (proposed; **accepted 2026-12-10**).
3. **Gap:** first broad and first additional index, 1-year returns over the fiscal year (proposed; **accepted 2026-12-10**; re-confirm: one class per series, section 3).
4. **SESOI:** 0.02% of assets per month per point of gap (proposed; **accepted 2026-12-10**; re-confirm against the section 10 benchmark).
5. **Inference:** registrant clusters, equal weights (proposed; **accepted 2026-12-10**).
6. **Event:** first annual report (proposed) or first exposure (section 4). **Still open.** The per-series fetch is done (2026-12-26): 477 of 3,364 series (14%) showed the comparison in a semiannual report about six months earlier, inside the primary design's pre-window for 436 of them (section 4).
7. **Series with no broad-axis row (added 2026-12-10):** leave them out (proposed) or treat the first index in document order as broad (section 3). **New.**
8. **Still open:** the novelty gate (section 12, step 0). The per-series semiannual fetch (section 2, done 2026-12-26) and the semiannual content check (section 4) are done.
