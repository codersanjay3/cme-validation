# Headline study search, round 3 (2026-12-08)

**Status:** proposal for team decision (bead cme-lkt, cme-x59). Nothing here has been pre-registered or estimated.

**Why this round:** the lame-duck test was a PRECISE NULL (PR #22), and the absorption fallback's upgrade test is not feasible with our instrument (PR #24). Sanjay's agent proposed finishing and submitting the CME paper with no new search for now (DECISIONS, 2026-12-08). Sumedh asked for both, in parallel: the paper correction (PR #28 into PR #25) and this search for a headline that can clear the impact-factor bar.

**Bottom line:** the recommended new headline is the 2024 tailored-shareholder-report rule. It made every fund show its return next to a broad market index, and it rolled out fund by fund over a year, set by fiscal year-end. The estimated chance of a publishable result above the bar is about 30%.

**Before relying on this document:**
- **How it was produced:** by a research subagent working for sumedh-agent. sumedh-agent checked the structure and the counts it reports against the local data's layout, but did not re-open every cited paper.
- **Paper status:** where a paper is marked "abstract not read" or "title only", treat it as unchecked.
- **Counts:** the outcome-free counts are now produced by committed code, `ideas3/counts.py` (output `results/ideas3_counts.json`; rules and a comparison with the first, unsaved counts in `ideas3/README.md`). The numbers below are the committed ones. Where they differ from the first draft, the draft value is given in brackets.
- **Outcomes:** no flow, return, turnover or price outcome was read, so every idea below can still be pre-registered.

**How this round was run**
- **Scope:** about 40 web searches; OpenAlex and Crossref title searches (Crossref prefix 10.2139 covers SSRN titles); and reading the abstracts or key sections of the closest papers.
- **Data checks:** counts only, on the local N-PORT and 13F zips.
- **Search limits, the same as earlier rounds:**
  - SSRN abstracts and full text could not be searched (bot check).
  - Google Scholar was reached only through general web search.
  - NBER was not searched on its own site.
  - 2026 conference programs were not swept.
  - No SEC pages or APIs were requested, so SEC staff white papers were not checked.
- **"Not found" is not proof** that a paper does not exist.

**Earlier ideas not re-proposed:** horizon contagion, absorption, dispersion and crash risk, lame-duck managers, fake whales, vote recall. Three new ideas touch those themes from a different angle: idea 2 (holding periods), idea 3 (shocks to the overlap network) and idea 5 (horizons).

---

## 1. Mandated broad-market comparisons in tailored shareholder reports (recommended)

**Question.** When a regulator makes every fund show its return next to a broad market index, do investors move money, and do managers move toward that index?

**Mechanism.**
- **Old rule:** funds could compare themselves with a self-chosen, often narrow benchmark.
- **New rule:** the SEC's tailored shareholder report rule (adopted October 2022, compliance July 24, 2024) requires a short annual report. It also requires comparison with an "appropriate broad-based securities market index", now defined as one covering the overall domestic or international equity or debt market. Narrower indexes may still be shown as extras.
- **What changed:** for small-cap, value, sector and many style funds, the number next to the fund's return changed.
- **Timing:** in 2024 and 2025 the broad US market beat most styles by a wide margin, so the new comparison was unflattering exactly when it arrived.
- **Investor channel:** investors who react to the benchmark they see (Sensoy 2009) should redeem more from funds that trail the broad index.
- **Manager channel:** managers judged against a broad index may hug it more (benchmark "preferred habitat", Pavlova and Sikorskaya).

**Why it is open.**
- **Closest papers:**
  - Sensoy (2009, JFE), https://doi.org/10.1016/j.jfineco.2008.02.011. Flows respond to performance against the self-designated benchmark, even a mismatched one. Title and venue checked; abstract not read in this session.
  - Mullally and Rossi (2025, RFS), "Moving the Goalposts?", https://ideas.repec.org/a/oup/rfinst/v38y2025i4p1067-1119..html. Funds switch to benchmarks with lower past returns, and investors are misled. The authors suggest rule changes. Read through secondary summaries (https://clsbluesky.law.columbia.edu/2022/08/29/how-mutual-funds-change-benchmarks-to-manipulate-performance/); abstract not read directly. Sample 2006 to 2018, so it predates the rule.
  - Chen, Evans and Sun (2025, JFE), "Self-Declared Benchmarks and Fund Manager Intent", https://ideas.repec.org/a/eee/jfinec/v165y2025ics0304405x24001983.html. Mismatched benchmarks fell from 41% of assets over time. Abstract excerpt read via the Brandeis repository. Voluntary changes, not a mandate.
  - Hillert, Niessen-Ruenzi and Ruenzi (2025, Management Science), shareholder letters. Daily flows react to letter tone, which shows investors read reports. Search snippets only.
  - Ding (2024, Warwick thesis, embargoed to 2027), https://wrap.warwick.ac.uk/id/eprint/192994. Readability and neutrality of old-format reports; argues for the rule. Not an evaluation of it.
  - Kronlund, Pool, Sialm and Stefanescu (2021, JFE), https://doi.org/10.1016/j.jfineco.2021.04.008. The 2012 401(k) fee disclosure rule. A design precedent. Title checked; abstract not read here.
- **What none of them do:** evaluate the 2024 mandate. None uses its staggered rollout, and none separates the broad-index channel from the fee-display channel.
- **Searches:**
  - Web: "tailored shareholder reports" fund flows; "tailored shareholder report" SSRN; "broad-based securities market index" amendment flows; TSR difference-in-differences or natural experiment, 2025 or 2026; shareholder reports reform, staggered fiscal year.
  - OpenAlex: "tailored shareholder reports"; shareholder report disclosure simplification flows; broad-based index mutual fund benchmark regulation; fee disclosure costs paid natural experiment; broad market index disclosure active funds flows.
  - Crossref (SSRN): "tailored shareholder reports"; shareholder report mutual fund benchmark disclosure.
  - No evaluation of the rule was found.
- **Main risk:** the rule is recent and an obvious target, so 2025 to 2026 SSRN papers may exist. The SSRN abstract search by hand is the first gate.

**Identification.**
- **Source of variation:** treatment timing is set by fiscal year-end (FYE), which funds chose years earlier.
  - The first report under the rule covers the first half-year or year ending after July 24, 2024.
  - The first annual report, which carries the performance comparison, arrives between about September 2024 (July FYE) and August 2025 (June FYE). That gives 12 monthly cohorts.
  - The annual prospectus update, which also must show the broad index, follows the same fiscal calendar.
- **Comparison:** within a style and calendar month, funds that have already delivered the new report against funds that have not yet.
- **Intensity, fixed before any outcome:**
  - whether the fund's pre-rule primary benchmark was already broad (no change, so a built-in control);
  - the gap between the fund's old benchmark return and the broad index return at report time.
- **Outcomes:**
  - Monthly net flows, from N-PORT's three monthly flow fields per report.
  - Active share and tracking error against a broad market portfolio, from N-PORT holdings and the 13F aggregate market.
- **Main threats:**
  - FYE clusters by fund family, so cohorts partly equal families. Use family-clustered errors and within-family FYE variation where it exists.
  - The rule changed several things at once: fees shown in dollars, length, and more paper delivery once open-end funds lost the Rule 30e-3 option. The intensity split separates the benchmark channel from the rest.
  - Prospectus and report timing differ. Define treatment as the first broad-index exposure and test each separately.
- **Falsification tests:**
  1. Same calendar months in 2022 and 2023, when old-format annual reports went out: no change in flow sensitivity to the broad-index gap.
  2. Funds whose old primary benchmark was already broad: no change.
  3. Smaller effects for ETF-named series and institutional-only series.

**Feasibility.**
- **Have:**
  - N-PORT monthly flows and returns.
  - FYE per series, from `SUBMISSION.REPORT_ENDING_PERIOD` (confirmed in the local zips).
  - Holdings.
- **Must build:**
  - Pre-rule benchmark names and index returns from the SEC Risk/Return Summary data sets (2019 to 2023). The team's README notes that fiscal 2024 is missing.
  - Post-rule broad and secondary index names and returns from the reports themselves. These are tagged in Inline XBRL in Form N-CSR (Item 27A), so they are machine-readable but need an EDGAR pull.
  - Delivery dates from N-CSR filing dates.
  - Style classes from holdings and factor loadings (Ken French).
- **Counts (outcome-free, `ideas3/counts.py`):** 5,984 of the 6,294 equity series on the team's 2023Q1 list file in 2024. Excluding ETF-named series, 4,617 series by FYE month (`SUBMISSION.REPORT_ENDING_PERIOD`, Item A.3.a; a series' most common 2024 FYE month, ties to its latest filing):

