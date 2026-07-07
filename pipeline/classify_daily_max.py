"""Extends `pipeline/classify_extremes.py`'s artifact-detection signature to the
DAILY level, specifically for the MAX (lottery effect) factor.

## Why the monthly classifier alone is not enough for MAX

`data/processed/underlying_extreme_classified.csv` classifies ticker-MONTHS whose
endpoint-to-endpoint monthly return exceeds 300%. But `max_daily_ret` (see
`pipeline/max_daily.py`) can be dominated by a single-day spike that FULLY REVERTS
before month-end -- such a month's monthly return (computed from month-start and
month-end prices only) can look completely ordinary even though one day inside it
was a 400x adjustment-factor artifact. Measured directly: of the 435 ticker-months
with `max_daily_ret > 300%`, only 108 (25%) are already covered by the monthly
artifact classifier; **327 (75%) are NOT** -- confirmed by cross-referencing
`underlying_max_daily.parquet` against `underlying_extreme_classified.csv` by hand
before writing this module.

## The extension: the same adjustment-divergence signature, applied per DAY

`classify_extremes.py`'s strongest, most general signature (added there specifically
because it catches large/liquid names the other signatures miss, e.g. TDS -- see
`notes/2026-07-07-adjustment-factor-corruption.md`) is: compare the raw Close ratio
to the Adj Close ratio across the same two days. If Adj Close jumps far more (or
less) than raw Close, the "return" lives in a bad backward-adjustment factor, not a
real trade. This module applies EXACTLY that test, at the single-day level, to each
of the 435 ticker-months flagged by `pipeline/max_daily.py` (bounded work: 435 file
reads, not a rescan of the whole 5,009-ticker corpus):

1. Find the specific day within the flagged ticker-month that produced the max
   return.
2. Compute that day's raw Close ratio (Close[day] / Close[day-1]).
3. If the Adj Close ratio and raw Close ratio disagree by more than
   `ADJUSTMENT_DIVERGENCE_THRESHOLD` (2x, same threshold as the monthly classifier),
   classify DAILY_ADJUSTMENT_ARTIFACT -- the spike lives in the adjustment math, not
   a real trade, and `max_daily_ret` for that ticker-month should not be trusted.
4. Otherwise: real Close movement on that specific day (whether or not the broader
   REASON for it is known) -- classified REAL_OR_UNVERIFIED. This is NOT a claim
   that every such day is a genuine, economically-meaningful lottery event (some
   could still be a real corporate action recorded correctly, a data glitch outside
   the adjustment-factor pattern, or similar) -- it means the one specific signature
   this module checks for did not fire. `factors/max_effect.py` treats these as
   legitimate signal (consistent with MAX's entire premise: it is SUPPOSED to
   capture genuine, extreme, lottery-like single-day moves).

Output: `data/processed/underlying_max_daily_classified.csv`, one row per flagged
(ticker, yyyymm), with the signature values and verdict, so the classification is
auditable.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PRICES_DIR = ROOT / "data" / "raw" / "underlying" / "prices" / "US"
MAX_DAILY_PATH = ROOT / "data" / "processed" / "underlying_max_daily.parquet"
CLASSIFIED_MONTHLY_PATH = ROOT / "data" / "processed" / "underlying_extreme_classified.csv"
OUT_PATH = ROOT / "data" / "processed" / "underlying_max_daily_classified.csv"

EXTREME_DAILY_THRESHOLD = 300.0  # percent, same round-number choice as the monthly threshold
ADJUSTMENT_DIVERGENCE_THRESHOLD = 2.0  # same threshold as classify_extremes.py


def classify_one_day(ticker: str, yyyymm: int) -> dict:
    path = PRICES_DIR / f"{ticker}.csv"
    if not path.exists():
        return {"ticker": ticker, "yyyymm": yyyymm, "verdict": "unknown", "reason": "price_file_missing"}

    daily = pd.read_csv(path, usecols=["Date", "Close", "Adj Close"], parse_dates=["Date"])
    daily = daily.sort_values("Date").reset_index(drop=True)
    daily["Adj Close"] = daily["Adj Close"].where(daily["Adj Close"] > 0)
    daily["yyyymm"] = daily["Date"].dt.year * 100 + daily["Date"].dt.month

    valid = daily.dropna(subset=["Adj Close"]).reset_index(drop=True)
    valid["adj_ret"] = valid["Adj Close"].pct_change() * 100.0
    valid["close_ret"] = valid["Close"].pct_change() * 100.0

    month_rows = valid[valid["yyyymm"] == yyyymm]
    if month_rows.empty or month_rows["adj_ret"].isna().all():
        return {"ticker": ticker, "yyyymm": yyyymm, "verdict": "unknown", "reason": "no_valid_days_in_month"}

    peak_idx = month_rows["adj_ret"].idxmax()
    adj_ret = float(valid.loc[peak_idx, "adj_ret"])
    close_ret = float(valid.loc[peak_idx, "close_ret"])
    peak_date = valid.loc[peak_idx, "Date"]

    adj_ratio = 1 + adj_ret / 100.0
    close_ratio = 1 + close_ret / 100.0
    if close_ratio != 0 and not np.isnan(close_ratio):
        divergence = max(abs(adj_ratio / close_ratio), abs(close_ratio / adj_ratio))
    else:
        divergence = float("inf")

    if divergence > ADJUSTMENT_DIVERGENCE_THRESHOLD:
        verdict, reason = "artifact", "daily_adjustment_divergence"
    else:
        verdict, reason = "real_or_unverified", "close_ret_matches_adj_ret"

    return {
        "ticker": ticker,
        "yyyymm": yyyymm,
        "peak_date": str(peak_date.date()),
        "max_daily_adj_ret": adj_ret,
        "same_day_close_ret": close_ret,
        "divergence": divergence,
        "verdict": verdict,
        "reason": reason,
    }


def classify_all(extreme_daily: pd.DataFrame) -> pd.DataFrame:
    rows = [classify_one_day(row["ticker"], int(row["yyyymm"])) for _, row in extreme_daily.iterrows()]
    return pd.DataFrame(rows)


if __name__ == "__main__":
    max_daily = pd.read_parquet(MAX_DAILY_PATH)
    extreme_daily = max_daily[max_daily["max_daily_ret"] > EXTREME_DAILY_THRESHOLD].copy()
    print(f"Ticker-months with max_daily_ret > {EXTREME_DAILY_THRESHOLD}%: {len(extreme_daily)}")

    monthly_classified = pd.read_csv(CLASSIFIED_MONTHLY_PATH)
    monthly_artifact_keys = set(
        zip(
            monthly_classified.loc[monthly_classified["verdict"] == "artifact", "ticker"],
            monthly_classified.loc[monthly_classified["verdict"] == "artifact", "yyyymm"],
        )
    )
    extreme_daily["already_covered_by_monthly_classifier"] = extreme_daily.apply(
        lambda r: (r["ticker"], r["yyyymm"]) in monthly_artifact_keys, axis=1
    )
    n_covered = int(extreme_daily["already_covered_by_monthly_classifier"].sum())
    print(f"Already covered by the monthly artifact classifier: {n_covered}")
    print(f"NOT covered (this module's target): {len(extreme_daily) - n_covered}")

    print("Classifying all flagged ticker-months (daily adjustment-divergence signature)...")
    classified = classify_all(extreme_daily)
    classified = classified.merge(
        extreme_daily[["ticker", "yyyymm", "already_covered_by_monthly_classifier"]], on=["ticker", "yyyymm"], how="left"
    )

    print(classified["verdict"].value_counts())
    print()
    print("Among rows NOT already covered by the monthly classifier:")
    residual = classified[~classified["already_covered_by_monthly_classifier"]]
    print(residual["verdict"].value_counts())

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    classified.to_csv(OUT_PATH, index=False)
    print(f"Wrote {OUT_PATH}")
