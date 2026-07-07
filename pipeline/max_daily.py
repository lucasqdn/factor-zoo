"""Daily per-ticker CSVs -> max-daily-return-per-month panel, for the MAX (lottery
demand) effect (Bali, Cakici & Whitelaw 2011): the signal is the MAXIMUM single-day
return realized by a stock within a calendar month.

Produces `data/processed/underlying_max_daily.parquet`, a sibling to
`underlying_monthly.parquet`, with columns:
    ticker          str
    yyyymm          int    period key, YYYYMM
    max_daily_ret   float  the largest single-day return (percent) among that
                           ticker's valid trading days THAT FALL WITHIN this
                           calendar month (a day's return is assigned to the month
                           CONTAINING that day, not the day before it)
    n_valid_days    int    count of valid (non-null Adj Close, computable return)
                           daily observations inside that ticker-month -- for
                           flagging thin months, same spirit as
                           `pipeline/underlying.py`'s `n_days`

This is a RAW, UNFILTERED measurement -- exactly like `pipeline/underlying.py`'s
monthly panel, artifact exclusion is NOT applied here. It is applied downstream, at
the point of use, by `factors/max_effect.py` cross-referencing
`data/processed/underlying_extreme_classified.csv` (see that module's docstring for
exactly how and why).

## Memory approach

Same as `pipeline/underlying.py`: one ticker's daily file at a time, never the
whole 2.2GB corpus in memory at once.
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PRICES_DIR = ROOT / "data" / "raw" / "underlying" / "prices" / "US"
FETCH_LOG_PATH = ROOT / "data" / "raw" / "underlying" / "fetch_log.csv"
OUT_PATH = ROOT / "data" / "processed" / "underlying_max_daily.parquet"


def list_ok_tickers(fetch_log_path: Path = FETCH_LOG_PATH) -> list[str]:
    """Same NA-sentinel-safe read as `pipeline/underlying.py::list_ok_tickers` --
    the ticker `NA` (Nano Labs Ltd) is a real symbol pandas would otherwise treat
    as missing."""
    log = pd.read_csv(fetch_log_path, keep_default_na=False, na_values=[""])
    return sorted(log.loc[log["status"] == "ok", "symbol"].astype(str).tolist())


def _ticker_max_daily(path: Path, ticker: str) -> pd.DataFrame:
    daily = pd.read_csv(path, usecols=["Date", "Adj Close"], parse_dates=["Date"])
    daily = daily.sort_values("Date").reset_index(drop=True)
    daily["Adj Close"] = daily["Adj Close"].where(daily["Adj Close"] > 0)

    valid = daily.dropna(subset=["Adj Close"]).reset_index(drop=True)
    if len(valid) < 2:
        return pd.DataFrame(columns=["ticker", "yyyymm", "max_daily_ret", "n_valid_days"])

    # Day i's return uses valid[i]/valid[i-1] - 1 (i.e. skips over any invalid days
    # in between using the nearest prior VALID price, same convention as monthly
    # returns in pipeline/underlying.py). Assigned to day i's OWN calendar month
    # (the day the return was realized), not the day before.
    daily_ret = valid["Adj Close"].pct_change() * 100.0
    yyyymm = valid["Date"].dt.year * 100 + valid["Date"].dt.month

    df = pd.DataFrame({"yyyymm": yyyymm, "daily_ret": daily_ret}).iloc[1:]  # first row has no return
    grouped = df.groupby("yyyymm")["daily_ret"].agg(max_daily_ret="max", n_valid_days="count").reset_index()
    grouped["ticker"] = ticker
    return grouped[["ticker", "yyyymm", "max_daily_ret", "n_valid_days"]]


def build_max_daily_panel(tickers: list[str] | None = None, *, price_dir: Path = PRICES_DIR, verbose_every: int = 500) -> pd.DataFrame:
    if tickers is None:
        tickers = list_ok_tickers()

    t0 = time.time()
    frames = []
    for i, ticker in enumerate(tickers):
        path = price_dir / f"{ticker}.csv"
        if not path.exists():
            continue
        result = _ticker_max_daily(path, ticker)
        if not result.empty:
            frames.append(result)
        if verbose_every and (i + 1) % verbose_every == 0:
            print(f"  processed {i + 1}/{len(tickers)} tickers ({time.time() - t0:.1f}s elapsed)")

    panel = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["ticker", "yyyymm", "max_daily_ret", "n_valid_days"])
    panel["yyyymm"] = panel["yyyymm"].astype(int)
    return panel.sort_values(["ticker", "yyyymm"]).reset_index(drop=True)


if __name__ == "__main__":
    print(f"Building max-daily-return panel from {PRICES_DIR} ...")
    tickers = list_ok_tickers()
    print(f"{len(tickers)} tickers with status=ok in fetch_log.csv")

    panel = build_max_daily_panel(tickers)

    print()
    print(f"Rows: {len(panel)}, tickers: {panel['ticker'].nunique()}, "
          f"yyyymm range {panel['yyyymm'].min()}-{panel['yyyymm'].max()}")
    print(f"max_daily_ret distribution: min={panel['max_daily_ret'].min():.2f}, "
          f"median={panel['max_daily_ret'].median():.2f}, max={panel['max_daily_ret'].max():.2f}")
    n_extreme = int((panel["max_daily_ret"] > 300).sum())
    print(f"Ticker-months with max_daily_ret > 300% (diagnostic only, not excluded here): {n_extreme}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(OUT_PATH, index=False)
    size_mb = OUT_PATH.stat().st_size / 1e6
    print(f"Wrote {OUT_PATH} ({size_mb:.1f} MB)")
