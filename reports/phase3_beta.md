# Phase 3: Low-beta / "BAB-lite" effect

Signal for holding month t: rolling 60-month (minimum 36 months) CAPM beta vs Mkt-RF, estimated through month t-1 and shift(1)-ed for no-lookahead alignment. Long the bottom 30% (low beta), short the top 30% (high beta), equal-weighted, monthly rebalance. Published anomaly: low-beta stocks earn higher risk-adjusted returns than high-beta stocks. **This is an unlevered, EW-tercile approximation, not a reconstruction of Frazzini-Pedersen's actual beta-weighted, leveraged BAB factor** -- see the divergences below.

## Named divergences from a literal replication

- EW only, never VW -- no free historical shares-outstanding source exists.
- 30th/70th percentile breakpoints on the whole eligible universe, not NYSE-only.
- Signal is a rolling 60-month (minimum 36 months) CAPM beta vs Mkt-RF, computed via the covariance/variance-ratio identity on wide (period x ticker) frames -- see `factors/low_beta.py`'s module docstring for the exact vectorized formula and the per-ticker moment-masking fix used to keep the covariance and variance estimates aligned to the same set of valid periods when a ticker has gaps inside its 60-month window (thin history or artifact exclusion).
- **THIS IS NOT FRAZZINI-PEDERSEN'S BAB.** This is an EQUAL-WEIGHTED, UNLEVERED tercile spread (bottom 30% beta minus top 30% beta, each leg equal-weighted, no leverage, no beta-neutralization). The published BAB factor is beta-weighted and leveraged so each leg has beta exactly 1 at formation -- a market-neutral construction this project cannot build without a leverage/borrowing-cost assumption this project has no data to support. Referred to as "low-beta/BAB-lite" throughout, never as "BAB," to keep this distinction visible.
- No published French series exists for this factor's exact construction, so there is no French-comparison section here (unlike STR/LTR).
- Artifact-classified ticker-months are excluded from `ret` BEFORE beta is computed (not just from the final long-short return), so an artifact month cannot corrupt a ticker's rolling beta estimate for up to 60 months after it occurs the way an unexcluded artifact would.

## Eligible universe over time and chosen start month

**Rule**: first month the eligible-stock count reaches >= 300. Full per-decade eligible-count history is in the coverage table below, including the thin early decades, so nothing is hidden by this floor.

| decade | mean eligible | min | max | n months |
|---|---|---|---|---|
| 1960s | 16.8 | 0 | 28 | 95 |
| 1970s | 76.5 | 28 | 158 | 120 |
| 1980s | 373.7 | 158 | 588 | 120 |
| 1990s | 835.3 | 594 | 1190 | 120 |
| 2000s | 1562.0 | 1196 | 1962 | 120 |
| 2010s | 2361.2 | 1968 | 2838 | 120 |
| 2020s | 3434.3 | 2845 | 4127 | 79 |

**Chosen start month: 198304**

## Headline statistics (primary cut: ex-artifact, restricted to start month)

- n months: **520**
- Mean monthly return: **-0.4023%**  |  Annualized (mean x 12): **-4.8272%**
- t-stat (simple): **-1.904**  |  t-stat (Newey-West, lag 6): **-1.793**
- CAPM alpha vs Mkt-RF: **0.2252%/month** (t=1.395, NW lag 6), beta=-0.845, n=518

## Robustness cuts: raw / ex-artifact (primary) / worst-case bracket

| cut | n | mean | annualized | t (simple) | t (NW6) | CAPM alpha | alpha t (NW6) |
|---|---|---|---|---|---|---|---|
| raw | 520 | -3.2123% | -38.5475% | -0.757 | -0.761 | -2.0936% | -0.525 |
| ex_artifact | 520 | -0.4023% | -4.8272% | -1.904 | -1.793 | 0.2252% | 1.395 |
| worst_case | 520 | -0.3785% | -4.5416% | -1.844 | -1.791 | 0.2355% | 1.527 |

The significance verdict (|t-NW| > 2) is CONSISTENT across cuts: {'raw': False, 'ex_artifact': False, 'worst_case': False}.

## Per-decade table (primary cut)

| decade | n | mean | annualized | t (NW6) |
|---|---|---|---|---|
| 1980s | 81 | 0.4986% | 5.9834% | 1.432 |
| 1990s | 120 | -0.7575% | -9.0903% | -2.249 |
| 2000s | 120 | -0.6771% | -8.1253% | -1.126 |
| 2010s | 120 | 0.0552% | 0.6625% | 0.184 |
| 2020s | 79 | -1.0638% | -12.7651% | -1.387 |

## Pre/post-200401 sub-period table (primary cut) -- the verdict-relevant split

| period | n | mean | annualized | t (NW6) |
|---|---|---|---|---|
| pre-200401 | 249 | -0.2710% | -3.2520% | -0.921 |
| post-200401 | 271 | -0.5229% | -6.2746% | -1.571 |

## Honest verdict

**Does the anomaly show up at all?** Weakly/ambiguously in our ex-artifact reconstruction: mean -0.402%/month (NEGATIVE (opposite of the published low-beta anomaly's predicted direction)), NW t-stat -1.79 over 520 months from 198304. Remember this is the BAB-lite (EW, unlevered, non-beta-neutral) construction, not Frazzini-Pedersen's actual BAB -- a weak or absent result here does not speak to whether the true, beta-weighted, leveraged BAB factor would replicate, since that construction actively neutralizes market beta and this one does not (this reconstruction's long-short return still has nonzero exposure to Mkt-RF, reported as CAPM alpha above/below the raw mean specifically to separate the two). **Does it survive the robustness cuts?** See the raw/ex-artifact/worst-case row above. **Named biases most relevant to BETA specifically**: (1) survivorship bias affects this factor differently than the others: high-beta stocks that crashed hard and delisted are disproportionately missing from a free survivor-biased dataset, which would understate the high-beta leg's true downside and bias our measured spread DOWN relative to the true population (same direction of concern as MAX's high-lottery leg, for the same underlying reason -- delisted extreme-return names vanish from free data). (2) The 60-month (min 36) rolling-window requirement is itself a real, if less severe than LTR's, survivor filter -- a stock needs 36 non-gap months of return history before it gets a beta estimate at all, which the eligible-count table below quantifies. (3) Unlike STR/MAX (1-month signals) or even LTR (a single 48-month compounding), a 60-month ROLLING window means one artifact month, if NOT excluded, would corrupt the beta estimate for every one of the following ~60 months rather than just one -- this is exactly why artifact exclusion is applied to the return panel BEFORE beta estimation here, not after (see divergences above); this is a materially larger correction burden than the other three factors carry. (4) Because this is an unlevered, non-beta-neutral spread, part of any measured long-short return here could reflect ordinary market-beta exposure rather than a true low-beta anomaly -- the CAPM alpha row above is the more relevant number for judging the anomaly specifically, not the raw mean. **This report does not and cannot prove a low-beta anomaly is real in the true population of US stocks, and it explicitly cannot speak to whether the ACTUAL published BAB factor (beta-weighted, leveraged, beta-neutral) would replicate -- it can only show whether, and how strongly, an EW unlevered tercile-spread analog appears in this specific survivorship-biased reconstruction, under quantified bias conditions stated above.**

## Chart

![cumulative long-short return](phase3_beta_cumulative_return.png)
