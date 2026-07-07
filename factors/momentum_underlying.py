"""Construct a UMD (up-minus-down / momentum) factor from an UNDERLYING stock-level
monthly panel, following Ken French's published construction as closely as free data
allows -- and documenting, loudly and in one place, every point where free data forces
a divergence from French's actual methodology.

## Panel contract (input to `build_umd`)

A DataFrame with columns:
    ticker   str    security identifier, stable over time
    yyyymm   int    period key, YYYYMM (e.g. 202605)
    ret      float  monthly total return, in PERCENT (matches French's units: 1.23
                     means 1.23%, not 0.0123)
    mktcap   float  nullable; market cap in any single consistent unit across the
                     whole panel (used for both the size sort and VW weighting)

One row per (ticker, yyyymm). Gaps (a ticker missing some months) are allowed and are
handled by calendar-correct month arithmetic (see `_to_period`), not by row-position
shifting -- shifting by row position on a per-ticker series with gaps would silently
pull in the wrong calendar month.

## Lag / alignment convention -- the part adversarial verifiers will attack

For HOLDING month t (the month whose return the portfolio earns):

  - Portfolios are FORMED at the end of month t-1, using only information available
    at that point in time. Nothing from month t itself is used for sorting or
    weighting -- only for realizing the holding-period return.
  - SIZE = mktcap at end of month t-1 (`mktcap.shift(1)` in calendar terms). Never
    the contemporaneous (month t) mktcap.
  - PRIOR-RETURN SIGNAL = the cumulative (compounded) return over the 11 months
    t-12, t-11, ..., t-2 inclusive. This SKIPS month t-1, the most recent completed
    month before formation -- the standard Jegadeesh-Titman / French convention,
    which excludes the most recent month specifically to avoid conflating momentum
    with the well-documented short-term (1-month) reversal effect. French's own
    file header for the published Mom factor says exactly this: "Prior return is
    measured from month -12 to -2."
  - DATA-SUFFICIENCY RULE (an explicit, documented choice, not French's exact
    published rule -- French's rule is stated in terms of having a valid PRICE at
    the start and end of the window; we only have monthly RETURNS, not prices, so
    we cannot replicate that rule literally): a ticker is eligible for month t's
    momentum sort only if ALL ELEVEN of its monthly returns for t-12..t-2 are
    non-null. A ticker with even one gap inside that 11-month window is excluded
    from month t's sort entirely (not partially compounded over the months it does
    have). This is stricter than "has a price 13 months and 2 months ago" would be
    if there were gaps in between -- we chose strictness over silently compounding
    across a hole in the data, which could hide a delisting, a bad data feed, or a
    corporate action that a price-only rule might paper over.
  - The holding-period return itself, `ret` at month t, must also be non-null for a
    ticker to contribute to that month's portfolio return.

In one line: **signal for holding month t = compounded return over t-12..t-2 (11
months); size and VW weight = mktcap at t-1; neither uses month t or month t-1's
own return.**

## Named divergences from French's actual methodology (free-data limitations)

1. **Breakpoints computed on the whole eligible universe, not NYSE-only.** French's
   actual 6_Portfolios_ME_Prior_12_2 breakpoints use NYSE-listed stocks only (both
   for the median-size breakpoint and the 30th/70th prior-return breakpoints), even
   though the portfolios themselves include NYSE+AMEX+NASDAQ stocks. Free data used
   here (and by the underlying-data pipeline this module will eventually consume)
   generally does not carry a reliable "primary listing exchange = NYSE" flag, so
   this implementation computes both breakpoints on the full eligible universe for
   month t. This is expected to bias size/momentum breakpoints (NASDAQ is smaller-
   cap and more momentum-volatile than NYSE on average), and is a leading candidate
   explanation for any divergence gate 2 measures against published French Mom.
2. **Independent sorts, monthly-recomputed breakpoints**, matching French's own
   stated convention for this specific factor (unlike SMB/HML, which fix ME
   breakpoints from June and hold them for a year, the momentum sort is described
   by French as using "market cap at the end of the previous month" each month --
   i.e. monthly-recomputed by construction, not a divergence here).
3. **Cumulative signal is compounded (geometric), not summed.** `(1+r/100)`
   multiplied across the 11 months, minus 1. This is the standard Jegadeesh-Titman/
   French convention for a multi-month return signal; documented here because a
   simple sum of monthly percent returns is a plausible but different alternative
   that would rank stocks differently in high-volatility names.

See `notes/` for a dedicated lesson on the lag-alignment convention and why each
off-by-one variant is a distinct, real bias (not just a technicality).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ("ticker", "yyyymm", "ret", "mktcap")

# Holding month t's momentum signal uses returns lagged 2..12 months (t-2 down to
# t-12), i.e. an 11-month window that SKIPS the most recent month t-1.
PRIOR_RETURN_LAGS = range(2, 13)

SIZE_BUCKETS = ("Small", "Big")
MOM_BUCKETS = ("Lo", "Med", "Hi")


def _validate_panel(panel: pd.DataFrame) -> None:
    _validate_panel_generic(panel, "mktcap")


def _validate_panel_generic(panel: pd.DataFrame, size_col: str) -> None:
    required = ("ticker", "yyyymm", "ret", size_col)
    missing = [c for c in required if c not in panel.columns]
    if missing:
        raise ValueError(f"panel is missing required column(s) {missing}; contract requires {required}")
    if panel["yyyymm"].isna().any():
        raise ValueError("panel has null yyyymm values; period key must be complete")
    dupes = panel.duplicated(subset=["ticker", "yyyymm"]).sum()
    if dupes:
        raise ValueError(f"panel has {dupes} duplicate (ticker, yyyymm) rows; expected exactly one row each")


def _to_period_index(yyyymm: pd.Series) -> pd.PeriodIndex:
    years = (yyyymm // 100).astype(int)
    months = (yyyymm % 100).astype(int)
    return pd.PeriodIndex(
        pd.to_datetime({"year": years, "month": months, "day": 1}), freq="M"
    )


def _period_to_yyyymm(period: pd.Period) -> int:
    return period.year * 100 + period.month


def build_umd(
    panel: pd.DataFrame,
    *,
    size_col: str = "mktcap",
    compute_vw: bool = True,
    compute_ew: bool = True,
    min_cell_size: int = 1,
) -> pd.DataFrame:
    """Construct UMD from an underlying monthly panel, 2 (size) x 3 (momentum) sort.

    `size_col`: which panel column to use for the SIZE bucket split (and, if
    `compute_vw`, for the VW weight too). Defaults to "mktcap" (phase 1/2 fixture
    contract, where the caller has -- or is knowingly faking, see
    `pipeline/fetch_fixture_panel.py` -- a genuine or proxy market-cap column). For
    phase 2's real underlying-data build, callers pass `size_col="dollar_volume"`.

    `compute_vw`: whether to compute the value-weighted leg AT ALL. **Set this to
    False whenever `size_col` is not a genuine market capitalization** (e.g. a
    dollar-trading-volume proxy) -- weighting portfolio returns by a non-cap
    quantity and calling the result "value-weighted" would silently misrepresent
    what was actually computed. `dollar_volume` is a legitimate basis for a SIZE
    BUCKET SPLIT (bigger-turnover names are plausibly bigger companies) but is not
    a legitimate portfolio WEIGHT -- there is no free historical shares-outstanding
    source to build one honestly (see `data/raw/underlying/FORMAT.md`), and this
    project treats "honest value weights are impossible from this data" as a hard
    constraint, not a caveat to route around.

    Returns a DataFrame indexed by `yyyymm` (int) with columns:
        umd_vw, umd_ew (whichever were requested)   the UMD variant(s), percent
        n_eligible             number of tickers eligible for month t's sort (had a
                                complete 11-month signal window, `size_col` at t-1,
                                and a holding-month return)
        <bucket>_vw, <bucket>_ew   for each of the 6 cells (SmallLo, SmallMed,
                                SmallHi, BigLo, BigMed, BigHi), the cell's VW and/or
                                EW return for month t (NaN if the cell was empty or
                                that weighting scheme was not requested)

    `min_cell_size`: if a cell has fewer than this many constituents in a given
    month, its return is still computed (not suppressed) but is a weak estimate --
    this is surfaced via the cell's return being based on very few names, not hidden.
    """
    _validate_panel_generic(panel, size_col)

    panel = panel.copy()
    panel["period"] = _to_period_index(panel["yyyymm"])

    full_range = pd.period_range(panel["period"].min(), panel["period"].max(), freq="M")

    # dropna=False is load-bearing, not cosmetic: pivot_table's default (dropna=True)
    # silently DROPS a ticker column if every value for that column is NaN in THIS
    # pivot. ret_wide and size_wide are two independent pivots of the same panel, so
    # a ticker with an all-NaN `ret` (but a valid size_col) would be dropped from
    # ret_wide while staying in size_wide -- the two frames then have different
    # column sets, and the boolean `&` a few lines down between misaligned frames
    # introduces NaN into what must be a strictly boolean mask, which later raises
    # `ValueError: Cannot mask with non-boolean array containing NA / NaN values`
    # (reproduced by hand: inject a ticker with ret all NaN and call build_umd).
    # dropna=False keeps every ticker present in `panel` as a column in BOTH pivots,
    # so they always share an identical column set and align cleanly.
    ret_wide = panel.pivot_table(index="period", columns="ticker", values="ret", aggfunc="first", dropna=False).reindex(full_range)
    size_wide = panel.pivot_table(index="period", columns="ticker", values=size_col, aggfunc="first", dropna=False).reindex(full_range)

    # SIZE: size_col at end of t-1. Never contemporaneous.
    mktcap_lag1 = size_wide.shift(1)

    # SIGNAL: compounded return over t-12..t-2 (11 months), requiring ALL eleven
    # months present -- see module docstring for why "all present" rather than a
    # looser first/last-price rule.
    signal_mask = pd.DataFrame(True, index=ret_wide.index, columns=ret_wide.columns)
    cum_factor = pd.DataFrame(1.0, index=ret_wide.index, columns=ret_wide.columns)
    for k in PRIOR_RETURN_LAGS:
        shifted = ret_wide.shift(k)
        signal_mask &= shifted.notna()
        cum_factor *= 1.0 + shifted.fillna(0.0) / 100.0
    signal_pct = (cum_factor - 1.0) * 100.0
    signal_pct = signal_pct.where(signal_mask)

    eligible = ret_wide.notna() & mktcap_lag1.notna() & signal_pct.notna()

    cell_names = [f"{sb}{mb}" for sb in SIZE_BUCKETS for mb in MOM_BUCKETS]
    records = []

    for t in full_range:
        elig_mask_t = eligible.loc[t]
        tickers_t = elig_mask_t[elig_mask_t].index
        yyyymm_t = _period_to_yyyymm(t)

        row = {"yyyymm": yyyymm_t, "n_eligible": int(len(tickers_t))}
        for cell in cell_names:
            if compute_vw:
                row[f"{cell}_vw"] = np.nan
            if compute_ew:
                row[f"{cell}_ew"] = np.nan

        if len(tickers_t) == 0:
            if compute_vw:
                row["umd_vw"] = np.nan
            if compute_ew:
                row["umd_ew"] = np.nan
            records.append(row)
            continue

        r = ret_wide.loc[t, tickers_t]
        mc = mktcap_lag1.loc[t, tickers_t]
        sig = signal_pct.loc[t, tickers_t]

        size_median = mc.median()
        q30, q70 = sig.quantile(0.30), sig.quantile(0.70)

        size_bucket = pd.Series(np.where(mc <= size_median, "Small", "Big"), index=tickers_t)
        mom_bucket = pd.Series(
            np.where(sig <= q30, "Lo", np.where(sig > q70, "Hi", "Med")), index=tickers_t
        )

        for sb in SIZE_BUCKETS:
            for mb in MOM_BUCKETS:
                cell_tickers = tickers_t[(size_bucket == sb) & (mom_bucket == mb)]
                cell = f"{sb}{mb}"
                if len(cell_tickers) == 0:
                    continue
                cell_ret = r.loc[cell_tickers]
                if compute_ew:
                    row[f"{cell}_ew"] = float(cell_ret.mean())
                if compute_vw:
                    cell_mc = mc.loc[cell_tickers]
                    if cell_mc.sum() > 0:
                        row[f"{cell}_vw"] = float((cell_mc * cell_ret).sum() / cell_mc.sum())

        def _umd(suffix: str) -> float:
            small_hi = row.get(f"SmallHi_{suffix}")
            big_hi = row.get(f"BigHi_{suffix}")
            small_lo = row.get(f"SmallLo_{suffix}")
            big_lo = row.get(f"BigLo_{suffix}")
            parts = (small_hi, big_hi, small_lo, big_lo)
            if any(p is None or (isinstance(p, float) and np.isnan(p)) for p in parts):
                return np.nan
            return 0.5 * (small_hi + big_hi) - 0.5 * (small_lo + big_lo)

        if compute_vw:
            row["umd_vw"] = _umd("vw")
        if compute_ew:
            row["umd_ew"] = _umd("ew")
        records.append(row)

    result = pd.DataFrame(records).set_index("yyyymm").sort_index()
    return result


def build_wml(panel: pd.DataFrame) -> pd.DataFrame:
    """Construct WML (Winners Minus Losers) with NO size dimension: EW momentum
    terciles only. WML_t = EW(top 30% by prior-return signal) - EW(bottom 30%).

    Uses the exact same lag convention and signal as `build_umd` (compounded return
    over t-12..t-2, all 11 months required present), but eligibility here does NOT
    require any size-proxy column -- a ticker only needs a holding-month return and
    a complete signal window. This is deliberately simpler than the 2x3 sort: it
    isolates the momentum dimension from the survivorship/universe-composition
    effects that a size split would additionally introduce (a stock needing a
    dollar-volume figure at t-1 is a slightly different eligibility filter than one
    needing only a return history).

    Returns a DataFrame indexed by `yyyymm` (int) with columns: wml, n_eligible,
    lo_ret, hi_ret (the EW tercile returns themselves, for inspection).
    """
    required = ("ticker", "yyyymm", "ret")
    missing = [c for c in required if c not in panel.columns]
    if missing:
        raise ValueError(f"panel is missing required column(s) {missing}; contract requires {required}")
    if panel["yyyymm"].isna().any():
        raise ValueError("panel has null yyyymm values; period key must be complete")

    panel = panel.copy()
    panel["period"] = _to_period_index(panel["yyyymm"])
    full_range = pd.period_range(panel["period"].min(), panel["period"].max(), freq="M")

    # dropna=False for consistency with build_umd (see its comment) -- no cross-frame
    # misalignment is possible here since build_wml only pivots one column, but this
    # keeps every panel ticker present in ret_wide regardless of an all-NaN history.
    ret_wide = panel.pivot_table(index="period", columns="ticker", values="ret", aggfunc="first", dropna=False).reindex(full_range)

    signal_mask = pd.DataFrame(True, index=ret_wide.index, columns=ret_wide.columns)
    cum_factor = pd.DataFrame(1.0, index=ret_wide.index, columns=ret_wide.columns)
    for k in PRIOR_RETURN_LAGS:
        shifted = ret_wide.shift(k)
        signal_mask &= shifted.notna()
        cum_factor *= 1.0 + shifted.fillna(0.0) / 100.0
    signal_pct = ((cum_factor - 1.0) * 100.0).where(signal_mask)

    eligible = ret_wide.notna() & signal_pct.notna()

    records = []
    for t in full_range:
        elig_mask_t = eligible.loc[t]
        tickers_t = elig_mask_t[elig_mask_t].index
        yyyymm_t = _period_to_yyyymm(t)

        if len(tickers_t) == 0:
            records.append({"yyyymm": yyyymm_t, "n_eligible": 0, "wml": np.nan, "lo_ret": np.nan, "hi_ret": np.nan})
            continue

        r = ret_wide.loc[t, tickers_t]
        sig = signal_pct.loc[t, tickers_t]
        q30, q70 = sig.quantile(0.30), sig.quantile(0.70)

        lo_tickers = tickers_t[sig <= q30]
        hi_tickers = tickers_t[sig > q70]

        lo_ret = float(r.loc[lo_tickers].mean()) if len(lo_tickers) else np.nan
        hi_ret = float(r.loc[hi_tickers].mean()) if len(hi_tickers) else np.nan
        wml = hi_ret - lo_ret if not (np.isnan(lo_ret) or np.isnan(hi_ret)) else np.nan

        records.append({
            "yyyymm": yyyymm_t,
            "n_eligible": int(len(tickers_t)),
            "wml": wml,
            "lo_ret": lo_ret,
            "hi_ret": hi_ret,
        })

    return pd.DataFrame(records).set_index("yyyymm").sort_index()


def _regression_test_all_nan_ticker(fixture_panel: pd.DataFrame) -> None:
    """Regression test for the all-NaN-ret ticker bug (fixed by dropna=False in the
    two pivot_table calls above): a ticker whose `ret` is entirely NaN but whose
    size_col is NOT all-NaN used to make pivot_table's default dropna=True drop that
    ticker from ret_wide but keep it in size_wide, so the two frames had different
    column sets -- the misaligned boolean `&` a few lines up then introduced NaN
    into what must be a strictly boolean eligibility mask, raising
    `ValueError: Cannot mask with non-boolean array containing NA / NaN values`.
    Reproduce by injecting a ticker ("PTAC", matching the bug report's example)
    with ret set entirely to NaN and a valid mktcap, and confirming build_umd no
    longer raises and PTAC is correctly never eligible (all-NaN ret can never
    satisfy the holding-return-present requirement).
    """
    panel = fixture_panel.copy()
    donor = panel[panel["ticker"] == panel["ticker"].iloc[0]].copy()
    donor["ticker"] = "PTAC"
    donor["ret"] = np.nan  # mktcap stays valid -> this is exactly the bug's trigger shape
    panel_with_bug_case = pd.concat([panel, donor], ignore_index=True)

    umd = build_umd(panel_with_bug_case)  # must not raise

    # PTAC must never be part of any cell (its ret is always NaN, so it can never be
    # eligible), and the rest of the panel's results must be UNCHANGED by its presence.
    umd_without_ptac = build_umd(panel)
    pd.testing.assert_frame_equal(umd, umd_without_ptac)
    print("REGRESSION TEST (all-NaN-ret ticker, e.g. PTAC) PASSED: "
          "build_umd no longer raises, and results are unchanged by the all-NaN ticker's presence.")


if __name__ == "__main__":
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    fixture_path = root / "data" / "processed" / "fixture_panel.csv"

    if not fixture_path.exists():
        print(f"No fixture at {fixture_path}. Run `uv run python pipeline/fetch_fixture_panel.py` first.")
    else:
        panel = pd.read_csv(fixture_path)
        print(f"Loaded fixture panel: {panel.shape[0]} rows, {panel['ticker'].nunique()} tickers, "
              f"yyyymm {panel['yyyymm'].min()}-{panel['yyyymm'].max()}")
        print("MACHINERY TEST FIXTURE (30 surviving mega-caps, price-proxy mktcap) -- see "
              "pipeline/fetch_fixture_panel.py docstring. Numbers below are NOT a research result.")

        umd = build_umd(panel)
        print()
        print("UMD (head):")
        print(umd[["umd_vw", "umd_ew", "n_eligible"]].head(15))
        print()
        print("UMD (tail):")
        print(umd[["umd_vw", "umd_ew", "n_eligible"]].tail(5))
        print()
        print("n months with a valid umd_vw:", umd["umd_vw"].notna().sum(), "/", len(umd))
        print("n months with a valid umd_ew:", umd["umd_ew"].notna().sum(), "/", len(umd))

        print()
        _regression_test_all_nan_ticker(panel)
