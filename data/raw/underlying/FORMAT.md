# data/raw/underlying/ — file layout and format

Stock-level data acquired to reconstruct momentum (and other factors) from
underlying securities, so pipeline biases can be measured against the published
Ken French series in `data/raw/`. Source: **Yahoo Finance**, via the `yfinance`
Python package. Ken French / CRSP were NOT used for this layer (no CRSP/Compustat
access exists in this project).

## Why Yahoo Finance, not Stooq

The task's preferred source (Stooq bulk `d_us_txt.zip` and the per-ticker
`stooq.com/q/d/l/` CSV endpoint) is now gated behind a client-side JavaScript
proof-of-work challenge (`stooq.com/__verify`, SHA-256 puzzle solved in-browser)
on **every** request, including the bulk-zip page and the per-ticker CSV link.
This was confirmed directly: `curl` against both endpoints returns HTTP 200 with
an HTML/JS challenge page instead of data, for both a live ticker (AAPL) and a
dead one (LEH). Solving that challenge programmatically would mean deliberately
circumventing an anti-bot control, which this agent treated as out of bounds
under the "no terms-violating scraping" instruction, and used the task's
explicit fallback instead: NASDAQ Trader symbol directory + a free per-ticker
fetch (`yfinance`, which wraps Yahoo Finance's public chart/quote JSON API).

## Directory structure

```
data/raw/underlying/
  nasdaqlisted.txt          NASDAQ Trader symbol directory (Nasdaq-listed issues)
  otherlisted.txt           NASDAQ Trader symbol directory (NYSE/NYSE American/ARCA/BATS-listed issues)
  build_universe.py         filters the two files above into a common-stock universe
  universe.csv               the filtered universe actually used to drive fetch_prices.py
  fetch_prices.py            reproducible fetch script (yfinance -> per-ticker CSV), 500-ticker threaded batches
  retry_empty.py             second-pass retry script for tickers that came back empty (rate-limit recovery), 40-ticker batches + 3s sleep
  coverage_stats.py          computes ticker count / history-depth distribution from fetch_log.csv
  fetch_log.csv              per-ticker outcome log (status ok/empty, detail, rows, first_date, last_date) -- merged across both fetch passes
  fetch_run.log               raw stdout of the first fetch pass (batch progress, yfinance's own error prints)
  retry_run.log                raw stdout of the retry pass
  prices/US/<TICKER>.csv      one CSV per ticker, daily OHLCV + actions (see below)
  survivorship_probe.csv     the seven dead-company probe results (the critical deliverable)
  provenance.md               source, as-of date, coverage stats, bias documentation
  FORMAT.md                   this file
  .gitignore                  excludes prices/US/*.csv (bulk data) from git
```

## Symbol directory files (`nasdaqlisted.txt`, `otherlisted.txt`)

- Source: `ftp://ftp.nasdaqtrader.com/SymbolDirectory/{nasdaqlisted,otherlisted}.txt`
  (HTTPS mirror `https://ftp.nasdaqtrader.com/dynamic/SymDir/...` timed out from
  this environment; plain `ftp://` worked).
- Pipe-delimited (`|`), CRLF line endings, one header row, one data row per listed
  instrument (stocks, ETFs, warrants, rights, units, preferreds — everything NASDAQ
  Trader tracks, not just common stock).
- `nasdaqlisted.txt` columns: `Symbol | Security Name | Market Category | Test Issue
  | Financial Status | Round Lot Size | ETF | NextShares`.
- `otherlisted.txt` columns: `ACT Symbol | Security Name | Exchange | CQS Symbol |
  ETF | Round Lot Size | Test Issue | NASDAQ Symbol`.
- Both files may have a trailing "File Creation Time..." footer row; `build_universe.py`
  strips it if present.

## Universe filter (`build_universe.py` -> `universe.csv`)

Combines both symbol-directory files and keeps rows where:
- `Test Issue != Y`
- `ETF != Y`
- Security Name does NOT match a regex for warrant/right/unit/preferred/depositary/
  notes/debenture language
- Ticker does NOT end in the Nasdaq suffix convention for non-common issue types
  (`W`=warrant, `R`=rights, `U`=unit, `P`=preferred) when the symbol is 4+ characters

This is a **heuristic**, not a perfect classification. Known gaps (report honestly,
do not silently claim a clean universe):
- SPAC "Acquisition Corp." ordinary/Class A shares pass the filter (they are
  legally common stock, but are shell companies, not operating businesses) —
  not excluded because there is no clean automatable signal for "is a SPAC" in
  this file.
- Preferred shares that don't contain "Preferred" in the name and don't use the
  `P` ticker suffix (e.g. NYSE-style `TICKER$D` share-class/preferred symbols)
  may slip through or, conversely, cause a 404 at fetch time (Yahoo doesn't
  recognize the raw `$`-suffixed NASDAQ symbol) — these show up as `status=no_column`
  or a 404 in `fetch_log.csv` and are excluded from the delivered CSVs by omission,
  not by deliberate design.
- Combined raw rows before filtering: 12,964. After filtering: see `provenance.md`
  for the exact count from this run.

## Price files (`prices/US/<TICKER>.csv`)

One CSV per ticker. Filename is the NASDAQ Trader `Symbol`/`ACT Symbol` with `.`
replaced by nothing changed in the filename itself (share-class dots like `BRK.B`
are converted to Yahoo's `-` form, e.g. `BRK-B`, only for the purpose of querying
Yahoo — **the file on disk is named after the Yahoo/query symbol, not always the
original NASDAQ Trader symbol**; check `fetch_log.csv`'s `symbol` column, which
records the original NASDAQ Trader symbol used to drive the fetch, if you need to
join back to `universe.csv`).

Columns (header row, comma-delimited):

```
Date,Open,High,Low,Close,Adj Close,Volume,Dividends,Stock Splits
```

- `Date`: `YYYY-MM-DD`, one row per US trading day. (Yahoo's raw timestamp is
  timezone-aware, e.g. `2026-07-06 00:00:00-04:00`; the fetch script writes it
  with `date_format="%Y-%m-%d"`, dropping the intraday time/timezone component,
  which is irrelevant for daily bars.)
- `Open, High, Low, Close`: **unadjusted** (raw, as-traded) prices in USD.
  `Close` is NOT split-adjusted and NOT dividend-adjusted.
- `Adj Close`: Yahoo's split-**and**-dividend-adjusted close. This is Yahoo's
  standard total-return proxy series — **this is the column the momentum
  reconstruction should use** to be comparable to Ken French's methodology,
  which uses total returns including reinvested dividends (approximately; French
  actually uses CRSP total returns, which handle delisting returns specially —
  see caveats in `provenance.md`).
  IMPORTANT: `Adj Close` is a real (non-integer) price index, not a return — the
  pipeline must compute returns as `Adj Close[t]/Adj Close[t-1] - 1` (or the log
  equivalent), it does not need `Dividends`/`Stock Splits` directly once it uses
  `Adj Close`.
- `Volume`: shares traded that day (raw, un-split-adjusted units as reported by
  Yahoo for that day, i.e. already reflects the share count in effect on that day
  — NOT split-adjusted like `Adj Close` is).
- `Dividends`: cash dividend per share paid **on that date** (0.0 on non-ex-dividend
  days). This is provided for transparency/auditability of the `Adj Close`
  adjustment; the pipeline should not need to re-derive `Adj Close` from this column.
- `Stock Splits`: split ratio applied **on that date** (e.g. `4.0` for a 4-for-1
  split, `0.0` on days with no split). Same transparency note as `Dividends`.

**Measured total-return gap** (why this distinction matters, done as a spot-check,
not exhaustively): for Coca-Cola (`KO`) over 2016-07-08 to 2026-07-06 (10 years),
a split-adjusted-but-dividend-EXCLUDED price series returned 82.8% cumulative
(6.22%/yr CAGR) vs. Yahoo's `Adj Close` (split+dividend) total return of 149.8%
cumulative (9.59%/yr CAGR) — a **3.37 percentage-point/year** gap attributable to
reinvested dividends, consistent with KO's historical ~3% dividend yield. Using
raw `Close` (not even split-adjusted) instead of `Adj Close` would understate
momentum-relevant returns by both the dividend yield AND introduce spurious
"crashes" at every historical stock split — do not use raw `Close` for return
computation.

## Missing data / failures

`fetch_log.csv` records, per attempted ticker: `status` (`ok`/`empty`/`no_column`/
`batch_error`), `detail` (error text if any), `rows`, `first_date`, `last_date`.
Tickers with `status != ok` have **no file** written under `prices/US/` — do not
assume every row of `universe.csv` has a corresponding price CSV; join against
`fetch_log.csv` to know what actually landed. Common failure reasons observed:
recently-IPO'd tickers where Yahoo restricts `period=max` to `1d`/`5d` (SPAC/rights
tickers still in a pre-listing or unit-separation window), and `$`-suffixed
preferred-share symbols that Yahoo's API doesn't resolve.

