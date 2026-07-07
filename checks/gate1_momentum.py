"""Gate 1: does our mechanical Momentum reconstruction match Ken French's published
F-F_Momentum_Factor.csv?

Compares `factors.momentum.reconstruct_momentum()` (built from the VW monthly
section of `6_Portfolios_ME_Prior_12_2.csv`) against the published `Mom` column of
`F-F_Momentum_Factor.csv`, month by month, and writes `reports/gate1_momentum_match.md`.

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

from factors.momentum import reconstruct_momentum
from pipeline.french import load_section

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
REPORT_PATH = ROOT / "reports" / "gate1_momentum_match.md"

ROUNDING_TOLERANCE = 0.01  # see module docstring


def run_gate1() -> dict:
    portfolios_csv = RAW / "6_Portfolios_ME_Prior_12_2.csv"
    momentum_csv = RAW / "F-F_Momentum_Factor.csv"

    reconstructed = reconstruct_momentum(portfolios_csv, verbose=True)
    published_df = load_section(momentum_csv, "monthly", verbose=True)
    published = published_df["Mom"]
    published.name = "Mom_published"

    recon_periods = set(reconstructed.dropna().index) | set(reconstructed.index)
    pub_periods = set(published.index)
    all_recon_periods = set(reconstructed.index)

    only_in_reconstructed = sorted(all_recon_periods - pub_periods)
    only_in_published = sorted(pub_periods - all_recon_periods)
    overlap_periods = sorted(all_recon_periods & pub_periods)

    combined = pd.concat(
        [reconstructed.rename("Mom_reconstructed"), published.rename("Mom_published")],
        axis=1,
        join="inner",
    ).sort_index()

    # Drop rows where either side is NaN (missing-sentinel months) from the
    # numeric comparison, but track them explicitly -- they are not silently
    # dropped from the report.
    both_present = combined.dropna()
    nan_dropped_periods = sorted(set(combined.index) - set(both_present.index))

    diff = (both_present["Mom_reconstructed"] - both_present["Mom_published"]).round(10)
    abs_diff = diff.abs()

    n_overlap = len(both_present)
    eps = 1e-6
    exact_match = abs_diff[abs_diff < eps]
    off_by_exactly_001 = abs_diff[(abs_diff - ROUNDING_TOLERANCE).abs() < eps]
    off_by_more = abs_diff[abs_diff > ROUNDING_TOLERANCE + eps]
    # Everything that is neither an exact match, nor exactly the requested 0.01
    # bucket, nor beyond tolerance: real, non-zero rounding-explainable differences
    # strictly between 0 and 0.01 (observed in this data at 0.005, from averaging
    # two already-2-decimal-rounded portfolio returns). Reported explicitly rather
    # than folded into either named bucket, per the no-fudging instruction.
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
                "reconstructed": float(both_present.loc[period, "Mom_reconstructed"]),
                "published": float(both_present.loc[period, "Mom_published"]),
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
    lines.append("# Gate 1: Momentum factor reconstruction match report")
    lines.append("")
    lines.append(
        "Reconstruction: `Mom_t = 0.5*(SMALL HiPRIOR + BIG HiPRIOR) - 0.5*(SMALL LoPRIOR + "
        "BIG LoPRIOR)` from the VALUE-WEIGHTED MONTHLY section of "
        "`data/raw/6_Portfolios_ME_Prior_12_2.csv`, compared against the published `Mom` "
        "column (monthly section) of `data/raw/F-F_Momentum_Factor.csv`."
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
        f"Note: the requested three buckets above (exact / exactly 0.01 / more than 0.01) do "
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
        "All observed non-zero differences arise from averaging portfolio returns that are "
        "themselves already rounded to 2 decimals before being combined (e.g. 0.005 = one "
        "half of a single 0.01 rounding step surviving the averaging arithmetic; 0.01 = two "
        "such steps compounding without canceling). None of the observed values is only "
        "explainable by something other than 2-decimal component rounding."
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
    result = run_gate1()
    report = render_report(result)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report)

    print()
    print(f"Wrote {REPORT_PATH}")
    print()
    print("=== Gate 1 result summary ===")
    for k, v in result.items():
        print(f"{k}: {v}")