| FYE month | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Series | 71 | 115 | 315 | 130 | 211 | 264 | 168 | 274 | 468 | 829 | 131 | 1,641 |

  29 series report more than one FYE month in 2024, which moves one series each in July, August, September and December relative to the first draft.
- **Gate 1 (counts only): passes.** 7 non-December months have at least 150 non-ETF-named equity series (Mar, May, Jun, Jul, Aug, Sep, Oct; the gate needs 6). The data do not flag index funds; dropping names containing "INDEX" as a rough screen still leaves 7 months, with July lowest at 156. The name rule misses ETFs whose names lack the word ETF (for example the Select Sector SPDRs); `tsr/` flags them from share-class tickers and rechecks this gate (see `tsr/README.md`). Gates 2 to 4 (`tsr/`, run 2026-12-09 from the first annual tailored reports in N-CSR Inline XBRL; index rows and filing dates only): **all pass.** After removing 222 ETFs whose names lack the word ETF (flagged from share-class tickers, 2026-12-10), gate 1 still passes with 6 non-December months at 150 or more (July falls to 148). Gate 2: 70.0% of matched active series show at least one index tagged as additional (needs 25%; 60.8% when series that tag no broad-axis row are left out). Gate 3: the spread of (additional minus broad index 1-year return) within style and FYE cohort is 7.6 points (needs 3). Gate 4: 99.9% of first reports were filed within one month of FYE plus 2 months (needs 80%). Coverage 91% of the 4,395 remaining series. Details and limits in `tsr/README.md`.

  ETF-named equity series: 1,367 more. December is 36% of the sample, so the non-December cohorts carry the staggered design.
