# Phase 3: MAX -- lottery-demand effect (Bali-Cakici-Whitelaw 2011)

Signal for holding month t: the stock's maximum single-day return realized within month t-1 (`pipeline/max_daily.py`). Long the bottom 30% (low MAX), short the top 30% (high MAX), equal-weighted, monthly rebalance. Published anomaly: low-MAX beats high-MAX (lottery-demand overpricing of high-MAX names).

## Named divergences from a literal replication

- EW only, never VW.
- 30th/70th percentile breakpoints on the whole eligible universe, not NYSE-only.
- Signal-leg artifact guard is a TWO-LAYER extension of the monthly classifier that is CONFIRMED TO UNDERCOUNT: 435 ticker-months have max_daily_ret > 300%, of which only 1 are classified artifact (monthly classifier + a daily adjustment-divergence extension applied to all 435) and 434 remain 'real_or_unverified'. A spot-check of the 5 largest 'real_or_unverified' rows by magnitude (NCPL 202011, SRXH 201211, ORLA 201812, TII 202104, JXG 201412) found all 5 to be near-certain artifacts on direct inspection of the daily price/volume series (e.g. NCPL: $0.21 to $476-599.90 on 27 shares of volume; SRXH: $4.62 to $4,622.22 on ZERO volume) -- a stale/zero-volume price-re-mark mechanism the adjustment-divergence signature structurally cannot detect (Close and Adj Close move identically in both cases, since no adjustment factor is involved). See `factors/max_effect.py`'s module docstring for the full correction and why this report's conclusion does not depend on this guard's coverage despite the confirmed undercount.
- No published French MAX series exists for comparison (French does not publish this factor); this report has no French-comparison section, unlike STR/LTR.

## Eligible universe over time and chosen start month

**Rule**: first month the eligible-stock count reaches >= 300. Full per-decade eligible-count history is in the coverage table below, including the thin early decades, so nothing is hidden by this floor.

| decade | mean eligible | min | max | n months |
|---|---|---|---|---|
| 1960s | 27.1 | 0 | 28 | 95 |
| 1970s | 117.0 | 28 | 167 | 120 |
| 1980s | 520.4 | 167 | 697 | 120 |
| 1990s | 1031.4 | 702 | 1440 | 120 |
| 2000s | 1793.8 | 1444 | 2153 | 120 |
| 2010s | 2651.1 | 2158 | 3260 | 120 |
| 2020s | 4094.5 | 3267 | 5002 | 79 |

**Chosen start month: 198004**

## Headline statistics (primary cut: ex-artifact, restricted to start month)

- n months: **556**
- Mean monthly return: **-0.4737%**  |  Annualized (mean x 12): **-5.6848%**
- t-stat (simple): **-2.218**  |  t-stat (Newey-West, lag 6): **-1.839**
- CAPM alpha vs Mkt-RF: **-0.0388%/month** (t=-0.181, NW lag 6), beta=-0.588, n=554

## Robustness cuts: raw / ex-artifact (primary) / worst-case bracket

| cut | n | mean | annualized | t (simple) | t (NW6) | CAPM alpha | alpha t (NW6) |
|---|---|---|---|---|---|---|---|
| raw | 556 | -2.7241% | -32.6889% | -0.775 | -0.768 | -1.8769% | -0.561 |
| ex_artifact | 556 | -0.4737% | -5.6848% | -2.218 | -1.839 | -0.0388% | -0.181 |
| worst_case | 556 | -0.3188% | -3.8250% | -1.550 | -1.319 | 0.1040% | 0.508 |

The significance verdict (|t-NW| > 2) is CONSISTENT across cuts: {'raw': False, 'ex_artifact': False, 'worst_case': False}.

## Per-decade table (primary cut)

| decade | n | mean | annualized | t (NW6) |
|---|---|---|---|---|
| 1980s | 117 | 0.1610% | 1.9319% | 0.521 |
| 1990s | 120 | -0.7319% | -8.7828% | -2.048 |
| 2000s | 120 | -1.1031% | -13.2369% | -1.546 |
| 2010s | 120 | -0.0962% | -1.1542% | -0.297 |
| 2020s | 79 | -0.6392% | -7.6700% | -0.615 |

## Pre/post-200401 sub-period table (primary cut) -- the verdict-relevant split

| period | n | mean | annualized | t (NW6) |
|---|---|---|---|---|
| pre-200401 | 285 | -0.4634% | -5.5612% | -1.365 |
| post-200401 | 271 | -0.4846% | -5.8148% | -1.252 |

