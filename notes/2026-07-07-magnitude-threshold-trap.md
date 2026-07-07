A blanket |return| magnitude threshold does not separate data errors from real economics — it deletes the fattest part of the REAL tail along with the errors, and the SmallLo cell (loser stocks) absorbs most of the damage because returns floor at -100% but not on the upside.

## What happened

Gate 2's first draft found 442 ticker-months with |ret| > 300% in the underlying
panel and excluded ALL of them from the momentum reconstruction, on the reasoning
that a >300% single-month return is implausible and probably a data artifact
(bad price, reverse split, stale quote). Excluding all 442 raised the
reconstruction's correlation against French's published EW analog from 0.043 to
0.927 and was reported as "contamination" removed.

A forensic audit refuted that framing on two counts:

1. **The worst 10 by magnitude are indeed mostly artifacts** (9 of 10: unlogged
   reverse splits, in-history ticker reuse, stale zero-volume quotes -- see
   `notes/2026-07-06-ticker-reuse-collisions.md` for two of these examples in
   detail). But this doesn't mean the OTHER 432 are the same kind of thing.
2. **A random sample from the 300-500% band was mostly REAL, volume-confirmed
   moves.** REGN (Regeneron) in February 2000 returned +358.9% on rising volume
   in the hundreds of thousands of shares/day, during the real, well-documented
   1999-2000 biotech bubble -- an entirely legitimate momentum-relevant return
   that a blanket 300% cut would have silently deleted. A signature-based
   re-classification of all 442 rows (`pipeline/classify_extremes.py`) confirmed
   this at scale: 95 of the 442 (21.5%, after adding an adjustment-factor
   cross-check signature and two documented manual overrides -- see
   `notes/2026-07-07-adjustment-factor-corruption.md`) show an artifact
   signature; the remaining 347 (78.5%) are real, and excluding only those 95
   already recovers correlation to 0.914 -- nearly all of the "recovery" a much
   larger, blunter cut produced.

**Correction (2026-07-07, added after this note was first written)**: the
examples above (PPCB, LICN, MI, CHRD, AMPY, ABVC, ALP, ATXG, HYFT) are ALL
illiquid microcaps, which could be misread as "data-quality artifacts only
happen in dead penny stocks." They don't -- see
`notes/2026-07-07-adjustment-factor-corruption.md` for TDS, a large,
continuously-liquid major telecom that produced a +3894.6% artifact from a
bogus adjustment factor, invisible to both of the signatures below because
neither gates on price level or volume. The SmallLo mechanism explained below
is about why illiquid microcaps are OVER-REPRESENTED among both real extreme
moves and artifacts, not that artifacts are CONFINED to that population.

## Why the SmallLo cell specifically absorbs the deletion

All 442 flagged returns are POSITIVE. This is not a coincidence of the sample --
it's structural: a monthly return is bounded below at -100% (you can't lose more
than the whole position) but unbounded above. A reverse split, a stale-quote
re-mark, or a genuine multi-hundred-percent rally can all produce a huge
POSITIVE outlier; essentially nothing can produce a huge NEGATIVE one in a single
month (the worst a single stock can do is go to zero). This means a magnitude
threshold applied symmetrically in principle acts ASYMMETRICALLY in practice: it
only ever deletes right-tail (positive) observations.

In this project's specific 2x3 momentum sort, that asymmetry has a direction:
the momentum SIGNAL used to bucket a stock into Lo/Med/Hi is its OWN prior
return, but the RETURN being averaged within a cell that month is a DIFFERENT
month's return (the holding month). A stock can have had a terrible prior
11-month return (landing it in the Lo bucket) and then have a huge, real,
positive rebound in the holding month -- and free, small-cap, illiquid names
(exactly the kind of name likely to be in a small-cap Lo bucket to begin with)
are also exactly the kind of name most prone to genuine explosive short-covering
rallies, reverse splits, and stale-quote artifacts alike. Both the real fat right
tail and the artifact-driven fake right tail concentrate in the same cell for the
same underlying reason: SmallLo is disproportionately populated by distressed,
illiquid microcaps. A magnitude cutoff can't distinguish "real explosive
rebound in a distressed microcap" from "reverse split in a distressed microcap"
using only the size of the return -- it has to look at the actual price series.

## The general lesson

**A cleaning rule that only looks at the SIZE of a value can't distinguish a
real extreme value from a fake one when the underlying process (small, illiquid,
distressed stocks) genuinely produces both -- and a rule built only from
illiquid-stock calibration examples will miss the same failure mode when it
shows up in a large, liquid name instead.** The fix is not a bigger or smaller
threshold on the same signal -- it's a different signal entirely: inspect the
actual price series for the SHAPE of an artifact (a single-day discontinuity
with no logged corporate action, a completely stale zero-volume quote, OR a
raw-Close-vs-Adj-Close divergence -- see
`notes/2026-07-07-adjustment-factor-corruption.md`) rather than filtering on
the OUTCOME (how big the resulting return was) or assuming WHERE it will show
up. See `pipeline/classify_extremes.py` for the signature tests this project
settled on, and `notes/2026-07-07-delisting-wave-attribution.md` for what the
genuinely real extreme returns (still ~78.5% of the flagged rows) actually
explain once the mislabeled "contamination" framing is corrected.
