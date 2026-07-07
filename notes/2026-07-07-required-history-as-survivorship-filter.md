A signal's required-history window is a survivorship filter with a magnitude that should be measured against a lighter baseline, not asserted qualitatively.

## What happened

Long-term reversal (LTR, phase 3 factor 2) needs a compounded return over
months t-60..t-13 (48 months) as its signal. Two designs were available: a
STRICT rule (all 48 months must be non-null) or a LOOSER rule (compound
whatever months are actually present, however few). Momentum's own required-
history rule (11 months, mostly-present) was already established in phase 2 as
this project's convention, so LTR reused the strict, all-N-months-present
version for consistency — but a 48-month strict window is a much heavier
survivor filter than an 11-month one, and "much heavier" is a claim that
should be quantified, not just stated.

## The quantification

`checks/phase3_ltr.py` computes momentum's own eligible-count series
(`build_umd` from `factors/momentum_underlying.py`) on the identical
underlying panel and takes the ratio of LTR's eligible count to momentum's,
month by month, wherever both exist. Result: **median ratio 80.0%, min 0%, max
100%**. In other words, in a typical month, roughly one in five stocks that
clear momentum's 11-month bar do NOT clear LTR's 48-month bar — a real,
substantial difference in universe composition driven purely by the length of
the required-history window, holding the underlying data and all other
filters constant.

## Why this interacts with survivorship bias specifically (not just "smaller
sample")

A stock needs 48 CONSECUTIVE clean months (no gaps, no artifact-nulled
returns) to enter LTR's sample at all. This is a stronger filter on "did this
company survive a long stretch without disappearing from the free dataset"
than momentum's much shorter window requires. Concretely: LTR's loser leg is
disproportionately "companies that had a terrible 4-year run and
NEVERTHELESS kept trading continuously" — the true long-run losers that
delisted partway through a bad 4-year stretch are excluded from the universe
ENTIRELY (not just missing from one month's sort), because they never
accumulate 48 straight non-null months in the first place. This should bias
the measured reversal estimate DOWN: the true underlying-population loser
leg's subsequent outperformance is probably understated, since the worst
losers (the ones that actually went to zero) never enter the sample to begin
with.

## The general lesson

**"This filter is heavier than that filter" is a testable claim, not a
description — compute the actual ratio against the lighter filter's own
eligible-count series on the same underlying data, and state the number.**
80.0% median / 0% min / 100% max is a much more falsifiable, adversarial-
fleet-proof statement than "LTR requires more history than momentum, which
plausibly introduces additional survivorship bias." See
`reports/phase3_ltr.md`'s dedicated "LTR eligible count vs momentum's eligible
count" section and `factors/ltr_underlying.py`'s module docstring for the full
required-history design discussion (including the REJECTED looser
alternative and why).
