"""Signature-based classification of the 442 extreme (|ret| > 300%) ticker-months
flagged by `pipeline/underlying.py`, replacing the earlier magnitude-threshold
exclusion (see `notes/2026-07-07-magnitude-threshold-trap.md` for why a blanket
>300% cut is wrong: a forensic audit found 9 of the worst 10 by magnitude ARE data
artifacts, but a 12-row sample of the 300-500% band was ~75% REAL, volume-confirmed
moves, e.g. REGN 200002's real biotech-bubble rally; a >1000%-only cut recovers
almost all of the correlation the >300% cut did, at a fraction of the deletions).

This module inspects, for EACH of the 442 flagged rows only (bounded work -- it
does NOT rescan the full 5,009-ticker panel), that ticker's own raw daily CSV and
classifies the row ARTIFACT or REAL using two signature tests:

  (a) single-day dominant-jump signature: the month's return is dominated by a
      SINGLE trading day's price ratio > 5x, that day's jump is not adequately
      explained by a recorded Stock Split, AND EITHER the trading history right
      before the jump was at-or-near-zero volume OR the pre-jump price was in
      sub-$0.25 penny territory. Real, liquid, single-day repricings compound over
      MANY trading days with rising volume (see REGN 200002 and BRTX 202008 below),
      not as one overnight step function out of penny/dead territory with no
      logged split.
  (b) stale/halted signature: the ENTIRE calendar month immediately before the
      flagged month has zero trading volume on every single day -- the "return" is
      Yahoo re-marking a frozen quote, not a real market move.

## Calibration set used to design/verify this classifier (all independently
## inspected by hand before writing the code, not asserted from the coordinator's
## summary alone)

ARTIFACT (single-day jump, no adequate split, penny pre-jump price):
  PPCB 202501 (0.010 -> 625.00, ratio 62,500x, a `Stock Splits=0.5` IS recorded that
    day but does not remotely explain a 62,500x move -- see the effective-ratio note
    below), LICN 202503 (0.038 -> 5.80, ratio ~153x, no split recorded), MI 202605
    (0.196 -> 18.90, ratio ~96x, no split recorded).
ARTIFACT (single-day jump, no split, penny pre-jump price, in-history ticker reuse
  -- see notes/2026-07-06-ticker-reuse-collisions.md, updated for this finding):
  CHRD 202011 (0.0736 -> 19.01, ratio ~258x -- this ticker's OWN price series
    silently switches to an unrelated company's, per the coordinator's forensic
    audit), AMPY 201610 (0.1166 -> 18.87, ratio ~162x, same mechanism).
ARTIFACT (stale/halted, zero volume in the prior month): ABVC 201509, ALP 201912,
  ATXG 202208, HYFT 201701 (all independently inspected: the prior calendar month
  shows Volume == 0 on every single day -- a frozen quote, not a traded price).
REAL (kept IN, independently verified): REGN 200002 (+358.9%) -- a gradual,
  multi-day, rising-volume rally (biggest single day ratio only ~1.76x, nowhere
  near the 5x threshold; volume in the hundreds of thousands, clearly liquid; this
  is the real 1999-2000 biotech-bubble momentum the coordinator's forensic sample
  flagged). BRTX 202008 (+17,050%, in the extreme TAIL, real per the coordinator) --
  a real short-squeeze-style rally compounding over ~15 trading days with rising
  volume (thousands to >100k shares/day); no single day exceeds the 5x threshold
  either (max single-day ratio ~3.3x).

## Deviations from a literal reading of the signature spec (stated, not silent)

1. **"No Stock Splits record" is checked as an EFFECTIVE ratio, not a bare zero
   check.** PPCB's own jump day has a NONZERO `Stock Splits` value (0.5) recorded --
   a literal `== 0` test would fail to flag the primary calibration example. Fixed
   by computing `effective_unexplained_ratio = jump_ratio / recorded_split` (falling
   back to `jump_ratio` when no split is recorded) and gating on THAT: a recorded
   0.5 (an ordinary 1-for-2 reverse split) does not begin to explain a 62,500x move,
   so the effective ratio stays far above threshold and PPCB is still flagged.
2. **"Post-jump decay" is NOT a hard gate on the penny-price branch.** CHRD and AMPY
   -- 2 of the coordinator's own "9/10 worst-10 are artifacts" -- do NOT decay after
   their jump (CHRD's price keeps climbing for weeks; AMPY holds near its new
   level, both consistent with the price series having silently switched to a
   DIFFERENT, stable company rather than a reverse-split pop that fades). A strict
   "AND decay" requirement would classify both as REAL, contradicting the
   coordinator's own audit. Decay is computed and reported (`post_jump_decay`,
   `post_jump_decay_ratio`) as a DIAGNOSTIC field in the output CSV for the reader
   to see, but does not gate the verdict.

Output: `data/processed/underlying_extreme_classified.csv`, one row per flagged
ticker-month, with every raw signature value used, so the classification is
auditable rather than a black box.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PRICES_DIR = ROOT / "data" / "raw" / "underlying" / "prices" / "US"
EXTREME_RETURNS_PATH = ROOT / "data" / "processed" / "underlying_extreme_returns.csv"
OUT_PATH = ROOT / "data" / "processed" / "underlying_extreme_classified.csv"

JUMP_RATIO_THRESHOLD = 5.0
PENNY_PRICE_THRESHOLD = 0.25
NEAR_ZERO_VOLUME_THRESHOLD = 50.0  # median shares/day, "at or near zero"
DECAY_LOOKAHEAD_DAYS = 15
DECAY_RATIO_THRESHOLD = 0.7  # diagnostic only, not a gate


def _prev_yyyymm(yyyymm: int) -> int:
    y, m = divmod(yyyymm, 100)
    return (y - 1) * 100 + 12 if m == 1 else y * 100 + (m - 1)


def classify_one(ticker: str, yyyymm: int) -> dict:
    path = PRICES_DIR / f"{ticker}.csv"
    if not path.exists():
        return {"ticker": ticker, "yyyymm": yyyymm, "verdict": "unknown", "reason": "price_file_missing"}

    daily = pd.read_csv(path, usecols=["Date", "Close", "Adj Close", "Volume", "Stock Splits"], parse_dates=["Date"])
    daily = daily.sort_values("Date").reset_index(drop=True)
    daily["yyyymm"] = daily["Date"].dt.year * 100 + daily["Date"].dt.month
    daily["adj_valid"] = daily["Adj Close"] > 0

    prev_ym = _prev_yyyymm(yyyymm)
    valid = daily[daily["adj_valid"]]
    prev_month_valid = valid[valid["yyyymm"] == prev_ym]
    this_month_valid = valid[valid["yyyymm"] == yyyymm]

    if prev_month_valid.empty or this_month_valid.empty:
        return {"ticker": ticker, "yyyymm": yyyymm, "verdict": "unknown", "reason": "insufficient_data_for_classification"}

    prev_end_idx = prev_month_valid.index[-1]
    this_end_idx = this_month_valid.index[-1]
    window_valid = daily.loc[prev_end_idx:this_end_idx]
    window_valid = window_valid[window_valid["adj_valid"]].reset_index(drop=True)

    if len(window_valid) < 2:
        return {"ticker": ticker, "yyyymm": yyyymm, "verdict": "unknown", "reason": "insufficient_valid_days_in_window"}

    adjc = window_valid["Adj Close"].to_numpy()
    ratios = adjc[1:] / adjc[:-1]
    jump_pos = int(np.argmax(ratios))  # ratios[jump_pos] is the jump INTO adjc[jump_pos+1]
    jump_ratio = float(ratios[jump_pos])
    jump_date = window_valid["Date"].iloc[jump_pos + 1]
    pre_jump_date = window_valid["Date"].iloc[jump_pos]
    pre_jump_price = float(adjc[jump_pos])
    post_jump_price = float(adjc[jump_pos + 1])
    recorded_split_raw = window_valid["Stock Splits"].iloc[jump_pos + 1]
    recorded_split = float(recorded_split_raw) if pd.notna(recorded_split_raw) else 0.0

    effective_ratio = jump_ratio / recorded_split if recorded_split not in (0, 0.0) else jump_ratio

    pre_jump_ym = pre_jump_date.year * 100 + pre_jump_date.month
    prior_hist = daily[daily["yyyymm"] == pre_jump_ym]
    prior_median_volume = float(prior_hist["Volume"].median()) if len(prior_hist) else float("nan")

    after = valid[valid["Date"] > jump_date].head(DECAY_LOOKAHEAD_DAYS)
    if len(after):
        min_after = float(after["Adj Close"].min())
        decay_ratio = min_after / post_jump_price if post_jump_price else float("nan")
        post_jump_decay = bool(decay_ratio <= DECAY_RATIO_THRESHOLD)
    else:
        decay_ratio = float("nan")
        post_jump_decay = None

    no_adequate_split_record = effective_ratio > JUMP_RATIO_THRESHOLD
    near_zero_volume = prior_median_volume <= NEAR_ZERO_VOLUME_THRESHOLD if not np.isnan(prior_median_volume) else False
    penny_price = pre_jump_price < PENNY_PRICE_THRESHOLD

    cond_a = (jump_ratio > JUMP_RATIO_THRESHOLD) and no_adequate_split_record and (near_zero_volume or penny_price)

    prev_month_all = daily[daily["yyyymm"] == prev_ym]
    cond_b = len(prev_month_all) > 0 and (prev_month_all["Volume"].fillna(0) == 0).all()

    if cond_a:
        verdict, reason = "artifact", "single_day_jump_no_adequate_split_record"
    elif cond_b:
        verdict, reason = "artifact", "stale_zero_volume_prior_month"
    else:
        verdict, reason = "real", "no_artifact_signature_matched"

    return {
        "ticker": ticker,
        "yyyymm": yyyymm,
        "jump_ratio": jump_ratio,
        "jump_date": str(jump_date.date()),
        "pre_jump_date": str(pre_jump_date.date()),
        "pre_jump_price": pre_jump_price,
        "post_jump_price": post_jump_price,
        "recorded_split_that_day": recorded_split,
        "effective_unexplained_ratio": effective_ratio,
        "prior_month_median_volume": prior_median_volume,
        "prior_calendar_month_all_zero_volume": bool(cond_b),
        "post_jump_decay_ratio": decay_ratio,
        "post_jump_decay": post_jump_decay,
        "verdict": verdict,
        "reason": reason,
    }


def classify_all(extreme_returns: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, row in extreme_returns.iterrows():
        rows.append(classify_one(row["ticker"], int(row["yyyymm"])))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print("=== Calibration check (independently inspected examples) ===")
    calibration = [
        ("PPCB", 202501, "artifact"),
        ("LICN", 202503, "artifact"),
        ("MI", 202605, "artifact"),
        ("CHRD", 202011, "artifact"),
        ("AMPY", 201610, "artifact"),
        ("ABVC", 201509, "artifact"),
        ("ALP", 201912, "artifact"),
        ("ATXG", 202208, "artifact"),
        ("HYFT", 201701, "artifact"),
        ("REGN", 200002, "real"),
        ("BRTX", 202008, "real"),
    ]
    n_pass = 0
    for ticker, yyyymm, expected in calibration:
        result = classify_one(ticker, yyyymm)
        ok = result["verdict"] == expected
        n_pass += ok
        print(f"  {ticker} {yyyymm}: verdict={result['verdict']:>8} (expected {expected:>8})  "
              f"[{'OK' if ok else 'MISMATCH'}]  reason={result['reason']}")
    print(f"Calibration: {n_pass}/{len(calibration)} match expectation.")

    print()
    print("=== Classifying all 442 flagged rows ===")
    extreme_returns = pd.read_csv(EXTREME_RETURNS_PATH)
    classified = classify_all(extreme_returns)
    classified.to_csv(OUT_PATH, index=False)

    print(f"Wrote {OUT_PATH}")
    print(classified["verdict"].value_counts())
    print()
    print("By reason:")
    print(classified["reason"].value_counts())
