"""Mechanical reconstruction of the Fama-French Long-Term Reversal factor (LT_Rev).

LT_Rev_t is defined (per Ken French's own file header for F-F_LT_Reversal_Factor.csv)
as:

    LT_Rev_t = 0.5 * (SMALL LoPRIOR_t + BIG LoPRIOR_t)
             - 0.5 * (SMALL HiPRIOR_t + BIG HiPRIOR_t)

i.e. the average return on the two (small, big) VALUE-WEIGHTED LOW-prior-return
portfolios minus the average return on the two value-weighted HIGH-prior-return
portfolios -- same Low-minus-High reversal sign convention as ST_Rev
(`factors/st_reversal.py`), but with prior return measured over the -60 to -13
month window, from the independent 2 (size) x 3 (prior return) sort published in
`6_Portfolios_ME_Prior_60_13.csv`.

Note: F-F_LT_Reversal_Factor.csv's own opening descriptive sentence mislabels this
file as containing "a momentum factor" (a copy-paste artifact from French's momentum
file template, per `data/raw/F-F_LT_Reversal_Factor.provenance.md`) -- the formula
sentence immediately after it, and the `LT_Rev` column name, correctly identify it as
a reversal (Low minus High) construction, which is what this module implements.

This module reconstructs LT_Rev purely from the published-components file -- it does
not read the already-published LT_Rev series at all. `checks/gate3_ltrev_match.py`
is what compares this reconstruction against the published series.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

# Allow running this file directly (`uv run python factors/lt_reversal.py`) as well
# as as a module: make sure the repo root is on sys.path so `pipeline` resolves.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.french import load_section

REQUIRED_COLUMNS = ("SMALL HiPRIOR", "BIG HiPRIOR", "SMALL LoPRIOR", "BIG LoPRIOR")


def reconstruct_lt_reversal(portfolios_csv: str | Path, *, section: str = "vw_monthly", verbose: bool = True) -> pd.Series:
    """Reconstruct LT_Rev_t = 0.5*(SmallLo+BigLo) - 0.5*(SmallHi+BigHi) from one
    section of a `6_Portfolios_ME_Prior_60_13.csv`-shaped file.

    Returns a pd.Series named "LT_Rev_reconstructed", indexed by YYYYMM period, in
    the same units (percent, i.e. not divided by 100) as the published components.
    """
    df = load_section(portfolios_csv, section, verbose=verbose)

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"{section} section is missing required column(s) {missing}; "
            f"got columns {list(df.columns)}"
        )

    lt_rev = 0.5 * (df["SMALL LoPRIOR"] + df["BIG LoPRIOR"]) - 0.5 * (
        df["SMALL HiPRIOR"] + df["BIG HiPRIOR"]
    )
    lt_rev.name = "LT_Rev_reconstructed"
    return lt_rev


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    portfolios_csv = root / "data" / "raw" / "6_Portfolios_ME_Prior_60_13.csv"

    lt_rev = reconstruct_lt_reversal(portfolios_csv)
    print()
    print("Reconstructed LT_Rev (head):")
    print(lt_rev.head())
    print("Reconstructed LT_Rev (tail):")
    print(lt_rev.tail())
    print("n months:", lt_rev.shape[0], "range:", lt_rev.index.min(), "-", lt_rev.index.max())
    print("NaN count:", lt_rev.isna().sum())