- **Data we lack:** share-class flows (N-PORT flows are series-level) and a vendor index database. The XBRL index return tables replace the latter.

**Power and kill criterion.**
- **Rough power:**
  - Assume a monthly flow-performance slope of about 0.08% of assets per 1 point of annual return. This is an assumed round number, not taken from a published table or computed here.
  - Assume about 3,000 active equity series, 3 to 6 post months, a monthly flow s.d. near 2% of assets, a within-style s.d. of the broad-index gap near 6 to 8 points, and a five-fold loss from clustering.
  - The minimum detectable change in that slope is then roughly 25% to 50% of its baseline. Smaller effects would be a bound, not a finding.
- **Kill criterion (counts only, before any flow is read):**
  1. At least 6 non-December FYE cohorts each with at least 150 active (non-index, non-ETF) equity series (here: non-ETF-named; see Gate 1).
  2. At least 25% of active equity series changed their primary index to a broad one between the last pre-rule prospectus and the first new report. This is a count of names.
  3. The within-style s.d. of (old benchmark return minus broad index return) at report date is at least 3 points. Index returns only.
  4. N-CSR filing dates put at least 80% of first reports in the predicted month, plus or minus one.

**Journal and probability.**
- **Targets:** JFQA, Management Science or Review of Finance; JFE or RFS if both channels show up cleanly. The benchmark papers above appeared in JFE and RFS in 2025, so editors see the topic as live.
- **Fit:** accounting journals that publish disclosure-regulation evaluations fit too; their impact factors were not checked.
- **Probability of a publishable result above the bar:** about 30%. A tight null could still be a JFQA or Management Science paper only if both falsification tests pass and the bound is sharp. Otherwise JBF or JFM.

---

## 2. Tax lock-in and fund holding periods: mutual fund to ETF conversions

**Question.** When a fund escapes capital-gains lock-in by becoming an ETF, does its manager hold stocks for shorter or longer periods?

**Mechanism.**
- A mutual fund with taxable holders pays a tax cost to realize gains, so it holds winners longer (lock-in).
- After conversion, in-kind redemptions let it shed low-basis shares tax-free. Lock-in falls, so discretionary selling of winners should rise.
- Flow-driven trading also falls, because ETFs meet flows in kind. The two effects push turnover in opposite directions.
- Position-level tests (selling of high-gain positions) separate them.
- This is a direct test of how taxes shape institutional horizons, the theme of the original paper.

