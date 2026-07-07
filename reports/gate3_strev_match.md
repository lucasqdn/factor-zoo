# Gate 3: ST_Rev (Short-Term Reversal) factor reconstruction match report

Formula (as stated by `data/raw/F-F_ST_Reversal_Factor.csv`'s own file header): `ST_Rev_t = 0.5*(SMALL LoPRIOR + BIG LoPRIOR) - 0.5*(SMALL HiPRIOR + BIG HiPRIOR)` -- ST_Rev is the average of the returns on two (big and small) LOW prior return portfolios minus the average of the returns on two HIGH prior return portfolios (long losers, short winners -- the mirror image of Momentum's sign convention). This matches the formula given in the task instructions verbatim; no discrepancy was found between the instructed formula and the file's own stated construction.

Reconstruction: `ST_Rev_t = 0.5*(SMALL LoPRIOR + BIG LoPRIOR) - 0.5*(SMALL HiPRIOR + BIG HiPRIOR)` from the VALUE-WEIGHTED MONTHLY section of `data/raw/6_Portfolios_ME_Prior_1_0.csv` (prior return window: most recent month, "-1 to -1"), compared against the published `ST_Rev` column (monthly section) of `data/raw/F-F_ST_Reversal_Factor.csv`.

This is the reconstruction cross-check that `data/raw/F-F_ST_Reversal_Factor.provenance.md` and `data/raw/6_Portfolios_ME_Prior_1_0.provenance.md` both explicitly flagged as a to-do, not yet performed at acquisition time ("recommend the pipeline stage perform the same reconstruction test... before relying on it as a gate"). This script is that check, run here for the first time.

**Precision context**: French publishes both the factor and its components rounded to 2 decimals, so reconstructing from rounded components can legitimately differ from the published factor by up to 0.01 due to compounding rounding error. That is expected and is NOT evidence of a pipeline bug. Any difference greater than 0.01 is NOT explainable by rounding and is flagged below, not suppressed.

## Summary statistics

- Overlapping months compared: **1204**
- Date range compared: **192602** to **202605**
- Exact match at 2 decimals: **545**
- Off by exactly 0.01: **57**
- Off by more than 0.01 (NOT rounding-explainable): **0**
- Max absolute difference: **0.0100000000**
- Mean absolute difference: **0.0029734219**

Note: the three buckets above (exact / exactly 0.01 / more than 0.01) do NOT partition all overlapping months in this dataset. There is a fourth, real cluster of **602** months at a non-zero absolute difference strictly between 0 and 0.01. Reported below in full rather than folded silently into either named bucket.

### Full distribution of |reconstructed - published| (not fudged away)

| abs diff | count |
|---|---|
| 0.000000 | 545 |
| 0.005000 | 602 |
| 0.010000 | 57 |

Sum of counts across all observed diff values: 1204 (cross-check against overlapping months = 1204).

Non-zero differences in the 0-0.01 band are consistent with averaging portfolio returns that are themselves already rounded to 2 decimals before being combined (e.g. 0.005 = one half of a single 0.01 rounding step surviving the averaging arithmetic; 0.01 = two such steps compounding without canceling).

## Months present in one series but not the other

None -- every month with a numeric value in one series has a matching period key in the other.

- No period had a NaN (missing-sentinel) value on either side within the overlap.

## Months off by more than 0.01 (flagged, not suppressed)

**None.** Every overlapping month is within the 0.01 rounding-explainable band.

## Totals (for context)

- Total months in reconstructed series (incl. any not overlapping): 1204
- Total months in published series (incl. any not overlapping): 1204
