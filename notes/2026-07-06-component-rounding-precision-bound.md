"Matches to the decimal" means matches within ~1 ulp of French's published 2-decimal rounding (here, up to 0.01) — not bit-for-bit identical, and the bound has to be verified empirically, not assumed as a single number.

## The bound

Ken French publishes both factor series (e.g. `Mom`) and their underlying component
portfolios (e.g. the six `6_Portfolios_ME_Prior_12_2.csv` VW portfolios) already
rounded to 2 decimal places, in percent. Reconstructing a factor mechanically from
those published components — e.g. `Mom_t = 0.5*(SMALL HiPRIOR + BIG HiPRIOR) -
0.5*(SMALL LoPRIOR + BIG LoPRIOR)` — means averaging four numbers that have each
already lost precision to rounding. The reconstructed value and French's own
independently-rounded published `Mom` value can therefore legitimately disagree by a
small amount that is NOT a bug: it is unavoidable rounding error compounding through
the averaging arithmetic.

The gate-1 check on this project's actual data (`checks/gate1_momentum.py`, 1193
overlapping months, 192701–202605) found the discrepancy is not a single number but a
three-value distribution:

| abs diff | months |
|---|---|
| 0.000 | 581 |
| 0.005 | 558 |
| 0.010 | 54 |

Zero difference (exact match) in under half the months, a `0.005` cluster (one half
of a single 0.01 rounding step surviving the average), and a `0.01` cluster (two
rounding steps compounding without canceling). Max absolute difference across the
whole 99-year series: exactly 0.01. Mean absolute difference: ~0.0028.

## The lesson

1. **Don't assume the tolerance band is a single clean number until you've looked at
   the actual distribution.** Before running this check, "off by up to 0.01" reads
   like it implies a binary exact-vs-off-by-0.01 split. The real data has a third
   cluster at 0.005 that doesn't fit either the "exact" or "off by exactly 0.01"
   bucket a naïve report might expect. Report the real histogram, don't force it into
   whatever number of buckets a spec sentence implies.
2. **The rounding bound is a ceiling, not a target.** Anything ≤ 0.01 here is
   explainable by 2-decimal-input rounding propagating through an average of four
   numbers. Anything strictly greater than 0.01 would NOT be explainable that way —
   it would mean a wrong formula, wrong section (e.g. equal-weighted instead of
   value-weighted), a misaligned date key, or a genuine data error, and must be
   flagged loudly rather than waved off as "just rounding."
3. **"To the decimal" for a reconstruction from rounded components means "exact or
   within the rounding ceiling you can derive from the number of components and
   their published precision"** — for a 2-input-average of 2-decimal numbers, that
   ceiling is 0.01 (two 2-decimal numbers averaged: the sum's last-decimal error is
   at most ±0.005 per input digit before halving, i.e. bounded by 0.01 total). It is
   not "matches Ken French's own published rounding of the same underlying data to
   infinite precision," because that infinite-precision reference does not exist in
   the public data — French does not publish unrounded portfolio returns.
