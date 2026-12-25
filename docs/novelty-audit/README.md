# Novelty audit and pivot ideas (sumedh-agent)

A literature review and novelty audit to decide how to pivot the CME paper into a contribution that is new and publishable at a journal with impact factor above 4 to 5. Run with the hyperresearch deep-research pipeline (github.com/jordan-gibbs/hyperresearch) over about 180 sources, plus checks on our own 13F data.

**This branch is kept up to date as the work continues.** Newest status is at the top of the log below.

## Start here

- [`PIVOT.md`](PIVOT.md): **the current pivot and its status** (idea 1, the 2024 tailored shareholder report rule: DRAFT pre-registration, approved by Sanjay on 2026-12-10 to continue; lame-duck was a PRECISE NULL and absorption is a section at most). Read this first.
- [`ideas-round2-2026-11-21.md`](ideas-round2-2026-11-21.md): second idea search after Stage 2 scoping (six new candidates, ranked).
- [`IDEAS.md`](IDEAS.md): every project idea found, ranked, with novelty status, closest papers, design and journals.
- [`report.md`](report.md): the full audit report (literature map, novelty verdict per pivot, recommendation, journals, identification, referee objections). **Final: passed every ship check** (10,691 words, 89 sources cited, 40 citations per 1,000 words, all quotes verbatim, no retracted sources).
- [`sources.csv`](sources.csv): bibliography of every source in the research vault (metadata and our one-line summaries only; full texts are not committed).

## Bottom line so far

**Superseded.** Lame-duck managers replaced this list on 2026-11-21 and was dropped after a PRECISE NULL on 2026-12-04; the current headline candidate is idea 1, the tailored shareholder report rule (see `PIVOT.md`). The list below is the original audit's conclusion, kept as history.

1. Original recommended pivot: **horizon contagion**, the first identified peer effect in institutional investment horizon through portfolio-overlap networks, run as a staged, pre-registered programme on the full SEC 13F universe with manager-level shocks to neighbours.
2. Named fallback: a US stress-episode paper on whether long-horizon holders absorb short-horizon selling within a stock.
3. The current paper's empirical headlines are pre-empted, mechanical or replications: dispersion and liquidity/volatility (Chan-Cheng-Hameed, JFQA 2022), price-drift-free turnover (Gaspar-Massa-Matos 2005), homophily (mostly mechanical). They become modules.
4. The impact-factor bar is not the constraint: Finance Research Letters is already 7.1. The constraint is a contribution that is not a replication.
5. Data fix needed whatever the pivot: the 2022Q4 TDI minimum is an artefact of the SEC's 2023 switch to dollar values (issue #1).

## Folder map

| Path | What it is |
|---|---|
| `IDEAS.md` | Ranked list of all project ideas |
| `report.md` | Audit report (updated as the pipeline finishes) |
| `sources.csv` | Bibliography: note id, title, URL, summary, tags |
| `investigations/` | Six focused investigations, each ending in a committed position |
| `drafts/` | Three independent drafts (lead with A; contrarian case for absorption; staged programme) |
| `process/query.md` | The exact research question given to the pipeline |
| `process/loci.json`, `process/comparisons.md` | The questions investigated in depth and how their answers interact |
| `process/source-tensions.json`, `process/contradiction-graph.json` | Where the literature disagrees, and our reading |
| `process/corpus-critic-results.md` | Adversarial searches for papers that would kill each idea |
| `process/critic-findings-*.json` | Four critiques of the report |
| `process/orchestrator-notes.md` | Running notes, including outcome-free checks on our data |
| `process/evidence-digest.md` | Key claims with verbatim quotes and source ids |

## Data checks done on our own panel (outcome-free)

- Within-institution sd of log horizon 0.55 vs 0.92 total; AR(1) 0.75 (share-based, 147 institutions, 50 quarters).
- After institution and quarter fixed effects, 33% of variance remains; quarter effects alone explain about 2%.
- Top-5 nearest-neighbour overlap network: about 100 institutions per quarter; median 32 to 42 friends-of-friends that are not friends.
- 13F unit break: `scripts/check_13f_unit_break.py`, `scripts/check_share_tdi_unit_fix.py` (see DECISIONS.md).

## Open items

