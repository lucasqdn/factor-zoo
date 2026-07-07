"""Daily per-ticker CSVs -> monthly panel, for the underlying (Yahoo Finance) stock
data in `data/raw/underlying/prices/US/*.csv` (5,009 files, ~2.2GB combined).

Produces a monthly panel matching the (ticker, yyyymm, ret, size-proxy) contract
consumed by `factors/momentum_underlying.py`:
    ticker          str    NASDAQ Trader symbol (join key into universe.csv / fetch_log.csv)
    yyyymm          int    period key, YYYYMM
    ret             float  monthly total return in PERCENT, from month-end Adj Close
    dollar_volume   float  trailing ~63-trading-day median of Close x Volume, sampled
                           at each month end. This is a SIZE PROXY, named as such --
                           it is dollar trading volume, not market capitalization.
                           No free historical shares-outstanding series exists for
                           this data (see data/raw/underlying/FORMAT.md), so a real
                           mktcap column cannot be built without look-ahead bias.
    n_days          int    count of valid (non-null Adj Close) daily observations
                           inside that ticker-month, for flagging thin/stale months.
    extreme_ret     bool   True if |ret| > 300% for that ticker-month.

## Memory approach

5,009 files x decades of daily rows is not something to load into one DataFrame at
once. This module processes ONE TICKER FILE AT A TIME: read only the four needed raw
columns, collapse immediately to that ticker's monthly rows (a few hundred at most),
discard the daily frame, and only concatenate the small monthly results across
tickers at the end. Peak memory is therefore bounded by one ticker's daily history,
not the whole corpus.

## Data-quality policy (documented, not silent)

- `Adj Close <= 0` or missing is mapped to NaN (not a valid price) before any return
  is computed from it.
- Dollar volume uses RAW `Close` x RAW `Volume` (not `Adj Close`), because it is
  meant to approximate the actual dollars that changed hands that trading day --
  `Adj Close` is a backward-adjusted total-return index, not the price at which
  shares actually traded, and multiplying it by raw share volume would not equal a
  real dollar amount for any date before the most recent split/dividend.
- Extreme monthly returns (`|ret| > 300%`) are COUNTED and LOGGED -- via
  `build_monthly_panel`'s returned `extreme_returns` frame -- and NEVER silently
  dropped. A huge return might be a genuine illiquid-microcap data artifact, but it
  might also be a real corporate event; deciding which is a judgment call for the
  report, not something this module should make unilaterally by deleting the row.
- A ticker-month with fewer than `MIN_DAYS_FLAG` (15) valid daily observations is
  flagged via the `n_days` column (suspect: stale price, trading halt, very sparse
  history) but NOT dropped -- downstream code can filter on `n_days` if it wants a
  stricter panel.
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PRICES_DIR = ROOT / "data" / "raw" / "underlying" / "prices" / "US"
FETCH_LOG_PATH = ROOT / "data" / "raw" / "underlying" / "fetch_log.csv"

MIN_DAYS_FLAG = 15
EXTREME_RET_THRESHOLD = 300.0  # percent
DOLLAR_VOLUME_WINDOW = 63  # trading days, ~1 calendar quarter


def list_ok_tickers(fetch_log_path: Path = FETCH_LOG_PATH) -> list[str]:
    """Tickers with status == 'ok' in fetch_log.csv -- i.e. that actually have a
    price CSV on disk. Do not assume every universe.csv row has a file.

    NOTE: read with pandas' default NA-sentinel list disabled (`keep_default_na=False`,
    `na_values=[""]` instead). A real ticker in this universe is literally `NA`
    (Nano Labs Ltd, Class A Ordinary Shares) -- pandas' default `na_values` includes
    the literal string "NA", so a naive `pd.read_csv(fetch_log_path)` silently turns
    that one real ticker into a NaN, which then breaks a plain string sort/comparison
    (`TypeError: '<' not supported between instances of 'float' and 'str'`) and would
    silently drop that ticker from the universe if the error were swallowed instead
    of raised. Confirmed by hand: row 1771 of fetch_log.csv, symbol "NA", status ok,
    999 rows, matches universe.csv's `NA,Nano Labs Ltd - Class A Ordinary Shares,...`.
    """
    log = pd.read_csv(fetch_log_path, keep_default_na=False, na_values=[""])
    return sorted(log.loc[log["status"] == "ok", "symbol"].astype(str).tolist())


def _load_ticker_daily(path: Path) -> pd.DataFrame:
    df = pd.read_csv(
        path,
        usecols=["Date", "Close", "Adj Close", "Volume"],
        parse_dates=["Date"],
    )
    # Data-quality policy: non-positive or absent Adj Close is not a valid price.
    df["Adj Close"] = df["Adj Close"].where(df["Adj Close"] > 0)
    return df


def _ticker_monthly(df: pd.DataFrame, ticker: str) -> pd.DataFrame:
    df = df.sort_values("Date").reset_index(drop=True)
    df["yyyymm"] = df["Date"].dt.year * 100 + df["Date"].dt.month

    # Dollar volume proxy: raw Close x raw Volume (see module docstring for why raw,
    # not Adj Close), then a trailing ~63-trading-day median, sampled at month end.
    df["dollar_vol_daily"] = df["Close"] * df["Volume"]
    df["dollar_vol_roll"] = (
        df["dollar_vol_daily"].rolling(DOLLAR_VOLUME_WINDOW, min_periods=10).median()
    )

    valid_adj = df.dropna(subset=["Adj Close"])
    if valid_adj.empty:
        return pd.DataFrame(columns=["ticker", "yyyymm", "ret", "dollar_volume", "n_days", "extreme_ret"])

    # Month-end Adj Close: the LAST valid observation in each calendar month.
    monthly_adj = valid_adj.groupby("yyyymm")["Adj Close"].last()
    # n_days: count of valid (non-null Adj Close) daily rows in that ticker-month.
    n_days = valid_adj.groupby("yyyymm").size()
    # dollar_volume: the rolling-median value as of the last trading day of the month
    # (using ALL rows, not just valid-Adj-Close rows, since volume/price can be valid
    # even on a day Adj Close was dropped for a data-quality reason).
    monthly_dollar_vol = df.groupby("yyyymm")["dollar_vol_roll"].last()

    monthly = pd.DataFrame(
        {
            "adj_close": monthly_adj,
            "n_days": n_days,
            "dollar_volume": monthly_dollar_vol,
        }
    ).sort_index()

    monthly["ret"] = monthly["adj_close"].pct_change() * 100.0
    monthly["extreme_ret"] = monthly["ret"].abs() > EXTREME_RET_THRESHOLD
    monthly["ticker"] = ticker

    # First month has no prior month -> ret is NaN by construction; drop it (nothing
    # downstream can use a return-less first observation).
    monthly = monthly.iloc[1:]

    return monthly.reset_index()[["ticker", "yyyymm", "ret", "dollar_volume", "n_days", "extreme_ret"]]


def build_monthly_panel(
    tickers: list[str] | None = None,
    *,
    price_dir: Path = PRICES_DIR,
    verbose_every: int = 500,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Build the monthly panel by processing one ticker file at a time.

    Returns (panel, extreme_returns, meta):
      panel            full monthly panel, all tickers, all data-quality columns kept
      extreme_returns  the subset of panel rows with extreme_ret == True, sorted by
                       |ret| descending, for reporting (never silently dropped from
                       `panel` itself)
      meta             dict of summary counters (n_tickers, n_rows, n_extreme, ...)
    """
    if tickers is None:
        tickers = list_ok_tickers()

    t0 = time.time()
    frames = []
    n_missing_file = 0
    for i, ticker in enumerate(tickers):
        path = price_dir / f"{ticker}.csv"
        if not path.exists():
            n_missing_file += 1
            continue
        daily = _load_ticker_daily(path)
        monthly = _ticker_monthly(daily, ticker)
        if not monthly.empty:
            frames.append(monthly)
        if verbose_every and (i + 1) % verbose_every == 0:
            print(f"  processed {i + 1}/{len(tickers)} tickers ({time.time() - t0:.1f}s elapsed)")

    panel = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(
        columns=["ticker", "yyyymm", "ret", "dollar_volume", "n_days", "extreme_ret"]
    )
    panel = panel.sort_values(["ticker", "yyyymm"]).reset_index(drop=True)

    extreme_returns = (
        panel.loc[panel["extreme_ret"]]
        .assign(abs_ret=lambda d: d["ret"].abs())
        .sort_values("abs_ret", ascending=False)
        .drop(columns=["abs_ret"])
        .reset_index(drop=True)
    )

    thin_months = panel.loc[panel["n_days"] < MIN_DAYS_FLAG]

    meta = {
        "n_tickers_requested": len(tickers),
        "n_tickers_missing_file": n_missing_file,
        "n_tickers_with_data": panel["ticker"].nunique(),
        "n_rows": len(panel),
        "n_extreme_returns": int(panel["extreme_ret"].sum()),
        "n_thin_months": len(thin_months),
        "yyyymm_min": int(panel["yyyymm"].min()) if len(panel) else None,
        "yyyymm_max": int(panel["yyyymm"].max()) if len(panel) else None,
        "elapsed_seconds": time.time() - t0,
    }
    return panel, extreme_returns, meta


