# Gate 1: Momentum factor reconstruction match report

Reconstruction: `Mom_t = 0.5*(SMALL HiPRIOR + BIG HiPRIOR) - 0.5*(SMALL LoPRIOR + BIG LoPRIOR)` from the VALUE-WEIGHTED MONTHLY section of `data/raw/6_Portfolios_ME_Prior_12_2.csv`, compared against the published `Mom` column (monthly section) of `data/raw/F-F_Momentum_Factor.csv`.

**Precision context**: French publishes both the factor and its components rounded to 2 decimals, so reconstructing from rounded components can legitimately differ from the published factor by up to 0.01 due to compounding rounding error. That is expected and is NOT evidence of a pipeline bug. Any difference greater than 0.01 is NOT explainable by rounding and is flagged below, not suppressed.

## Summary statistics

- Overlapping months compared: **1193**
- Date range compared: **192701** to **202605**
- Exact match at 2 decimals: **581**
- Off by exactly 0.01: **54**
- Off by more than 0.01 (NOT rounding-explainable): **0**
- Max absolute difference: **0.0100000000**
- Mean absolute difference: **0.0027912825**

Note: the requested three buckets above (exact / exactly 0.01 / more than 0.01) do NOT partition all overlapping months in this dataset. There is a fourth, real cluster of **558** months at a non-zero absolute difference strictly between 0 and 0.01. Reported below in full rather than folded silently into either named bucket.

### Full distribution of |reconstructed - published| (not fudged away)

| abs diff | count |
|---|---|
| 0.000000 | 581 |
| 0.005000 | 558 |
| 0.010000 | 54 |

Sum of counts across all observed diff values: 1193 (cross-check against overlapping months = 1193).

All observed non-zero differences arise from averaging portfolio returns that are themselves already rounded to 2 decimals before being combined (e.g. 0.005 = one half of a single 0.01 rounding step surviving the averaging arithmetic; 0.01 = two such steps compounding without canceling). None of the observed values is only explainable by something other than 2-decimal component rounding.

## Months present in one series but not the other

None -- every month with a numeric value in one series has a matching period key in the other.

- No period had a NaN (missing-sentinel) value on either side within the overlap.

## Months off by more than 0.01 (flagged, not suppressed)

**None.** Every overlapping month is within the 0.01 rounding-explainable band.

## Totals (for context)

- Total months in reconstructed series (incl. any not overlapping): 1193
- Total months in published series (incl. any not overlapping): 1193
