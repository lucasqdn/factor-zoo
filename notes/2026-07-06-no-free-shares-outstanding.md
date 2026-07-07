No free source of historical shares-outstanding exists for this project, which forbids an honest value-weighted momentum factor from underlying data — not a gap to route around with today's share count, but a hard constraint that reshaped gate 2 into an EW-only decomposition.

## What's actually missing, precisely

Yahoo Finance (`Ticker.get_info()["sharesOutstanding"]` / `["marketCap"]`, and the
`quoteSummary`/`v7/finance/quote` endpoints checked directly during this phase,
both of which returned `"Unauthorized: Invalid Crumb"` for anonymous requests)
exposes only a **current, single point-in-time** shares-outstanding figure. There
is no free, anonymous, historical time series of a company's share count over
time. This was independently reconfirmed while building `pipeline/fetch_fixture_panel.py`
in phase 2's preliminary machinery test (same "Invalid Crumb" result, same
conclusion), and is the data agent's own finding in
`data/raw/underlying/FORMAT.md`/`provenance.md`.

## Why "just use today's share count for all of history" is not a shortcut, it's a bug

A company's share count is not constant: buybacks retire shares, secondary
offerings and stock-based compensation issue new ones, and splits change the
count by a known ratio (which `Adj Close` already handles, but raw share COUNT
does not track through that mechanically without separately parsing
`Stock Splits`). Applying today's share count to a price from 1995 to compute a
"1995 market cap" is not an approximation of unknown precision -- it is
**look-ahead bias in a very literal sense**: it uses information (today's share
count, which reflects three decades of subsequent corporate actions) that could
not have been known in 1995 to construct a "size" figure that then determines
1995's portfolio sort and portfolio weight. A momentum factor built this way
would be silently peeking at the future to decide the past's portfolio
membership -- exactly the category of bias this whole project exists to catch,
not something to wave through because a workaround was convenient.

## What this forbids, concretely, in this codebase

- `factors/momentum_underlying.py`'s `build_umd()` has a `compute_vw` flag that
  must be set to `False` whenever the `size_col` passed in is not a genuine
  market cap (see that function's docstring). For phase 2's real underlying-data
  run, `size_col="dollar_volume"` (a trailing ~63-trading-day median of
  Close x Volume) is used ONLY to split stocks into Small/Big buckets -- a
  liquidity-based proxy for size, which is a defensible (if imperfect) basis for
  a BUCKET SPLIT -- but `compute_vw=False` means no VW cell return or VW UMD is
  ever computed from it. There is no "fake VW" column anywhere in this project's
  underlying-data output.
- `checks/gate2_divergence.py`'s entire framing had to change because of this:
  gate 2 is NOT "does our VW UMD match French's VW Mom" (that comparison is
  impossible to build honestly). It is a decomposition where Effect 1 isolates
  the VW-vs-EW weighting difference using ONLY French's own two published
  weighting schemes (both real, both cap-weighted-or-not as French actually
  computed them), and Effect 2 compares our EW-only rebuild against French's own
  EW analog -- so weighting is never the free variable being measured against a
  faked value-weighted number.

## What would actually fix this (not pursued this phase, flagged not fabricated)

The SEC's EDGAR XBRL "company facts" API exposes historical shares-outstanding
figures as reported in each company's periodic filings (10-K/10-Q cover pages
report shares outstanding as of the filing date) -- this is a plausible free,
point-in-time-correct historical source, but was not built in this phase (flagged
as a follow-up by the data agent, and left as a follow-up here too, not silently
substituted with a proxy pretending to be the real thing).

## The general lesson

When a required input has no honest free substitute, the correct response is to
change what you measure (here: EW decomposition instead of a fake VW comparison)
and say so loudly in the code and the report -- not to use the closest
mechanically-available proxy and label the result with the name of the thing it
isn't. A `dollar_volume`-weighted return calling itself "value-weighted" would be
a false claim baked into a column name; `compute_vw=False` makes the absence
structural instead of a matter of remembering not to trust that column.