## Honest verdict

**Does the anomaly show up at all? No -- and the sign is the wrong way round.** Our ex-artifact reconstruction's long-short mean is **-0.474%/month (NEGATIVE)**, NW t-stat -1.84, over 556 months from 198004. Published MAX literature (Bali-Cakici-Whitelaw 2011) predicts low-MAX beats high-MAX, i.e. a POSITIVE long_short mean under this report's sign convention (bottom30_ret - top30_ret, bottom = low MAX). Our point estimate is negative: in this reconstruction, high-MAX stocks on average slightly OUTPERFORMED low-MAX stocks, the opposite of the published lottery-demand effect. This sign reversal is consistent across all three robustness cuts (raw -2.72%, ex-artifact -0.47%, worst-case -0.32% -- all negative). That said, **none of the three cuts reach conventional 5% two-tailed NW significance** (|t_nw| < 2 in every cut), so the honest reading is "our reconstruction does not find a statistically reliable effect in either direction," not "our reconstruction proves the anomaly is reversed." The decade table below shows the wrong-sign point estimate is driven mainly by the 1990s (the only single decade that clears |t_nw|>2, and it is negative, i.e. wrong-signed); other decades are directionally mixed and individually insignificant. **Does the cut sequence change the story?** Going from raw to ex-artifact shrinks the point estimate's magnitude a great deal -- raw mean -2.72%/month vs ex-artifact -0.47%/month -- meaning the single confirmed daily-adjustment artifact excluded by that cut was distorting the raw estimate substantially (consistent with `pipeline/max_daily.py`'s known ABVC-style extreme value: one huge fake number in a small eligible universe swings a monthly mean hard). The worst-case cut (excluding all 435 extreme-daily-return ticker-months, confirmed artifact or not) shrinks the mean further, to -0.32%/month -- still negative, still not significant. No cut in this sequence produces a statistically significant result, and no cut flips the sign to positive (matching the published anomaly's predicted direction). **Why this conclusion holds despite the confirmed artifact-guard undercount (see divergences above)**: the ex-artifact cut's guard is known, via spot-check, to miss real artifacts (stale/zero-volume price re-marks that the adjustment-divergence signature cannot see), so the primary cut's own artifact count should be read as a floor, not a precise figure. This report's conclusion does not lean on that guard being precise: the WORST-CASE cut excludes all 435 flagged ticker-months regardless of classification status, and it still lands at -0.32%/month, NW t=-1.32 -- wrong-signed and not significant, the same qualitative result as the primary cut. Because the worst-case bracket requires no assumption about how many of the remaining 'real_or_unverified' rows are actually artifacts, the non-replication finding is robust to the guard's known imprecision. **Named biases most relevant to MAX specifically**: (1) survivorship bias should be pushing our measured result IN THE PUBLISHED ANOMALY'S DIRECTION (positive), not away from it -- stocks that have a huge speculative single-day spike and then crater to delisting are exactly the kind of name missing from free survivor-only data, so the true high-MAX (short) leg's underperformance in the real population is probably worse than what we measure here, which would make the true long_short mean MORE positive than our estimate, not less. That our estimate is negative despite this bias pushing the other way is notable: it suggests the sign reversal found here is not simply an artifact of survivorship bias, though a small-sample/non-significant result could still flip under a true, unbiased population. (2) The daily-artifact guard is CONFIRMED to undercount (see divergences above) -- some fraction of either leg's measured extremity is likely still contaminated by undetected daily artifacts of the stale/zero-volume-price-re-mark type, which would bias the spread in an unpredictable direction and could itself explain part of the discrepancy with the published literature (which uses full CRSP coverage and professional-grade adjustment data, not this project's free daily CSVs) -- this is why the worst-case bracket, not the ex-artifact primary cut, is what this report's conclusion actually rests on. (3) Thin cells affect the early decades as everywhere else in this project. **This report does not and cannot prove the MAX effect is real, fake, or reversed in the true population of US stocks -- it can only show that in this specific survivorship-biased, EW, incompletely-daily-artifact-guarded reconstruction, the measured effect is statistically indistinguishable from zero and, if anything, points the opposite direction from the published anomaly. That is a genuine non-replication in this dataset, not a confirmation of reversal.**

## Chart

![cumulative long-short return](phase3_max_cumulative_return.png)
