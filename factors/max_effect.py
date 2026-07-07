"""MAX (lottery-demand) effect, Bali, Cakici & Whitelaw (2011), rebuilt from
underlying stock-level data.

Signal for HOLDING month t: the stock's maximum single-DAY return realized within
month t-1 (`max_daily_ret`, from `pipeline/max_daily.py`). Published anomaly:
lottery-seeking investors overpay for stocks with a recent extreme positive daily
return, so LOW-MAX stocks subsequently outperform HIGH-MAX stocks. Long the bottom
30% (low MAX), short the top 30% (high MAX), equal-weighted, monthly rebalance --
same "bottom minus top = anomaly" sign convention as the other three phase-3
factors (see `factors/contested_common.py`'s module docstring).

## Guarding the signal against artifacts (the part this factor needs that the
## others don't)

`max_daily_ret` is a MAXIMUM -- a single dominant bad day anywhere in the month
poisons the whole month's signal, and a monthly-return-based artifact classifier
(`pipeline/classify_extremes.py`, built for phase 2) can MISS an intra-month spike
that fully reverts before month-end (the month's endpoint-to-endpoint return then
looks ordinary even though one day inside it was a 400x adjustment-factor
artifact). Measured directly: of 435 ticker-months with `max_daily_ret > 300%`,
only 108 (25%) are already covered by the monthly artifact classifier.

This module guards the signal in two layers, per the "reuse/extend" instruction:

1. **Reuse**: any ticker-month already classified `artifact` by
   `pipeline/classify_extremes.py` (the monthly classifier) has its
   `max_daily_ret` set to NaN before use as a signal.
2. **Extend**: `pipeline/classify_daily_max.py` applies the SAME adjustment-
   divergence signature (raw Close vs Adj Close ratio) at the single-DAY level to
   every one of the 435 flagged ticker-months (bounded work, not a full second
   classifier), catching artifacts the monthly classifier's endpoint-only view
   misses. Measured result: only 1 additional artifact found this way among the
   327 previously-uncovered rows.

**This near-null count UNDERCOUNTS the true artifact rate -- it is not evidence
those 326 rows are mostly real.** A spot-check of the 5 largest uncovered
`max_daily_ret` values (NCPL 202011, SRXH 201211, ORLA 201812, TII 202104, JXG
201412) found all 5 to be near-certain artifacts on direct inspection of the
underlying daily price/volume series -- e.g. NCPL jumps from $0.21 to
$476-$599.90 on 2020-11-11 with **27 shares of volume**, and SRXH jumps from
$4.62 to $4,622.22 on 2012-11-30 with **zero volume that day**. Both are
textbook stale/bad-quote artifacts (a price re-mark with no real trading behind
it), and both are structurally INVISIBLE to the adjustment-divergence signature:
Close and Adj Close move identically in both cases (divergence ratio exactly
1.0), because this artifact mechanism has nothing to do with a backward-
adjustment factor at all -- there is no split-adjustment divergence for the
signature to detect. The daily guard's near-null extra-artifact count therefore
reflects the signature's blind spot to THIS class of artifact, not a genuine
absence of remaining artifacts among the 326 unflagged rows.

**Practical consequence for this factor's conclusion**: because the ex-artifact
guard is known to undercount, `reports/phase3_max.md`'s non-replication finding
does NOT rest on trusting this guard's coverage. It rests on the worst-case
bracket, which excludes ALL 435 flagged ticker-months (not just the 109
classified artifacts) regardless of guard precision -- a deliberately pessimistic
cut that requires no assumption about how many of the 326 unflagged rows are
real. That worst-case cut still shows the same wrong-signed, statistically
insignificant result as the primary cut (see the report), which is why the
report's verdict stands despite this guard's disclosed limitation: the
conclusion is bracket-robust, not guard-coverage-dependent.

**Named, disclosed residual limitation**: the daily adjustment-divergence
signature can only catch artifacts where Adj Close and raw Close DISAGREE (a bad
backward-adjustment factor). It CANNOT catch a stale/zero-volume price re-mark or
an unlogged split/reorg where Close and Adj Close move identically together (no
divergence exists to detect in the first place), including when that event's
monthly endpoint return also happens not to exceed the monthly classifier's 300%
threshold. This is a real, now spot-check-confirmed gap, stated here rather than
silently left implicit -- see `reports/phase3_max.md`'s worst-case bracket for
how the report's conclusion is bounded against it without relying on this
guard's precision.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from factors.contested_common import build_tercile_long_short, full_calendar_range, pivot_wide  # noqa: E402
from factors.momentum_underlying import _to_period_index  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
MAX_DAILY_PATH = PROCESSED / "underlying_max_daily.parquet"
MONTHLY_CLASSIFIED_PATH = PROCESSED / "underlying_extreme_classified.csv"
DAILY_CLASSIFIED_PATH = PROCESSED / "underlying_max_daily_classified.csv"

EXTREME_DAILY_THRESHOLD = 300.0


def load_max_daily_signal(*, guard: str = "ex_artifact") -> pd.DataFrame:
    """Loads `underlying_max_daily.parquet` and applies the requested guard:
    "raw" (no exclusion), "ex_artifact" (exclude monthly-classified-artifact AND
    daily-adjustment-divergence-classified ticker-months -- the primary guard),
    or "worst_case" (exclude EVERY ticker-month with max_daily_ret > 300%, the
    blunt outer-bound cut, matching the same "worst_case bracket" spirit used
    elsewhere in this project)."""
    panel = pd.read_parquet(MAX_DAILY_PATH)
    if guard == "raw":
        return panel

    monthly_classified = pd.read_csv(MONTHLY_CLASSIFIED_PATH)
    monthly_artifact_keys = pd.MultiIndex.from_frame(
        monthly_classified.loc[monthly_classified["verdict"] == "artifact", ["ticker", "yyyymm"]]
    )
    panel_index = pd.MultiIndex.from_arrays([panel["ticker"], panel["yyyymm"]])
    mask_monthly_artifact = panel_index.isin(monthly_artifact_keys)

    daily_classified = pd.read_csv(DAILY_CLASSIFIED_PATH)
    daily_artifact_keys = pd.MultiIndex.from_frame(
        daily_classified.loc[daily_classified["verdict"] == "artifact", ["ticker", "yyyymm"]]
    )
    mask_daily_artifact = panel_index.isin(daily_artifact_keys)

    panel = panel.copy()
    panel.loc[mask_monthly_artifact | mask_daily_artifact, "max_daily_ret"] = float("nan")

    if guard == "ex_artifact":
        return panel

    if guard == "worst_case":
        mask_any_extreme = panel["max_daily_ret"] > EXTREME_DAILY_THRESHOLD
        # also catch rows already nulled above but whose RAW value (before nulling)
        # exceeded the threshold -- reload raw to find those too
        raw = pd.read_parquet(MAX_DAILY_PATH)
        mask_raw_extreme = pd.Series(
            pd.MultiIndex.from_arrays([raw["ticker"], raw["yyyymm"]]).isin(
                pd.MultiIndex.from_frame(raw.loc[raw["max_daily_ret"] > EXTREME_DAILY_THRESHOLD, ["ticker", "yyyymm"]])
            ),
            index=panel.index,
        )
        panel.loc[mask_any_extreme.fillna(False) | mask_raw_extreme, "max_daily_ret"] = float("nan")
        return panel

    raise ValueError(f"unknown guard {guard!r}")


def build_max(panel: pd.DataFrame, *, guard: str = "ex_artifact") -> pd.DataFrame:
    """`panel` is the standard monthly return panel (`ret` column already subject
    to whatever return-leg exclusion cut the caller wants -- see
    `factors/contested_common.py::build_exclusion_cuts`). `guard` controls the
    SIGNAL-leg (max_daily_ret) exclusion independently -- see
    `load_max_daily_signal`."""
    full_range = full_calendar_range(panel)
    ret_wide = pivot_wide(panel, "ret", full_range=full_range)

    max_daily_panel = load_max_daily_signal(guard=guard)
    max_daily_wide = pivot_wide(max_daily_panel, "max_daily_ret", full_range=full_range)

    signal_wide = max_daily_wide.shift(1)  # month t-1's max daily return, calendar-correct shift

    return build_tercile_long_short(signal_wide, ret_wide, lo_label="bottom30", hi_label="top30")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    panel = pd.read_parquet(root / "data" / "processed" / "underlying_monthly.parquet")
    print(f"Loaded panel: {panel.shape[0]} rows, {panel['ticker'].nunique()} tickers")

    max_result = build_max(panel, guard="ex_artifact")
    print(max_result.tail(10))
    print("n months with valid long_short:", max_result["long_short"].notna().sum(), "/", len(max_result))
