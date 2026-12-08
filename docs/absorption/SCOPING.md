# Within-stock absorption: scoping (counts only, 2026-12-08)

**Verdict: the upgrade test is not feasible as built. The uninstrumented test is easy, but it is the part the audit already judged worth only a section.**

- **Why this was scoped.** The lame-duck test returned a PRECISE NULL (PR #22). Its stopping rule sends the project back to the absorption paper (`docs/lameduck/DECISION.md`).
- **The audit's verdict on that paper** (`docs/novelty-audit/investigations/interim-report-dispersion-and-absorption-beyond-chan-cheng-hameed.md`): it is a section, not a paper for a journal with impact factor above 4. One result would upgrade it: long-horizon 13F holders are net *buyers* in stocks that short-horizon holders sell, in at least two stress episodes, robust to a flow-induced-selling instrument.
- **What this note answers:** could we run that test with our data, and how precise would it be? No outcome of the test was read (see Blindness below).
- **Code and output:** `absorption/scope.py`, `absorption/test_scope.py`, `results/absorption_scoping.json`. Deterministic; about 1 minute.
- **Beads:** cme-01l (this note); cme-23d and cme-41y (data errors found on the way).

## The test, as it would be pre-registered

- **Stress quarters (proposed):** 2015Q3, 2018Q4, 2020Q1, 2022Q2. 2022Q1 and 2022Q3 are alternates.
  - The list comes from `IDEAS.md` (written 2026-11-18, before any data work). It also names 2008 and 2011, which our 13F panel (2013 on) cannot cover.
- **Horizon classes:** for each stress quarter, filers are split into terciles by mean share-based turnover (split-rebased) over the 8 quarters before it (at least 4 required). L is the lowest-turnover tercile (long horizon), S the highest.
- **Stock sample:** 13F holdings worth at least $100M at the end of the quarter before, with at least one S and one L holder.
- **Variables**, as shares changed over the quarter divided by all 13F shares held at the start:
  - x = net change by S holders;
  - y = net change by L holders;
  - only filers present in both quarters; stock splits rebased by the panel's price-confirmed rule.
- **Two questions:**
  - *Relative absorption:* the slope of y on x across stocks within a stress quarter (negative means L buys what S sells).
  - *Absolute absorption (the upgrade):* y > 0 in the decile of stocks with the heaviest S selling.
- **Instrument (needed for the upgrade):** flow-induced selling from N-PORT funds with quarterly outflows above 5%. Each such fund is assumed to sell its holdings in proportion to its outflow, summed per stock and scaled by 13F shares.
  - N-PORT starts in 2019Q4, so the instrumented test exists only for 2020Q1 and 2022Q2 (and the 2022 alternates).

## Counts

| Stress quarter | Stocks | With 3+ S and 3+ L holders | Filers per class | L share of 13F value | S share | Median S share of a stock | Median L share |
|---|---|---|---|---|---|---|---|
| 2015Q3 | 4,498 | 4,304 | 1,245 | 0.55 | 0.12 | 0.14 | 0.46 |
| 2018Q4 | 4,512 | 4,396 | 1,441 | 0.43 | 0.16 | 0.13 | 0.39 |
| 2020Q1 | 4,493 | 4,364 | 1,688 | 0.58 | 0.11 | 0.14 | 0.49 |
| 2022Q2 | 5,632 | 5,251 | 1,987 | 0.66 | 0.09 | 0.15 | 0.52 |
| 2022Q1 (alt.) | 5,760 | 5,374 | 1,978 | 0.65 | 0.09 | 0.15 | 0.50 |
| 2022Q3 (alt.) | 5,410 | 5,036 | 1,998 | 0.62 | 0.09 | 0.14 | 0.47 |

Samples are large. Every stress quarter has about 4,500 to 5,800 stocks, nearly all with several holders in each class.

## Power for the uninstrumented test

From the 34 normal quarters (2015Q2 to 2026Q2, quarantine excluded), each spread on its own:

- **sd of x** (S net change): 0.072 of 13F shares, median across quarters.
- **sd of y** (L net change): 0.062.
- **Heavy selling:** in the stocks with the heaviest S selling (10th percentile), S sells 4.4% of 13F shares in a normal quarter.

| | MDE per stress quarter (80% power, 5% two-sided) |
|---|---|
| Relative slope of y on x, OLS | 0.032 to 0.036 |
| Absolute: mean y in the top S-selling decile | 0.7% to 0.8% of 13F shares |

- **Scale:** S holds about 14% of 13F shares in the median stock. In a stress quarter where S sells a fifth of its holdings (Cella, Ellul and Giannetti found 21% for Lehman), that is about 3% of 13F shares. Absorbing a quarter of it would move y by about 0.75%, right at the MDE.
- **Caveats:** these MDEs treat stocks as independent within a quarter. Industry-correlated shocks will widen them, so they are optimistic. Spreads in stress quarters are likely larger than in normal ones.
- **Why this is not enough:** without an instrument, a negative slope cannot separate absorption from S and L reacting differently to the same news. That is why the audit made the instrument part of the upgrade.

## The instrument fails

**First stage in the 19 normal quarters with N-PORT data** (2020Q3 to 2026Q2, quarantine excluded): one cross-section per quarter, HC1 errors.

| Endogenous variable | Median F | Quarters with F >= 10 | Slope sign |
|---|---|---|---|
| S net change | 6.2 | 8 of 19 | flips |
| Net change of all but L (S, M, unclassified) | 11.5 | 10 of 19 | flips (-5.3 to +7.7) |
| Total 13F net change | 8.7 | 9 of 19 | flips |

- **The IV MDE is about 0.95 to 1.06** for 2020Q1 and 2022Q2. The test could not tell no absorption from full absorption.
- **The flow data are not the problem.**
  - Inside N-PORT, a fund's own holdings change follows its flow: slope 0.31 to 0.76, t 13 to 24, in four normal quarters.
  - What fails is aggregation. Flow-induced selling is small: in 2020Q1 the median stock's pressure is 0.2% of its 13F shares (1.4% at the 1st percentile), against a 7% spread in S selling.
  - It is also spread across classes, because the advisers of the selling funds are 13F filers in every tercile.
- **Contamination:** the selling funds' own advisers sit inside the L class too. So without a fund-to-adviser link, the instrument mechanically predicts part of y, and the exclusion restriction fails by construction.

## Data errors found (outside this test)

- **13F panel, cme-23d (P1).** In 397 of 302,093 filer-quarters, reported value and shares x the common price differ by more than 10x.
  - CIK 1589176 reports holdings of $259 trillion in 2018Q2 and 2018Q3 (500,000x), 90% of the panel's reported value. The builder's unit check only catches 1,000x.
  - Share-count errors are larger in some quarters. In 2017Q3 one filer's shares at market prices make up 99.8% of share-weighted value.
  - Share-based turnover (Stage 1) is exposed. `scope.py` drops rows whose implied price is more than 10x off (83,748 of 62.4 million rows read).
- **N-PORT holdings, cme-41y (P2).** 0.04% of rows have share counts that do not fit their values (one fund reports 506 million Costco shares worth $600 million). They carry 8% of all shares.
  - The lame-duck turnover could be touched; the bead says how to check without reading outcomes. `scope.py` drops rows more than 2x off.

## Blindness

- **Not computed:** any 13F holdings change ending in a quarantined quarter. Quarantined: each stress quarter and the quarter after it, all of 2022, and 2023Q1. `changes()` refuses them, and a test checks this.
- **Never related, in any quarter:** y to x, or y to the instrument, in any statistic printed or stored.
- **Read:**
  - 13F holdings levels in every quarter;
  - institution turnover in every quarter (already used by Stage 1);
  - N-PORT fund flows in stress quarters, to size the instrument;
  - in normal quarters, the spreads of x and y separately, and the first stage.
- **Disclosure:** the total-13F first stage includes L's change, so in normal quarters it mixes in part of the reduced form for y. If a pre-registration uses normal quarters as a comparison group, it must disclose this.

## Recommendation

**Do not make absorption the headline.** Reasons:

1. The upgrade needs an instrumented, absolute effect in at least two episodes. Only two episodes have N-PORT data, and the instrument as built is weak and contaminated.
2. Fixing it needs a fund-to-adviser link: N-CEN adviser identifiers matched to the 13F cover page. The 2022 Form 13F amendments added CRD and SEC file numbers to the cover page; whether the SEC data sets carry them, and from which quarter, is unchecked. Even with the link, a stock's fund-driven selling stays small next to the spread of S selling, so a strong first stage is not likely.
3. The literature leans toward "long-horizon holders sell less", not "buy" (Glossner et al. 2020Q1; Cella, Ellul and Giannetti; Barbon et al.). So the likely finding is relative absorption, which the audit already rated as a section.

**What it can still be:** a pre-registered descriptive section (relative slope and top-decile level, four episodes, OLS, MDE about 0.03). It could sit in a combined paper with the Stage 1 horizon facts and the lame-duck bound.

**Alternative, if the team wants one more try:** a bounded step to build the fund-to-adviser link and re-run the first stage in normal quarters only. Go on only if F >= 10 with a stable sign in at least 15 of 19 quarters. Expect one to two days, mostly the N-CEN download and name matching.

**Decision needed:** Sanjay and Sumedh (bead cme-x59). Since neither absorption nor lame-duck carries a paper at the impact-factor bar, this probably means a new headline idea.
