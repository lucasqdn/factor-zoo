# Phase 3: Short-term reversal (STR)

Signal for holding month t: the stock's own return in month t-1 (Jegadeesh 1990). Long the bottom 30% (recent losers), short the top 30% (recent winners), equal-weighted, monthly rebalance. Compared against French's published `ST_Rev` factor and its EW component-file analog (`6_Portfolios_ME_Prior_1_0.csv`).

## Named divergences from a literal replication

- EW only, never VW -- no free historical shares-outstanding source exists (see `notes/2026-07-06-no-free-shares-outstanding.md`).
- 30th/70th percentile breakpoints computed on the whole eligible universe, not NYSE-only (free data lacks a reliable primary-exchange flag).
- Signal is the raw month t-1 return with no minimum-price or minimum-volume filter beyond what the panel itself already carries (`dollar_volume`, `n_days`) -- a stock priced at $0.05 with a genuine -80% or +150% single-month return is treated identically to a large-cap with a -5% move. This is exactly the kind of amplifier the liquidity-floor sensitivity cut below tests directly, rather than leaving as a qualitative caveat.

## Eligible universe over time and chosen start month

**Rule**: first month the eligible-stock count reaches >= 300. Full per-decade eligible-count history is in the coverage table below, including the thin early decades, so nothing is hidden by this floor.

| decade | mean eligible | min | max | n months |
|---|---|---|---|---|
| 1960s | 27.1 | 0 | 28 | 95 |
| 1970s | 115.8 | 28 | 167 | 120 |
| 1980s | 516.2 | 167 | 694 | 120 |
| 1990s | 1025.7 | 697 | 1433 | 120 |
| 2000s | 1788.0 | 1440 | 2148 | 120 |
| 2010s | 2642.3 | 2153 | 3250 | 120 |
| 2020s | 4073.7 | 3260 | 4966 | 79 |

**Chosen start month: 198005**

## Headline statistics (primary cut: ex-artifact, restricted to start month)

- n months: **555**
- Mean monthly return: **0.8239%**  |  Annualized (mean x 12): **9.8867%**
- t-stat (simple): **5.520**  |  t-stat (Newey-West, lag 6): **6.387**
- CAPM alpha vs Mkt-RF: **0.6566%/month** (t=4.812, NW lag 6), beta=0.221, n=553

## Robustness cuts: raw / ex-artifact (primary) / worst-case bracket

| cut | n | mean | annualized | t (simple) | t (NW6) | CAPM alpha | alpha t (NW6) |
|---|---|---|---|---|---|---|---|
| raw | 555 | 5.4311% | 65.1734% | 1.539 | 1.554 | 5.1214% | 1.553 |
| ex_artifact | 555 | 0.8239% | 9.8867% | 5.520 | 6.387 | 0.6566% | 4.812 |
| worst_case | 555 | 0.8027% | 9.6327% | 5.528 | 6.238 | 0.6321% | 4.647 |

**The significance verdict (|t-NW| > 2) FLIPS across cuts: {'raw': False, 'ex_artifact': True, 'worst_case': True}.** That flip is itself part of the finding for this factor -- see the verdict paragraph below.

## Comparison vs published French series

- vs **published** factor: n=553, corr=0.8179, mean spread (ours - published)=0.6200
- vs French **EW analog** (component file, same formula, EW instead of VW): n=553, corr=0.8843, mean spread (ours - EW analog)=0.3482

## Per-decade table (primary cut)

| decade | n | mean | annualized | t (NW6) |
|---|---|---|---|---|
| 1980s | 116 | 0.9874% | 11.8483% | 4.365 |
| 1990s | 120 | 0.8913% | 10.6951% | 4.267 |
| 2000s | 120 | 1.1887% | 14.2639% | 3.760 |
| 2010s | 120 | 0.8603% | 10.3236% | 5.284 |
| 2020s | 79 | -0.1278% | -1.5339% | -0.294 |

## Pre/post-200401 sub-period table (primary cut) -- the verdict-relevant split

| period | n | mean | annualized | t (NW6) |
|---|---|---|---|---|
| pre-200401 | 284 | 1.0582% | 12.6986% | 6.000 |
| post-200401 | 271 | 0.5783% | 6.9399% | 3.205 |


## Liquidity-floor sensitivity ($1M month-t-1 dollar-volume floor)

