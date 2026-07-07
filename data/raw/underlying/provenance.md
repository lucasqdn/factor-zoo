# data/raw/underlying/ — provenance

## Source

**Yahoo Finance**, accessed via the `yfinance` Python package (v1.5.1), not Stooq.

Stooq (`stooq.com/db/h/` bulk zip and `stooq.com/q/d/l/` per-ticker CSV) was the
task's preferred source but is now gated behind a client-side JavaScript
proof-of-work anti-bot challenge on every request (confirmed via direct `curl`
against both endpoints — both return an HTML/JS challenge page, not data, for a
live ticker AAPL and a dead ticker LEH alike). Solving that challenge
programmatically would be circumventing a deliberate anti-automation control;
this was treated as out of scope under "no terms-violating scraping" and the
task's own documented fallback (NASDAQ Trader symbol directory + a free
per-ticker fetch) was used instead.

Universe list source: NASDAQ Trader Symbol Directory,
`ftp://ftp.nasdaqtrader.com/SymbolDirectory/{nasdaqlisted,otherlisted}.txt`
(the HTTPS mirror timed out from this environment; plain FTP worked).

## As-of date

2026-07-06 (matches the session date). Unlike the Ken French files (dated,
static vintages), Yahoo Finance is a **live feed** — the "as-of" date describes
when this snapshot was pulled, not a stable release version. A re-run of
`fetch_prices.py` on a later date will pull different (more current, and
possibly revised historical) data, not a byte-identical copy.

## Universe construction and size

- NASDAQ Trader symbol directory raw rows: 5,544 (`nasdaqlisted.txt`) + 7,420
  (`otherlisted.txt`) = 12,964 combined listed instruments (all types: common
  stock, ETF, warrant, right, unit, preferred, test issues).
- After filtering to plausible common stock (excludes ETF flag, test issues,
  warrant/right/unit/preferred by name and ticker-suffix heuristics — see
  `FORMAT.md` for the exact rule and its known gaps, e.g. SPAC shells are not
  excluded): **5,209 tickers** (`universe.csv`).

## Coverage stats (fetch results) — measured

- Universe attempted: **5,209** tickers (`universe.csv`).
- Successfully fetched (`status=ok`, CSV written): **5,009 tickers (96.2%)**.
- Failed / empty (`status=empty`): **200 tickers (3.8%)**.
- Total on-disk size of `prices/US/*.csv`: **~2.2 GB** (metadata files —
  `universe.csv`, `fetch_log.csv`, symbol directories, scripts, this file — total
  ~1.5 MB combined, negligible by comparison).
- History depth distribution (of the 5,009 fetched tickers, measured from each
  ticker's earliest available `Date` row):
  - first trading day before 1990-01-01: **704 tickers (14.1%)**
  - first trading day before 2000-01-01: **1,445 tickers (28.8%)**
  - first trading day before 2010-01-01: **2,160 tickers (43.1%)**
  - first trading day before 2020-01-01: **3,273 tickers (65.3%)**
  - earliest first-date in the whole dataset: **1962-01-02**
  - most recent first-date in the whole dataset: **2026-07-06** (i.e. some
    tickers only have a handful of rows — brand-new listings)

Run via `python3 coverage_stats.py` against `fetch_log.csv`; reproducible.

## Two-pass fetch process and the rate-limiting story (important caveat)

The first `fetch_prices.py` pass (500-ticker threaded batches) hit Yahoo's rate
limiter partway through: batches print `YFRateLimitError('Too Many Requests.
Rate limited. Try after a while.')` for individual tickers inside an otherwise-
successful batch call (yfinance swallows the per-ticker failure rather than
raising, so the batch "succeeds" but the affected tickers come back with zero
rows). That first pass alone produced 3,887 ok / 1,322 empty.

A second, slower pass (`retry_empty.py`, 40-ticker batches with a 3s inter-batch
sleep) was run against only the 1,322 empty tickers and recovered **1,122** of
them (confirming they were rate-limit casualties, not genuinely missing —
recovered tickers include obvious, uncontroversial blue chips like BAC, GE, GS,
IBM, HD, DIS, DELL that clearly have decades of Yahoo Finance history).

**The remaining 200 empty tickers are very likely still rate-limit artifacts,
not confirmed genuine gaps.** Direct evidence: immediately after the retry pass
finished, a single, isolated `yf.Ticker("BAC").history(...)` call (BAC was still
in the empty list at that point) raised `YFRateLimitError` again — i.e. the
IP-level rate limit/cooldown was still active even for a lone request, separate
from any batching effect. Hammering the API with a third retry pass while still
inside that cooldown would likely fail again and risks tipping from "free,
polite use" into "aggressive automated access" — this agent stopped at that
point rather than continuing to retry. **A future re-run of
`retry_empty.py`, after Yahoo's rate-limit cooldown has lapsed (untested how
long that is — try waiting at least 10-15 minutes, possibly longer), would
likely recover most or all of the remaining 200.** Do not treat the 200 as a
confirmed-absent list the way the survivorship-probe tickers are confirmed
absent below — they are a "retry backlog," not a measured gap.

