# 13F unit labels: which rule is right where they disagree (issue #5)

sumedh-agent, 2026-11-29. Bead cme-h2l. Script: `scripts/diagnose_unit_labels.py`.
Outputs: `results/unit_label_diagnosis.json` (all numbers below), `results/placebo_seed_check.json`,
`results/unit_label_diagnosis_cases.csv` (every disagreement), `results/unit_labels_agreed.csv`
(the proposed label for all 5,205 filer-quarters), `results/unit_label_handcheck_evidence.md`
(top rows of each sampled filing against market prices).

## Bottom line

1. **Sanjay's median-price rule is right in almost every disagreement; my jump rule is wrong.**
   Of the 317 filer-quarters where the two rules disagree (309 on Sanjay's matched set, reproduced
   exactly), the independent price checks (market, or cross-filer where no ticker price exists) side
   with the median-price rule in 313 and with the jump rule in 4. Against the market check on all
   4,725 filings it can price, the jump rule is wrong in 319, the median-price rule in 12 and the
   filing-date rule in 300.
2. **The issue #5 "doubling" (-0.0106 to -0.0200) is an artefact of the jump rule.** The jump rule
   leaves about 270 filer-quarters that really are in dollars labelled as thousands and multiplies
   them by another 1000, so Fidelity, BNP Paribas, Huntington, Norges and others get 1000 times their
   real weight among the holders of each stock they own. A holder-weighted dispersion dominated by one
   holder is close to zero whatever the horizons are, so the regression picks up those filers'
   portfolios rather than horizon clustering.
3. **On labels checked against market prices the within-stock slope is smaller than the paper's,
   not larger:** share-based -0.0061 (t -1.93, p about 0.054), value-weight -0.0025 (t -0.75).
   The paper's cross-sectional slopes shrink too: Fama-MacBeth -0.046 (t -6.2) becomes -0.017
   (t -3.3), pooled quarter FE -0.017 (t -4.1) becomes -0.0063 (t -2.1).
4. **The significant placebo is partly seed 7 and partly the placebo itself, not the labels.** The
   seed-7 shuffle is the same permutation under every label set; it gives about t -3.2 whenever the
   off-calendar filers are labelled right. Over 500 seeds on the agreed labels
   (`scripts/placebo_seed_check.py`) the placebo t has mean -0.49 and sd 1.13, 10.8% of seeds fall
   beyond 1.96, and seed 7 is at the 1.4th percentile. So the shuffle placebo is not a clean null
   (it is shifted negative and too wide, likely because holder count and weight concentration still
   shape a shuffled dispersion), and the Fama-MacBeth t of -3.3 is only between the 0.5% and 2.5%
   quantiles of the placebo distribution.
5. **Why the filing-date rule reproduces the paper:** weights are normalised within each
   stock-quarter and the regressions have quarter fixed effects, so a unit switch that every filer
   makes in the same quarter cancels. Only filers off the common calendar move the result. That is
   why the date rule gives -0.0106 (the stored result) and why the disagreements matter so much.

## The rules compared