## Market cap / shares outstanding

Yahoo Finance (`Ticker.get_info()["sharesOutstanding"]` / `["marketCap"]`) only
exposes a **current, single-point-in-time** shares-outstanding figure — there is
no free historical shares-outstanding time series available from this source.
**Applying today's shares outstanding to historical prices to build a historical
market-cap series is look-ahead bias** (a company's share count changes over time
via buybacks, secondary offerings, splits, etc.) — this project has NOT built
such a series; if the pipeline wants value weights, it must either (a) accept and
document this look-ahead as a deliberate, named simplification, or (b) find
another free historical shares-outstanding source (none identified as of this
acquisition pass — SEC EDGAR XBRL facts API could in principle supply historical
share counts per filing, but was not pursued in this pass; flagged as follow-up,
not fabricated).

## Adjustment method summary (for the pipeline builder)

| Column | Split-adjusted? | Dividend-adjusted? | Use for momentum returns? |
|---|---|---|---|
| `Open/High/Low/Close` | No | No | No — will show fake jumps at splits |
| `Adj Close` | Yes | Yes (total return) | **Yes** |
| `Volume` | No (as-traded that day) | n/a | only if needed for liquidity filters |

## Reproducing this data

Run, from `data/raw/underlying/`:
```
pip install yfinance pandas   # tested: yfinance 1.5.1, pandas 3.0.3
python3 build_universe.py     # rebuilds universe.csv from the symbol directory files
python3 fetch_prices.py       # refetches all prices; will overwrite prices/US/*.csv
```
Re-running will NOT reproduce byte-identical data: Yahoo Finance is a live feed
(French's files are dated vintage snapshots; Yahoo's aren't), and its own
historical data is also subject to revision (e.g. corrected dividend/split
records). Treat re-downloads as a new vintage, not a checksum-verifiable
re-fetch — this is a materially different reproducibility guarantee than the
Ken French files in `data/raw/`, and should be called out as such wherever this
data is used.

## Addendum (2026-07-07, added by the pipeline-builder agent during gate-2
remediation): a shared vendor/Yahoo backfill start date, not real listing dates