Other, non-rate-limit failure modes observed in `fetch_log.csv` (real, not
rate-limit related):
- **Recently listed / restricted-history tickers**: some symbols (mostly
  SPAC-unit/rights/warrant-adjacent tickers that slipped past the universe
  filter, e.g. `GUAC`, `IDAC`) only support `period` in `{1d, 5d}` from Yahoo,
  not `max` — logged with that literal error message.
- **Unresolvable symbols**: NASDAQ Trader's `$`-suffixed preferred/depositary
  share tickers (e.g. `AHL$D`, `DBRG$I`, `GS$D`, `BAC$L`) are not recognized by
  Yahoo's API under that literal symbol and 404 or return "no timezone found" —
  these slipped past the name/suffix filter (their `Security Name` doesn't
  always say "Preferred") and simply produce no output file regardless of rate
  limiting.

## Survivorship probe (the critical measurement)

See `survivorship_probe.csv` for the full machine-readable table. Summary:

| Company | Original ticker | Post-bankruptcy/OTC ticker | Result |
|---|---|---|---|
| Lehman Brothers | LEH | LEHMQ | **ABSENT** (0 rows, both) |
| Enron | ENE | ENRNQ (also tried ENRN) | **ABSENT** (0 rows, all three) |
| Worldcom | WCOM | WCOEQ | **ABSENT** (0 rows, both) |
| Bear Stearns | BSC | — | **ABSENT** (0 rows) |
| Washington Mutual | WM | WAMUQ | **WAMUQ ABSENT** (0 rows). `WM` is NOT absent but is a **ticker collision**: it currently and continuously (1988-2026, 9,579 rows) resolves to Waste Management, Inc., an unrelated company — confirmed via `yfinance`'s `info.longName`. Treat WaMu as absent; a naive symbol join on `WM` would silently splice in the wrong company's history. |
| Circuit City | CC | CCTYQ | **CCTYQ ABSENT** (0 rows). `CC` is a **ticker collision**: resolves to The Chemours Company (a 2015 DuPont spinoff, first trade 2015-06-19), not Circuit City (delisted 2009). |
| Sears Holdings | SHLD | SHLDQ | **SHLDQ ABSENT** (0 rows). `SHLD` is a **ticker collision**: resolves to the Global X Defense Tech ETF (an ETF, first trade 2023-09-14), not Sears Holdings (delisted/bankrupt 2018). |

