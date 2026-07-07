"""Low-beta / "BAB-lite" effect, rebuilt from underlying stock-level data.

Signal for HOLDING month t: the stock's rolling 60-month CAPM beta vs Mkt-RF,
estimated using data through month t-1 (minimum 36 months of history required),
`.shift(1)`-ed for calendar-correct no-lookahead alignment -- exactly the same
lag-alignment convention as `factors/str_underlying.py`'s `ret_wide.shift(1)`.
Long the bottom 30% (low beta), short the top 30% (high beta), equal-weighted,
monthly rebalance -- same "bottom minus top = anomaly" sign convention as the
other three phase-3 factors (see `factors/contested_common.py`'s module
docstring). Published anomaly (Frazzini & Pedersen 2014, and the earlier
Black/Jensen/Scholes low-beta literature): low-beta stocks earn higher
risk-adjusted returns than high-beta stocks, i.e. this report's "bottom30
(low beta) minus top30 (high beta)" should be positive if the CAPM-alpha
version of the anomaly shows up.

## THIS IS NOT FRAZZINI-PEDERSEN'S BAB -- an explicit, named divergence

Frazzini & Pedersen's actual "Betting Against Beta" factor is BETA-WEIGHTED and
LEVERAGED: the low-beta leg is levered UP and the high-beta leg is levered DOWN
so that each leg has a beta of exactly 1 at portfolio formation, making BAB a
market-neutral, unit-beta-on-each-side long-short. That construction requires
per-stock leverage (an assumption about borrowing costs and margin availability
this project has no data to support) and beta-proportional position sizing (not
equal weighting).

This module builds something simpler and explicitly weaker: an EQUAL-WEIGHTED,
UNLEVERED tercile spread (bottom 30% beta minus top 30% beta, each leg equal-
weighted, no leverage, no beta-neutralization). This measures the low-beta
anomaly's DIRECTION and roughly its magnitude among real (non-levered) equal-
weighted portfolios, but it is not a reconstruction of the published BAB factor
and should never be reported or compared as if it were -- hence "BAB-lite," not
"BAB," everywhere in this project's naming and reporting.

## Vectorized rolling-beta computation

Per-ticker OLS in a loop over ~5,000 tickers x ~770 months would be slow and is
unnecessary: beta = Cov(excess_ret, Mkt-RF) / Var(Mkt-RF), and both the
covariance and the variance can be computed from rolling first and second
moments (E[XY] - E[X]E[Y], E[Y^2] - E[Y]^2) using `.rolling(60, min_periods=36)`
on whole (period x ticker) wide frames at once -- no per-ticker loop.

One correctness subtlety, handled explicitly here: a ticker's excess-return
column can have gaps within its 60-month window (thin trading history, or an
artifact-excluded month nulled out by `contested_common.build_exclusion_cuts`).
If the market series' rolling mean/variance were computed over its OWN full
window (ignoring which specific months are missing for THIS ticker), the
covariance identity would silently mix moments computed over different period
sets -- E[Y] over all 60 months paired with E[XY] over only the ticker's valid
months. To avoid this, the market series is first MASKED to NaN wherever the
ticker's own excess return is NaN, separately for every ticker column, before
taking its rolling mean/mean-of-squares. This guarantees every moment in a
given ticker's beta calculation is computed over the exact same set of periods,
at the cost of building one more (period x ticker) -sized matrix -- a genuine,
worthwhile precision fix over the naive shortcut of reusing one unmasked market
series for every ticker.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from factors.contested_common import (  # noqa: E402
    build_tercile_long_short,
    full_calendar_range,
    load_french_mkt_rf,
    pivot_wide,
)
from factors.momentum_underlying import _to_period_index  # noqa: E402

BETA_WINDOW = 60
BETA_MIN_PERIODS = 36


def _yyyymm_series_to_period_indexed(s: pd.Series) -> pd.Series:
    """Re-index a yyyymm(int)-indexed Series to a PeriodIndex, so it can be
    aligned against the wide (period x ticker) frames built by `pivot_wide`."""
    idx = _to_period_index(pd.Series(s.index))
    return pd.Series(s.to_numpy(), index=idx)


def compute_rolling_beta(excess_ret_wide: pd.DataFrame, mkt_rf_period: pd.Series) -> pd.DataFrame:
    """Rolling 60-month (min 36) CAPM beta of every column of `excess_ret_wide`
    against `mkt_rf_period`, using the per-ticker moment-masking approach
    described in the module docstring. Returns a wide (period x ticker) frame of
    beta values, NOT yet shifted for lookahead (the caller applies `.shift(1)`).
    """
    m = mkt_rf_period.reindex(excess_ret_wide.index)

    # Mask the market series to this ticker's own missing pattern, per column, so
    # every rolling moment below is computed over an identical set of periods.
    m_masked = pd.DataFrame(
        np.where(excess_ret_wide.notna().to_numpy(), np.broadcast_to(m.to_numpy()[:, None], excess_ret_wide.shape), np.nan),
        index=excess_ret_wide.index,
        columns=excess_ret_wide.columns,
    )

    xm_wide = excess_ret_wide * m_masked  # NaN wherever excess_ret is NaN (m_masked already NaN there too)

    xm_mean = xm_wide.rolling(BETA_WINDOW, min_periods=BETA_MIN_PERIODS).mean()
    x_mean = excess_ret_wide.rolling(BETA_WINDOW, min_periods=BETA_MIN_PERIODS).mean()
    m_mean = m_masked.rolling(BETA_WINDOW, min_periods=BETA_MIN_PERIODS).mean()
    m2_mean = (m_masked ** 2).rolling(BETA_WINDOW, min_periods=BETA_MIN_PERIODS).mean()

    cov = xm_mean - x_mean * m_mean
    var_m = m2_mean - m_mean ** 2

    with np.errstate(divide="ignore", invalid="ignore"):
        beta = cov / var_m
    beta = beta.replace([np.inf, -np.inf], np.nan)
    return beta


def build_beta_signal(panel: pd.DataFrame) -> pd.DataFrame:
    """Builds the shift(1)-ed, no-lookahead beta SIGNAL wide frame from `panel`
    (the standard monthly return panel, already subject to whatever return-leg
    exclusion cut the caller wants -- artifact-excluded months are nulled out of
    `ret` before beta is computed, so they do not enter the rolling beta input,
    consistent with the pending-task instruction to "exclude artifact-classified
    months from the rolling beta input.")."""
    full_range = full_calendar_range(panel)
    ret_wide = pivot_wide(panel, "ret", full_range=full_range)

    mkt_rf, rf = load_french_mkt_rf()
    mkt_rf_period = _yyyymm_series_to_period_indexed(mkt_rf).reindex(full_range)
    rf_period = _yyyymm_series_to_period_indexed(rf).reindex(full_range)

    excess_ret_wide = ret_wide.sub(rf_period, axis=0)

    beta_wide = compute_rolling_beta(excess_ret_wide, mkt_rf_period)
    signal_wide = beta_wide.shift(1)  # calendar-correct: beta known through t-1 drives month-t holding
    return signal_wide


def build_beta_factor(panel: pd.DataFrame) -> pd.DataFrame:
    full_range = full_calendar_range(panel)
    ret_wide = pivot_wide(panel, "ret", full_range=full_range)
    signal_wide = build_beta_signal(panel)
    return build_tercile_long_short(signal_wide, ret_wide, lo_label="bottom30", hi_label="top30")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    panel = pd.read_parquet(root / "data" / "processed" / "underlying_monthly.parquet")
    print(f"Loaded panel: {panel.shape[0]} rows, {panel['ticker'].nunique()} tickers")

    result = build_beta_factor(panel)
    print(result.tail(10))
    print("n months with valid long_short:", result["long_short"].notna().sum(), "/", len(result))
