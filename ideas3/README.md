# Round-3 idea counts (outcome-free)

Re-creates, in committed code, the counts quoted in
`docs/novelty-audit/ideas-round3-2026-12-08.md`, whose original one-off scripts were not saved.
Counts and names only: no flow, return, turnover, price or net-asset field is read, so every
idea can still be pre-registered. No network access. Deterministic (two runs give byte-identical output).

## Run

From the repo root (about 10 seconds, about 1.1 GB memory; holdings tables are never opened):

```bash
.venv/bin/python -I ideas3/counts.py \
    --nport-cache ../cme-validation/nport_cache \
    --sec13f-cache ../cme-validation/sec13f_cache
```

Defaults are `nport_cache/` and `sec13f_cache/` in the repo root. The equity list defaults to
`<nport-cache>/equity_series_2023q1.csv`. Output: `results/ideas3_counts.json`.

## Rules (full detail in the docstring of `counts.py`)

**Idea 1, FYE cohorts.**
- Universe: series on the team's 2023Q1 equity list (`stage2/nport_coverage.py`: at least 80% of
  value in common stock, ASSET_CAT EC in shares, and at least 20 stocks) that filed N-PORT in calendar 2024.
- FYE: `SUBMISSION.REPORT_ENDING_PERIOD`, which the data-set readme defines as Item A.3.a,
  "Date of fiscal year-end". There is no other fiscal-year-end field. A series' FYE month is
  the most common month across its 2024 filings, with ties going to its latest filing.
- ETF-named: the series name on its latest 2024 filing contains the word `ETF`. This misses ETFs whose
  names lack the word (for example the Select Sector SPDRs, ProShares, WisdomTree); idea 1's
  `tsr/` code on the stacked branches flags those from share-class tickers.
- Gate 1: non-December months with at least 150 non-ETF-named series. A rough variant also drops
  names containing `INDEX`. That is a name screen only, not a verified index-fund flag.

**Idea 3, 13F holdings-to-notice switches.**
- Type per (CIK, quarter) comes from the latest original 13F-HR or 13F-NT. A switch is an NT quarter
  whose previous filed quarter (same CIK) is HR; 492 of the 531 are adjacent quarters. Linked means another filer's 13F-HR for the same or the next quarter lists
  the switcher in `OTHERMANAGER2`, matched by CIK or 13F file number.
- Coverage limit: the cache has no 2013Q1 13F zip, and 2026 runs only through filings made by August 2026.

**Idea 2, MF to ETF conversion candidates. Not verified.**
- A candidate is a non-ETF series that stops filing paired with a new ETF-named series whose first
  report falls 92 days before to 183 days after that stop. Their normalized names must have a similarity
  of at least 0.90.
- Each pair must be checked against the reorganization filing before use. Known false matches
  include Direxion single-stock bear funds and Fiera/Anfield.

## Results vs the round-3 document

| Count | Doc | This script | Note |
|---|---|---|---|
| Equity series on 2023Q1 list | 6,294 | 6,294 | match |
| Of which filed in 2024 | 5,984 | 5,984 | match |
| Non-ETF-named / ETF-named | 4,617 / 1,367 | 4,617 / 1,367 | match |
| Non-ETF by FYE month | Jul 169, Aug 273, Sep 469, Dec 1,640 | Jul 168, Aug 274, Sep 468, Dec 1,641 | other 8 months match; 29 series report more than one FYE month in 2024, so the month a series gets depends on the tie rule |
| Gate 1 months (>= 150, non-Dec) | (needs 6) | 7: Mar, May to Oct | also 7 after dropping INDEX names |
| 13F filer CIKs | 16,557 | 16,517 | doc counted raw CIK strings; 40 CIKs appear both with and without leading zeros (raw count reproduced: 16,557) |
| 13F HR-to-NT switches | 516 | 531 events, 500 CIKs | rule not recorded in the doc; the 8 variants in `switch_rule_variants` give 439 to 571 events (426 to 520 CIKs); 395 of the 531 are named in another filer's OTHERMANAGER2 in the same or next quarter |
| Conversion candidates | 81 | 76 pairs, 72 new ETFs | doc rule not recorded; by-year shape is similar |
