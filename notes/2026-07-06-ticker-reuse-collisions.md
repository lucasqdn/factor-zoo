A ticker symbol is not a stable company identifier over decades — WM, CC, and SHLD each got reassigned to an unrelated live entity after the original company died, and 2 of the 3 are silently present in our momentum panel as their NEW company, not the old one.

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
