# Phase 3: Long-term reversal (LTR)

Signal for holding month t: compounded return over months t-60..t-13 (48 months, skipping the most recent 12 -- De Bondt & Thaler 1985's 3-to-5-year formation window). Long the bottom 30% (long-run losers), short the top 30% (long-run winners), equal-weighted, monthly rebalance. Compared against French's published `LT_Rev` factor and its EW component-file analog (`6_Portfolios_ME_Prior_60_13.csv`).

## Named divergences from a literal replication

- EW only, never VW -- no free historical shares-outstanding source exists.
- 30th/70th percentile breakpoints on the whole eligible universe, not NYSE-only.
- STRICT required-history rule (all 48 of months t-60..t-13 must be non-null) -- a much heavier filter than momentum's 11-month window, and one that interacts with survivorship bias in a specific, named way: see `factors/ltr_underlying.py`'s module docstring. Quantified below: LTR's eligible count runs at a median 80.0% of momentum's eligible count in the same months (same raw panel, same universe, different history requirement only).

## Eligible universe over time and chosen start month

**Rule**: first month the eligible-stock count reaches >= 300. Full per-decade eligible-count history is in the coverage table below, including the thin early decades, so nothing is hidden by this floor.

| decade | mean eligible | min | max | n months |
|---|---|---|---|---|
| 1960s | 9.9 | 0 | 27 | 95 |
| 1970s | 51.0 | 27 | 151 | 120 |
| 1980s | 295.9 | 152 | 516 | 120 |
| 1990s | 720.8 | 517 | 1051 | 120 |
| 2000s | 1411.5 | 1055 | 1779 | 120 |
| 2010s | 2184.9 | 1785 | 2638 | 120 |
| 2020s | 3051.3 | 2644 | 3731 | 79 |

**Chosen start month: 198504**

## Headline statistics (primary cut: ex-artifact, restricted to start month)

- n months: **496**
- Mean monthly return: **0.7464%**  |  Annualized (mean x 12): **8.9568%**
- t-stat (simple): **4.852**  |  t-stat (Newey-West, lag 6): **3.611**
- CAPM alpha vs Mkt-RF: **0.7211%/month** (t=3.652, NW lag 6), beta=0.047, n=494

## Robustness cuts: raw / ex-artifact (primary) / worst-case bracket

| cut | n | mean | annualized | t (simple) | t (NW6) | CAPM alpha | alpha t (NW6) |
|---|---|---|---|---|---|---|---|
| raw | 496 | 7.7433% | 92.9192% | 1.463 | 1.479 | 7.4673% | 1.519 |
| ex_artifact | 496 | 0.7464% | 8.9568% | 4.852 | 3.611 | 0.7211% | 3.652 |
| worst_case | 496 | 0.6339% | 7.6066% | 4.442 | 3.480 | 0.6235% | 3.427 |

**The significance verdict (|t-NW| > 2) FLIPS across cuts: {'raw': False, 'ex_artifact': True, 'worst_case': True}.** That flip is itself part of the finding for this factor -- see the verdict paragraph below.

## Comparison vs published French series

- vs **published** factor: n=494, corr=0.6483, mean spread (ours - published)=0.6604
- vs French **EW analog** (component file, same formula, EW instead of VW): n=494, corr=0.8146, mean spread (ours - EW analog)=0.5868

## Per-decade table (primary cut)

| decade | n | mean | annualized | t (NW6) |
|---|---|---|---|---|
| 1980s | 57 | -0.0276% | -0.3317% | -0.057 |
| 1990s | 120 | 0.8882% | 10.6586% | 3.045 |
| 2000s | 120 | 1.2662% | 15.1949% | 3.434 |
| 2010s | 120 | 0.2238% | 2.6854% | 0.811 |
| 2020s | 79 | 1.0937% | 13.1240% | 1.280 |

## Pre/post-200401 sub-period table (primary cut) -- the verdict-relevant split

| period | n | mean | annualized | t (NW6) |
|---|---|---|---|---|
| pre-200401 | 225 | 0.9301% | 11.1606% | 3.512 |
| post-200401 | 271 | 0.5939% | 7.1270% | 1.955 |


## LTR eligible count vs momentum's eligible count (same panel, same months)

Median ratio (LTR eligible / momentum eligible): **80.0%**. Min: 0.0%, Max: 100.0%. This directly quantifies how much heavier the 48-month strict-history requirement filters the universe relative to momentum's 11-month requirement, on identical underlying data.

## Honest verdict

**Does the anomaly show up at all?** Yes in our ex-artifact reconstruction: mean 0.746%/month, NW t-stat 3.61 over 496 months from 198504. **Does it survive the robustness cuts?** See the raw/ex-artifact/worst-case row above. **Does it survive the pre/post-2004 split?** The subperiod table above is labeled "verdict-relevant" specifically because this is exactly the modern-sample check the long-term-reversal literature's own publication-decay debate turns on: pre-200401 NW t=3.512 (clearly significant) versus post-200401 NW t=1.955, which sits right at the conventional |t|=2 significance boundary -- not clean confirmation, not clean failure. This is consistent with (not proof of) the published literature's own finding that long-term reversal's modern-sample strength has decayed since the original discovery-era papers; a t-stat this close to the boundary should not be read as either a replication or a non-replication on its own. **Named biases most relevant to LTR specifically**: (1) the required-history rule (above) means our LTR sample is a STRONGER survivor filter than any other factor in this project -- a stock must survive 4 continuous years with zero data gaps to be eligible at all, meaning the loser leg here is disproportionately "companies that had a terrible 4-year run and NEVERTHELESS kept trading continuously," which is a real but narrow subset of true long-run losers (the ones that delisted partway through are excluded from the universe ENTIRELY, not just from one month's sort). This should bias our reversal estimate DOWN (the true loser population outperforms even more dramatically once you include the ones that went to zero and were removed from every free dataset). (2) Thin cells dominate the pre-1990s decades even more than for STR/momentum, given the 4-year history requirement compounds with the underlying universe's own early-decade thinness (see the eligible-count table). (3) A 48-month compounded signal is LESS exposed to any single month's extreme-return artifact than STR's 1-month signal (122 classified artifact ticker-months exist in this panel overall), since one bad month is diluted across 48 months of compounding rather than being the entire signal -- but a stock experiencing an unlogged reverse split anywhere in the 48-month window still has its ENTIRE signal thrown out by the strict all-48-months-present rule if that artifact month happens to show as a null (it generally won't, since artifacts are usually classified as extreme VALUES, not missing values -- meaning an artifact inside the window can still corrupt the compounded signal's magnitude, not just its presence; the ex-artifact cut handles this by nulling the artifact month's return, which then correctly excludes the stock from that window's sort via the strict rule). **This report does not and cannot prove long-term reversal is a real anomaly in the true population of US stocks -- it can only show whether, and how strongly, the effect appears in this specific, heavily-survivor-filtered, EW, non-NYSE-breakpoint reconstruction, under quantified bias conditions stated above.**

## Chart

![cumulative long-short return](phase3_ltr_cumulative_return.png)
