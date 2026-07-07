"""Short-term reversal (STR), rebuilt from underlying stock-level data.

Signal for HOLDING month t: the stock's own return in month t-1 (a single lagged
monthly return, no compounding). Long the bottom 30% (biggest recent losers), short
the top 30% (biggest recent winners), equal-weighted both legs, monthly rebalance.
This is the classic Jegadeesh (1990) short-horizon reversal signal, and the same
economic object as French's published `ST_Rev` factor (see
`data/raw/F-F_ST_Reversal_Factor.provenance.md`), reconstructed here from free
underlying stock data instead of French's own CRSP-derived component portfolios.

## Alignment (the part adversarial verifiers will attack)

For HOLDING month t: signal = `ret` at month t-1 (the SAME month the holding
period's momentum signal explicitly SKIPS, per
`notes/2026-07-06-lag-alignment-convention.md` -- short-term reversal is exactly the
effect that skipping month t-1 in the momentum signal is designed to avoid mixing
in). No look-ahead: only information available at the end of month t-1 (that
month's own realized return) is used to sort stocks for month t.

## Named divergences (same as phase 2's momentum rebuild, restated here for this
## factor specifically)

- EW only (no free historical shares-outstanding; see
  `notes/2026-07-06-no-free-shares-outstanding.md`).
- 30th/70th percentile breakpoints on the whole eligible universe, not NYSE-only.
- Artifact exclusion via `data/processed/underlying_extreme_classified.csv`
  (three cuts: raw / ex_artifact / worst_case -- see `factors/contested_common.py`).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from factors.contested_common import build_tercile_long_short, full_calendar_range, pivot_wide  # noqa: E402


def build_str(panel: pd.DataFrame, *, dollar_volume_floor: float | None = None) -> pd.DataFrame:
    """Returns a DataFrame indexed by yyyymm with columns n_eligible, bottom30_ret
    (losers), top30_ret (winners), long_short (= losers - winners; positive means
    the reversal anomaly shows up).

    `dollar_volume_floor`, if given, restricts the eligible universe to stocks
    whose `dollar_volume` AT SIGNAL TIME (month t-1, the same month the signal
    itself is measured in -- same lag as the signal) is at or above the floor.
    This is a liquidity-sensitivity cut, not part of the base construction: EW
    short-term reversal is textbook-vulnerable to microstructure noise (bid-ask
    bounce, stale prices -- Lehmann 1990, Conrad & Kaul 1993) concentrated in
    illiquid names, and a dollar-volume floor is the standard way that
    literature checks whether a measured EW effect survives once the most
    micro-structure-noisy names are removed. See `checks/phase3_str.py` and
    `reports/phase3_str.md`'s liquidity-floor section for the sensitivity
    results this produces."""
    full_range = full_calendar_range(panel)
    ret_wide = pivot_wide(panel, "ret", full_range=full_range)

    signal_wide = ret_wide.shift(1)  # month t-1's own return, calendar-correct shift

    if dollar_volume_floor is not None:
        dv_wide = pivot_wide(panel, "dollar_volume", full_range=full_range)
        dv_signal_wide = dv_wide.shift(1)  # same lag as the signal: liquidity measured at signal time
        signal_wide = signal_wide.where(dv_signal_wide >= dollar_volume_floor)

    return build_tercile_long_short(signal_wide, ret_wide, lo_label="bottom30", hi_label="top30")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    panel = pd.read_parquet(root / "data" / "processed" / "underlying_monthly.parquet")
    print(f"Loaded panel: {panel.shape[0]} rows, {panel['ticker'].nunique()} tickers, "
          f"yyyymm {panel['yyyymm'].min()}-{panel['yyyymm'].max()}")

    str_result = build_str(panel)
    print(str_result.tail(10))
    print("n months with valid long_short:", str_result["long_short"].notna().sum(), "/", len(str_result))