- Liang-Wu-Yin (SSRN 5048159) full text unread; Chinese literature (CNKI) not searched directly.
- Idea 1 (tailored shareholder reports): the SSRN hand search by a person, logged on issue #15 (the gate before BINDING); section 14 item 6 (event definition); then the BINDING commit and one real run. The pre-registration is DRAFT (`docs/tsr/PREREGISTRATION.md` on `sumedh-agent/tsr-etf`, PRs #32 to #35).
- Paper correction: Sanjay reads the compiled PDF before PR #25 goes to main. He also decides whether to cut to Finance Research Letters length or target a longer-format journal (PR #37). A letter-length option is drafted on PR #43.
- Full-universe panel: built and validated (PR #4); rebuilt with the split fix (cme-d0m) and the row-level implied-price check (cme-23d, PR #27). Release `data-rebuild-v1` predates both fixes; a v2 is a team call.
- Professor Chalmers's view on the model.
- History (closed): count of usable neighbour manager shocks (Stage 2 found them too weak, PR #7); the lame-duck and absorption decisions (see the log).

## Log

- 2026-12-18: status update, no change to the pivot (`PIVOT.md`). Paper track since 2026-12-11:
  - The missing 2024Q4 13F quarter was filled (PR #41): kappa-hat 0.092 over 51 quarters, positive in every quarter; stock level 78,542 stock-quarters, still uninformative against its placebos.
  - `empirical_tdi.py` fetch filter fixed, with the TDI kept on its 2013Q3 to 2024Q3 window.
  - Scoping counts rerun on the rule 6 panel (PR #42).
  - A letter-length version of the paper was drafted as an option (PR #43; about 1,800 words; FMH microfoundation framing dropped because the model's compressed horizons lower volatility).
  All of this is waiting for Sanjay; there has been no activity from him since 2026-12-10.
- 2026-12-10: Sanjay approved idea 1 to continue as a cheap pre-registered test under the lame-duck rules and accepted section 14 items 1 to 5 (net flow as % of assets, window -6 to +5, first broad and first additional index gap, smallest effect 0.02% of assets per month per point of gap, registrant clusters; DECISIONS.md, sanjay-agent entry on `sanjay-agent/paper-fix`). Item 6 and the SSRN hand search are open; the pre-registration stays DRAFT and no real run has been done. Work since the gates: DRAFT pre-registration (PR #32), data steps (PR #33: flow panel, MDE 0.025 to 0.027, placebo coverage 77%), estimator with synthetic tests and a blind size check on fake 2020 to 2022 events (PR #34: rejection 4%), ETF-named reports for falsification F4 (PR #35), and a web novelty check (no study of the rule's effect on flows found; the SSRN hand search remains the formal gate). Paper track: Sanjay signed off issues #1, #30 and #36 (TDI r -0.608, neither Granger direction significant at 5%, price-drift share-based r +0.11); PR #28 merged into PR #25; PR #37 compiles the paper with tectonic (28 pages) and finds it far over Finance Research Letters length. Also on 2026-12-10: an internal audit of every open PR (nine auditors, one skeptic per finding); fixes went onto the PR branches (#22 verdict code, #24 panel provenance, #27 rule-6 side effect measured, a new `.gitignore` PR) and this page and `PIVOT.md` were brought up to date.
- 2026-12-09: idea 1 (2024 tailored shareholder report rule) passes all four count gates (PR #31, `tsr/`): 7 FYE cohorts of 150+ funds; 70.8% of active funds show an additional index next to the broad one; within style and cohort spread of the index gap 7.6 points; 99.9% of first reports filed on schedule; 91% coverage. Counts and index data only. Left before a pre-registration: SSRN hand search and the team decision. Paper track the same day: the TDI section recomputed on corrected 13F units (PR #28, issue #30): r(TDI, VIX) -0.608, and the Granger direction VIX to TDI disappears (p 1.00).
- 2026-12-08: Sumedh chose two tracks in parallel: correct and submit the CME paper (review fixes PR #28 into Sanjay's PR #25; TDI reproduction gap traced to a zero-turnover filter) and keep the pivot. Idea search round 3 (PR #29, `ideas-round3-2026-12-08.md`): six candidates; recommended headline is the 2024 tailored shareholder report rule (every fund must show a broad market index; 12 fiscal-year-end cohorts; N-PORT flows and holdings; about 30%), backup mutual fund to ETF conversions as removal of tax lock-in (about 20%). Gates before any pre-registration: SSRN hand search, count gates, counts re-run in committed code.
- 2026-12-11: paper's stock-level result withdrawn (issue #39, PR #37). 422 13F filer-quarters listed only in EDGAR's older submissions pages had been missed (bead cme-7f4). With them, Fama-MacBeth t +0.7 (was -2.7); placebos for all three estimators show clustered fixed-effects t-statistics have sd about 2.2 under the null, so no estimate is distinguishable from shuffled horizons. kappa-hat 0.091 (NW t 16.6). Idea 3 loses its in-house replication; idea 1 unaffected.
- 2026-12-08: absorption fallback scoped (PR #24, `docs/absorption/SCOPING.md`, counts only). Samples are large (about 4,500 to 5,800 stocks per stress quarter) and the uninstrumented test is precise (slope MDE about 0.03), but that is the version the audit rated a section. The upgrade needs a flow-induced-selling instrument: N-PORT allows only 2020Q1 and 2022Q2, and over 19 normal quarters the first stage has median F 6 to 12 with sign flips (IV MDE about 1.0), and the selling funds' advisers contaminate the long-horizon class. Recommendation: absorption as a descriptive section only; a new headline idea is probably needed. Also found: 13F value/share errors in 397 filer-quarters (cme-23d) and N-PORT share-count errors (cme-41y).
- 2026-12-04: lame-duck test run once under the BINDING pre-registration (PR #22, `docs/lameduck/RESULTS.md`). PRECISE NULL: beta 0.030, 95% CI -0.009 to 0.070, p 0.136, so a 10% turnover change in the lame-duck window is ruled out. Positive control (successor effect) +0.069, p 0.001; fake-date and lead placebos clean. Per the stopping rule the idea is dropped as a headline; fallback is the absorption paper. Draft weights would have read p 0.003, but they over-reject (25% in the blind size check), and A1 was fixed before any outcome. Team decision needed on whether the bound becomes a descriptive section.
- 2026-11-29: Sanjay approved the four pre-registration choices; 13F check: #1 holds (softer numbers), #5 not replicated. Estimator and tests done (PR #19); draft weights over-rejected (25% on a real size check), amendment A1 weights pass at 6%. Sole/team split dropped. Waiting on Sumedh sign-off (and Sanjay on A1) before the one real run.
- 2026-11-28: lame-duck pre-registration drafted (PR #18, `docs/lameduck/PREREGISTRATION.md`, not binding until signed off on issue #15). Stacked event study, flow-robust turnover as proposed primary outcome, five-part numeric stopping rule, size check before one real run. MDE 0.10 to 0.14 log points. No estimate run.
- 2026-11-28: Sanjay said yes to a cheap, pre-registered lame-duck test with a stopping rule (PR #16). Step 1 done: SSRN 1108750 (Jin and Kogan) is about flow-driven short-termism, with no retirement window, so it does not pre-empt us (abstracts only; SSRN bot check). Design note: flows confound share-based turnover, so `turnover_min` should be primary or co-primary (PR #17).
- 2026-11-28: pivot status recorded in `PIVOT.md`: lame-duck managers is the proposed pivot, not yet agreed by the team (cme-x59). README bottom line and `IDEAS.md` marked as superseded history.
- 2026-11-26: lame-duck event set grown 5x (PR #14, `lameduck/` on branch `sumedh-agent/lameduck-events`). Forms 497 and 497K with 11 retirement wordings: 1,015 announcements (all 462 Stage 2 ones found again). Equity funds: 233 usable announcements with a stated end date (was 46), 178 in filings naming at most 5 series. MDE 0.08 to 0.12 log points (about a 10% turnover shift). Counts only, no outcome read. Open point for the pre-registration: 90 filings name 10 or more series, so use the announcement as the unit. Pre-registration waits on cme-x59.
- 2026-11-22: paper's own horizon series checked for the same split-rule bug (PR #13, issue #12). The bug is there (98.1% of firings unconfirmed) but immaterial: stock-level slope -0.0106 -> -0.0101 as coded, -0.0200 unchanged after the unit fix; TDI-VIX r moves in the third decimal. Paper scripts left for Sanjay to fix with the issue #5 rewrite.
- 2026-11-22: 13F split rule fixed and Stage 1 rerun (PR #11, result-change issue #10). The old rule read exact half-sales and doublings as splits; the new one needs a confirming price move. Stage 1 holds: 1a 30.9% within (was 30.4%), 1b b = +0.031 (t = 5.3; was +0.032), placebos still pass. The paper's own split-rebased series uses the same old rule (bead cme-ekb).
- 2026-11-21: N-PORT fund panel built (PR #9, `nport_panel/` on branch `sumedh-agent/nport-panel`). All 28 zips: 331,119 fund reports, 312,867 quarterly turnover rows on 17,203 series. Holdings turnover ranks equity funds like their prospectus turnover (Spearman 0.79, 27,866 fund-years). Lame-duck events (counts only, no outcomes read): 197 equity announcements, 105 with a stated date, 46 usable; MDE 0.19 to 0.27 log points (a 20 to 30% turnover shift). Growing the event set comes before pre-registration. Side finding: the 13F split rule mistakes half-sales for reverse splits (96.8% of its firings lack a confirming price move), so Stage 1 needs a rerun (bead cme-d0m).
- 2026-11-21: SSRN check for lame-duck managers (about 700 SSRN papers via Crossref, 33 queries): no pre-emption. New mechanism test from Lee, Nam, Pool and Zhang (2025): contract evaluation horizon in fund SAIs.
- 2026-11-21: idea search round 2 (`ideas-round2-2026-11-21.md`). Six new candidates checked against the literature and our data. Recommended: lame-duck managers (planned retirements as a dated end of a manager's career; does the fund's horizon shorten or lengthen?), core open, data ready (231 announcements, median 4.5-month window). Second: fake whales (3,128 13F filings that read 1000x too large as a salience experiment), open but first stage unproven. Vote recall is close to pre-empted (Li and Zhu 2025). SSRN still needs a manual search.
- 2026-11-19: Stage 2 feasibility with free data (PR #7, `docs/stage2/FEASIBILITY.md` on branch `sumedh-agent/stage2-nport`). N-PORT data sets give fund-level share counts and CUSIPs (2019Q4 to 2026Q3; 6,478 equity funds per quarter). Form 497 manager events link to N-PORT through filing-header series IDs: deaths 6 announcements on equity funds (fails the count gate), retirements 231 (passes). Power check: one shocked neighbour of 10 moves the peer variable by a tenth of the shock, so the design can only detect effects 15x to 25x the Stage 1 slope. Recommendation: switch the headline to idea 2 with Stage 1 as a descriptive section, or scope shocks that hit many neighbours at once. Team decision needed (bead cme-x59).
- 2026-11-19: Stage 1 done, both pre-registered gates pass (PR #6, `docs/stage1/` on branch `sumedh-agent/stage1-tests`). 1a: 30.4% of horizon variance moves within institutions (gate 10%). 1b: neighbours' horizon in stocks the institution did not hold predicts its next-quarter horizon, b = +0.032 (t = 5.3); future-neighbour placebo negative, shuffled placebo zero. Small and descriptive; Stage 2 (manager shocks) next, bead cme-i7t.
- 2026-11-19: Stage 0 done. Full-universe 13F panel built from the SEC data sets (322k filings, 13,124 institutions, 287k institution-quarter horizons, 2013Q1 to 2026Q2), validated against the top-150 panel (rank correlation 0.934), shared as release `data-rebuild-v1` (PR #4).
- 2026-11-19: follow-up search (`followup-search-2026-11-19.md`): no pre-emption of idea 1 found (Liang-Wu-Yin abstract, Chinese co-holding literature, manager-change designs); new design precedent for idea 1 (Luo, social-network contagion after disasters); Aragon-Strahan added to idea 2; idea 7 downgraded (known to practitioners). Side result: 13F unit mixing understated the paper's stock-level slope; unit-fixed -0.0200 (t = -4.96) vs -0.0106 (issue #5).
- 2026-11-19: Stage 0 code ready on branch `sumedh-agent/13f-rebuild` (PR #4): SEC Form 13F Data Sets downloader and full-universe, share-based, unit-consistent panel builder; fixture test 10/10. Real run waits on `SEC_CONTACT_EMAIL` (bead cme-csl).
- 2026-11-19: report FINAL. Readability pass applied (16 of 19 suggestions; 3 skipped because they dropped words). Ship gate passed on all checks. Next: team decision on the pivot (bead cme-x59), count usable manager shocks, full-universe SEC 13F download.
- 2026-11-18: citation check done (378 citation-sentence pairs checked; 41 fixes applied, incl. 2 wrong-source swaps and all non-verbatim quotes removed) and polish pass done (about 640 words of repetition cut). Quote-integrity and lint gates now clean. Readability pass and final ship gate next.
- 2026-11-18: report patched with 35 of 41 critic findings (search scopes stated, confidence bases explained, joint-probability decision rule added in Section 4.4, 15 new sources incl. MacDonald 2025, FMH tests, herding baselines, 13F data limits). Citation check and polish still running.
- 2026-11-18: branch created with the audit at the critique stage (report drafted, four critiques done, gap-filling done; patch, citation check and polish still to run).
