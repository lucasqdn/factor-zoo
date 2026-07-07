"""Mechanical reconstruction of the Fama-French Momentum factor (Mom / UMD).

Mom_t is defined (per Ken French's own file header for F-F_Momentum_Factor.csv) as:

    Mom_t = 0.5 * (SMALL HiPRIOR_t + BIG HiPRIOR_t)
          - 0.5 * (SMALL LoPRIOR_t + BIG LoPRIOR_t)

i.e. the average return on the two (small, big) VALUE-WEIGHTED high-prior-return
portfolios minus the average return on the two value-weighted low-prior-return
portfolios, from the independent 2 (size) x 3 (prior return[-12,-2]) sort published
in `6_Portfolios_ME_Prior_12_2.csv`.

This module reconstructs Mom purely from that published-components file -- it does
not read the already-published Mom series at all. `checks/gate1_momentum.py` is
what compares this reconstruction against the published series.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

# Allow running this file directly (`uv run python factors/momentum.py`) as well as
# as a module (`uv run python -m factors.momentum`): make sure the repo root (parent
# of this file's directory) is on sys.path so `pipeline` resolves either way.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.french import load_section

REQUIRED_COLUMNS = ("SMALL HiPRIOR", "BIG HiPRIOR", "SMALL LoPRIOR", "BIG LoPRIOR")


def reconstruct_momentum(portfolios_csv: str | Path, *, section: str = "vw_monthly", verbose: bool = True) -> pd.Series:
    """Reconstruct Mom_t = 0.5*(SmallHi+BigHi) - 0.5*(SmallLo+BigLo) from one
    section of a `6_Portfolios_ME_Prior_12_2.csv`-shaped file.

    `section`: which of French's own sections to use as the four component
    portfolios -- "vw_monthly" (default; gate 1's ground-truth reconstruction,
    matches the published VW `Mom` factor) or "ew_monthly" (French's own
    EQUAL-WEIGHTED analog of the same 2x3 sort -- there is no single published
    "EW Mom" factor file, so this is how gate 2 gets an apples-to-apples
    EW-weighting-only comparison point against our EW underlying-data rebuild,
    isolating the weighting-scheme effect from every other divergence source).

    Returns a pd.Series named "Mom_reconstructed", indexed by YYYYMM period, in the
    same units (percent, i.e. not divided by 100) as the published components.
    """
    df = load_section(portfolios_csv, section, verbose=verbose)

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"{section} section is missing required column(s) {missing}; "
            f"got columns {list(df.columns)}"
        )

    mom = 0.5 * (df["SMALL HiPRIOR"] + df["BIG HiPRIOR"]) - 0.5 * (
        df["SMALL LoPRIOR"] + df["BIG LoPRIOR"]
    )
    mom.name = "Mom_reconstructed"
    return mom


def load_french_firm_counts(portfolios_csv: str | Path, *, verbose: bool = True) -> pd.Series:
    """French's eligible-universe size per month: sum of the `firm_counts` section's
    six columns (SmallLo+SmallMed+SmallHi+BigLo+BigMed+BigHi), i.e. the total number
    of stocks French's construction placed into ANY of the 6 cells that month. Used
    by gate 2 to compare against our own `n_eligible` coverage, month by month.
    """
    df = load_section(portfolios_csv, "firm_counts", verbose=verbose)
    total = df.sum(axis=1)
    total.name = "french_firm_count"
    return total


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    portfolios_csv = root / "data" / "raw" / "6_Portfolios_ME_Prior_12_2.csv"

    mom = reconstruct_momentum(portfolios_csv)
    print()
    print("Reconstructed Mom (head):")
    print(mom.head())
    print("Reconstructed Mom (tail):")
    print(mom.tail())
    print("n months:", mom.shape[0], "range:", mom.index.min(), "-", mom.index.max())
    print("NaN count:", mom.isna().sum())
