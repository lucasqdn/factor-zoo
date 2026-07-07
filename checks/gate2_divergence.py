"""Gate 2: how far does a UMD series built from underlying stock-level data diverge
from Ken French's published Mom factor?

Unlike gate 1 (which asks "does our reconstruction match published French to the
decimal, using French's OWN published component portfolios") gate 2 is not a
match/no-match gate -- it is a MEASUREMENT gate. Any underlying-data reconstruction
is expected to diverge from French's CRSP-based, NYSE-breakpoint, survivorship-
corrected series; the entire point of phase 2 onward is to characterize and attribute
that divergence, not to eliminate it. Do not treat a low correlation or a large
tracking error as a failure here -- report it.

The comparator (`compare_to_french`) is deliberately generic: it takes ANY
reconstructed monthly series (a `pd.Series` indexed by yyyymm, in percent) and
compares it against published French Mom, so the same code path can be re-run
against attribution variants (VW vs EW, different breakpoint rules, different
lag conventions, etc.) without rewriting the comparison logic per variant.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.french import load_section
from factors.momentum import load_french_firm_counts, reconstruct_momentum

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

PORTFOLIOS_CSV = RAW / "6_Portfolios_ME_Prior_12_2.csv"

# Coverage-floor rule for the headline "where does our data become usable" cutoff --
# see run_full_decomposition() for where this is applied and justified in the report.
MIN_ELIGIBLE_FOR_START = 300


def _decade_of(yyyymm_index: pd.Index) -> pd.Index:
    """Real calendar decade from a YYYYMM index (year*100+month) -- extract the year
    FIRST, then bucket it. (`yyyymm // 10 * 10` directly zeroes the wrong digit; see
    the bug this project already caught and fixed in `compare_to_french`.)"""
    year = yyyymm_index // 100
    return year // 10 * 10


def load_published_mom() -> pd.Series:
    df = load_section(RAW / "F-F_Momentum_Factor.csv", "monthly", verbose=False)
    s = df["Mom"].copy()
    s.name = "published"
    return s


def compare_to_french(reconstructed: pd.Series, published: pd.Series) -> dict:
    """Compare `reconstructed` (yyyymm-indexed, percent) against `published` (same)
    over their overlapping window. Returns a dict of stats; does not write anything.
    """
    reconstructed = reconstructed.dropna()
    reconstructed.name = "reconstructed"
    combined = pd.concat([reconstructed, published.rename("published")], axis=1, join="inner").dropna()

    if combined.empty:
        return {
            "n_overlap": 0,
            "date_range": None,
            "correlation": float("nan"),
            "mean_reconstructed": float("nan"),
            "mean_published": float("nan"),
            "tracking_error_std": float("nan"),
            "mean_diff": float("nan"),
            "max_abs_diff": float("nan"),
            "decade_table": pd.DataFrame(),
            "combined": combined,
        }

    diff = combined["reconstructed"] - combined["published"]
    decade_groups = combined.assign(decade=_decade_of(combined.index))
    decade_rows = []
    for dec, grp in decade_groups.groupby("decade"):
        n = len(grp)
        corr = grp["reconstructed"].corr(grp["published"]) if n >= 3 else float("nan")
        decade_rows.append(
            {
                "decade": f"{int(dec)}s",
                "n_months": n,
                "mean_reconstructed": grp["reconstructed"].mean(),
                "mean_published": grp["published"].mean(),
                "corr": corr,
            }
        )
    decade_table = pd.DataFrame(decade_rows)

    result = {
        "n_overlap": len(combined),
        "date_range": (int(combined.index.min()), int(combined.index.max())),
        "correlation": float(combined["reconstructed"].corr(combined["published"])) if len(combined) >= 3 else float("nan"),
        "mean_reconstructed": float(combined["reconstructed"].mean()),
        "mean_published": float(combined["published"].mean()),
        "tracking_error_std": float(diff.std()),
        "mean_diff": float(diff.mean()),
        "max_abs_diff": float(diff.abs().max()),
        "decade_table": decade_table,
        "combined": combined,
    }
    return result


def cumulative_return_chart(combined: pd.DataFrame, out_path: Path, title: str) -> None:
    """Plot cumulative growth of 1 unit for both series over the overlap window."""
    cum_recon = (1 + combined["reconstructed"] / 100).cumprod()
    cum_pub = (1 + combined["published"] / 100).cumprod()

    fig, ax = plt.subplots(figsize=(9, 5))
    x = combined.index.astype(str)
    ax.plot(x, cum_recon.values, label="reconstructed", linewidth=1.5)
    ax.plot(x, cum_pub.values, label="published (French Mom)", linewidth=1.5)
    ax.set_title(title)
    ax.set_ylabel("cumulative growth of 1 unit")
    ax.set_xlabel("yyyymm")
    n = len(x)
    step = max(1, n // 12)
    ax.set_xticks(range(0, n, step))
    ax.set_xticklabels([x[i] for i in range(0, n, step)], rotation=45, ha="right")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=130)
    plt.close(fig)


def render_report(result: dict, label: str, source_note: str) -> str:
    lines = []
    lines.append(f"# Gate 2 divergence report: {label}")
    lines.append("")
    lines.append(source_note)
    lines.append("")
    lines.append(
        "This is a MEASUREMENT, not a match/no-match gate. Divergence from published "
        "French Mom is expected here -- gate 2 exists to characterize and attribute it, "
        "not to eliminate it."
    )
    lines.append("")

    if result["n_overlap"] == 0:
        lines.append("**No overlapping months between the reconstructed and published series.**")
        return "\n".join(lines)

    dr = result["date_range"]
    lines.append("## Summary statistics")
    lines.append("")
    lines.append(f"- Overlapping months: **{result['n_overlap']}** ({dr[0]}-{dr[1]})")
    lines.append(f"- Correlation (reconstructed vs published), full overlap: **{result['correlation']:.4f}**")
    lines.append(f"- Mean monthly return, reconstructed: **{result['mean_reconstructed']:.4f}**")
    lines.append(f"- Mean monthly return, published: **{result['mean_published']:.4f}**")
    lines.append(f"- Tracking error (std of reconstructed - published): **{result['tracking_error_std']:.4f}**")
    lines.append(f"- Mean difference (reconstructed - published): **{result['mean_diff']:.4f}**")
    lines.append(f"- Max absolute difference: **{result['max_abs_diff']:.4f}**")
    lines.append("")

    lines.append("## Per-decade table")
    lines.append("")
    dt = result["decade_table"]
    lines.append("| decade | n months | mean reconstructed | mean published | corr |")
    lines.append("|---|---|---|---|---|")
    for _, row in dt.iterrows():
        corr_str = f"{row['corr']:.4f}" if pd.notna(row["corr"]) else "n/a (<3 months)"
        lines.append(
            f"| {row['decade']} | {int(row['n_months'])} | {row['mean_reconstructed']:.4f} | "
            f"{row['mean_published']:.4f} | {corr_str} |"
        )
    lines.append("")

    return "\n".join(lines)


def run_gate2(reconstructed: pd.Series, label: str, source_note: str) -> dict:
    """Full gate-2 pipeline for one reconstructed series: compare, chart, report."""
    published = load_published_mom()
    result = compare_to_french(reconstructed, published)

    slug = label.lower().replace(" ", "_").replace("/", "_")
    report_path = REPORTS / f"gate2_divergence_{slug}.md"
    chart_path = REPORTS / f"gate2_divergence_{slug}_cumulative_return.png"

    report_text = render_report(result, label, source_note)
    if result["n_overlap"] > 0:
        cumulative_return_chart(result["combined"], chart_path, f"Cumulative return: {label} vs published French Mom")
        report_text += f"\n## Chart\n\n![cumulative return]({chart_path.name})\n"

    report_path.write_text(report_text)
    print(f"Wrote {report_path}")
    if result["n_overlap"] > 0:
        print(f"Wrote {chart_path}")
    return result


def run_fixture_machinery_test() -> None:
    """The phase-2-preliminary machinery test against the 30-ticker fixture (kept
    for reuse/regression -- NOT what `__main__` runs now that real underlying data
    is available; call this explicitly if you want to re-check the fixture path)."""
    from factors.momentum_underlying import build_umd

    fixture_path = ROOT / "data" / "processed" / "fixture_panel.csv"
    if not fixture_path.exists():
        print(f"No fixture at {fixture_path}. Run `uv run python pipeline/fetch_fixture_panel.py` first.")
        return

    panel = pd.read_csv(fixture_path)
    print(f"Loaded fixture panel: {panel.shape[0]} rows, {panel['ticker'].nunique()} tickers, "
          f"yyyymm {panel['yyyymm'].min()}-{panel['yyyymm'].max()}")

    machinery_test_note = (
        "**MACHINERY TEST, NOT A RESEARCH RESULT.** Built from `data/processed/fixture_panel.csv`: "
        "30 real, currently-listed large-cap US tickers pulled from Yahoo Finance "
        "(see `pipeline/fetch_fixture_panel.py`), i.e. maximal survivorship bias by construction "
        "(every name here is a long-lived winner still trading today), and the `mktcap` column is "
        "a real adjusted-close PRICE reused as a proxy -- not a true market capitalization, since "
        "no free anonymous source of historical shares-outstanding was available. This run exists "
        "only to prove the construction and comparator code execute end to end and align dates "
        "correctly. The statistics below are expected to look nothing like a real momentum factor "
        "and should not be interpreted as one."
    )

    umd = build_umd(panel)
    print(f"n months with valid umd_vw: {umd['umd_vw'].notna().sum()}, umd_ew: {umd['umd_ew'].notna().sum()}")

    for variant in ("vw", "ew"):
        series = umd[f"umd_{variant}"].dropna()
        result = run_gate2(series, f"fixture_{variant}", machinery_test_note)
        print(f"[{variant}] n_overlap={result['n_overlap']}, corr={result['correlation']}, "
              f"mean_diff={result['mean_diff']}, tracking_error_std={result['tracking_error_std']}")


# ============================================================================
# Phase 2 FULL RUN: the real divergence decomposition against real underlying
# stock-level data (data/raw/underlying/), not the fixture.
#
# Because honest value weights are impossible from this data (no free historical
# shares-outstanding, see data/raw/underlying/FORMAT.md), this is NOT a single
# reconstruction-vs-published comparison. It is a DECOMPOSITION: each pairwise
# comparison below isolates one named effect, so a large divergence can be
# attributed to a specific mechanism instead of reported as one undifferentiated
# "our number doesn't match" result.
#
#   Effect 1 (weighting, pure):        French VW Mom        vs French EW analog
#   Effect 2 (universe/survivorship):  French EW analog      vs our EW 2x3 (variant A)
#                                       French EW analog      vs our EW WML (variant B)
#   Coverage:                          our eligible count    vs French firm count
#   Direction:                         four legs (SmallLo/SmallHi/BigLo/BigHi),
#                                       ours vs French's EW component portfolios
# ============================================================================


def leg_comparison(umd_a: pd.DataFrame, french_ew_components: pd.DataFrame, start_month: int | None) -> pd.DataFrame:
    leg_map = {
        "SmallLo": "SMALL LoPRIOR",
        "SmallHi": "SMALL HiPRIOR",
        "BigLo": "BIG LoPRIOR",
        "BigHi": "BIG HiPRIOR",
    }
    rows = []
    for our_col, french_col in leg_map.items():
        ours_series = umd_a[f"{our_col}_ew"].dropna()
        french_series = french_ew_components[french_col]
        combined = pd.concat(
            [ours_series.rename("ours"), french_series.rename("french")], axis=1, join="inner"
        ).dropna()
        if start_month is not None:
            combined = combined.loc[combined.index >= start_month]
        n = len(combined)
        spread = combined["ours"] - combined["french"] if n else pd.Series(dtype=float)
        rows.append(
            {
                "leg": our_col,
                "n_months": n,
                "mean_ours": float(combined["ours"].mean()) if n else float("nan"),
                "mean_french": float(combined["french"].mean()) if n else float("nan"),
                "mean_spread_ours_minus_french": float(spread.mean()) if n else float("nan"),
                "corr": float(combined["ours"].corr(combined["french"])) if n >= 3 else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def coverage_table(eligible_a: pd.Series, eligible_b: pd.Series, french_counts: pd.Series) -> pd.DataFrame:
    df = pd.concat(
        [eligible_a.rename("ours_2x3"), eligible_b.rename("ours_wml"), french_counts.rename("french")],
        axis=1,
        join="outer",
    ).sort_index()
    rows = []
    for dec, grp in df.assign(decade=_decade_of(df.index)).groupby("decade"):
        mean_french = grp["french"].mean()
        rows.append(
            {
                "decade": f"{int(dec)}s",
                "n_months": len(grp),
                "mean_ours_2x3": grp["ours_2x3"].mean(),
                "mean_ours_wml": grp["ours_wml"].mean(),
                "mean_french": mean_french,
                "coverage_ratio_2x3": (grp["ours_2x3"].mean() / mean_french) if pd.notna(mean_french) and mean_french else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def run_full_decomposition() -> dict:
    from pipeline.underlying import load_or_build_panel
    from factors.momentum_underlying import build_umd, build_wml

    print("Loading French published series (VW Mom, EW analog, firm counts)...")
    vw_mom = reconstruct_momentum(PORTFOLIOS_CSV, section="vw_monthly", verbose=True)
    ew_mom = reconstruct_momentum(PORTFOLIOS_CSV, section="ew_monthly", verbose=True)
    french_ew_components = load_section(PORTFOLIOS_CSV, "ew_monthly", verbose=False)
    french_firm_counts = load_french_firm_counts(PORTFOLIOS_CSV, verbose=True)

    print("Loading underlying monthly panel (cached parquet if available)...")
    panel = load_or_build_panel()
    print(
        f"panel: {panel.shape[0]} rows, {panel['ticker'].nunique()} tickers, "
        f"yyyymm {panel['yyyymm'].min()}-{panel['yyyymm'].max()}"
    )

    print("Building variant A: EW 2x3 (dollar-volume size proxy, compute_vw=False)...")
    umd_a = build_umd(panel, size_col="dollar_volume", compute_vw=False, compute_ew=True)
    print("Building variant B: EW momentum-only terciles (WML, no size dimension)...")
    wml_b = build_wml(panel)

    effect1 = compare_to_french(ew_mom, vw_mom)  # weighting only, both sides French
    effect2a = compare_to_french(umd_a["umd_ew"].dropna(), ew_mom)
    effect2b = compare_to_french(wml_b["wml"].dropna(), ew_mom)

    eligible_a = umd_a["n_eligible"]
    start_candidates = eligible_a[eligible_a >= MIN_ELIGIBLE_FOR_START]
    start_month = int(start_candidates.index.min()) if len(start_candidates) else None

    if start_month is not None:
        effect2a_restricted = compare_to_french(
            umd_a.loc[umd_a.index >= start_month, "umd_ew"].dropna(), ew_mom
        )
        effect2b_restricted = compare_to_french(
            wml_b.loc[wml_b.index >= start_month, "wml"].dropna(), ew_mom
        )
    else:
        effect2a_restricted = effect2b_restricted = None

    cov_table = coverage_table(eligible_a, wml_b["n_eligible"], french_firm_counts)
    legs = leg_comparison(umd_a, french_ew_components, start_month)

    extreme_path = PROCESSED / "underlying_extreme_returns.csv"
    extreme_returns = pd.read_csv(extreme_path) if extreme_path.exists() else pd.DataFrame()

    # --- Robustness cut: how much of effect 2's raw divergence is attributable to
    # the (rare, ~0.04% of ticker-months) EXTREME return outliers rather than to
    # survivorship/universe/size-proxy effects? Excludes those ticker-months'
    # returns (set to NaN, which correctly cascades through eligibility for the
    # 12 subsequent months' signal windows too, via the existing "all 11 months
    # present" rule) and rebuilds variant A from scratch. This does NOT replace or
    # retroactively edit pipeline/underlying.py's panel (extreme returns are still
    # counted/logged/kept there, per the stated data-quality policy) -- it is a
    # separate, clearly-labeled diagnostic to show the mechanism, not assert it.
    print("Building robustness cut: variant A with extreme-return ticker-months excluded...")
    panel_ex_extreme = panel.copy()
    panel_ex_extreme.loc[panel_ex_extreme["extreme_ret"], "ret"] = float("nan")
    umd_a_ex = build_umd(panel_ex_extreme, size_col="dollar_volume", compute_vw=False, compute_ew=True)
    if start_month is not None:
        effect2a_ex_extreme = compare_to_french(
            umd_a_ex.loc[umd_a_ex.index >= start_month, "umd_ew"].dropna(), ew_mom
        )
        legs_ex_extreme = leg_comparison(umd_a_ex, french_ew_components, start_month)
    else:
        effect2a_ex_extreme = None
        legs_ex_extreme = pd.DataFrame()

    return {
        "vw_mom": vw_mom,
        "ew_mom": ew_mom,
        "french_firm_counts": french_firm_counts,
        "panel": panel,
        "umd_a": umd_a,
        "wml_b": wml_b,
        "effect1": effect1,
        "effect2a": effect2a,
        "effect2b": effect2b,
        "effect2a_restricted": effect2a_restricted,
        "effect2b_restricted": effect2b_restricted,
        "coverage_table": cov_table,
        "start_month": start_month,
        "leg_table": legs,
        "extreme_returns": extreme_returns,
        "effect2a_ex_extreme": effect2a_ex_extreme,
        "legs_ex_extreme": legs_ex_extreme,
    }


def _fmt_stats_block(result: dict) -> list[str]:
    if result is None or result["n_overlap"] == 0:
        return ["- No overlapping months."]
    dr = result["date_range"]
    return [
        f"- Overlapping months: **{result['n_overlap']}** ({dr[0]}-{dr[1]})",
        f"- Correlation: **{result['correlation']:.4f}**",
        f"- Mean (series A): **{result['mean_reconstructed']:.4f}**  |  Mean (series B): **{result['mean_published']:.4f}**",
        f"- Mean spread (A - B): **{result['mean_diff']:.4f}**",
        f"- Tracking error (std of A - B): **{result['tracking_error_std']:.4f}**",
        f"- Max abs diff: **{result['max_abs_diff']:.4f}**",
    ]


def _decade_table_md(dt: pd.DataFrame, col_a_label: str, col_b_label: str) -> list[str]:
    lines = [f"| decade | n months | mean {col_a_label} | mean {col_b_label} | corr |", "|---|---|---|---|---|"]
    for _, row in dt.iterrows():
        corr_str = f"{row['corr']:.4f}" if pd.notna(row["corr"]) else "n/a (<3 months)"
        lines.append(
            f"| {row['decade']} | {int(row['n_months'])} | {row['mean_reconstructed']:.4f} | "
            f"{row['mean_published']:.4f} | {corr_str} |"
        )
    return lines


def render_full_report(res: dict) -> str:
    lines = []
    lines.append("# Gate 2: momentum divergence decomposition (real underlying data)")
    lines.append("")
    lines.append(
        "Built from `data/raw/underlying/prices/US/*.csv` (5,009 real tickers, Yahoo Finance, "
        "via `pipeline/underlying.py` -> `data/processed/underlying_monthly.parquet`). "
        "**Honest value weights are impossible from this data** -- there is no free historical "
        "shares-outstanding series (see `data/raw/underlying/FORMAT.md`), so every underlying-data "
        "variant below is EQUAL-WEIGHTED; the `dollar_volume` column (trailing ~63-trading-day "
        "median of Close x Volume) is used ONLY as a size-bucket-split proxy in variant A, never "
        "as a portfolio weight."
    )
    lines.append("")
    lines.append(
        "This is a MEASUREMENT, not a match/no-match gate. Each comparison below isolates ONE named "
        "effect, so a large divergence can be attributed to a specific mechanism rather than reported "
        "as one undifferentiated miss. A big, ugly, honestly-attributed divergence is success, not "
        "failure, for this gate."
    )
    lines.append("")

    lines.append("## Effect 1: weighting only (pure French vs French, no data-quality issues)")
    lines.append("")
    lines.append("French published VW Mom vs French's own EW analog of the same 2x3 sort (`ew_monthly` section).")
    lines.append("")
    lines.extend(_fmt_stats_block(res["effect1"]))
    lines.append("")
    lines.append("Per-decade (A = EW analog, B = published VW Mom):")
    lines.append("")
    lines.extend(_decade_table_md(res["effect1"]["decade_table"], "EW analog", "VW Mom"))
    lines.append("")

    lines.append("## Effect 2: universe + survivorship + size-proxy (the effect this phase measures)")
    lines.append("")
    lines.append("### 2a. French EW analog vs our variant A (EW 2x3, dollar-volume size proxy)")
    lines.append("")
    lines.extend(_fmt_stats_block(res["effect2a"]))
    lines.append("")
    lines.append("Per-decade (A = our EW 2x3, B = French EW analog):")
    lines.append("")
    lines.extend(_decade_table_md(res["effect2a"]["decade_table"], "ours (2x3)", "French EW analog"))
    lines.append("")

    lines.append("### 2b. French EW analog vs our variant B (EW momentum-only terciles, WML)")
    lines.append("")
    lines.extend(_fmt_stats_block(res["effect2b"]))
    lines.append("")
    lines.append("Per-decade (A = our WML, B = French EW analog):")
    lines.append("")
    lines.extend(_decade_table_md(res["effect2b"]["decade_table"], "ours (WML)", "French EW analog"))
    lines.append("")

    lines.append("## Chosen comparison start month")
    lines.append("")
    lines.append(
        f"**Rule**: first month our variant-A eligible-stock count reaches >= {MIN_ELIGIBLE_FOR_START} "
        "stocks. Below that floor, the cross-sectional median/30th/70th breakpoints are estimated from "
        "too few names to be a meaningful sort, and a single stock's return can swing an equal-weighted "
        "cell average substantially. This is a coverage-quality floor, not a cherry-pick of a favorable "
        "period -- full per-decade tables above and below already show ALL decades, including the thin "
        "early ones, so nothing is hidden by this choice."
    )
    lines.append("")
    if res["start_month"] is not None:
        lines.append(f"**Chosen start month: {res['start_month']}**")
        lines.append("")
        lines.append("Restricted-window statistics (from the chosen start month onward):")
        lines.append("")
        lines.append("- Effect 2a (our EW 2x3 vs French EW analog), restricted:")
        lines.extend(f"  {s}" for s in _fmt_stats_block(res["effect2a_restricted"]))
        lines.append("")
        lines.append("- Effect 2b (our WML vs French EW analog), restricted:")
        lines.extend(f"  {s}" for s in _fmt_stats_block(res["effect2b_restricted"]))
    else:
        lines.append(f"**No month reached the {MIN_ELIGIBLE_FOR_START}-stock floor.**")
    lines.append("")

    lines.append("## Coverage: our eligible-stock count vs French's firm-count total, per decade")
    lines.append("")
    lines.append(
        "French's `firm_counts` section sums to the total number of stocks placed into ANY of the "
        "6 size x prior-return cells that month (its point-in-time, NYSE-breakpoint-based, "
        "CRSP-sourced eligible universe). `ours_2x3` is variant A's eligible count (needs 11 months "
        "of signal + a holding return + `dollar_volume` at t-1); `ours_wml` is variant B's (needs "
        "only the signal + holding return, no size proxy -- expected to be larger)."
    )
    lines.append("")
    ct = res["coverage_table"]
    lines.append("| decade | n months | mean ours (2x3) | mean ours (WML) | mean French | coverage ratio (2x3/French) |")
    lines.append("|---|---|---|---|---|---|")
    for _, row in ct.iterrows():
        ratio_str = f"{row['coverage_ratio_2x3']:.3f}" if pd.notna(row["coverage_ratio_2x3"]) else "n/a"
        mo23 = f"{row['mean_ours_2x3']:.1f}" if pd.notna(row["mean_ours_2x3"]) else "n/a"
        mowml = f"{row['mean_ours_wml']:.1f}" if pd.notna(row["mean_ours_wml"]) else "n/a"
        mfr = f"{row['mean_french']:.1f}" if pd.notna(row["mean_french"]) else "n/a"
        lines.append(f"| {row['decade']} | {int(row['n_months'])} | {mo23} | {mowml} | {mfr} | {ratio_str} |")
    lines.append("")

    lines.append("## Direction analysis: which leg drives the divergence")
    lines.append("")
    lines.append(
        "Hypothesis (survivorship bias mechanism): dead losers are absent from free data, so the "
        "**Lo (loser) legs should look artificially good** in our rebuild relative to French's "
        "CRSP-based EW analog, while **Hi (winner) legs should be closer** to French (survivors "
        "dominate both the true winner leg and our universe) -- meaning our rebuilt UMD should be "
        "biased DOWN (Hi-Lo compressed) even though each leg's absolute level is biased UP. Table "
        "below reports each leg separately, restricted to the chosen start month, so the mechanism "
        "is visible rather than asserted."
    )
    lines.append("")
    lt = res["leg_table"]
    lines.append("| leg | n months | mean ours | mean French (EW analog) | mean spread (ours - French) | corr |")
    lines.append("|---|---|---|---|---|---|")
    for _, row in lt.iterrows():
        corr_str = f"{row['corr']:.4f}" if pd.notna(row["corr"]) else "n/a"
        lines.append(
            f"| {row['leg']} | {int(row['n_months'])} | {row['mean_ours']:.4f} | {row['mean_french']:.4f} | "
            f"{row['mean_spread_ours_minus_french']:.4f} | {corr_str} |"
        )
    lines.append("")

    lo_spread_small = lt.loc[lt["leg"] == "SmallLo", "mean_spread_ours_minus_french"].iloc[0] if len(lt) else float("nan")
    lo_spread_big = lt.loc[lt["leg"] == "BigLo", "mean_spread_ours_minus_french"].iloc[0] if len(lt) else float("nan")
    hi_spread_small = lt.loc[lt["leg"] == "SmallHi", "mean_spread_ours_minus_french"].iloc[0] if len(lt) else float("nan")
    hi_spread_big = lt.loc[lt["leg"] == "BigHi", "mean_spread_ours_minus_french"].iloc[0] if len(lt) else float("nan")
    lines.append(
        f"Observed: Lo-leg spreads (SmallLo {lo_spread_small:+.4f}, BigLo {lo_spread_big:+.4f}) vs "
        f"Hi-leg spreads (SmallHi {hi_spread_small:+.4f}, BigHi {hi_spread_big:+.4f}). "
        "See the numbers above for whether the Lo legs are indeed more inflated than the Hi legs -- "
        "reported verbatim, not adjusted to fit the hypothesis."
    )
    lines.append("")

    lines.append("## Robustness cut: how much of effect 2 is extreme-return contamination vs a real effect")
    lines.append("")
    lines.append(
        "The raw effect-2a correlation (0.057 whole-history / restricted-window value above) is "
        "extremely low and its tracking error and max-abs-diff are enormous -- both signs of "
        "something more than survivorship bias at work. To isolate the mechanism, this diagnostic "
        "rebuilds variant A with the 442 EXTREME-return ticker-months (|ret| > 300%, see below) "
        "excluded from `ret` (kept in the panel and still counted/logged -- this is a separate, "
        "clearly-labeled comparison, not a retroactive edit of the data-quality policy). This is "
        "NOT a claim that all 442 are data errors (some, like post-bankruptcy-reorg repricings, may "
        "be genuine); it isolates how much of the raw divergence they explain, whatever their cause."
    )
    lines.append("")
    ex = res.get("effect2a_ex_extreme")
    lines.append("| | corr | mean spread (ours - French) | tracking error | max abs diff |")
    lines.append("|---|---|---|---|---|")
    orig = res["effect2a_restricted"] or res["effect2a"]
    lines.append(
        f"| WITH extreme returns (restricted window) | {orig['correlation']:.4f} | {orig['mean_diff']:.4f} | "
        f"{orig['tracking_error_std']:.4f} | {orig['max_abs_diff']:.4f} |"
    )
    if ex is not None and ex["n_overlap"] > 0:
        lines.append(
            f"| EXCLUDING extreme-return months (restricted window) | {ex['correlation']:.4f} | {ex['mean_diff']:.4f} | "
            f"{ex['tracking_error_std']:.4f} | {ex['max_abs_diff']:.4f} |"
        )
    lines.append("")

    legs_ex = res.get("legs_ex_extreme")
    if legs_ex is not None and len(legs_ex):
        lines.append("Leg-level spreads with extreme-return months excluded (compare to the leg table above):")
        lines.append("")
        lines.append("| leg | n months | mean ours | mean French | mean spread (ours - French) | corr |")
        lines.append("|---|---|---|---|---|---|")
        for _, row in legs_ex.iterrows():
            corr_str = f"{row['corr']:.4f}" if pd.notna(row["corr"]) else "n/a"
            lines.append(
                f"| {row['leg']} | {int(row['n_months'])} | {row['mean_ours']:.4f} | {row['mean_french']:.4f} | "
                f"{row['mean_spread_ours_minus_french']:.4f} | {corr_str} |"
            )
        lines.append("")

    lines.append("## Extreme monthly returns (from the underlying-data pipeline, not dropped)")
    lines.append("")
    er = res["extreme_returns"]
    lines.append(f"Total extreme ticker-months (|ret| > 300%) across the whole panel: **{len(er)}**. "
                  "Full list in `data/processed/underlying_extreme_returns.csv`. Worst 10 by |ret|:")
    lines.append("")
    if len(er):
        top10 = er.reindex(er["ret"].abs().sort_values(ascending=False).index).head(10)
        lines.append("| ticker | yyyymm | ret (%) | dollar_volume | n_days |")
        lines.append("|---|---|---|---|---|")
        for _, row in top10.iterrows():
            lines.append(
                f"| {row['ticker']} | {int(row['yyyymm'])} | {row['ret']:.2f} | {row['dollar_volume']:.2f} | {int(row['n_days'])} |"
            )
    lines.append("")

    return "\n".join(lines)


def make_decomposition_charts(res: dict) -> list[Path]:
    paths = []
    chart_specs = [
        ("effect1", "Effect 1: French EW analog vs published VW Mom (weighting only)"),
        ("effect2a", "Effect 2a: our EW 2x3 (dollar-volume proxy) vs French EW analog"),
        ("effect2b", "Effect 2b: our WML (momentum terciles) vs French EW analog"),
        ("effect2a_ex_extreme", "Effect 2a, extreme-return months excluded: our EW 2x3 vs French EW analog"),
    ]
    for key, title in chart_specs:
        result = res.get(key)
        if result is None or result["n_overlap"] == 0:
            continue
        out_path = REPORTS / f"gate2_divergence_{key}_cumulative_return.png"
        cumulative_return_chart(result["combined"], out_path, title)
        paths.append(out_path)
    return paths


if __name__ == "__main__":
    import time

    t0 = time.time()
    res = run_full_decomposition()
    report_text = render_full_report(res)
    chart_paths = make_decomposition_charts(res)
    report_text += "\n## Charts\n"
    for p in chart_paths:
        caption = p.stem.replace("gate2_divergence_", "").replace("_", " ")
        report_text += f"\n### {caption}\n\n![{caption}]({p.name})\n"

    report_path = REPORTS / "gate2_divergence.md"
    report_path.write_text(report_text)
    elapsed = time.time() - t0

    print()
    print(f"Wrote {report_path}")
    for p in chart_paths:
        print(f"Wrote {p}")
    print(f"Total runtime: {elapsed:.1f}s")

    print()
    print("=== Headline numbers ===")
    print("Effect 1 (EW analog vs VW Mom):", {k: v for k, v in res["effect1"].items() if k not in ("decade_table", "combined")})
    print("Effect 2a (ours 2x3 vs EW analog):", {k: v for k, v in res["effect2a"].items() if k not in ("decade_table", "combined")})
    print("Effect 2b (ours WML vs EW analog):", {k: v for k, v in res["effect2b"].items() if k not in ("decade_table", "combined")})
    print("Chosen start month:", res["start_month"])
    print("Leg table:")
    print(res["leg_table"].to_string(index=False))