Confirmed directly against `fetch_log.csv`: **200 of the 5,009 successfully
fetched tickers share the identical `first_date` value `1980-03-17`**, including
well-known, decades-older or newer household names with no plausible reason to
share a real IPO/listing date -- `BRK.A` (Berkshire Hathaway), `ADP` (Automatic
Data Processing), and `AMD` (Advanced Micro Devices) are all in this group,
alongside `AAME`, `ACNT`, `ADI`, `AGYS`, `AMAT`, `ATRO`, `BRID`, `BSET`, `BSIN`,
`CBSH`, `CINF`, `CMCSA`, `CMTL`, `CSWC`, `EML`, `ESCA`, `FELE`, `FLXS`, and 182
more.

This is a **Yahoo/vendor backfill cutoff** -- the date some batch process's
historical-data backfill window happens to start from for these 200 symbols --
not 200 unrelated companies coincidentally going public on the same day. Do not
treat any ticker's `first_date` in `fetch_log.csv` as a real listing/IPO date
without cross-checking it isn't part of this (or a similar) shared-date cluster;
`(ok["first_date"].value_counts())` surfaces it in one line.

**Downstream consequence, confirmed**: `factors/momentum_underlying.py`'s
eligible-stock count (12 months of prior-return history required before a ticker
is usable) jumps from 173 to 383 stocks in a single month (198104) rather than
growing smoothly, because this entire 200-ticker batch becomes eligible
simultaneously, ~13 months after their shared fabricated start date. Anyone using
an eligible-count threshold to pick a "when does coverage become usable" cutoff
(see `checks/gate2_divergence.py`'s `MIN_ELIGIBLE_FOR_START` rule) should know
that specific date is shaped by this artifact, not by an organic improvement in
market coverage. See `notes/2026-07-07-vendor-backfill-start-date.md` in the main
project for the full analysis.
