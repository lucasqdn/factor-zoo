"""Build a small REAL-ticker monthly-panel fixture for exercising the underlying-data
momentum construction machinery end to end (phase 2, gate 2).

THIS IS A MACHINERY TEST FIXTURE, NOT A RESEARCH DATASET. It pulls ~30 large, liquid,
currently-listed US tickers -- i.e. maximal survivorship bias by construction (every
name here is a long-lived winner that is still trading today). Any momentum-vs-French
comparison run on it will look nothing like the real thing. That is expected and is
exactly the point noted in the phase-2 task: we only need this to prove the
construction code runs, aligns dates correctly, and produces report artifacts -- not
to produce a result anyone should cite.

Data source: Yahoo Finance's public chart JSON endpoint
(`query1.finance.yahoo.com/v8/finance/chart/<TICKER>`), fetched directly with
`requests` (no `yfinance` dependency needed; this is the same endpoint yfinance uses
under the hood). No synthetic or generated prices -- every value here is a real
adjusted-close pulled live for a real ticker.

IMPORTANT caveat, stated loudly because it affects the VW leg of the fixture: this
endpoint does not expose shares outstanding or market cap without an authenticated
session (Yahoo's `quoteSummary`/`v7/finance/quote` endpoints return "Unauthorized:
Invalid Crumb" for anonymous requests -- confirmed by hand before writing this
module). There is therefore no free, anonymous, real-time source of genuine
historical market cap available here. As a stand-in for the machinery test ONLY,
this fixture uses each ticker's own adjusted close PRICE as the `mktcap` column
value. This is a real, unfabricated number (a real traded price) reused as a
proxy -- but it is NOT a market capitalization (no shares-outstanding scaling), so
size buckets and VW weights computed from it in the fixture are meaningless as
research output. They still faithfully exercise the size-sort and value-weighting
CODE PATHS, which is all this fixture is for. Phase 3's real underlying-data build
must not reuse this proxy.

Usage: `uv run python pipeline/fetch_fixture_panel.py` writes
`data/processed/fixture_panel.csv` with columns `ticker,yyyymm,ret,mktcap` matching
the panel contract consumed by `factors/momentum_underlying.py`.
"""

from __future__ import annotations

import datetime as _dt
from pathlib import Path

import pandas as pd
import requests

# 30 real, currently-listed, large-cap US tickers. Chosen only for liquidity/long
# history so the fixture has enough months to exercise a 12-month lookback plus
# several rebalances -- NOT chosen to produce a meaningful momentum result.
FIXTURE_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "JPM", "JNJ", "V",
    "PG", "UNH", "HD", "MA", "DIS", "BAC", "XOM", "CVX", "KO", "PEP",
    "WMT", "MCD", "NKE", "INTC", "CSCO", "ORCL", "IBM", "GE", "CAT", "BA",
]

CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
# NOTE: `range=max&interval=1mo` silently returns Yahoo-coarsened QUARTERLY bars for
# long histories (confirmed by hand: AAPL's `range=max` response has bars spaced 3
# months apart going back to 1984, despite `interval=1mo`). Using a bounded `range`
# (here 15y) keeps true monthly granularity -- confirmed the same request with
# `range=10y&interval=1mo` returns properly monthly-spaced timestamps.
RANGE = "15y"
INTERVAL = "1mo"

HEADERS = {"User-Agent": "Mozilla/5.0 (factor-zoo research fixture fetch)"}


def _fetch_one(ticker: str) -> pd.DataFrame:
    resp = requests.get(
        CHART_URL.format(ticker=ticker),
        params={"range": RANGE, "interval": INTERVAL},
        headers=HEADERS,
        timeout=20,
    )
    resp.raise_for_status()
    payload = resp.json()
    result = payload["chart"]["result"]
    if not result:
        raise ValueError(f"{ticker}: empty chart result (error={payload['chart'].get('error')})")
    r = result[0]
    ts = r["timestamp"]
    adjclose = r["indicators"]["adjclose"][0]["adjclose"]

    dates = [_dt.datetime.fromtimestamp(t, _dt.timezone.utc) for t in ts]
    df = pd.DataFrame({"date": dates, "adjclose": adjclose}).dropna(subset=["adjclose"])
    df["yyyymm"] = df["date"].dt.year * 100 + df["date"].dt.month

    # Drop the final bar if it is the CURRENT (not-yet-closed) calendar month --
    # otherwise its "monthly return" would be a partial-month return, not a true
    # month-over-month return.
    today = _dt.datetime.now(_dt.timezone.utc)
    current_yyyymm = today.year * 100 + today.month
    df = df[df["yyyymm"] != current_yyyymm]

    # One row per yyyymm (Yahoo should already guarantee this at monthly interval,
    # but guard against any duplicate/re-request artifacts).
    df = df.drop_duplicates(subset=["yyyymm"], keep="last").sort_values("yyyymm").reset_index(drop=True)

    # Monthly total return in percent, from adjusted close (adjclose already
    # incorporates dividends/splits, so pct-change of adjclose approximates a total
    # return the same way French's CRSP-based returns are total returns).
    df["ret"] = df["adjclose"].pct_change() * 100.0
    # mktcap PROXY -- see module docstring: this is the real adjusted-close price,
    # NOT a real market capitalization. Kept for the machinery test's size-sort and
    # VW-weighting code paths only.
    df["mktcap"] = df["adjclose"]
    df["ticker"] = ticker

    return df.loc[1:, ["ticker", "yyyymm", "ret", "mktcap"]]  # drop first row (no prior month -> ret is NaN)


def build_fixture_panel(tickers: list[str] = FIXTURE_TICKERS) -> pd.DataFrame:
    frames = []
    failures = []
    for ticker in tickers:
        try:
            frames.append(_fetch_one(ticker))
            print(f"  fetched {ticker}: OK")
        except Exception as exc:  # noqa: BLE001 -- report and continue, don't abort the whole fixture
            failures.append((ticker, str(exc)))
            print(f"  fetched {ticker}: FAILED ({exc})")

    if failures:
        print(f"WARNING: {len(failures)}/{len(tickers)} tickers failed to fetch: {failures}")

    if not frames:
        raise RuntimeError("no tickers fetched successfully; cannot build fixture panel")

    panel = pd.concat(frames, ignore_index=True)
    panel = panel.sort_values(["ticker", "yyyymm"]).reset_index(drop=True)
    return panel


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    out_path = root / "data" / "processed" / "fixture_panel.csv"

    print(f"Fetching {len(FIXTURE_TICKERS)} real tickers from Yahoo Finance (range={RANGE}, interval={INTERVAL})...")
    panel = build_fixture_panel()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(out_path, index=False)

    print()
    print(f"Wrote {out_path}")
    print(f"rows={len(panel)}, tickers={panel['ticker'].nunique()}, "
          f"yyyymm range={panel['yyyymm'].min()}-{panel['yyyymm'].max()}")
    print("MACHINERY TEST FIXTURE -- mktcap column is a price proxy, NOT a real market cap. "
          "See module docstring.")