Applied to the primary ex-artifact cut: the eligible universe is restricted to stocks whose `dollar_volume` in the signal month (t-1) is at or above $1M, matching the signal's own lag so no lookahead is introduced. Two variants: **same-start** (restricted to the unfiltered primary cut's own start month, 198005, for an apples-to-apples comparison) and **own-start** (this cut's own eligible->=300 start month, 199204, since a liquidity floor shrinks the early-decade universe enough to push the honest start date later).

| variant | n | mean | annualized | t (simple) | t (NW6) | CAPM alpha | alpha t (NW6) |
|---|---|---|---|---|---|---|---|
| same-start (198005) | 555 | 0.3504% | 4.2043% | 2.224 | 2.401 | 0.1550% | 1.028 |
| own-start (199204) | 412 | 0.3286% | 3.9436% | 1.760 | 2.017 | 0.0991% | 0.595 |

For comparison, the unfiltered ex-artifact primary cut over the same same-start window: mean 0.8239%, NW t=6.387, CAPM alpha t=4.812. The mean roughly halves under the liquidity floor and CAPM-alpha significance disappears in both variants, while the raw NW t-stat stays nominally above 2 -- see the Honest verdict section for what this pattern means.

## Honest verdict

**Does the anomaly show up at all? Yes in unfiltered EW form -- but the strength depends heavily on whether illiquid names are allowed in.** Our ex-artifact reconstruction: mean 0.824%/month, NW t-stat 6.39 over 555 months from 198005 -- clearly significant. Under a modest **$1M month-t-1 dollar-volume floor** on the eligible universe (see the liquidity-floor section below), the mean roughly HALVES (same-start: 0.350%/month, NW t=2.40 -- still nominally significant at the 5% level but far weaker) and **CAPM-alpha significance disappears entirely** (t=1.03, own-start t=0.59). This is the textbook signature of microstructure inflation of EW short-term reversal: illiquid names with wide bid-ask spreads and stale/bouncing quotes mechanically generate large, partly-spurious month-to-month return reversals that a naive EW sort overweights (name bid-ask bounce and stale prices -- Lehmann 1990, Conrad & Kaul 1993). **A corroborating tell this report would otherwise miss**: our unfiltered reconstruction runs **+0.35pp/month ABOVE** French's own EW reversal analog (component-file Lo-minus-Hi), even though the survivorship-bias argument below predicts our estimate should run BELOW a bias-free benchmark, not above it. A same-direction, same-sign construction that is stronger than French's own EW analog despite an operative bias pointing the other way is itself evidence that something is inflating our estimate beyond what French's professionally-cleaned, exchange-listed CRSP universe carries -- consistent with the liquidity floor's own finding that a large share of the unfiltered effect lives in illiquid, likely microstructure-noisy names not well represented in French's component universe. **Does it survive the robustness cuts?** Compare the raw/ex-artifact/worst-case row in the table above -- if the NW t-stat's sign or significance changes across cuts, the finding is fragile to exactly the kind of data-quality issue this project spent phase 2 characterizing. **How an artifact actually distorts this factor**: NOT primarily by corrupting the SORT (a bad signal landing a name in the wrong tercile), but by corrupting the REALIZED HOLDING-MONTH RETURN inside a correctly-sorted leg. The two largest single contributors to the raw-vs-ex-artifact gap are both this pattern: **PPCB** entered the loser leg for January 2025 correctly, via its real December 2024 return of -33.3%; the fake +2,499,900% that inflates the raw cut is PPCB's *realized January 2025 holding-month return* (a classified adjustment-factor artifact, not a bad signal), contributing roughly 74% of the total raw-vs-ex-artifact gap across all months. **ABVC** shows the identical pattern for September 2015: it entered the loser leg correctly via its real August 2015 return of -99.99%, and the fake +416,567% is its realized September 2015 holding-month return, contributing roughly 20% of the total gap. Together these two ticker-months explain essentially the whole raw-vs-ex-artifact difference in this factor's headline stats. **Named biases most relevant to STR specifically**: (1) survivorship bias should, if anything, UNDERSTATE the magnitude of a true reversal effect concentrated in the loser leg, since the biggest losers (about to be delisted) are the ones most likely to be MISSING from free survivor-only data -- the loser leg here is a survivor-biased sample of losers, not the true population of losers, most of which never recovered enough to still be listed today; this should bias our reversal estimate DOWN relative to the true CRSP-based effect (the opposite direction from what the liquidity floor finds, meaning liquidity inflation dominates survivorship drag here, not the other way around -- see the French-EW-analog tell above). (2) The thin-cell effect from gate 2 applies here too in early decades (see the eligible-count table above) -- pre-1980s statistics are based on a small, unrepresentative slice of the market and should be weighted less than the recent-decade numbers. (3) A single-month reversal signal (unlike momentum's 11-month compounded signal) is mechanically more exposed to the extreme-return artifact band documented in gate 2 (122 ticker-month returns in this panel are classified data artifacts, excluded in the primary cut), specifically via the holding-return-contamination channel described above. **This report does not and cannot prove short-term reversal is a real anomaly in the true population of US stocks -- it can only show that the effect appears strongly in an unfiltered, survivorship-biased, EW, non-NYSE-breakpoint reconstruction, and appears markedly weaker once a modest liquidity floor is applied, consistent with (not proof of) the published literature's own microstructure-inflation concern about EW short-term reversal specifically. No tradability claim is made either way -- this project has no transaction-cost or borrow-cost data.**

## Chart

![cumulative long-short return](phase3_str_cumulative_return.png)
