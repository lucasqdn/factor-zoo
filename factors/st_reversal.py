"""Mechanical reconstruction of the Fama-French Short-Term Reversal factor (ST_Rev).

ST_Rev_t is defined (per Ken French's own file header for F-F_ST_Reversal_Factor.csv)
as:

    ST_Rev_t = 0.5 * (SMALL LoPRIOR_t + BIG LoPRIOR_t)
             - 0.5 * (SMALL HiPRIOR_t + BIG HiPRIOR_t)

i.e. the average return on the two (small, big) VALUE-WEIGHTED LOW-prior-return
portfolios minus the average return on the two value-weighted HIGH-prior-return
portfolios -- note the sign is the mirror image of Momentum's construction
(`factors/momentum.py`): reversal is long losers, short winners. Prior return here
is the most recent month's return (the "-1,-1" window), from the independent 2
(size) x 3 (prior return) sort published in `6_Portfolios_ME_Prior_1_0.csv`.

This module reconstructs ST_Rev purely from that published-components file -- it
does not read the already-published ST_Rev series at all.
`checks/gate3_strev_match.py` is what compares this reconstruction against the
published series.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

# Allow running this file directly (`uv run python factors/st_reversal.py`) as well
# as as a module: make sure the repo root is on sys.path so `pipeline` resolves.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.french import load_section

REQUIRED_COLUMNS = ("SMALL HiPRIOR", "BIG HiPRIOR", "SMALL LoPRIOR", "BIG LoPRIOR")


def reconstruct_st_reversal(portfolios_csv: str | Path, *, section: str = "vw_monthly", verbose: bool = True) -> pd.Series:
    """Reconstruct ST_Rev_t = 0.5*(SmallLo+BigLo) - 0.5*(SmallHi+BigHi) from one
    section of a `6_Portfolios_ME_Prior_1_0.csv`-shaped file.

    Returns a pd.Series named "ST_Rev_reconstructed", indexed by YYYYMM period, in
    the same units (percent, i.e. not divided by 100) as the published components.
    """
    df = load_section(portfolios_csv, section, verbose=verbose)

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"{section} section is missing required column(s) {missing}; "
            f"got columns {list(df.columns)}"
        )

    st_rev = 0.5 * (df["SMALL LoPRIOR"] + df["BIG LoPRIOR"]) - 0.5 * (
        df["SMALL HiPRIOR"] + df["BIG HiPRIOR"]
    )
    st_rev.name = "ST_Rev_reconstructed"
    return st_rev


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    portfolios_csv = root / "data" / "raw" / "6_Portfolios_ME_Prior_1_0.csv"

    st_rev = reconstruct_st_reversal(portfolios_csv)
    print()
    print("Reconstructed ST_Rev (head):")
    print(st_rev.head())
    print("Reconstructed ST_Rev (tail):")
    print(st_rev.tail())
    print("n months:", st_rev.shape[0], "range:", st_rev.index.min(), "-", st_rev.index.max())
    print("NaN count:", st_rev.isna().sum())
