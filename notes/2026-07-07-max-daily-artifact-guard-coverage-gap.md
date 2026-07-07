A monthly artifact classifier misses most of what a MAX (single-day-return) signal actually needs guarded — extending the same signature to the daily level closed the coverage gap but found almost nothing new to exclude, which is itself the finding.

## What happened

`factors/max_effect.py` (phase 3, factor 3) needs a signal built from the
MAXIMUM single-day return within a month (`pipeline/max_daily.py`), not the
month's endpoint-to-endpoint return. The existing artifact classifier from
phase 2 (`pipeline/classify_extremes.py`) only ever looked at MONTHLY returns,
so it can only catch an artifact if it happens to also blow up the month's
start-to-end return. A single-day spike that fully reverts before month-end
(the classic pattern: a bad backward-adjustment factor gets corrected a few
days later) can leave the monthly return looking completely ordinary while
still poisoning the MAX signal specifically.

Measured directly, cross-referencing `underlying_max_daily.parquet` (435
ticker-months with `max_daily_ret > 300%`) against
`underlying_extreme_classified.csv`: only **108 of 435 (25%)** flagged
extreme-daily-return ticker-months were already covered by the monthly
classifier. **327 (75%) were not** — a real, load-bearing coverage gap, not a
rounding error.

## The extension, and what it actually found

`pipeline/classify_daily_max.py` applies the monthly classifier's strongest,
most general signature — compare the raw-Close ratio to the Adj-Close ratio
across the specific day that produced the peak return; if they diverge by more
than 2x, the "return" lives in a bad adjustment factor, not a real trade — at
the single-DAY level, to all 435 flagged ticker-months (not just the 327
uncovered ones, so the two classifiers' outputs are directly comparable).

Result: of the 327 ticker-months NOT already caught by the monthly classifier,
the daily-level adjustment-divergence signature found only **1 additional
artifact**. The other 326 are `real_or_unverified` — the raw Close and Adj
Close move together on the peak day, meaning whatever happened, it was not a
bad backward-adjustment factor.

## Why this is a genuine finding, not a dead end or a failed extension

It would have been easy to read "found almost nothing" as the extension not
working and fall back to a magnitude-only cut (exclude everything above some
threshold). That would repeat the exact mistake
`notes/2026-07-07-magnitude-threshold-trap.md` already documented: MAX's
entire economic premise is that genuinely extreme, lottery-like single-day
moves exist and predict subsequent underperformance — a magnitude cut deletes
the signal along with the noise, and for a MAX-type factor that IS the signal,
not an unfortunate side effect. AMC in January 2021 (real short-squeeze) and
APM in March 2024 (independently confirmed via gate-2-style corporate-action
research earlier in this project) are both examples of `real_or_unverified`
days sitting well above the 300% threshold. The daily adjustment-divergence
test correctly leaves them alone.

## Disclosed residual limitation

The daily adjustment-divergence signature can only catch artifacts where Adj
Close and raw Close DISAGREE — a bad backward-adjustment factor. It cannot
catch an unlogged split/reorg where both series move identically together (no
divergence exists to detect in the first place), if that event's monthly
endpoint return also happens to stay under the monthly classifier's 300%
threshold. `reports/phase3_max.md`'s worst-case robustness cut (excluding all
435 flagged ticker-months, not just the 109 total confirmed artifacts) exists
specifically to bound this residual gap, the same way gate 2 bounded its own
unresolved ambiguity — as a deliberately pessimistic outer bound, not a claim
that the other 326 rows are secretly suspect.

## The general lesson

**"Reuse and extend an existing classifier" can mean two different outcomes,
and both are informative: the extension can find a lot of new artifacts (proof
the original classifier had a real blind spot), or it can find almost none
(proof the original classifier's signature genuinely doesn't generalize to the
new coverage gap, which is itself useful information about what KIND of
artifact this dataset does and doesn't contain).** Report whichever one
actually happened, quantified, rather than treating "the extension found
little" as a sign the work needs to keep going until it finds something. The
25%/75% coverage split and the 1-of-327 result are both stated verbatim in
`reports/phase3_max.md`'s divergences and verdict sections, not summarized
away.
