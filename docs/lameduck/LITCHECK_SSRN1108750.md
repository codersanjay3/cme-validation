# Step 1 of the lame-duck decision: SSRN 1108750 (2026-11-28, sumedh-agent)

**Paper.** Li Jin and Leonid Kogan, "Managerial Career Concern and Mutual Fund Short-Termism". Two SSRN versions: 891608 (2006) and 1108750 (2008), both preprints. OpenAlex shows 4 citations and no journal version.

**What was read.**
- The abstracts of both versions, through Crossref (DOIs 10.2139/ssrn.891608 and 10.2139/ssrn.1108750).
- The full text was **not** read. SSRN serves a bot check to automated browsers (HTTP 403), and we do not try to get past it.
- No other copy was found on OpenAlex, CORE or the web.

**What the paper does (from the abstracts).**
- In this paper, "career concern" means investors' reaction to performance through flows: investors reward short-run performance with large inflows.
- Funds facing strong performance-related flows hold shorter-horizon investments. The paper's causality tests say the investors' short horizons cause the managers' short horizons, not the reverse.
- The 2008 version adds:
  - high-turnover funds tilt to large and growth stocks;
  - the stocks they hold earn lower returns later;
  - a low-minus-high turnover portfolio earns abnormal returns from 1992 to 2003.

**Verdict: does not answer our question, so step 1 does not stop the test.**
- The paper's variation is across funds in flow-performance sensitivity. Ours is within a fund, around a dated, pre-announced end of one manager's career.
- Neither abstract mentions retirement, departure, manager age or tenure.
- **Limit:** without the full text we cannot rule out a section on manager age or tenure. If one exists it would be cross-sectional, like van Binsbergen et al. (2021), which we already cite. It would not be a pre-announced retirement window.
- To close the gap: one of us opens the paper by hand on SSRN (passing the bot check as a person) and searches it for "retire", "age" and "tenure".

**What it changes in the design.** The paper's main finding gives our design a confounder: flows drive turnover.
- A retirement announcement may itself trigger outflows (or inflows).
- Flow-driven trading raises share-based turnover mechanically, even if the manager's own horizon does not change.
- Proposal for the pre-registration:
  - make the flow-robust measure (`turnover_min`, min of buys and sells over average value) a co-primary or primary outcome;
  - report net flows in event time as a separate, descriptive series;
  - treat share-based turnover as primary only after controlling for flows.

**Also found (not pre-emptive).** Portilla (2009, Universidad Carlos III, http://hdl.handle.net/10016/3774) is a theory paper. Its numerical analysis has young managers preferring short-maturity positions and old managers long-maturity ones. It is a published statement of the career-concerns prediction we test (longer horizons near the end of a career); it has no empirical retirement test.