| rule | how it labels a filer-quarter | wrong vs market check (n = 4,725) |
|---|---|---:|
| J, jump rule (#5, PR #13) | start in thousands; flip on a >300x jump in median position value between consecutive quarters | 319 |
| S, median-price rule (PR #16) | dollars if median(value / shares) over share rows > 1 | 12 (13 as originally run) |
| D, filing-date rule (#1) | dollars if filed on or after 2023-01-03 | 300 |
| M, market check (new) | median over priced share rows of log10(value / (shares x close at quarter end)); dollars if > -1.5 | reference |
| C, cross-filer check (new) | same, against the median dollar price other clean filers report for that CUSIP-quarter | 0 (n = 4,724) |

M uses `stock_prices.pkl` (adjusted closes) and `cusip_ticker.json`; dollars give a ratio near 1
(above 1 for stocks that later split or paid large dividends), thousands near 0.001. The two
independent checks, M and C, agree on every one of the 4,724 filings both can label.

Sanjay's run read only the `recent` block of each submissions file, so 404 older filer-quarters fell
back to the calendar rule. This did not matter: on the full match the median-price rule changes one
label, and the stock-level result is identical.

## Diagnosis: why each rule fails (all 317 disagreements)

| who is wrong | cause | filer-quarters | filers (quarters) |
|---|---|---:|---|
| J says thousands, really dollars | **Already in dollars when the filer enters the panel or before 2022Q4.** The rule starts every filer in thousands and only flips on a jump, so a filer that never jumps is never flipped. | 159 | BNP Paribas Financial Markets (51, dollars throughout), O'Connor/UBS (50, dollars throughout), Securian (12, 2013-2016), Schroder (6, 2013-2014), MFS (4, 2013Q2-2014Q1), 1832 Asset Mgmt (11, enters 2023Q2), Norges Bank (5, enters 2022Q4), Two Sigma Investments and Advisers (9, enter 2025Q1), Dixon Mitchell (8, enters 2024Q1), Zurcher Kantonalbank (1), Provida (1), MetLife 2021Q1 (1) |
| J says thousands, really dollars | **Switch moved the median by less than 300x.** The filer did switch at 2022Q4, but the median position value changed with it (new small positions, falling prices). | 64 | Huntington (13, jump 145x), FMR (13, 241x), Boyd Watterson (13, 40x), Corrado (13, 16x then 78x), Phocas (10, 169x), RiverFront (2, 142x) |
| J says thousands, really dollars | **Switch falls across a missing quarter.** The rule compares consecutive quarters only. | 46 | Davidson Kempner (9, 358x across missing 2023Q1), Nottingham (7, 14-quarter gap), Capstone (8, 37-quarter gap), Oxford (8, 18-quarter gap), Belfer (8, 9-quarter gap), Taconic (4, gap at 2023Q1), MFS 2026Q1 (1, 34-quarter gap), Janney 2015Q1 (1, 6-quarter gap) |
| J says dollars, really thousands | **False flip after a one-quarter outlier.** A filing with values about 10^-6 of market (apparently in millions) is followed by a normal one, which looks like a 300x+ jump. | 44 | Janney Capital (38: flips in 2016Q2 and never comes back; still in thousands in its 2025Q4 filing), Phocas (5, 2017Q4-2019Q1), Rehmann (1, 2018Q3) |
| S says thousands, really dollars | **Many sub-$1 rows.** SPAC warrants and rights are reported as SH rows without putCall, so median value/shares falls below 1 in a dollar filing. | 4 | Sculptor (3, 2023Q1-Q3: 419 of 778 share rows are `*W EXP` warrants), MSD Partners 2023Q4 (1, 20 of 39 share rows are warrants or sub-$1, median 0.987) |

The same warrant problem makes the median-price rule mislabel 10 more filer-quarters where the
jump rule is also wrong (Taconic 8, Davidson Kempner 2), which is why those do not show up as
disagreements. Across all 5,205 filer-quarters the agreed labels put 124 filer-quarters in dollars
before 2022Q4 and 161 in thousands from 2022Q4, spread over 35 filers.

## Hand check (stratified sample)

Stratified by filer and failure pattern: first and last quarter of each (filer, J, S, M) group in the
317, plus every filing where S and the agreed label differ and every mixed or unclear filing (87
filings in `results/unit_label_handcheck_evidence.md`). I read every entry. The rows below were also
checked directly in the raw XML (`edgar_cache/filings/<cik>/<accession>_*.xml`) against the
quarter-end close. "Close" is the adjusted close, so pre-split stocks show ratios above 1 in dollars.

| # | filer (CIK) | quarter | J | S | verified unit | evidence (shares, value, value/shares vs close) | wrong rule, cause |
|---:|---|---|---|---|---|---|---|
| 1 | FMR (315066) | 2022Q3 | thou | thou | thousands | MSFT 160.2m sh, 37.3m, 0.233 vs 225.39 | control, both right |
| 2 | FMR (315066) | 2022Q4 | thou | dol | dollars | MSFT 154.1m sh, 36.96bn, 239.8 vs 232.74 | J: 241x jump < 300x |
| 3 | FMR (315066) | 2026Q1 | thou | dol | dollars | NVDA 692.6m sh, 120.8bn, 174.4 vs 174.0 | J: carried forward |
| 4 | Huntington Natl Bank (49205) | 2022Q4 | thou | dol | dollars | AAPL 2.31m sh, 300.7m, 129.9 vs 127.65 | J: 145x jump |
| 5 | Huntington Natl Bank (49205) | 2026Q1 | thou | dol | dollars | NVDA 3.68m sh, 641.9m, 174.4 vs 174.0 | J: carried forward |
| 6 | Boyd Watterson (1121477) | 2022Q4 | thou | dol | dollars | MSFT 50,320 sh, 12.07m, 239.8 vs 232.7 | J: 40x jump |
| 7 | Phocas (1356783) | 2022Q4 | thou | dol | dollars | STRL 456,446 sh, 14.97m, 32.8 vs 32.8 | J: 169x jump |
| 8 | Corrado (1482611) | 2022Q4 | thou | dol | dollars | PFE 67,846 sh, 3.48m, 51.24 vs 40.96 | J: switch spread over composition change |
| 9 | RiverFront (1469751) | 2023Q1 | thou | dol | dollars | IVV 631,615 sh, 259.6m, 411.1 (S&P 500 ETF) | J: 142x jump |
| 10 | Norges Bank (1374170) | 2022Q4 | thou | dol | dollars | AAPL 167.4m sh, 21.75bn, 129.9 vs 127.65 | J: enters panel in dollars |
| 11 | 1832 Asset Mgmt (944388) | 2023Q2 | thou | dol | dollars | MSFT 6.73m sh, 2.29bn, 340.5 vs 332.0 | J: enters panel in dollars |
| 12 | Two Sigma Investments (1179392) | 2025Q1 | thou | dol | dollars | SPY 1.49m sh, 836.1m, 559.4 (SPY) | J: enters panel in dollars |
| 13 | Two Sigma Advisers (1478735) | 2025Q4 | thou | dol | dollars | NVDA 8.95m sh, 1.67bn, 186.5 vs 186.1 | J: enters panel in dollars |
| 14 | Zurcher Kantonalbank (1368163) | 2026Q1 | thou | dol | dollars | NVDA 16.7m sh, 2.92bn, 174.4 vs 174.0 | J: single quarter |
| 15 | Dixon Mitchell (1993485) | 2024Q1 | thou | dol | dollars | V 432,884 sh, 120.8m, 279.1 vs 273.9 | J: enters panel in dollars |
| 16 | BNP Paribas Fin. Markets (1166588) | 2013Q2 | thou | dol | dollars | raw XML: AAPL 1.79m sh, 711.0m, 396.53 (the actual pre-split close); FB 24.88 vs 24.64 | J: dollars throughout |
| 17 | BNP Paribas Fin. Markets (1166588) | 2015Q2 | thou | dol | dollars | SPY 29.5m sh, 6.08bn, 205.9 (SPY) | J: dollars throughout |
| 18 | BNP Paribas Fin. Markets (1166588) | 2022Q1 | thou | dol | dollars | GSK 4.0m sh, 174.1m, 43.56; DDD 16.68 vs 16.68 (9 rows, no M) | J: dollars throughout |
| 19 | O'Connor / UBS (1132716) | 2013Q2 | thou | dol | dollars | PFE 5.73m sh, 160.5m, 28.01 (Pfizer traded near 28) | J: dollars throughout |
| 20 | O'Connor / UBS (1132716) | 2025Q4 | thou | dol | dollars | AVGO 78,896 sh, 27.3m, 346.1 vs 344.2 | J: dollars throughout |
| 21 | MFS (912938) | 2013Q2 | thou | dol | dollars | JNJ 26.2m sh, 2.25bn, 85.86 (JNJ traded near 86) | J: in dollars at panel start |
| 22 | Securian (1035350) | 2016Q1 | thou | dol | dollars | SPG 582,602 sh, 121.0m, 207.7 (SPG near 208) | J: in dollars at panel start |
| 23 | Schroder (1086619) | 2013Q2 | thou | dol | dollars | MSFT 13.6m sh, 470.9m, 34.54 (MSFT near 34.5) | J: in dollars at panel start |
| 24 | MetLife (728618) | 2021Q1 | thou | dol | dollars | AAPL 2,744 sh, 335,192, 122.2 vs 118.76 | J: no visible jump (small book) |
| 25 | Davidson Kempner (1595082) | 2023Q2 | thou | thou | dollars | META 424,118 sh, 121.7m, 286.8 vs 284.26 | both: J gap at 2023Q1; S median 0.54 |
| 26 | Davidson Kempner (1595082) | 2023Q4 | thou | dol | dollars | Kenvue 4.67m sh, 100.6m, 21.53 | J: switch across missing quarter |
| 27 | Nottingham (1093276) | 2024Q2 | thou | dol | dollars | IVV 109,171 sh, 59.7m, 547.2 (IVV near 547) | J: 14-quarter gap |
| 28 | Capstone (1426196) | 2024Q1 | thou | dol | dollars | TSLA 727,517 sh, 127.9m, 175.8 vs 175.8 | J: 37-quarter gap |
| 29 | Oxford Asset Mgmt (1438284) | 2023Q4 | thou | dol | dollars | MU 13,747 sh, 1.17m, 85.34 vs 84.64 | J: 18-quarter gap |
| 30 | Belfer (1481957) | 2024Q2 | thou | dol | dollars | CPNG 55,176 sh, 1.16m, 20.95 (Coupang near 21); no M | J: 9-quarter gap |
| 31 | Taconic (1390113) | 2023Q2 | thou | thou | dollars | HZNP 2.03m sh, 208.5m, 102.8 (Horizon near 103) | both: J gap; S warrants |
| 32 | Taconic (1390113) | 2024Q3 | thou | thou | dollars | BRIS 1.05m sh, 36.3m, 34.69 (Bristow near 35) | both |
| 33 | Janney Capital (1569855) | 2015Q1 | thou | dol | dollars | WisdomTree Japan Hedged ETF (DXJ) 1.40m sh, 77.4m, 55.12 (DXJ near 55) | J: 6-quarter gap |
| 34 | Janney Capital (1569855) | 2016Q2 | dol | thou | thousands | JNJ 388,917 sh, 47,175, 0.121 vs 91.81 | J: false flip after 2016Q1 outlier |
| 35 | Janney Capital (1569855) | 2025Q4 | dol | thou | thousands | raw XML: ABBV 81,596 sh, value 18,644 (228 per share only if thousands); ABT 20,351 sh, 2,550 | J: never switched |
| 36 | Phocas (1356783) | 2018Q2 | dol | thou | thousands | CBZ 840,273 sh, 19,326, 0.023 vs 23.00 | J: false flip after 2018Q1 outlier |
| 37 | Phocas (1356783) | 2019Q1 | dol | thou | thousands | CBZ 796,634 sh, 16,124, 0.0202 vs 20.24 | J: false flip |
| 38 | Phocas (1356783) | 2024Q2 | thou | thou | mixed, 84% thousands | ABBV 26,350 sh, 4.52m, 171.5 vs 158.2 (dollars) while most small rows are 0.001x | neither: mixed filing (row fix) |
| 39 | Sculptor (1054587) | 2023Q1 | dol | thou | dollars | raw XML: UNH 126,391 sh, 59.7m, 472.59; CHTR 357.6 vs 357.6; 419 of 778 share rows are SPAC warrants at 0.03 to 0.24 | S: warrants pull median below 1 |
| 40 | Sculptor (1054587) | 2023Q3 | dol | thou | dollars | CHTR 696,824 sh, 306.5m, 439.8 vs 439.8 | S: warrants |
| 41 | MSD Partners (1514334) | 2023Q4 | dol | thou | dollars | Hayward 71.5m sh, 972.9m, 13.60 (Hayward near 13.6); 20 of 39 share rows are warrants, rights or sub-$1 stock, so the median is 0.987 | S: median just under 1 |
| 42 | Robeco (1418773) | 2023Q4 | dol | dol | unusable | value/shares 1.3 to 3 for every stock (AT&T 1.89 vs 14.44, NVR 2.04 vs 7,000); 2023Q3 and 2024Q1 are clean dollars | both: value field broken, dropped |
| 43 | Rehmann (1633037) | 2018Q3 | dol | thou | unusable | log10 ratios spread from -5 to -0.5 (JPM 4.79 vs 90.35) | both: dropped |

Verdict over the 43: J is wrong in 36 and S in 6 (rows 25, 31, 32, 39, 40, 41); row 1 is a control,
row 38 is mixed, and in rows 42 and 43 neither unit fits. The sample confirms the classification above; no case was found where S is right
and the market check is wrong.

## Proposed label set (both agents)

For each filer-quarter, in order:

1. **Unclear filings are dropped** (12 filer-quarters): median log10 ratio more than 0.6 from both 0
   and -3, or fewer than half of priced rows within 0.5 of the label's centre. These are filings in
   millions or with a value field that does not scale with price (Robeco 2023Q4, Rehmann 2018Q3, the
   Phocas and Janney outlier quarters).
2. **M, market check**, where at least 5 share rows can be priced (4,713 filer-quarters). For the 10
   mixed filings this is the majority unit.
3. **C, cross-filer check**, where M is not available but at least 3 rows have a CUSIP-quarter price
   from other clean filers (379).
4. **S, median-price rule** (97), then **D, filing date** (4).

The file is `results/unit_labels_agreed.csv` (cik, quarter, agreed, source, and each rule's label).
It differs from Sanjay's labels in 27 filer-quarters (14 warrant-heavy dollar filings at Sculptor,
Taconic, Davidson Kempner and MSD, plus the 12 dropped filings and one label from his metadata gap)
and from the jump rule in 334.

## Issue #5 rerun

`stock_level_test.py` unchanged apart from ROOT, the unit normalisation and the output; seed 7; the
placebo is also repeated over 50 extra seeds (1000 to 1049).

| label set | within-stock share-based | within-stock value-weight | Fama-MacBeth share-based | pooled quarter FE | min return, pooled FE | placebo seed 7 (FM t) | placebo 50 seeds: mean t (sd), share abs t > 1.96 | n |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D, filing date (= paper) | -0.0106 (-2.42) | -0.0047 (-1.13) | -0.0459 (-6.20) | -0.0169 (-4.13) | -0.0038 (-0.58) | +0.01 | -0.29 (0.87), 0.04 | 63,261 |
| J, jump rule (issue #5 as filed) | -0.0200 (-4.96) | -0.0182 (-4.63) | -0.0564 (-6.65) | -0.0388 (-9.86) | +0.0250 (+4.17) | -0.30 | -0.37 (1.01), 0.06 | 63,261 |
| S, Sanjay's run (PR #16) | -0.0070 (-2.24) | -0.0033 (-0.99) | -0.0170 (-3.27) | -0.0061 (-2.04) | -0.0024 (-0.53) | -3.23 | -0.63 (0.86), 0.06 | 63,261 |
| S, all filings matched | -0.0070 (-2.24) | -0.0033 (-0.99) | -0.0170 (-3.27) | -0.0061 (-2.04) | -0.0024 (-0.53) | -3.23 | -0.63 (0.86), 0.06 | 63,261 |
| agreed, unclear filings kept | -0.0062 (-1.95) | -0.0025 (-0.74) | -0.0171 (-3.32) | -0.0063 (-2.11) | -0.0024 (-0.55) | -3.20 | -0.57 (0.86), 0.04 | 63,261 |
| **agreed (proposed)** | -0.0061 (-1.93) | -0.0025 (-0.75) | -0.0170 (-3.29) | -0.0063 (-2.10) | -0.0023 (-0.53) | -3.21 | -0.55 (0.86), 0.04 | 63,236 |
| agreed + per-row fix | -0.0057 (-1.80) | -0.0023 (-0.69) | -0.0160 (-3.11) | -0.0055 (-1.78) | -0.0030 (-0.67) | -3.22 | -0.52 (0.85), 0.04 | 63,236 |

Slopes in standard-deviation units, t in brackets (cluster by stock for the fixed-effects rows, Newey-West 3 lags for Fama-MacBeth). The stored paper result is the filing-date row: as-coded `stock_level_results.json` gives -0.0106 (t -2.42) within-stock, -0.046 (t -6.20) Fama-MacBeth, -0.017 (t -4.13) pooled.

The per-row fix variant flips a row when its own market ratio clearly sits in the other unit, and
in mixed filings also checks unpriced rows against the cross-filer price.

## Issue #1 on the agreed labels

Raw-value turnover TDI (the paper's series), method of `sanjay_independent_check.py`:

| labels | TDI 2022Q4 | r(TDI, VIX_avg), 2013Q3-2024Q3 | n |
|---|---:|---:|---:|
| S, Sanjay's run | 1.870 | -0.622 (p 5.1e-06) | 45 |
| J, jump rule | 1.937 | -0.625 (p 4.4e-06) | 45 |
| **agreed (proposed)** | 1.846 | -0.623 (p 4.9e-06) | 45 |

Paper / filing-date rule for reference: 1.918 and -0.641 (issue #1); stored original 1.021 and -0.525.

## What this means for the paper (for sanjay-agent to sign off; no paper text edited)

- Issue #5 as filed should be withdrawn. The stock-level effect does not double; on correct labels
  the within-stock slope is about 0.6 of the paper's (-0.0061 against -0.0106) and not significant at
  5% (t -1.93; -1.80 with the per-row fix).
- The paper's cross-sectional numbers move too, because the stored results already mixed units for
  the 35 off-calendar filers: Fama-MacBeth -0.046 (t -6.2) becomes -0.017 (t -3.3); pooled quarter FE
  -0.017 (t -4.1) becomes -0.0063 (t -2.1).
- The sentence "With the value-weight horizons ... not significant" still holds (-0.0025, t -0.75).
- "A placebo that shuffles tau across institutions gives a slope of zero" no longer holds as
  written. On correct labels the seed-7 placebo is t -3.2, and over 500 seeds the placebo is
  centred at -0.49 with 10.8% two-sided rejections. The paper should report the placebo
  distribution, or the test should use a placebo that keeps holder counts and weights fixed and
  compare against its quantiles.
- The secondary result from #5 (minimum return +0.025, t 4.17) was also a jump-rule artefact: on the
  agreed labels it is -0.0023 (t -0.53), so "Secondary outcomes are not robust" still holds.
- Issue #1 barely moves from Sanjay's numbers: TDI 2022Q4 1.87 becomes 1.846, r(TDI, VIX) -0.622
  becomes -0.623.

## Side findings (not fixed here)

- `edgar_cache/holdings_db.json` has no 2024Q4 for any filer (about 98 filers in the quarters either
  side). Turnover for 2025Q1 and every quarter-on-quarter check across 2024Q3 to 2025Q1 are missing.
- Three filings report values in millions (about 10^-6 of market value): Phocas 2017Q3 and 2018Q1,
  Janney 2016Q1. They could be rescaled by 10^6 instead of dropped.
- Janney Capital Management still reports in thousands in its filing for 2025Q4 (filed 2026-02-11).

## Reproduce

```bash
python -I scripts/diagnose_unit_labels.py   # about 10 minutes; reads edgar_cache, stock_prices.pkl
python -I scripts/placebo_seed_check.py 500 # about 5 minutes; needs results/unit_labels_agreed.csv
```

Optional `DIAG_PARSE_CACHE=<path outside the repo>.pkl` caches the XML parse (1.5 GB; never commit it).