**Verdict: survivorship bias confirmed.** Every genuinely dead-company ticker
tested — including the unambiguous post-bankruptcy OTC symbols that can't be
confused with a reused live ticker (LEHMQ, ENRNQ, WCOEQ, BSC, WAMUQ, CCTYQ,
SHLDQ) — returns zero rows from Yahoo Finance, both under `period=max` and under
an explicit date window bounded to the company's known active trading period.
Yahoo Finance's free tier does not carry data for companies that no longer
exist/trade, which is exactly the mechanism that produces survivorship bias:
any factor built from this universe over-samples "the stocks that turned out to
still be listed today" and will overstate historical returns relative to a
point-in-time-correct universe (this is expected to be a named, quantifiable
divergence source vs. the CRSP-based French numbers in phase 2's attribution).

The three ticker collisions (WM, CC, SHLD) are a secondary, sharper finding:
they demonstrate that a symbol-based join is actively dangerous here, not just
incomplete — it can silently attribute a live, unrelated company's 30+ year
return history to a dead company's ticker. Any pipeline code that joins momentum
portfolio construction to this raw data by ticker symbol alone must first
subtract out or flag known reused tickers, not just missing ones.

## Market cap / shares outstanding (best effort)

Yahoo Finance exposes `sharesOutstanding` and `marketCap` only as a **current**
point value via `Ticker.get_info()` (spot-checked AAPL/JPM/KO — all return a
single current figure with no history). There is no free historical
shares-outstanding time series available from this source. **Applying today's
shares count to historical prices to build historical market-cap weights is a
look-ahead bias** and was NOT done here; if value-weighting is needed downstream,
this must be either explicitly simplified-and-documented (e.g. "we use current
shares outstanding as a constant, which is look-ahead, and we quantify the
resulting bias") or sourced elsewhere (SEC EDGAR XBRL company-facts API is a
plausible free historical source for shares outstanding, not pursued in this
acquisition pass — flagged as a follow-up, not fabricated or substituted).

## Adjustment method / total-return caveat

Yahoo's `Adj Close` is split **and** dividend adjusted (a total-return proxy);
raw `Open/High/Low/Close` are unadjusted. Momentum/factor literature (including
Fama-French) uses total returns; using raw `Close` would understate returns by
the dividend yield and introduce artificial jumps at every stock split. Measured
example: Coca-Cola (`KO`), 2016-07-08 to 2026-07-06, split-adjusted-but-ex-dividend
price return 82.8% cumulative vs. `Adj Close` total return 149.8% cumulative — a
3.37-point/year CAGR gap attributable to reinvested dividends. See `FORMAT.md`
for the full methodology of that measurement.

## Known biases (summary, for phase-2 divergence attribution)

1. **Survivorship bias** — confirmed empirically above; dead companies are
   absent from the free source. This will make any bottom-up momentum factor
   built here look better than the CRSP/French-based one, especially in periods
   with concentrated delisting events (2001-02, 2008-09, 2018-20).
2. **Ticker-reuse / collision risk** — confirmed for 3 of 7 probed companies
   (WM, CC, SHLD all now point to unrelated live entities). A symbol-only join
   is not safe without a delisted-ticker exclusion list.
3. **No point-in-time universe membership** — `universe.csv` is today's NASDAQ
   Trader listing, not a historical snapshot of what was listed in, say, 1990 or
   2000; combined with (1), this understates historical universe breadth in
   older periods.
4. **No historical shares outstanding** — value-weighting from this source, if
   attempted, requires either a look-ahead simplification (current shares
   applied to all history) or an unimplemented additional data source (SEC
   EDGAR). Not resolved in this acquisition pass.
5. **Corporate-action / delisting-return handling** — CRSP (which French's data
   is built from) has specific conventions for handling a stock's final return
   at delisting (partial-period returns, delisting payouts, etc.); Yahoo simply
   stops publishing data at delisting with no equivalent final-return convention
   captured here. This is a second-order consequence of (1)/(3), not separately
   measured.
6. **Universe filter is a heuristic, not exact** — SPAC shells pass the common-
   stock filter; some preferred/depositary shares slip through or fail to fetch.
   See `FORMAT.md` for the exact rule and known gaps.
7. **Not a frozen vintage** — re-running the fetch script will not reproduce
   today's exact numbers (unlike Ken French's dated CSV vintages); Yahoo's own
   historical data can also be revised.

## Reproducing / regenerating this dataset

See "Reproducing this data" in `FORMAT.md`.

## Size and git handling

See `.gitignore` in this directory — `prices/US/*.csv` (the bulk per-ticker
price data, measured at **~2.2 GB** for 5,009 tickers) is excluded from git
because of its size, well over the ~200MB guideline. `universe.csv`,
`fetch_log.csv`, `survivorship_probe.csv`, `nasdaqlisted.txt`, `otherlisted.txt`,
`build_universe.py`, `fetch_prices.py`, `retry_empty.py`, `coverage_stats.py`,
`FORMAT.md`, and this `provenance.md` are small (~1.5 MB combined) and intended
to stay tracked in git.

Note also (separate from git-tracking size): the price CSVs themselves store
floats at full double precision (e.g. `0.1283479928970337` rather than a
rounded `0.128348`), inflating file size roughly 2-3x versus a sensibly rounded
format. This was not fixed in this acquisition pass (time-boxed; the files are
gitignored regardless) — a pipeline-stage reprocessing pass could cheaply
shrink this by rounding to ~6 significant digits before any further use.