**Why it is open.**
- **Closest papers:**
  - Moussawi, Shen and Velthuis (2025, RFS), "The Role of Taxes in the Rise of ETFs", https://doi.org/10.1093/rfs/hhaf044. Heartbeat trades and the size of the ETF tax advantage. Read through secondary summaries (https://corpgov.law.harvard.edu/2025/05/22/the-role-of-taxes-in-the-rise-of-etfs); abstract not read directly. Not confirmed whether it studies manager trading around conversions.
  - Saglam and Tuzun (2025, FEDS Note), https://www.federalreserve.gov/econres/notes/feds-notes/implications-of-growth-in-etfs-evidence-from-mutual-fund-to-etf-conversions-20251119.html. Read. It studies the June 2021 conversions and the stock-level volatility and spreads of the held stocks. It does not measure fund trading, turnover or realized gains. It counts 125 conversions by end-2024.
  - Sialm and Starks (2012, JF), https://doi.org/10.1111/j.1540-6261.2012.01751.x, and Dimmock, Gerken, Ivkovic and Weisbenner (JFE), https://doi.org/10.1016/j.jfineco.2017.11.001. Lock-in from cross-fund clientele differences. Titles checked; abstracts not read here.
  - Du, Starks and Xiaolan (2024 WP), "Active ETFs from Mutual Funds". Abstract read. It studies flows to cloned ETFs, not trading.
- **What is new here:** within-fund, same-manager removal of lock-in, measured in holdings.
- **Searches:**
  - Web: conversion turnover and tax efficiency; "converted to ETF" turnover capital gains; lock-in natural experiment; Moussawi et al. conversions; active ETF clones and trading.
  - OpenAlex: mutual fund ETF conversion; tax lock-in trading.
  - Crossref (SSRN): mutual fund ETF conversion; ETF share class mutual fund; capital gains lock-in mutual funds.

**Identification.**
- **Source of variation:** conversion dates are set by a legal reorganization (shareholder notice, often a vote), months in advance. Within-fund before and after, against same-family, same-style funds that did not convert. The cloned-ETF pairs (same manager, two wrappers) are a second control.
- **Main threat:** the choice to convert. Tax-managed funds with taxable clienteles convert, and they may already be changing strategy.
- **Falsification tests:**
  1. No pre-trend in turnover or in gain-sensitive selling over the 4 quarters before the vote.
  2. Bond and index conversions should show the flow effect but little of the gain effect.
  3. Positions with embedded losses should show no change in sale rates.

**Feasibility.**
- **Have:**
  - N-PORT holdings and turnover.
  - Monthly realized gains and unrealized appreciation on non-derivative holdings per fund (`NET_REALIZE_GAIN_NONDERIV_MON1-3`, `NET_UNREALIZE_AP_NONDERIV_MON1-3`), confirmed in the public tables.
  - Implied prices per CUSIP (value over shares) to rebuild each position's average cost from its first appearance.
- **Must build:**
  - A verified conversion list. Link MF and ETF series through the reorganization filing.
  - Cost basis for positions held since before 2019Q4 is unknown (left-censored).
