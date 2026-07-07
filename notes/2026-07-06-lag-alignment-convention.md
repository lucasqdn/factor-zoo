Momentum's holding-month t uses the compounded return over months t-12..t-2 (11 months, skipping t-1) as its signal, and mktcap at end of t-1 for size/weighting — every other off-by-one shift is a distinct, real look-ahead or reversal-contamination bias, not a rounding nuance.

## The convention, stated in one sentence

For HOLDING month t: signal = compounded return over t-12, t-11, ..., t-2 (11 months);
size and value-weight = mktcap at end of month t-1; nothing from month t-1's own
return or month t itself enters the signal or the size sort.

## Why skip t-1 at all

If you included month t-1's return in the momentum signal, you would be mixing two
well-documented, economically DIFFERENT effects into one number:

- **Momentum** (Jegadeesh-Titman 1993): stocks that did well over the last ~3-12
  months tend to keep doing well over the next month. This is the effect the factor
  is meant to isolate.
- **Short-term reversal** (the ST_Rev factor in this same data library): stocks that
  did well over the LAST ONE MONTH tend to underperform next month (bid-ask bounce,
  microstructure noise, forced-liquidation overreaction). This is a different, faster,
  partly-mechanical effect.

Include month t-1 in the signal and the two effects partially cancel or contaminate
each other in a way that varies over time and universe -- the resulting series would
not cleanly measure either momentum or reversal. This is why French's own file header
for `F-F_Momentum_Factor.csv` explicitly states "Prior return is measured from month
-12 to -2," and why `factors/momentum_underlying.py`'s `PRIOR_RETURN_LAGS = range(2, 13)`
implements exactly that window, not `range(1, 13)` or `range(1, 12)`.

## Every off-by-one variant is a DIFFERENT bias, not a rounding error

| Variant | What it actually measures | Bias direction |
|---|---|---|
| Signal = t-12..t-1 (includes t-1) | Momentum blended with short-term reversal | Understates true momentum in reversal-heavy regimes; overstates it when reversal and momentum align |
| Signal = t-11..t-2 (10 months, drops t-12) | A shorter-formation-period momentum, closer to 11-month J-T but missing the earliest month's information | Not directly comparable to French's 12-month-formation Mom; will show lower autocorrelation with the true series purely from formation-period mismatch, not from a data or bias problem |
| Size = mktcap at t (contemporaneous) instead of t-1 | LOOK-AHEAD BIAS: you would be sorting stocks into size buckets using information (this month's market cap) that was not fully known before the holding period began (this month's price move affects this month's cap) | Inflates apparent predictive power -- a stock's momentum-driven price move this month would partly determine its own size bucket for the same month's return, which is circular |
| Weight = mktcap at t (contemporaneous) instead of t-1 for VW | Same look-ahead problem, applied to the weighting scheme rather than the bucket assignment: a stock's realized return this month partly determines its own portfolio weight for that same month's return | Mechanically correlates weight with realized return within the month, inflating the VW portfolio's apparent return relative to a true ex-ante-weighted portfolio |
| Signal uses simple SUM of monthly percent returns instead of COMPOUNDED (geometric) return | A different (not wrong, just different) definition of "prior return" | Diverges more for high-volatility names, where sum and compound-then-subtract-1 differ more; changes which stocks land in the top/bottom momentum bucket, especially during high-dispersion periods |

The common thread: a look-ahead variant (contemporaneous size or contemporaneous
weight) is not merely "off by one month" in some abstract technical sense -- it lets
information from the holding period leak into the portfolio construction that
determines that same holding period's return. That is a fundamentally different, and
much more dangerous, kind of error than a formation-window length choice (10 vs 11
vs 12 months), which just changes what the factor measures, not whether the
measurement is internally consistent.

## Implementation note: calendar-correct shifting, not row-position shifting

`factors/momentum_underlying.py` pivots the panel to a full monthly `PeriodIndex`
(`pd.period_range(min, max, freq="M")`) BEFORE calling `.shift(k)`, specifically so
that a ticker with a gap in its history (a missing month) does not get the wrong
calendar month pulled in by a row-position shift. Shifting a per-ticker Series that
has gaps by row position (e.g. `.iloc` offset on a sparse index) would silently treat
"12 rows back" as "12 calendar months back" only when there are no gaps -- with gaps,
it silently becomes "12 observed months back," which is a different and wrong
quantity. Reindexing to the full calendar range first makes `.shift(k)` correct by
construction, and any resulting NaN correctly marks "this month's data was actually
missing," which then correctly excludes that ticker from that month's sort via the
data-sufficiency rule (see `factors/momentum_underlying.py` module docstring).
