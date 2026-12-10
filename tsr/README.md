# Tailored shareholder reports: count gates for idea 1

Idea 1 of `docs/novelty-audit/ideas-round3-2026-12-08.md` asks whether the SEC's tailored
shareholder report rule changed fund flows and portfolios. The rule had a compliance date of
2024-07-24, and it made every fund compare its return with a broad-based market index.
Before any pre-registration, four count gates must pass. Gate 1 (cohort sizes) is in
`ideas3/counts.py`; this folder runs gates 2 to 4.

| Script | What it does | Output |
|---|---|---|
| `fetch.py` | For each of the 4,617 non-ETF equity series, finds the N-CSR with its first annual report under the rule and parses the Inline XBRL index rows | `tsr_cache/` (gitignored) |
| `gates.py` | Gates 2 to 4 from the cached index rows and filing dates | `results/tsr_gates.json` |
| `test_fetch.py` | Synthetic Inline XBRL check of the parser (no network) | stdout |
| `fetch.py --etf` | Same for the 1,367 ETF-named equity series (falsification F4) | `tsr_cache/targets_etf.csv`, `tsr_cache/ix_etf/` |
| `fetch.py --extras` | Adds line-graph index values and prior semiannual flags to each cached report | `tsr_cache/ix/` |
| `check_semiannual.py` | Whether semiannual reports carry the comparison (37 filings, counts only) | `results/tsr_semiannual_check.json` |
| `flows.py` | Monthly flow panel with the pre-registered data rules, and a whole-panel check with no event alignment | `tsr_cache/flows.parquet`, `results/tsr_flow_panel_check.json` |
| `power.py` | Minimum detectable beta for `docs/tsr/PREREGISTRATION.md` section 11 | `results/tsr_power.json` |
| `coverage.py` | Placebo line-graph coverage and semiannual exposure counts | `results/tsr_coverage.json` |
| `estimate.py` | Pre-registered estimates: `size` runs the blind size check; `real --prereg <commit>` refuses unless that commit's pre-registration is BINDING | `results/tsr_size_check.json`, `results/tsr_estimate.json` |
| `test_estimate.py` | Synthetic panels with a known beta, null, pre-trend, placebo, size and sign-off guard (about 10 s) | stdout |

Run from the repo root (with `SEC_CONTACT_EMAIL` set, about 6 SEC requests a second, resumable):

```bash
python tsr/test_fetch.py
python tsr/fetch.py
python tsr/gates.py
```

## Blindness

The study's outcomes are fund flows, and the fund's own holdings and returns. This folder
keeps none of them.
- `fetch.py` skips every fact whose context has `oef:ClassAxis` (the fund's own
  figures) and does not store the HTML.
- What it keeps: filing date, report period, series and class ids from the filing
  header, and index rows (broad or additional, the name shown, period, return).
- Index returns are public market data.

The gate rules are in the docstring of `gates.py`, fixed before the counts were looked at.

## Result (2026-12-09): gates 2 to 4 pass

From `results/tsr_gates.json`:
- **Coverage:** 4,214 of the 4,617 series (91%), and 3,842 of the 4,220 active ones, were
  matched to their first annual report under the rule with index rows. That is 1,235 N-CSR
  filings from 788 registrants.

| Gate | Value | Needed |
|---|---|---|
| 2. Active series whose first report shows an additional (narrower) index next to the broad one | 70.8% | at least 25% |
| 3. Spread of (additional minus broad index 1-year return), within style and FYE cohort | 7.6 points | at least 3 |
| 4. First reports filed within one month of FYE plus 2 months | 99.9% | at least 80% |

- **Gate 2:** the share is 61% to 84% in every FYE month.
- **Gate 3:** 2,362 series have an additional index. The median gap is -3.0 points: the
  narrower index trailed the broad one, as expected in 2024 and 2025.
- **Gate 4:** almost all reports were filed 2 or 3 months after the fiscal year-end.

**Limits:**
- Gate 2 is a proxy. A fund that dropped its old narrow benchmark entirely is missed, and
  a fund that already showed both indexes is counted. The pre-rule prospectus benchmark
  (SEC Risk/Return Summary data) would settle it but was not used.
- Style comes from fund names.

**Blindness note:** some filers, mostly Fidelity, tag a share class's own return with an
index axis (members like `C000016598_NoLoadClassMember_1YRMember`).
- The first fetch kept 4,477 such rows. They entered one draft computation of gate 3
  (7.7 points) before `fetch.is_fund_row` was added.
- No value was looked at row by row.
- They were purged from the cache (`fetch.py --purge`), and the parser now drops them.