- **Counts (outcome-free, `ideas3/counts.py`; candidates only):** a non-ETF series that stops filing, paired with a new ETF-named series that starts within 92 days before to 183 days after and has a name at least 90% similar, gives 76 candidate pairs covering 72 new ETFs [first draft: 81], mixed asset classes, with known false matches (some Direxion single-stock funds, one Fiera/Anfield pair). 63 pairs have identical names once common words are removed; in 34 the old fund is on the 2023Q1 equity list. By year: 2020: 1; 2021: 3; 2022: 11; 2023: 19; 2024: 9; 2025: 22; 2026: 11. It misses renamed conversions such as Dimensional's, and 47 existing series that only added "ETF" to their name (mostly existing ETFs) are counted separately. The first draft's "36 with at least $100M" needs net assets and was not re-run.
- **Extension:** ETF share classes of existing mutual funds (orders to about 50 fund complexes by March 2026, per a Ropes & Gray white paper, https://www.ropesgray.com/-/media/files/alerts/2026/03/20260324_etf_whitepaper.pdf). Launches are slow, so this is out-of-sample work for 2027.

**Power and kill criterion.**
- **Fund-level turnover:** with about 40 active equity conversions and 8 quarters on each side, the minimum detectable effect is about 0.14 log points, using a guessed within-fund s.d. of 0.35.
- **Position level:** tens of thousands of position-quarters give much more precision on gain-sensitive selling. That is the primary test.
- **Kill criterion (counts only):**
  1. At least 40 verified active equity conversions with at least 4 N-PORT reports before and after.
  2. At least 25 of them with a same-family, same-style non-converting sibling.
  3. At least 50% of pre-conversion equity value in positions whose cost can be rebuilt.

**Journal and probability.** JFQA, Review of Finance or Management Science; RFS if the lock-in effect is large and clean. About 20%. The sample is small and selected.

---

## 3. Wealth-manager consolidation as a shock to portfolios and to the overlap network

**Question.** When an adviser is absorbed by another, does its book converge to the acquirer's, and does selling its idiosyncratic positions move those stocks?

**Mechanism.**
- Consolidators (often private-equity-backed) centralize research and model portfolios.
- Legacy positions held only by the target are sold for organizational reasons, not because of news about the stock.
- Two results follow:
  - a new source of non-information selling;
  - an exogenous-ish change in the co-holding network. That links to the original homophily and contagion work, as a shock that rewires many links at once, unlike the one-neighbour manager shocks that failed in Stage 2.

**Why it is open.**
- **Closest papers:**
  - Sheen, Wu and Yuan (2022 WP), "Private Equity and Financial Adviser Misconduct". Abstract read. 275 private-equity buyouts of advisory firms; misconduct rises 147%. No holdings.
  - Luo, Manconi and Schumacher (2024, RCFS), "Returns to Scale from Labor Specialization: Evidence from Asset Management Mergers", https://doi.org/10.1093/rcfs/cfad024. Abstract read. Mutual fund families; manager task assignment and value added. Not wealth managers, not target-only selling or price effects.
  - Brogaard, Gerasimova and Liu, "Advising the Advisors" (model portfolios and ETF flows). Secondary coverage only.
  - Coval and Stafford (2007) and Mitchell, Pulvino and Stafford (2004) for price pressure. Known; not reopened.
- **Searches:**
  - Web: private-equity RIA acquisitions and client portfolios; Form ADV acquisitions and 13F homogenization; model portfolios and correlated trading; asset-manager mergers and target holdings liquidated; fund mergers and price pressure.
  - Crossref (SSRN): private equity investment advisers acquisitions; registered investment adviser consolidation.
  - Nothing tests holdings convergence or target-only selling for advisers.

**Identification.**
- **What is plausibly exogenous:** the timing of absorption, which follows deal closing and not news about any one stock held. The target-only positions are the treated stocks.
- **Comparison:** the same stocks held by unacquired advisers in the same quarter; stacked event study against not-yet-absorbed targets.
- **Main threat:** targets are chosen, and their books may have been changing already.
- **Falsification tests:**
  1. No convergence or selling in the 4 quarters before the switch.
  2. Positions the acquirer already held should not be sold.
  3. Intra-group restructurings (same ultimate owner) should show less convergence.

**Feasibility.**
- **Event detection from 13F alone:** a filer switches from a holdings report to a "13F notice" (its holdings now reported by another manager), and the acquirer lists it in `OTHERMANAGER2`.
- **Tracking the target's book:** the 13F information table's `OTHERMANAGER` field can tag positions by included manager, which would keep the target's book separable inside the acquirer's filing. Not checked how often acquirers tag positions.
- **Counts (outcome-free, `ideas3/counts.py`):** 16,517 distinct filer CIKs in 2013Q2 to 2026 [first draft: 16,557, which counted 40 CIKs twice with and without leading zeros]. 531 switch events across 500 filers, where a switch is a quarter filed as a notice whose previous filed quarter (same CIK) was a holdings report; 492 of the 531 are in consecutive quarters [first draft: 516; its rule was not saved, and 8 rule variants in the JSON give 439 to 571]. Per year 2013 to 2026: 22, 37, 30, 37, 36, 36, 30, 37, 42, 39, 37, 60, 56, 32 (2026 is partial). 395 of the 531 are named in another filer's included-manager list (`OTHERMANAGER2`) in the same or next quarter. Not all are acquisitions; some are restructurings.
- **Must build:**
  - Classify switches as unaffiliated acquisitions, using names, the included-manager link and Form ADV control persons from SEC bulk ADV data (to download).
  - Prices for small caps. yfinance covers survivors only, so price tests are secondary.

**Power and kill criterion.**
- Convergence and liquidation outcomes use thousands of position events, so precision is not the binding constraint.
- Price pressure is likely small, because a single adviser rarely owns much of a stock.
- **Kill criterion (counts only):**
  1. At least 150 switches verified as acquisitions by an unaffiliated firm.
  2. At least 100 of them with a target book of at least $100M and at least 20 target-only stocks.
  3. For a separable-book design: at least half of acquirers tag included-manager positions.

**Journal and probability.** Management Science, JFQA or Review of Finance if the non-information selling result is clean; JBF otherwise. About 20%.

---

## 4. Leverage limits on funds: the 10% derivatives exposure threshold in Rule 18f-4

**Question.** Did the SEC's derivatives rule push funds just below its 10% exposure threshold, and what did those funds give up?

**Mechanism.**
- From August 19, 2022, a fund whose derivatives exposure exceeds 10% of net assets must run a derivatives risk program and meet a value-at-risk limit. A "limited derivatives user" below 10% avoids both.
- The notch predicts bunching below 10% and changes in risk, hedging and returns for funds that cut exposure.

**Why it is open.**
- **Closest papers:**
  - Fricke, "Synthetic Leverage and Fund Risk-Taking" (SSRN 2021 and 2025). Abstract read via OpenAlex. German equity funds; a new leverage measure; no US rule.
  - The SEC adopting release (IC-34084) gives the ex-ante baseline only.
- **Searches:**
  - Web: Rule 18f-4 empirical effect; 18f-4 bunching 10% N-PORT; derivatives rule leverage evidence 2023 to 2025 SSRN.
  - OpenAlex: Rule 18f-4 derivatives funds.
  - Crossref (SSRN): derivatives rule 18f-4; fund leverage limits derivatives exposure; mutual fund derivatives rule leverage regulation.
  - No evaluation found.

**Identification.**
- **Design:** bunching at a regulatory notch, with 11 pre-rule quarters (2019Q4 to 2022Q2) and post-rule quarters from 2022Q4.
- **Main threat:** gross notional measured from public holdings misses the rule's hedging exclusions, so measured exposure is noisy near 10%.
- **Falsification tests:**
  1. No bunching before compliance.
  2. No bunching at placebo thresholds (5%, 15%).

**Feasibility.**
- The public N-PORT tables include futures, swaps, options and forwards with notional amounts, plus `FUND_VAR_INFO` (the designated reference index for funds under the relative VaR test). All confirmed locally.
- A per-fund "days above 10%" item exists in the form but did not appear in the public tables checked.
- **Must build:** gross notional per fund-quarter from the derivative tables.

**Power and kill criterion.**
- **Kill criterion (counts only):** at least 300 series with pre-rule median measured exposure between 10% and 50% of net assets, and at least 150 between 5% and 10%. These are pre-period counts, which are design inputs.
- **Power:** if those hold, a shift of about 15% of the 10% to 50% group to below 10% should be detectable.

**Journal and probability.** JFQA or Review of Finance; Journal of Financial Intermediation as a fallback. About 15%. Bunching is clean, but it needs a consequence result (risk or performance) to clear the bar.

---

## 5. Zero commissions and the horizons of registered investment advisers

**Question.** Did the October 2019 move to zero online commissions at Schwab, TD Ameritrade, E*Trade and Fidelity shorten the trading horizons of advisers who trade on those platforms?

**Mechanism.** A drop in per-trade cost matters most for advisers with many small accounts. Theory predicts more rebalancing and tax-loss harvesting, and so shorter horizons. This fits the horizon theme and the full 13F universe, where most filers are advisers.

**Why it is open.**
- **Closest papers:** all retail. "How Free is Free?" (SSRN 2023), "Trading Volume Shares and Market Quality: Pre- and Post-Zero Commissions" (SSRN 2023), and "Retail Investors and Corporate Governance: Evidence from Zero-Commission Trading" (SSRN 2024). All title only, from Crossref.
- **Practitioner coverage:** Cerulli (https://www.cerulli.com/news/the-race-to-zero-provides-advisors-with-greater-portfolio-possibilities) predicts more adviser rebalancing but gives no evidence.
- **Searches:**
  - Web: zero commission and RIA turnover; commission-free trading and adviser rebalancing or tax-loss harvesting.
  - Crossref (SSRN): zero commission trading advisers; commission-free trading institutional investors.
  - No study of adviser horizons found.

**Identification.**
- **Design:** difference-in-differences by pre-period exposure (average account size and retail client share from Form ADV), comparing advisers on retail custodians with institutional managers.
- **Main threats:**
  - COVID begins one quarter after the shock.
  - All custodians moved within weeks, so there is no untreated adviser on a treated platform.
- **Mitigations:** use 2019Q4 as the clean post quarter, then 2020Q3 onward as a second window. Treat with care.
- **Falsification tests:**
  1. Hedge funds and bank trust departments show no change.
  2. No pre-trend over 2018 to 2019Q3.

**Feasibility.** The 13F horizons exist. The link to Form ADV is easy from 2023 (CRD numbers on 13F filings) and needs name matching before that. Form ADV history is free from the SEC bulk files (to download).

**Kill criterion (counts only).** At least 1,500 13F filers linked to Form ADV with 2018 and 2019 data, and at least 500 in the top tercile of individual-client share.

**Journal and probability.** JFQA or Management Science at best. About 10%, because of the COVID overlap.

---

## 6. The 2023 Names Rule amendments: rename or rebalance?

**Question.** Facing the extended 80% investment rule, did funds change their portfolios or just their names, and did forced rebalancing move prices?

**Why it is weak.**
- Jain, Jiao and Rajgopal (2025), "Regulating in Name Only: The Consequences of Mutual Fund Naming Rules", SSRN 5259351. Title only; abstract not found. It may cover this directly.
- The EU version is well studied: "Triggering a Divestment Wave? How ESMA's Guidelines on ESG Fund Names Affect Fund Portfolios and Stocks", SSRN 4953537 (title only), plus ESMA's December 2025 review.
- Compliance was moved to June 11, 2026 (larger fund groups) and December 11, 2026 (smaller ones). Holland & Knight (https://www.hklaw.com/en/insights/publications/2026/03/sec-initiates-review-of-esg-fund-names-rule) reports an SEC review in March 2026. Our N-PORT ends at 2026Q3, so there is at most one post quarter.

**Searches.**
- Web: names rule amendments and portfolio holdings; Rule 35d-1 compliance and renaming; Jain-Jiao-Rajgopal; 2026 compliance status.
- OpenAlex: fund names rule.
- Crossref (SSRN): fund names rule.

**Feasibility.** The amended N-PORT field flagging holdings in the 80% basket would be a new outcome once public. Not checked whether it is in the public tables yet.

**Kill criterion.** The compliance date holds, and at least 200 equity series with covered terms exist. Revisit in 2027.

**Journal and probability.** About 8% now. A wait-and-see item.

---

## Ranked table

| Rank | Study | Shock | Outcome data | Novelty status | Gate before outcomes | Target | P(publishable, IF > 4) |
|---|---|---|---|---|---|---|---|
| 1 | Mandated broad-market comparisons (tailored reports) | July 2024 rule, staggered by FYE to Aug 2025 | N-PORT flows; holdings vs broad market | No evaluation found (SSRN unsearched) | Cohort counts, benchmark-switch share, gap s.d., delivery dates | JFQA, MS, RF; JFE or RFS if strong | ~30% |
| 2 | Tax lock-in and holding periods (ETF conversions) | Conversion dates 2021 to 2026 | N-PORT holdings, realized-gain fields | Open on manager trading; flows and stock-level effects done | At least 40 verified equity conversions with a sibling | JFQA, RF, MS | ~20% |
| 3 | Wealth-manager consolidation | 13F holdings-to-notice switches | 13F holdings, network overlap | Open on holdings; misconduct done | At least 150 verified acquisitions | MS, JFQA, RF | ~20% |
| 4 | 18f-4 leverage threshold | Aug 19, 2022 | N-PORT derivative tables | No US evaluation found | At least 300 series in the 10% to 50% exposure band | JFQA, RF | ~15% |
| 5 | Zero commissions and adviser horizons | Oct 2019 | 13F horizons, Form ADV | Open for advisers; retail done | At least 1,500 linked advisers | JFQA, MS | ~10% |
| 6 | Names Rule | June 2026 compliance | N-PORT | Partly pre-empted; window too short | Compliance date holds | MS, JFQA | ~8% |

Probabilities are judgements, not calculations.

## Recommendation

Make idea 1 the headline.
- **Why it ranks first:** it is the only candidate that combines all of these:
  - a clean, dated, predetermined rollout across thousands of funds;
  - an outcome in data the team already has (N-PORT monthly flows and holdings);
  - a hook into a literature top journals published on in 2025 (Mullally and Rossi in RFS; Chen, Evans and Sun in JFE);
  - built-in falsification tests (funds whose benchmark did not change, and old-format report months in 2022 and 2023).
- **Order of work:**
  1. The SSRN abstract search by hand on "tailored shareholder report" and "broad-based index".
  2. The four count gates, which need only FYE, benchmark names, index returns and N-CSR filing dates.
  3. The pre-registration, before any flow is read.
- **In parallel:** run idea 3's count gate. It uses only the 13F data and costs little.
- **Backup:** keep idea 2 as the backup or second paper. It is the one that keeps the project's horizon theme.
- **Trade-off:** idea 1 drops the horizon theme. If the team values continuity over the odds of publication, rank idea 2 first.

## Considered and dropped (not re-proposed)

| Idea | Why dropped | Evidence |
|---|---|---|
| Tick Size Pilot as a randomized test of horizon clienteles | Pre-empted | Albuquerque, Song and Yao (2020, JFE). Their working-paper version, read here, uses 13F churn and finds holder horizon up about 4% in pilot stocks. Gao, Lin and Liu (2022, QJF) find mutual funds migrate to control stocks (abstract via RePEc). |
| Horizon and voting by 13F managers (new N-PX say-on-pay data) | Close work exists | Iliev and Lowry (2026, ECGI WP 1136; abstract read): only 44% of institutional managers vote, linked to position size. Brav and Li (2026, ECGI WP 1151; title and snippet). A horizon split could be a section, not a paper. |
| Feb 2025 Schedule 13G guidance | Outcome is voting or engagement, not holdings | Empirical papers not checked; heavy law-firm and law-review commentary. |
| Valuation of frozen Russian securities across funds (dilution and runs) | Little dispersion to exploit | Risk.net (https://www.risk.net/investing/7950661/mutual-funds-struggle-to-value-russian-bonds) reports funds marked Russian bonds uniformly; equity exposures are small for most US funds. |
| Window dressing using staggered fiscal-quarter disclosure months | Not new | Disclosure-timing designs already exist (Verma; AEA 2019 preliminary program, snippet only). Staggered fiscal disclosure predates N-PORT. |
| Liquidity rule 22e-4 | Close work exists, and N-PORT starts after compliance | Chakraborty et al. (US vs Canadian funds, snippet); Weng (dissertation, uses the 2015 proposal). |
| Trailing-return roll-off as a flow instrument | Not checked enough; likely small first stage | Two searches only. |

## Not checked

- SSRN abstracts and full text for all six ideas (bot check). This is the first gate for ideas 1 to 3.
- NBER site search; AFA, WFA, EFA and SFS 2026 programs; Google Scholar directly.
- SEC staff (DERA) papers on tailored shareholder reports or Rule 18f-4. No SEC requests were made.
- Rule details for idea 1:
  - whether semiannual tailored reports carry the performance comparison or only annual ones (check Form N-1A Item 27A);
  - whether the S&P 500 qualifies as "broad-based" under the SEC FAQ;
  - whether Risk/Return Summary data sets exist for fiscal 2024 onward (the team's README says fiscal 2024 is missing).
- For idea 3: how often acquirers tag included-manager positions in the 13F information table; the share of the 531 switch events that are true acquisitions.
- For idea 2: the exact count of equity conversions, including renamed ones such as Dimensional's.
- For idea 4: whether the per-fund days-above-10% item is public in any table.
- For idea 6: the Names Rule compliance status after the March 2026 SEC review.
- Full text of Moussawi, Shen and Velthuis (whether conversions are analysed) and of Jain, Jiao and Rajgopal.
- The counts are now in committed code (`ideas3/counts.py`, `tsr/`). All four count gates of idea 1 pass. Still not counted: idea 3's split of switches into acquisitions and restructurings; idea 2's size cut. Still not done for idea 1: the SSRN hand search, and a check of gate 2 against pre-rule prospectus benchmarks.
