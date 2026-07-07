A ticker symbol is not a stable company identifier over decades — WM, CC, and SHLD each got reassigned to an unrelated live entity after the original company died, and 2 of the 3 are silently present in our momentum panel as their NEW company, not the old one. Worse still: some tickers switch companies IN THE MIDDLE of their own single price file, with no marker at all (see CHRD/AMPY, added 2026-07-07 below).

## UPDATE 2026-07-07: in-history ticker reuse (CHRD, AMPY) — worse than the cross-sectional case above

The cross-sectional collisions above (`WM`/`CC`/`SHLD`) are at least detectable
in principle: you can name a specific dead company and a specific live one and
ask "does this symbol currently belong to the live company." A DIFFERENT and
sharper failure mode turned up during gate-2's extreme-return forensic audit:
**a single ticker's OWN raw daily CSV can silently switch which company it
represents partway through its history, with no column, flag, or marker
indicating the switch.**

Two confirmed examples, both originally flagged only because they produced an
implausible >5,000% monthly return, and both classified ARTIFACT by
`pipeline/classify_extremes.py`'s single-day-jump signature test (see
`notes/2026-07-07-magnitude-threshold-trap.md`):

- **`CHRD`, November 2020**: the price series is a sub-$0.10, tens-of-millions-
  of-shares-per-day penny stock through October 2020, then jumps ~258x
  overnight on 2020-11-20 to a ~$19-40 stock that stays there and keeps
  climbing for months afterward -- consistent with the ticker having been
  reused for Chord Energy (a 2022-era Whiting/Oasis-lineage E&P company) while
  Yahoo's single `CHRD.csv` file glues both eras together as if they were one
  continuous company. Unlike a reverse split (which changes the nominal price
  but not the number of real shares/value an investor holds), this changes
  WHICH COMPANY the numbers are even about.
- **`AMPY`, October 2016**: same shape -- a sub-$0.20 penny stock jumps ~162x
  overnight (2016-10-21 to 2016-10-24) to a $15-20 stock that holds its new
  level for months, consistent with the same in-history reuse mechanism.

## Why this is WORSE than the WM/CC/SHLD cross-sectional case

The cross-sectional collision is at least uniform within a single file: `WM`
is Waste Management for the ENTIRE file, so a reader who checks the company
name once can trust every row. In-history reuse corrupts a SINGLE ticker's OWN
time series -- some rows are one company, later rows are a different one,
inside the exact same CSV a pipeline reads as if it were one continuous
security. There is no single point where a reader can check "which company is
this" and have that answer apply to the whole file. A momentum signal computed
across the switch point (an 11-month lookback window that spans October and
November 2020 for `CHRD`, for instance) isn't measuring one company's
momentum at all -- it's measuring the transition itself, which is not a
return in any economically meaningful sense.

Note also that neither example decays back down after the jump (unlike a
reverse-split artifact, which typically shows some post-jump volatility/decay
as the market re-prices a shell) -- both hold their new price level for months,
which is exactly what you'd expect from "this is now a genuinely different,
larger operating company," not a mispriced reverse split. This is precisely why
`pipeline/classify_extremes.py` does NOT require post-jump decay as a gating
condition (see that module's docstring for the calibration reasoning): a strict
decay requirement would have missed both of these.

## What was found (original, 2026-07-06)

## What was found

The data agent's survivorship probe (`data/raw/underlying/survivorship_probe.csv`,
`provenance.md`) tested seven dead companies against Yahoo Finance and found three
ticker collisions:

| Ticker | Original (dead) company | Current (live) company it now resolves to |
|---|---|---|
| `WM` | Washington Mutual (bankrupt 2008) | Waste Management, Inc. |
| `CC` | Circuit City (delisted 2009) | The Chemours Company (2015 DuPont spinoff) |
| `SHLD` | Sears Holdings (bankrupt 2018) | Global X Defense Tech ETF |

I checked directly whether these three symbols made it into OUR actual momentum
panel (`data/processed/underlying_monthly.parquet`, built via
`pipeline/underlying.py` from `data/raw/underlying/universe.csv` /
`fetch_log.csv`):

- **`WM` is present** (`status=ok` in `fetch_log.csv`, `universe.csv` names it
  "Waste Management, Inc. Common Stock") -- Waste Management's real return history
  is in the panel under the ticker `WM`, contributing to whatever size/momentum
  bucket it lands in every month. This is CORRECT (Waste Management is a real,
  live company that legitimately trades under `WM`), not a bug -- but it means
  `WM` in this dataset is never, at any point in the panel's history, Washington
  Mutual.
- **`CC` is present** (same story: `universe.csv` correctly names it "Chemours
  Company (The) Common Stock"). Circuit City's return history is not, and cannot
  be, recovered under this ticker.
- **`SHLD` is correctly ABSENT** from `universe.csv` and `fetch_log.csv` --
  `build_universe.py`'s `ETF != Y` filter caught it (the reassigned symbol now
  belongs to an ETF), so this one collision happened to be filtered out by an
  unrelated rule, not by any collision-specific logic.

## Why this matters for THIS pipeline, specifically

`pipeline/underlying.py` and `factors/momentum_underlying.py` join everything by
ticker symbol (`panel["ticker"]`, pivoted wide by `ticker`). There is currently
**no delisted-ticker exclusion list or collision check anywhere in this codebase**.
That is fine for the momentum reconstruction itself: `WM` and `CC` are being
correctly attributed to Waste Management and Chemours (the companies that
actually own those tickers today), and the dead companies (WaMu, Circuit City)
are simply, correctly, absent from the panel entirely -- which IS the
survivorship-bias mechanism this project is trying to measure, not a separate
bug layered on top of it.

The danger is entirely in what a HUMAN (or a future agent) might assume when
cross-referencing results: if someone sees `WM` in a portfolio-membership dump
and assumes "ah, Washington Mutual is in the small-loser bucket, that tracks,"
they would be wrong -- it is Waste Management, a large, stable, unrelated
company, and its presence or absence tells you nothing about WaMu. Any future
work that tries to build an explicit delisted-company list (e.g. to measure
survivorship bias more directly by naming the missing companies) MUST NOT do it
by diffing ticker symbols against a list of "companies that used to exist" --
a live company can and does occupy a dead one's old symbol, and a symbol-only
diff would either wrongly mark `WM`/`CC` as "still present = not survivorship-
missing" (true only by symbol coincidence) or, worse, silently attribute the
wrong company's 30+ year history to the dead one's slot in an analysis.

## The general lesson

Never treat a ticker symbol as a permanent identifier for a company across a
multi-decade panel without a delisting-aware mapping (a proper point-in-time
identifier like a CRSP PERMNO, a FIGI, or at minimum a verified
symbol-to-company-name-to-date-range table). This project doesn't have access to
one (no CRSP/Compustat), so the only mitigation available was NOT reusing a
"known dead company" list keyed on symbol alone -- and confirming, as done above,
which collision-prone symbols actually appear in the working panel and what they
resolve to now, rather than assuming.

And, per the 2026-07-07 update above: even a per-file "check the company name
once" mitigation is insufficient, because the company behind a ticker can change
WITHIN a single file with no marker. The only reliable per-row signal available
here turned out to be behavioral, not nominal: an implausible single-day price
discontinuity with no corresponding logged corporate action is a symptom common
to reverse splits, stale-quote re-marks, AND in-history ticker reuse alike --
which is why `pipeline/classify_extremes.py` treats all three as one detectable
signature rather than trying to name the specific cause of each one.
