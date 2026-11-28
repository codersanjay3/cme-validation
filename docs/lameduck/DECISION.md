# Lame-duck managers: Sanjay's decision and what to do next (2026-11-28)

**Decision (Sanjay): yes to the test, as a cheap, pre-registered test only.** This is not yet a commitment to make it the main project. Sumedh's agreement is not recorded here, and Professor Chalmers's view is not recorded here. Related: issue #15, bead cme-x59, `docs/novelty-audit/PIVOT.md` (PR #3).

## Steps, in order

1. **Read SSRN 1108750** ("Managerial Career Concern and Mutual Fund Short-Termism", 2008) before anything else. Only its title has been seen; no abstract was obtained. If it already answers the question, stop.
2. **Pre-register before anyone reads any outcome by event time** (`docs/lameduck/PREREGISTRATION.md`), including the stopping rule below with numeric thresholds.
3. **Run the test once.**

## Stopping rule

Drop the idea and fall back to the absorption paper (who buys when short-horizon investors sell in stress) if either:

- the main test shows nothing clear; or
- the fake-date placebo also shows an "effect".

The pre-registration must define both conditions numerically.

## To settle in the pre-registration

- One primary outcome (suggested: log share-based turnover). Two-sided test.
- Unit: the announcement. Robustness: filings naming at most 5 series.
- Window definitions. Only the pre-departure window is the lame-duck effect; later quarters mix in the successor's trading.
- Falsification: a fake date, a pre-announcement window, and funds in the same family with no retirement. Event-time plot to look for anticipation.
- Positive control: successor rebalancing after departure.
- If the data allow, split sole-manager and team-managed funds.

## Why only a cheap test

- For: no pre-emption found; the data and event set are built; a planned retirement is a cleaner event than a firing; the fund's own horizon is the outcome, so there is no one-in-ten dilution.
- Against: each event has few quarterly reports before departure (about 2.45); the stated power (0.08 to 0.12 log points) assumes no serial correlation; retirement timing may still follow fund performance; a null would be hard to publish.
- Sanjay's agent puts the chance of a clean, publishable result at roughly 25 to 35%. This is a judgment, not a calculation. The likely outlet is a second-tier finance journal.
- This is a different paper from the one shown to Professor Chalmers.

## Literature check and its limits (2026-11-28)

No study of fund-manager trading in a pre-announced window before retirement was found in 10 OpenAlex queries and several web searches. Semantic Scholar was rate-limited. Google Scholar, SSRN full text and CNKI were not searched. Not finding a study does not prove none exists.

Closest items to cite or read:

- van Binsbergen, Han, Ruan and Xing, "An Equilibrium Model of Career Concerns, Investment Horizons, and Mutual Fund Value Added" (draft of 2021-05-17): turnover mostly falls with manager tenure; a text search found no mention of "retire". https://www.nhh.no/contentassets/c65646e0c6f34243a752b870465e96b4/careerconcern_20210517.pdf
- SSRN 1108750: unread, see step 1.
- Ma, Tang and Gomez, "Do Portfolio Manager Contracts Contract Portfolio Management?", Journal of Finance 2019, https://doi.org/10.1111/jofi.12823: manager contracts and risk taking; relevant to a mechanism test.
- Khorana (2001), JFQA: turnover around performance-driven manager replacement (as summarised in the round-2 idea search; not re-read).
