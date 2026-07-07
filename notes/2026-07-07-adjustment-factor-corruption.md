Data-quality artifacts are not confined to dead penny stocks — TDS, a major continuously-liquid telecom, produced a +3894.6% "return" from a bogus adjustment factor, invisible to every signature that only looks at penny prices or thin volume. The systematic detector is comparing the raw Close ratio to the Adj Close ratio across the same two days.

## What was found

Every artifact this project had found before this (PPCB, LICN, MI, CHRD, AMPY,
ABVC, ALP, ATXG, HYFT) was a small, illiquid, often penny-priced stock. That
pattern quietly built an unstated assumption into the first two detection
signatures in `pipeline/classify_extremes.py`: both gate on either a sub-$0.25
pre-jump price or near-zero prior trading volume. A fresh forensic sweep of all
350 then-"real" rows broke that assumption: **TDS (Telephone and Data Systems, a
large, continuously-traded major telecom, not a shell) produced a flagged
+3894.6% monthly "return" in May 2005 with no single-day jump signature and no
penny price to catch it.**

Inspecting the raw daily file directly: on 2005-05-13 TDS's Adj Close was
$0.546 (a Close of $35.158, i.e. a heavily split-adjusted long-run series); on
the very next trading day, 2005-05-16, Adj Close jumped to $22.27 (a ~40.75x
ratio) while raw Close was essentially FLAT ($35.133, a ratio of ~0.999) --
Yahoo's raw file records a `Stock Splits` value of `1.95122` on that exact day,
a nonsensical adjustment factor that doesn't correspond to any real 40x
corporate action. TDS's actual traded price did not move; only the
backward-adjustment math applied to historical `Adj Close` values broke.

Because TDS's pre-jump Adj Close ($0.546) is well above the $0.25 penny
threshold, and its prior-month trading volume (300k-600k shares/day) is nowhere
near zero, NEITHER of the first two signatures could ever have caught this --
they were never designed to, because every calibration example available at the
time happened to be a penny stock.

## The fix: compare raw Close to Adj Close directly, not just Adj Close to itself

`Adj Close` is derived FROM `Close` by applying a cumulative adjustment factor
built from logged dividends and splits. If that adjustment factor is wrong (a
bogus split ratio, a double-counted dividend, whatever the underlying vendor
bug is), `Adj Close` will show a discontinuity that `Close` -- the actually
traded price -- does not. This is true regardless of the absolute price level
or how liquid the stock is; it depends only on Yahoo's adjustment computation
being wrong for that specific ticker on that specific day. Comparing the two
series' ratios across the same two days catches this directly:
`adjustment_divergence = max(adj_ratio / close_ratio, close_ratio / adj_ratio)`;
a large divergence (project threshold: > 2x) with a big Adj Close jump (> 5x)
means the "return" lives entirely in the adjustment math, not in the market.

A sweep of all 442 flagged rows with this signature found exactly one hit: TDS.
That specificity is itself informative -- it means the other 349 real-classified
rows' Adj Close and Close ratios agree, i.e. whatever moved their price really
did trade at that new level (or, for a handful of remaining ambiguous cases, at
least didn't fail this particular check -- see
`notes/2026-07-07-vendor-backfill-start-date.md`'s sibling finding, the
residual-ambiguity sweep in `reports/gate2_divergence.md`, for the cases this
signature still can't resolve).

## Quantified: how often does Yahoo simply not log a real split?

The adjustment-factor cross-check (TDS) is one detection MECHANISM among several
that ultimately traced back to the same underlying vendor behavior: a real
corporate action happened, and Yahoo's `Stock Splits` column does not reflect
it. After resolving the 35 rows that survived all three automatic signatures
via individually-cited external research (see `reports/gate2_divergence.md`'s
"Residual ambiguity" section), the project's FULL set of confirmed data-quality
artifacts across all detection paths is 18 ticker-months (2 from an earlier
manual-override pass -- WBX, NVR -- plus 16 newly confirmed via this sweep).
Checking each one directly against its own raw `Stock Splits` value on the jump
day:

**17 of these 18 show `Stock Splits == 0.0` in Yahoo's raw file -- completely
unlogged -- despite an externally-confirmed reverse split or corporate action
on or immediately around that exact date**: ABTS, AUC, DKI, DRIO, GMM, HAO,
NYC, OMH, OPAD, PSHG, SLXN, SMX, SXTC, UBXG, WBX (15 confirmed reverse
splits), and ENLT, NVR (2 non-split data-splice/discontinuity cases that
still show `Stock Splits == 0.0` despite a real corporate-history break). The
18th row, JL, shows a small nonzero placeholder (`0.1`) that does not
correspond to any real split ratio (its confirmed split was 1-for-10) --
functionally the same failure, just not literally zero. TDS (discussed above)
is the ONE case in the whole set where Yahoo recorded a *technically nonzero*
`Stock Splits` value (`1.95122`) that is itself wrong rather than simply
absent -- a distinct, narrower failure mode from the other 17.

For a free data source used, by some estimates, by millions of individual
investors and no small number of hobbyist and academic quantitative research
projects (this one included), a **~17-in-442 (~3.8%) rate of completely
unlogged real corporate actions among only the ticker-months that happened to
produce an extreme (>300%) monthly return** is a meaningful, quantified
data-quality fact about the source, not an isolated curiosity. Anyone building
a return series from Yahoo Finance's free daily-bar data and computing returns
from `Adj Close` without a cross-check against raw `Close` should expect to
encounter this failure mode, not treat it as a one-off surprise.

## The general lesson (and a correction to an earlier note)

`notes/2026-07-07-magnitude-threshold-trap.md` (written before this finding) is
accurate about WHY a magnitude threshold is the wrong cleaning tool, but its
examples happen to all be illiquid microcaps, which could be read as implying
data-quality artifacts only live in dead penny stocks. **They don't.** A
backward-adjustment computation can break for a large, liquid, well-covered
name exactly as easily as for a shell company -- the bug is in the vendor's
adjustment PIPELINE, not in the stock's fundamentals or liquidity. Any
data-quality check that only fires below some price or volume threshold will
systematically miss this class of error entirely; the adjustment-factor
cross-check catches it because it depends on comparing two columns the vendor
itself provides, not on any assumption about what kind of company produces bad
data.
