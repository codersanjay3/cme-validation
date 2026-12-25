# Results: lame-duck managers (one pre-registered run, 2026-12-04)

**Verdict: PRECISE NULL.** The idea is dropped as a headline, as section 10 of the pre-registration requires. The bound can serve as a descriptive section.

- **Pre-registration:** `docs/lameduck/PREREGISTRATION.md` at commit `212dd1f6b99fe198302ea7fee8d924087891e27c` (BINDING; both sign-offs on issue #15).
- **Code:** the same commit. `python lameduck/estimate.py real --prereg 212dd1f6b99fe198302ea7fee8d924087891e27c`, run once on 2026-12-04 at 20:08 UTC, exit 0, 50 seconds.
- **Output:** `results/lameduck_estimate.json`, committed unchanged in `a1771fa` (sha256 `5cd0a6eb...a92bcc0`). Every number below is read from that file.
- **Figure:** `results/lameduck_event_time.png`, drawn from the JSON by `lameduck/plot_event_time.py` (no re-estimation).
- **Seeds:** 20261128 for the controls, the size check and the wild bootstrap.
- **Deviations from the pre-registration:** none.

## What it says in one paragraph

Over the window between a retirement announcement and the manager's stated last day, fund turnover changes by +3.0% (log points 0.030), with a 95% interval of -0.9% to +7.0%. A change of 10% either way, the smallest effect of interest, is ruled out. The same data do find the successor effect the design was built to catch (+6.9%, p = 0.001), and no placebo or pre-trend moves. So the lame-duck window is not when the trading changes; the change comes after the new manager takes over.

## Sample (section 6)

| | |
|---|---|
| Announcements (stacks) | 233 |
| Treated series events | 659 |
| Controls per stack (median) | 200 |
| Rows | 415,565 |
| Clusters (trusts) | 910 |

## Main estimate (section 6) and positive control (section 7)

Outcome `log(turnover_min + 0.01)`. Series-by-stack and quarter-by-stack fixed effects. Weights per amendment A1. CR1 by trust, t with 909 df.

| | b | SE | t | p | 95% CI |
|---|---|---|---|---|---|
| **beta (Lame)** | **0.030** | 0.020 | 1.49 | **0.136** | [-0.009, 0.070] |
| delta (Post, positive control) | 0.069 | 0.021 | 3.28 | 0.001 | [0.028, 0.110] |

- Wild cluster bootstrap p for beta (R6; Rademacher, 9,999 draws): **0.138**. It agrees with CR1.
- Positive control **passes**: delta > 0 with p < 0.05.
- Realized precision: SE 0.020, so the MDE at 80% power is about 2.8 x 0.020 = 0.057. That is better than the 0.10 to 0.14 planned in section 11, which is why the null is a bound and not "not detectable".

## Falsification tests (section 8)

**F1, fake date (365 days earlier, pre-announcement rows only):** 196 stacks, 557 treated series.

| | b | SE | p | 95% CI |
|---|---|---|---|---|
| beta_fake | 0.008 | 0.023 | 0.735 | [-0.037, 0.053] |
| delta_fake | 0.045 | 0.031 | 0.147 | [-0.016, 0.105] |

Passes: p >= 0.10 and |beta_fake| = 0.008 < 0.5 x 0.030.

**F2, leads (reference: the earliest of the last 4 pre reports):**

| | b | SE | p |
|---|---|---|---|
| lead -3 | -0.002 | 0.047 | 0.961 |
| lead -2 | 0.024 | 0.036 | 0.504 |
| lead -1 | 0.008 | 0.042 | 0.843 |
| Lame (in this model) | 0.038 | 0.032 | 0.245 |
| Post (in this model) | 0.076 | 0.036 | 0.036 |

Joint test of the three leads: F(3, 909) = 0.30, **p = 0.827**. Passes.

**Event-time path** (`results/lameduck_event_time.png`), each coefficient against the earliest pre report:

| report | b | SE | p |
|---|---|---|---|
| lame 0 | 0.065 | 0.031 | 0.037 |
| lame 1 | -0.027 | 0.046 | 0.550 |
| lame 2 | 0.049 | 0.059 | 0.410 |
| lame 3 | 0.090 | 0.102 | 0.376 |
| lame 4 | 0.228 | 0.162 | 0.158 |
| lame 5 | -0.095 | 0.164 | 0.563 |
| post 1 | 0.082 | 0.049 | 0.095 |
| post 2 | 0.074 | 0.036 | 0.039 |
| post 3 | 0.072 | 0.045 | 0.111 |
| post 4 | 0.076 | 0.045 | 0.092 |

Lame 3 to 5 rest on few funds (wide intervals). The first lame report is up 6.5% at p = 0.037; it is one of ten path coefficients and is not part of any pre-registered test, so it is not read as evidence.

**F3, same-family funds (informs interpretation only):** 128 stacks, 985 sibling series. beta -0.030 (SE 0.029, p 0.301, CI [-0.086, 0.026]); delta -0.019 (p 0.500). No family-wide effect.

## Robustness (section 9)

| | stacks | beta | SE | p | 95% CI | delta | p |
|---|---|---|---|---|---|---|---|
| Main | 233 | 0.030 | 0.020 | 0.136 | [-0.009, 0.070] | 0.069 | 0.001 |
| R0 draft weights (over-reject) | 233 | 0.031 | 0.010 | 0.003 | [0.011, 0.052] | 0.066 | <0.001 |
| R1 at most 5 series | 178 | 0.040 | 0.025 | 0.115 | [-0.010, 0.089] | 0.089 | <0.001 |
| R2 stated or notice ends | 242 | 0.031 | 0.020 | 0.117 | [-0.008, 0.070] | 0.067 | 0.001 |
| R3 exposure share | 233 | 0.008 | 0.024 | 0.728 | [-0.039, 0.056] | 0.060 | 0.004 |
| R4 full-interval lame rows only | 152 | 0.002 | 0.027 | 0.954 | [-0.051, 0.054] | 0.065 | 0.012 |
| R5 unweighted | 233 | 0.017 | 0.016 | 0.299 | [-0.015, 0.048] | 0.044 | 0.004 |
| R6 wild bootstrap p | | | | 0.138 | | | |
| R7 sole vs team | dropped (amendment A1) | | | | | | |

- **R0 reads p = 0.003, and it should not be believed.** The point estimate is the same as the main one (0.031 vs 0.030); only the standard error halves. The blind size check found that these weights reject a true null 25% of the time on real control funds (`results/lameduck_size_check.json`), against 6% for the primary weights. Amendment A1 was made on synthetic data and control funds before any treated outcome was read (issue #15), so it was not chosen to produce this null. A reader will still ask, so the paper must show both lines and the size check together.
- R4 (lame rows only where the whole report interval is after the announcement, s = 1) gives 0.002 (p = 0.95), and R3 (exposure-weighted Lame, s in place of the 0/1 indicator) gives 0.008 (p = 0.73). **This reading is post hoc:** both are smaller than the main 0.030, which suggests the small positive main beta comes from reports that straddle the announcement, as the event-time path also hints. That conflicts with the pre-registration's assumption (section 4) that partial exposure can only dilute beta toward zero. None of these estimates is significant, so it is not evidence either way.
- delta is positive and significant in every specification.

## Stopping rule (section 10)

| Condition | Value | Holds |
|---|---|---|
| 1. beta p < 0.05 | p = 0.136 | **no** |
| 2. delta > 0, p < 0.05 | 0.069, p = 0.001 | yes |
| 3. F1 p >= 0.10 and \|beta_fake\| < 0.5 \|beta\| | p = 0.735; 0.008 < 0.015 | yes |
| 4. F2 leads joint p >= 0.05 | p = 0.827 | yes |
| 5. Same sign, at-most-5-series subset | +0.040 vs +0.030 | yes |

Condition 1 fails, so the result is not a CLEAR EFFECT. beta has p >= 0.05 and its 95% interval [-0.009, 0.070] lies inside (-0.10, +0.10), so section 10 labels it a **PRECISE NULL**: reported as a bound, idea dropped as a headline, fall back to the absorption paper (`DECISION.md`). No rerun with another specification.

## Secondary outcomes (section 5, exploratory)

**S1, `log(turnover_split)` (rows above 0.001):** beta 0.055 (SE 0.026, p 0.037, CI [0.003, 0.107]); delta 0.078 (p 0.007).
- This is the share-based measure that counts flow-driven trading, which is why it was not primary (section 5).
- It is exploratory, one of several secondary tests, with no correction for multiple testing. It is not evidence for H-short.

**S2, net flow per quarter:** beta 0.76 (SE 0.97, p 0.433); delta 0.88 (p 0.397).
- The flow variable is not usable as built. Every event-time coefficient sits near 4 (3.4 to 4.1) with almost the same SE, which means a few extreme values in the reference report move the whole path. Values of this size (hundreds of percent of net assets per quarter) are not plausible fund flows.
- Not investigated or fixed here: it is secondary, and any fix now would be chosen after seeing outcomes. If flows are wanted later, the variable needs a pre-stated rule for small or missing net assets, and the result is labelled post hoc.

## Blindness

Before this run, no turnover, flow, return or holdings value of a treated series aligned to its announcement or end date had been read (pre-registration section 13; `test_blind_loader` confirms the size check excluded all 2,716 event series). This run read them once.

## What is still open

- Team decision on what this result becomes: a short descriptive section in the absorption paper, or nothing. The pre-registration makes neither automatic.
- The successor effect (delta about +7%) is the robust finding here, but it is a known result (Khorana 2001; Jin and Scherbina 2011) and was the positive control, not the hypothesis.
