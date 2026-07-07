"""Long-term reversal (LTR), rebuilt from underlying stock-level data.

Signal for HOLDING month t: the stock's compounded (geometric) return over months
t-60 through t-13 inclusive (48 months), skipping the most recent 12 months --
De Bondt & Thaler's (1985) 3-to-5-year formation window, the same window French's
published `LT_Rev` factor uses (component file `6_Portfolios_ME_Prior_60_13.csv`,
i.e. "prior return from -60 to -13"). Long the bottom 30% (long-run losers), short
the top 30% (long-run winners), equal-weighted, monthly rebalance.

## Required-history rule (an explicit, disclosed choice -- see module docstring for
## why it matters more here than anywhere else in this project)

Same STRICT rule as `factors/momentum_underlying.py`'s momentum signal: a ticker is
eligible for month t's sort only if ALL 48 of its monthly returns for t-60..t-13 are
non-null. A single gap anywhere in that 4-year window excludes the ticker from that
month's sort entirely (not partially compounded around the hole).

**Why this rule is a much heavier filter here than for momentum's 11-month window,
and why that interacts with survivorship bias specifically:** requiring 48
CONSECUTIVE non-null months is a strict superset of "the company was continuously
listed, continuously traded, and continuously present in this free data source for
4 straight years." Survivorship bias (the free data source's dead companies are
simply absent -- see `data/raw/underlying/provenance.md`'s survivorship probe) does
not apply uniformly: it specifically REMOVES the companies most likely to have HAD a
gap or a delisting inside any given 48-month window (financial distress, near-
delisting, going private, bankruptcy-adjacent trading halts). The LTR eligible
universe is therefore not just "the surviving companies" (already true for momentum)
but "the surviving companies that ALSO never had so much as a single missing month
in any 4-year window" -- a materially more selected, higher-quality-survivor sample
than momentum's. This is quantified in `reports/phase3_ltr.md`'s eligible-count
table: expect the LTR eligible count to run noticeably BELOW the WML/momentum
eligible count in the same months, and the effect to be most visible in the earlier
decades when the underlying universe itself was thin.

A looser alternative (e.g. "has a valid price near t-60 and near t-13, regardless of
gaps between") was considered and rejected: it would silently compound across
whatever gap exists (a delisting gap, a bad-data gap, a corporate-action gap) as if
the intervening months simply didn't exist, which could either hide or fabricate
return magnitude arbitrarily depending on what happened in the gap. Strictness was
chosen over a looser rule that could hide exactly the kind of problem this project
exists to catch, consistent with the same choice already made and documented for
momentum (see `factors/momentum_underlying.py`'s module docstring).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from factors.contested_common import build_tercile_long_short, full_calendar_range, pivot_wide  # noqa: E402

# Holding month t's signal uses returns lagged 13..60 months (t-13 down to t-60),
# a 48-month window skipping the most recent 12 months.
PRIOR_RETURN_LAGS = range(13, 61)


def build_ltr(panel: pd.DataFrame) -> pd.DataFrame:
    """Returns a DataFrame indexed by yyyymm with columns n_eligible, bottom30_ret
    (long-run losers), top30_ret (long-run winners), long_short (= losers -
    winners; positive means the LT reversal anomaly shows up)."""
    full_range = full_calendar_range(panel)
    ret_wide = pivot_wide(panel, "ret", full_range=full_range)

    signal_mask = pd.DataFrame(True, index=ret_wide.index, columns=ret_wide.columns)
    cum_factor = pd.DataFrame(1.0, index=ret_wide.index, columns=ret_wide.columns)
    for k in PRIOR_RETURN_LAGS:
        shifted = ret_wide.shift(k)
        signal_mask &= shifted.notna()
        cum_factor *= 1.0 + shifted.fillna(0.0) / 100.0
    signal_wide = ((cum_factor - 1.0) * 100.0).where(signal_mask)

    return build_tercile_long_short(signal_wide, ret_wide, lo_label="bottom30", hi_label="top30")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    panel = pd.read_parquet(root / "data" / "processed" / "underlying_monthly.parquet")
    print(f"Loaded panel: {panel.shape[0]} rows, {panel['ticker'].nunique()} tickers, "
          f"yyyymm {panel['yyyymm'].min()}-{panel['yyyymm'].max()}")

    ltr_result = build_ltr(panel)
    print(ltr_result.tail(10))
    print("n months with valid long_short:", ltr_result["long_short"].notna().sum(), "/", len(ltr_result))
