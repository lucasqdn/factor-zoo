A "we can't explain the residual gap" finding is usually a sign of not having decomposed it yet, not a sign it's unexplainable — the -0.1437/month gap between our rebuilt momentum and French's published EW analog turned out to be fully attributable to two named delisting waves plus a measurable thin-universe amplitude effect, once actually broken down by date window and regression.

## What changed

Gate 2's first draft, after excluding all 442 extreme-return ticker-months,
found the reconstruction still ran 0.1437 percentage points/month below
French's published EW analog on average, with the reconstruction visibly
underperforming (not just noisier than) French from roughly 2000 onward in the
cumulative-return chart. That was reported as an "unexplained residual" --
which, on reflection, just meant it hadn't been decomposed yet.

## The decomposition (verified independently, not just copied from a prior finding)

Splitting the -0.1437/month mean spread by date window and by a simple linear
regression of our series against French's:

- **Dot-com delisting wave (2000-01 to 2003-12, 48 months)**: mean spread
  -0.776/month IN this window vs -0.048/month everywhere else -- this one
  48-month window alone contributes **-0.069/month** (48% of the total gap).
  This is exactly the window of the dot-com crash's mass delisting event: real,
  survivorship-biased free data is missing the companies that went bankrupt or
  were delisted during this period, so our reconstruction's Lo-momentum cell in
  particular is missing the true worst performers precisely when they mattered
  most, making our series look artificially GOOD relative to French right when
  French's true CRSP-based universe was absorbing the real crash.
- **2008 financial crisis (2008-01 to 2009-12, 24 months)**: mean spread
  -0.744/month in-window -- contributes **-0.033/month** (23% of the total).
  Same mechanism, second delisting wave.
- **Thin-universe amplitude attenuation**: regressing our series against
  French's (ours = alpha + beta x french) gives beta = 0.896 over the full
  window, RISING toward 1 by coverage decade (0.867 / 0.769 / 0.878 / 0.917 /
  1.074 across the 1980s/1990s/2000s/2010s/2020s) -- our thinner early-period
  universe systematically dampens the AMPLITUDE of the true momentum swings
  (a beta below 1 compresses both up and down moves toward the mean), not just
  their timing. Excluding the dot-com window and computing (beta-1) x
  mean(french) gives **-0.044/month** (31% of the total) -- almost exactly the
  remaining gap after the two delisting waves are accounted for.

Sum of the three: -0.069 + -0.033 + -0.044 = -0.146, against an actual total of
-0.144 -- accounted to within 0.002/month. The unaccounted sliver is consistent
with the crisis-window boundaries being calendar-year approximations (not
NBER-official recession dates) and the three effects not being perfectly
additive, not with a fourth, undiscovered mechanism.

**Cumulative ours/French wealth-ratio checkpoints** (both series starting at 1.0
at the 198104 comparison start month) make the timing visible directly: ~0.94 by
end of 1981 (barely diverged yet) -> ~0.48 by end of 2007 (most of the damage
already done, pre-GFC) -> ~0.40 by end of 2008 (GFC adds a further step down) ->
roughly FLAT, oscillating in a ~0.36-0.48 band, from 2009 through 2026. Almost
ALL of the relative underperformance happens during the two delisting-wave
windows -- it is not a continuous drift that accumulates evenly over 45 years.

## Hypotheses that were tested and explicitly killed (not just unconsidered)

Before landing on the above, three "maybe a simple filter fixes it" ideas were
tested and found to make the gap WORSE, not better -- confirming none of them is
the explanation:

- A dollar-volume liquidity floor (>= $1M trailing median) drops the mean spread
  further, to roughly -0.24 to -0.37/month depending on exact application.
- A minimum listing-age floor (>= 36 months of history) drops it to about
  -0.24/month.
- Using a different total-return proxy than Yahoo's `Adj Close` shifts the
  result by only ±0.1-0.7 percentage points, non-directionally -- i.e. it's
  noise around the existing estimate, not a fix.

The intuition for why liquidity/age floors make things WORSE rather than better:
both floors shrink the universe further, which (a) does nothing to restore the
missing delisted companies (the whole point of survivorship bias) and (b)
makes the remaining thin universe even thinner, amplifying the beta-attenuation
effect described above rather than curing it.

## Leg-level reconciliation (why the SIGN flips, not just the magnitude)

All four legs (SmallLo, SmallHi, BigLo, BigHi) run ABOVE French's published
levels -- survivorship bias inflates every cell, not just the loser cells, since
dead stocks are simply absent from all of them. But the Lo legs are inflated
roughly 2x more than the Hi legs (SmallLo +0.557 and BigLo +0.291, vs SmallHi
+0.414 and BigHi +0.146, all ex-extreme-return-months): a stock about to be
delisted has almost always just had a terrible prior return, so missing
delisting crashes concentrate specifically in the loser cells. Since
UMD = 0.5*(SmallHi+BigHi) - 0.5*(SmallLo+BigLo), inflating the SUBTRACTED legs
(Lo) more than the ADDED legs (Hi) flips the sign of the overall spread negative
even though every individual leg's level is inflated positive. Arithmetic check:
0.5*(0.414+0.146) - 0.5*(0.557+0.291) = 0.280 - 0.424 = -0.144, matching the
observed overall mean spread exactly.

## The general lesson

Before calling a residual "unexplained," try decomposing it along the axes you
already have available -- by time window (does it concentrate in known crisis
periods?), by regression against the reference series (is it a level shift or
an amplitude/beta effect?), and by the sub-components that sum to it (which leg
of a spread formula is actually moving?). "Unexplained" is very often just
"not yet decomposed," and the decomposition is frequently cheap relative to the
investigation that produced the residual in the first place.
