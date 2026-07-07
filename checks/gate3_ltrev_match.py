"""Gate 3b: does our mechanical LT_Rev reconstruction match Ken French's published
F-F_LT_Reversal_Factor.csv?

Compares `factors.lt_reversal.reconstruct_lt_reversal()` (built from the VW monthly
section of `6_Portfolios_ME_Prior_60_13.csv`) against the published `LT_Rev` column
of `F-F_LT_Reversal_Factor.csv`, month by month, and writes
`reports/gate3_ltrev_match.md`.

This is the reconstruction test that `data/raw/F-F_LT_Reversal_Factor.provenance.md`
and `data/raw/6_Portfolios_ME_Prior_60_13.provenance.md` both explicitly flagged as
NOT yet performed ("recommend the pipeline stage perform the same reconstruction
test... before relying on it as a gate"). This script is that check, run for the
first time.

Tolerance context (stated up front, not used to suppress anything): French publishes
both the factor and its components rounded to 2 decimals. Reconstructing from rounded
components can legitimately differ from the published, independently-rounded factor
by up to ~0.01 due to compounding rounding error -- that is expected and not a bug.
Anything beyond 0.01 is NOT explainable by rounding alone and is flagged as such,
never suppressed or rounded away.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from factors.lt_reversal import reconstruct_lt_reversal
from pipeline.french import load_section

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
REPORT_PATH = ROOT / "reports" / "gate3_ltrev_match.md"

ROUNDING_TOLERANCE = 0.01  # see module docstring

FACTOR_NAME = "LT_Rev"
RECON_COL = "LT_Rev_reconstructed"
PUB_COL = "LT_Rev_published"
PORTFOLIOS_FILE = "6_Portfolios_ME_Prior_60_13.csv"
FACTOR_FILE = "F-F_LT_Reversal_Factor.csv"
PUBLISHED_COLUMN = "LT_Rev"
FORMULA_TEXT = (
    "`LT_Rev_t = 0.5*(SMALL LoPRIOR + BIG LoPRIOR) - 0.5*(SMALL HiPRIOR + BIG HiPRIOR)`"
)


def run_gate() -> dict:
    portfolios_csv = RAW / PORTFOLIOS_FILE
    factor_csv = RAW / FACTOR_FILE

    reconstructed = reconstruct_lt_reversal(portfolios_csv, verbose=True)
    published_df = load_section(factor_csv, "monthly", verbose=True)
    published = published_df[PUBLISHED_COLUMN]
    published.name = PUB_COL

    pub_periods = set(published.index)
    all_recon_periods = set(reconstructed.index)

    only_in_reconstructed = sorted(all_recon_periods - pub_periods)
    only_in_published = sorted(pub_periods - all_recon_periods)
    overlap_periods = sorted(all_recon_periods & pub_periods)

    combined = pd.concat(
        [reconstructed.rename(RECON_COL), published.rename(PUB_COL)],
        axis=1,
        join="inner",
    ).sort_index()

    both_present = combined.dropna()
    nan_dropped_periods = sorted(set(combined.index) - set(both_present.index))

    diff = (both_present[RECON_COL] - both_present[PUB_COL]).round(10)
    abs_diff = diff.abs()

    n_overlap = len(both_present)
    eps = 1e-6
    exact_match = abs_diff[abs_diff < eps]
    off_by_exactly_001 = abs_diff[(abs_diff - ROUNDING_TOLERANCE).abs() < eps]
    off_by_more = abs_diff[abs_diff > ROUNDING_TOLERANCE + eps]
    other_rounding = abs_diff[
        (abs_diff >= eps) & (abs_diff < ROUNDING_TOLERANCE - eps)
    ]

    max_abs_diff = abs_diff.max() if n_overlap else float("nan")
    mean_abs_diff = abs_diff.mean() if n_overlap else float("nan")
    diff_value_counts = {
        round(float(v), 6): int(c) for v, c in abs_diff.value_counts().sort_index().items()
    }

    flagged_months = []
    for period in off_by_more.index:
        flagged_months.append(
            {
                "period": int(period),
                "reconstructed": float(both_present.loc[period, RECON_COL]),
                "published": float(both_present.loc[period, PUB_COL]),
                "abs_diff": float(abs_diff.loc[period]),
            }
        )
    flagged_months.sort(key=lambda r: r["period"])

    result = {
        "n_overlap": n_overlap,
        "date_range": (int(min(overlap_periods)), int(max(overlap_periods))) if overlap_periods else None,
        "n_exact_match": int(len(exact_match)),
        "n_off_by_exactly_001": int(len(off_by_exactly_001)),
        "n_off_by_other_rounding": int(len(other_rounding)),
        "n_off_by_more": int(len(off_by_more)),
        "flagged_months": flagged_months,
        "max_abs_diff": float(max_abs_diff),
        "mean_abs_diff": float(mean_abs_diff),
        "diff_value_counts": diff_value_counts,
        "only_in_reconstructed": [int(p) for p in only_in_reconstructed],
        "only_in_published": [int(p) for p in only_in_published],
        "nan_dropped_periods": [int(p) for p in nan_dropped_periods],
        "n_reconstructed_total": int(len(reconstructed)),
        "n_published_total": int(len(published)),
    }
    return result


def render_report(result: dict) -> str:
    lines = []
    lines.append(f"# Gate 3: {FACTOR_NAME} (Long-Term Reversal) factor reconstruction match report")
    lines.append("")
    lines.append(
        f"Formula (as stated by `data/raw/{FACTOR_FILE}`'s own file header): {FORMULA_TEXT} "
        "-- LT_Rev is the average of the returns on two (big and small) LOW prior "
        "return portfolios minus the average of the returns on two HIGH prior return "
        "portfolios (long losers, short winners -- same reversal sign convention as "
        "ST_Rev). This matches the formula given in the task instructions verbatim; "
        "no discrepancy was found between the instructed formula and the file's own "
        "stated construction. Note: the file's own OPENING descriptive sentence "
        "mislabels this file as containing \"a momentum factor\" -- a copy-paste "
        "artifact from French's momentum file template, per this repo's own "
        "`data/raw/F-F_LT_Reversal_Factor.provenance.md`. The formula sentence "
        "immediately after it, and the `LT_Rev` column name, correctly identify this "
        "as a reversal (Low minus High) construction, which is what was used here."
    )
    lines.append("")
    lines.append(
        f"Reconstruction: {FORMULA_TEXT} from the VALUE-WEIGHTED MONTHLY section of "
        f"`data/raw/{PORTFOLIOS_FILE}` (prior return window: month -60 to -13), "
        "compared against the published `LT_Rev` column (monthly section) of "
        f"`data/raw/{FACTOR_FILE}`."
    )
    lines.append("")
    lines.append(
        "This is the reconstruction cross-check that "
        f"`data/raw/{FACTOR_FILE.replace('.csv', '.provenance.md')}` and "
        f"`data/raw/{PORTFOLIOS_FILE.replace('.csv', '.provenance.md')}` both "
        "explicitly flagged as a to-do, not yet performed at acquisition time "
        "(\"recommend the pipeline stage perform the same reconstruction test... "
        "before relying on it as a gate\"). This script is that check, run here for "
        "the first time."
    )
    lines.append("")
    lines.append(
        "**Precision context**: French publishes both the factor and its components "
        "rounded to 2 decimals, so reconstructing from rounded components can "
        f"legitimately differ from the published factor by up to {ROUNDING_TOLERANCE} "
        "due to compounding rounding error. That is expected and is NOT evidence of a "
        f"pipeline bug. Any difference greater than {ROUNDING_TOLERANCE} is NOT explainable "
        "by rounding and is flagged below, not suppressed."
    )
    lines.append("")
    lines.append("## Summary statistics")
    lines.append("")
    dr = result["date_range"]
    lines.append(f"- Overlapping months compared: **{result['n_overlap']}**")
    lines.append(f"- Date range compared: **{dr[0]}** to **{dr[1]}**" if dr else "- Date range compared: n/a (no overlap)")
    lines.append(f"- Exact match at 2 decimals: **{result['n_exact_match']}**")
    lines.append(f"- Off by exactly 0.01: **{result['n_off_by_exactly_001']}**")
    lines.append(f"- Off by more than 0.01 (NOT rounding-explainable): **{result['n_off_by_more']}**")
    lines.append(f"- Max absolute difference: **{result['max_abs_diff']:.10f}**")
    lines.append(f"- Mean absolute difference: **{result['mean_abs_diff']:.10f}**")
    lines.append("")
    lines.append(
        f"Note: the three buckets above (exact / exactly 0.01 / more than 0.01) do "
        f"NOT partition all overlapping months in this dataset. There is a fourth, real cluster "
        f"of **{result['n_off_by_other_rounding']}** months at a non-zero absolute difference "
        f"strictly between 0 and 0.01. Reported below in full rather than folded silently into "
        f"either named bucket."
    )
    lines.append("")
    lines.append("### Full distribution of |reconstructed - published| (not fudged away)")
    lines.append("")
    lines.append("| abs diff | count |")
    lines.append("|---|---|")
    for v, c in result["diff_value_counts"].items():
        lines.append(f"| {v:.6f} | {c} |")
    total_check = sum(result["diff_value_counts"].values())
    lines.append("")
    lines.append(
        f"Sum of counts across all observed diff values: {total_check} "
        f"(cross-check against overlapping months = {result['n_overlap']})."
    )
    lines.append("")
    lines.append(
        "Non-zero differences in the 0-0.01 band are consistent with averaging portfolio "
        "returns that are themselves already rounded to 2 decimals before being combined "
        "(e.g. 0.005 = one half of a single 0.01 rounding step surviving the averaging "
        "arithmetic; 0.01 = two such steps compounding without canceling)."
    )
    lines.append("")

    lines.append("## Months present in one series but not the other")
    lines.append("")
    if not result["only_in_reconstructed"] and not result["only_in_published"]:
        lines.append("None -- every month with a numeric value in one series has a matching period key in the other.")
    else:
        if result["only_in_reconstructed"]:
            lines.append(f"- Periods only in reconstructed series ({len(result['only_in_reconstructed'])}): {result['only_in_reconstructed']}")
        if result["only_in_published"]:
            lines.append(f"- Periods only in published series ({len(result['only_in_published'])}): {result['only_in_published']}")
    lines.append("")
    if result["nan_dropped_periods"]:
        lines.append(
            f"- Periods present as a period key in both series but dropped from the numeric "
            f"comparison because one side was NaN (missing-sentinel month): "
            f"{result['nan_dropped_periods']}"
        )
    else:
        lines.append("- No period had a NaN (missing-sentinel) value on either side within the overlap.")
    lines.append("")

    lines.append("## Months off by more than 0.01 (flagged, not suppressed)")
    lines.append("")
    if not result["flagged_months"]:
        lines.append("**None.** Every overlapping month is within the 0.01 rounding-explainable band.")
    else:
        lines.append(f"**{len(result['flagged_months'])} month(s) exceed the 0.01 rounding-explainable band.** Every one is listed below, none folded or sampled.")
        lines.append("")
        lines.append("| Period (YYYYMM) | Reconstructed | Published | Abs diff |")
        lines.append("|---|---|---|---|")
        for row in result["flagged_months"]:
            lines.append(
                f"| {row['period']} | {row['reconstructed']:.4f} | {row['published']:.4f} | {row['abs_diff']:.4f} |"
            )
    lines.append("")

    lines.append("## Totals (for context)")
    lines.append("")
    lines.append(f"- Total months in reconstructed series (incl. any not overlapping): {result['n_reconstructed_total']}")
    lines.append(f"- Total months in published series (incl. any not overlapping): {result['n_published_total']}")
    lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    result = run_gate()
    report = render_report(result)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report)

    print()
    print(f"Wrote {REPORT_PATH}")
    print()
    print("=== Gate 3 (LT_Rev) result summary ===")
    for k, v in result.items():
        print(f"{k}: {v}")