CACHE_PATH_PARQUET = ROOT / "data" / "processed" / "underlying_monthly.parquet"
CACHE_PATH_CSV_GZ = ROOT / "data" / "processed" / "underlying_monthly.csv.gz"


def load_or_build_panel(*, force_rebuild: bool = False) -> pd.DataFrame:
    """Load the cached monthly panel if present, else build it and cache it."""
    if not force_rebuild and CACHE_PATH_PARQUET.exists():
        return pd.read_parquet(CACHE_PATH_PARQUET)
    if not force_rebuild and CACHE_PATH_CSV_GZ.exists():
        return pd.read_csv(CACHE_PATH_CSV_GZ)

    panel, extreme_returns, meta = build_monthly_panel()
    CACHE_PATH_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(CACHE_PATH_PARQUET, index=False)
    return panel


if __name__ == "__main__":
    print(f"Building monthly panel from {PRICES_DIR} ...")
    tickers = list_ok_tickers()
    print(f"{len(tickers)} tickers with status=ok in fetch_log.csv")

    panel, extreme_returns, meta = build_monthly_panel(tickers)

    print()
    print("=== build_monthly_panel summary ===")
    for k, v in meta.items():
        print(f"{k}: {v}")

    print()
    print(f"Extreme returns (|ret| > {EXTREME_RET_THRESHOLD}%): {len(extreme_returns)}")
    print("Worst 10 by |ret|:")
    print(extreme_returns.head(10).to_string(index=False))

    CACHE_PATH_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(CACHE_PATH_PARQUET, index=False)
    size_mb = CACHE_PATH_PARQUET.stat().st_size / 1e6
    print()
    print(f"Wrote {CACHE_PATH_PARQUET} ({size_mb:.1f} MB)")

    extreme_path = ROOT / "data" / "processed" / "underlying_extreme_returns.csv"
    extreme_returns.to_csv(extreme_path, index=False)
    print(f"Wrote {extreme_path} ({len(extreme_returns)} rows)")
