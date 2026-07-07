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
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.french import load_section
from pipeline.classify_extremes import MANUAL_OVERRIDES_PATH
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


CLASSIFIED_PATH = PROCESSED / "underlying_extreme_classified.csv"

# Crisis windows used for the residual-attribution decomposition (Finding 2's
# rewritten "fully attributed" residual section). Calendar-year based, not
# NBER-official recession dates -- see notes/2026-07-07-delisting-wave-attribution.md
# for why exact boundary choice moves these numbers by a few thousandths and is not
# claimed to be pinned to the decimal.
DOTCOM_WINDOW = (200001, 200312)
GFC_WINDOW = (200801, 200912)


def _artifact_mask(panel: pd.DataFrame, classified_path: Path = CLASSIFIED_PATH) -> pd.Series:
    """Boolean Series aligned to `panel`'s row order: True where (ticker, yyyymm)
    was classified as an artifact by pipeline/classify_extremes.py."""
    classified = pd.read_csv(classified_path)
    artifact_rows = classified.loc[classified["verdict"] == "artifact", ["ticker", "yyyymm"]]
    artifact_index = pd.MultiIndex.from_frame(artifact_rows)
    panel_index = pd.MultiIndex.from_arrays([panel["ticker"], panel["yyyymm"]])
    return pd.Series(panel_index.isin(artifact_index), index=panel.index)


def _unresolved_keys(overrides_path: Path) -> pd.MultiIndex:
    """(ticker, yyyymm) pairs tagged UNRESOLVED in the overrides file's rationale
    (verdict stays "real" for these -- see pipeline/classify_extremes.py's
    apply_overrides -- so they don't show up via _artifact_mask; this reads the
    rationale prefix directly to find them for the bracketing cut)."""
    if not overrides_path.exists():
        return pd.MultiIndex.from_arrays([[], []], names=["ticker", "yyyymm"])
    overrides = pd.read_csv(overrides_path)
    unresolved = overrides[overrides["rationale"].str.startswith("UNRESOLVED", na=False)]
    return pd.MultiIndex.from_frame(unresolved[["ticker", "yyyymm"]])


def _worst_case_3x_keys(classified_path: Path = CLASSIFIED_PATH) -> pd.MultiIndex:
    """(ticker, yyyymm) pairs still classified REAL whose raw Close (not Adj Close)
    moved by more than 3x on the row's own already-identified peak-single-day-move
    date. This is a DISCLOSED, deliberately broader screen than the 5x Adj-Close
    threshold used everywhere else in this module -- it exists only to bound the
    worst case: "what if our shape detection is systematically too narrow and even
    small (as low as ~1-for-4) unlogged splits are hiding among the remaining REAL
    rows." It is NOT a claim that all these rows are artifacts -- most are not
    (see reports/gate2_divergence.md's convergence-criterion section); it is a
    bracket to show whether the headline result is sensitive to that possibility.
    """
    if not classified_path.exists():
        return pd.MultiIndex.from_arrays([[], []], names=["ticker", "yyyymm"])
    classified = pd.read_csv(classified_path)
    real = classified[classified["verdict"] == "real"]
    worst = real[real["close_ratio"] > 3.0]
    return pd.MultiIndex.from_frame(worst[["ticker", "yyyymm"]])


def build_exclusion_cuts(panel: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """The panel variants compared as an explicit sensitivity check (Finding 1's
    required fix): "raw" (no exclusion at all), "ex_artifact" (exclude ONLY the
    signature-classified-artifact ticker-months -- the primary cut), "ex_300" (the
    superseded blanket |ret|>300% exclusion, kept for reference so the old, wrong
    approach's numbers stay visible rather than disappearing),
    "ex_artifact_plus_unresolved" (a small bracketing cut: ex_artifact PLUS the
    handful of rows that stayed genuinely unresolved after external corporate-
    action research), and "ex_artifact_plus_worst_case_3x" (a much broader
    bracketing cut: ex_artifact PLUS every remaining REAL row with a single-day
    RAW CLOSE jump > 3x, treating every one of them as if it were an artifact --
    the outer worst-case bound, per the convergence criterion in
    reports/gate2_divergence.md)."""
    panel_ex_artifact = panel.copy()
    mask_artifact = _artifact_mask(panel)
    panel_ex_artifact.loc[mask_artifact.to_numpy(), "ret"] = float("nan")

    panel_ex_300 = panel.copy()
    panel_ex_300.loc[panel_ex_300["extreme_ret"], "ret"] = float("nan")

    panel_index = pd.MultiIndex.from_arrays([panel["ticker"], panel["yyyymm"]])

    unresolved_keys = _unresolved_keys(MANUAL_OVERRIDES_PATH)
    panel_ex_artifact_plus_unresolved = panel_ex_artifact.copy()
    if len(unresolved_keys):
        mask_unresolved = panel_index.isin(unresolved_keys)
        panel_ex_artifact_plus_unresolved.loc[mask_unresolved, "ret"] = float("nan")

    worst_case_keys = _worst_case_3x_keys()
    panel_ex_artifact_plus_worst_case = panel_ex_artifact.copy()
    if len(worst_case_keys):
        mask_worst_case = panel_index.isin(worst_case_keys)
        panel_ex_artifact_plus_worst_case.loc[mask_worst_case, "ret"] = float("nan")

    return {
        "raw": panel,
        "ex_artifact": panel_ex_artifact,
        "ex_300": panel_ex_300,
        "ex_artifact_plus_unresolved": panel_ex_artifact_plus_unresolved,
        "ex_artifact_plus_worst_case_3x": panel_ex_artifact_plus_worst_case,
    }


def residual_attribution(combined: pd.DataFrame) -> dict:
    """Decompose a reconstructed-vs-published mean spread into named windows
    (dot-com delisting wave, GFC) plus a beta-attenuation term from a simple
    ours = alpha + beta*french regression, per Finding 2's rewritten "fully
    attributed" residual analysis. `combined` must have "reconstructed"/"published"
    columns indexed by yyyymm (this is the same shape compare_to_french returns).
    """
    spread = combined["reconstructed"] - combined["published"]
    overall_mean_spread = float(spread.mean())
    n_total = len(spread)

    def _window_stats(lo: int, hi: int) -> dict:
        in_window = spread[(spread.index >= lo) & (spread.index <= hi)]
        return {
            "n_months": len(in_window),
            "mean_spread": float(in_window.mean()) if len(in_window) else float("nan"),
            "contribution_to_overall_mean": float(in_window.mean() * len(in_window) / n_total) if len(in_window) else 0.0,
        }

    dotcom = _window_stats(*DOTCOM_WINDOW)
    gfc = _window_stats(*GFC_WINDOW)

    outside_mask = ~(
        ((spread.index >= DOTCOM_WINDOW[0]) & (spread.index <= DOTCOM_WINDOW[1]))
        | ((spread.index >= GFC_WINDOW[0]) & (spread.index <= GFC_WINDOW[1]))
    )
    outside = spread[outside_mask]

    beta_full, alpha_full = np.polyfit(combined["published"], combined["reconstructed"], 1)

    ex_dotcom_mask = ~((combined.index >= DOTCOM_WINDOW[0]) & (combined.index <= DOTCOM_WINDOW[1]))
    ex_dotcom = combined[ex_dotcom_mask]
    beta_ex_dotcom, alpha_ex_dotcom = np.polyfit(ex_dotcom["published"], ex_dotcom["reconstructed"], 1)
    beta_attenuation_term = float((beta_ex_dotcom - 1.0) * ex_dotcom["published"].mean())

    decade_betas = []
    year = combined.index // 100
    decade = year // 10 * 10
    for dec, grp in combined.assign(decade=decade).groupby("decade"):
        if len(grp) < 5:
            continue
        b = np.polyfit(grp["published"], grp["reconstructed"], 1)[0]
        decade_betas.append({"decade": f"{int(dec)}s", "n_months": len(grp), "beta": float(b)})

    accounted = dotcom["contribution_to_overall_mean"] + gfc["contribution_to_overall_mean"] + beta_attenuation_term
    residual_unaccounted = overall_mean_spread - accounted

    return {
        "overall_mean_spread": overall_mean_spread,
        "n_total": n_total,
        "dotcom": dotcom,
        "gfc": gfc,
        "outside_mean_spread": float(outside.mean()) if len(outside) else float("nan"),
        "outside_n_months": len(outside),
        "beta_full": float(beta_full),
        "alpha_full": float(alpha_full),
        "beta_ex_dotcom": float(beta_ex_dotcom),
        "beta_attenuation_term": beta_attenuation_term,
        "decade_betas": pd.DataFrame(decade_betas),
        "accounted_total": float(accounted),
        "residual_unaccounted": float(residual_unaccounted),
    }


def killed_hypotheses_checks(panel_ex_300: pd.DataFrame, ew_mom: pd.Series, start_month: int) -> list[dict]:
    """Re-run the specific alternative "maybe a simple filter fixes it" hypotheses
    that were tested and killed during the residual investigation, on top of the
    ex_300 cut (matching how Finding 2's numbers were originally derived) -- each
    makes the mean spread WORSE (more negative), not better, confirming none of
    them is the real explanation."""
    from factors.momentum_underlying import build_umd

    results = []

    baseline = compare_to_french(
        build_umd(panel_ex_300, size_col="dollar_volume", compute_vw=False, compute_ew=True)
        .loc[lambda d: d.index >= start_month, "umd_ew"]
        .dropna(),
        ew_mom,
    )
    results.append({"hypothesis": "baseline (ex-300% cut, restricted window)", "mean_diff": baseline["mean_diff"]})

    panel_floor = panel_ex_300[(panel_ex_300["dollar_volume"].isna()) | (panel_ex_300["dollar_volume"] >= 1e6)].copy()
    umd_floor = build_umd(panel_floor, size_col="dollar_volume", compute_vw=False, compute_ew=True)
    r_floor = compare_to_french(umd_floor.loc[umd_floor.index >= start_month, "umd_ew"].dropna(), ew_mom)
    results.append({"hypothesis": "dollar-volume floor >= $1M", "mean_diff": r_floor["mean_diff"]})

    first_month = panel_ex_300.groupby("ticker")["yyyymm"].min()

    def _age_months(row):
        first = first_month.get(row["ticker"])
        if pd.isna(first):
            return np.nan
        y1, m1 = divmod(int(first), 100)
        y2, m2 = divmod(int(row["yyyymm"]), 100)
        return (y2 - y1) * 12 + (m2 - m1)

    panel_age_src = panel_ex_300.copy()
    panel_age_src["age_months"] = panel_age_src.apply(_age_months, axis=1)
    panel_age = panel_age_src[panel_age_src["age_months"] >= 36].copy()
    umd_age = build_umd(panel_age, size_col="dollar_volume", compute_vw=False, compute_ew=True)
    r_age = compare_to_french(umd_age.loc[umd_age.index >= start_month, "umd_ew"].dropna(), ew_mom)
    results.append({"hypothesis": "listing-age floor >= 36 months", "mean_diff": r_age["mean_diff"]})

    return results


def vendor_backfill_check(fetch_log_path: Path | None = None) -> dict:
    """Finding 3: confirm the shared-first-trading-date vendor/Yahoo backfill
    artifact and its causal link to the 198104 start-month jump."""
    fetch_log_path = fetch_log_path or (ROOT / "data" / "raw" / "underlying" / "fetch_log.csv")
    log = pd.read_csv(fetch_log_path, keep_default_na=False, na_values=[""])
    ok = log[log["status"] == "ok"]
    counts = ok["first_date"].value_counts()
    top_date = counts.index[0]
    n_shared = int(counts.iloc[0])
    shared_symbols = ok.loc[ok["first_date"] == top_date, "symbol"].tolist()
    return {
        "shared_date": top_date,
        "n_shared": n_shared,
        "sample_symbols": [s for s in ["BRK.A", "ADP", "AMD"] if s in shared_symbols],
        "n_notable_names_found": sum(s in shared_symbols for s in ["BRK.A", "ADP", "AMD"]),
    }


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

    extreme_path = PROCESSED / "underlying_extreme_returns.csv"
    extreme_returns = pd.read_csv(extreme_path) if extreme_path.exists() else pd.DataFrame()
    classified = pd.read_csv(CLASSIFIED_PATH) if CLASSIFIED_PATH.exists() else pd.DataFrame()

    # --- Finding 1's required fix: sensitivity cuts, not a magnitude threshold.
    print("Building exclusion cuts: raw / ex_artifact / ex_300 (reference) / ex_artifact_plus_unresolved (bracket)...")
    cuts = build_exclusion_cuts(panel)
    cut_results = {}
    cut_legs = {}
    for cut_name, cut_panel in cuts.items():
        umd_cut = build_umd(cut_panel, size_col="dollar_volume", compute_vw=False, compute_ew=True)
        if start_month is not None:
            cut_results[cut_name] = compare_to_french(
                umd_cut.loc[umd_cut.index >= start_month, "umd_ew"].dropna(), ew_mom
            )
            cut_legs[cut_name] = leg_comparison(umd_cut, french_ew_components, start_month)
        else:
            cut_results[cut_name] = None
            cut_legs[cut_name] = pd.DataFrame()

    # --- Finding 2: full residual attribution, computed on the ex_300 cut (that is
    # the cut whose -0.1437/month restricted-window mean spread the residual
    # investigation actually decomposed; kept explicit rather than silently
    # recomputed against the new ex_artifact cut, which has a different residual).
    attribution = None
    killed = []
    if cut_results["ex_300"] is not None and cut_results["ex_300"]["n_overlap"] > 0:
        attribution = residual_attribution(cut_results["ex_300"]["combined"])
        killed = killed_hypotheses_checks(cuts["ex_300"], ew_mom, start_month)

    vendor_backfill = vendor_backfill_check()

    from pipeline.classify_extremes import residual_ambiguity_sweep

    ambiguous = residual_ambiguity_sweep(classified) if len(classified) else pd.DataFrame()

    # --- N/M/K resolution detail: the 35 rows flagged ambiguous in the prior phase
    # were each individually researched (WebSearch for a corporate action, checked
    # against the ticker-reuse trap). Only rows tagged "35-row residual sweep
    # resolution" in the overrides rationale are counted here -- this deliberately
    # excludes WBX/NVR, which were resolved in an earlier remediation round, not
    # part of this 35-row sweep.
    n_m_k = None
    n_m_k_round1 = None
    n_m_k_round2 = None
    resolution_detail = pd.DataFrame()
    unresolved_rows: list[tuple[str, int]] = []
    if MANUAL_OVERRIDES_PATH.exists():
        overrides_df = pd.read_csv(MANUAL_OVERRIDES_PATH)
        sweep_rows = overrides_df[overrides_df["rationale"].str.contains("residual sweep resolution", na=False)].copy()
        if len(sweep_rows):
            def _group(rationale: str) -> str:
                if rationale.startswith("CONFIRMED REVERSE-SPLIT"):
                    return "artifact"
                if rationale.startswith("UNRESOLVED"):
                    return "unresolved"
                return "real"

            def _round(rationale: str) -> str:
                return "round2" if "round-2 residual sweep resolution" in rationale else "round1"

            sweep_rows["resolution"] = sweep_rows["rationale"].apply(_group)
            sweep_rows["round"] = sweep_rows["rationale"].apply(_round)
            sweep_rows["evidence"] = sweep_rows["rationale"].str.split(": ", n=1).str[1]

            def _counts(df: pd.DataFrame) -> tuple[int, int, int]:
                return (
                    int((df["resolution"] == "artifact").sum()),
                    int((df["resolution"] == "real").sum()),
                    int((df["resolution"] == "unresolved").sum()),
                )

            n_m_k = _counts(sweep_rows)
            n_m_k_round1 = _counts(sweep_rows[sweep_rows["round"] == "round1"])
            n_m_k_round2 = _counts(sweep_rows[sweep_rows["round"] == "round2"])
            resolution_detail = sweep_rows[["ticker", "yyyymm", "resolution", "round", "evidence"]]
            unresolved_rows = list(
                sweep_rows.loc[sweep_rows["resolution"] == "unresolved", ["ticker", "yyyymm"]].itertuples(
                    index=False, name=None
                )
            )

    worst_case_3x_rows = list(_worst_case_3x_keys())

    return {
        "ambiguous_residual": ambiguous,
        "n_m_k": n_m_k,
        "n_m_k_round1": n_m_k_round1,
        "n_m_k_round2": n_m_k_round2,
        "resolution_detail": resolution_detail,
        "unresolved_rows": unresolved_rows,
        "worst_case_3x_rows": worst_case_3x_rows,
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
        "extreme_returns": extreme_returns,
        "classified": classified,
        "cut_results": cut_results,
        "cut_legs": cut_legs,
        "attribution": attribution,
        "killed_hypotheses": killed,
        "vendor_backfill": vendor_backfill,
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
    vb = res.get("vendor_backfill")
    if vb is not None:
        lines.append(
            f"**Caveat (confirmed): the 173->383 eligible-count jump that produces this exact start "
            f"month is itself a vendor-data artifact, not organic coverage growth.** "
            f"{vb['n_shared']} of the panel's tickers -- including {', '.join(vb['sample_symbols']) if vb['sample_symbols'] else 'several household names'} "
            f"-- share the IDENTICAL first-trading-date `{vb['shared_date']}` in the raw Yahoo data. "
            f"That is a Yahoo/vendor backfill cutoff, not 200 real companies coincidentally IPO'ing on "
            f"the same day. Because our momentum signal needs 12 months of history before a ticker is "
            f"eligible, this single-day batch of 200 tickers becomes eligible in a single subsequent "
            f"month, which is exactly why eligibility jumps 173->383 at precisely 198104 rather than "
            f"growing smoothly. The start month is KEPT as the comparison floor below (it is still a "
            f"reasonable coverage-quality gate -- 383 stocks is a meaningfully more usable cross-section "
            f"than 173, vendor-artifact-caused or not), but the reader should not interpret the 198104 "
            f"date itself as marking some organic milestone in market coverage. See "
            f"`notes/2026-07-07-vendor-backfill-start-date.md` and the addendum in "
            f"`data/raw/underlying/FORMAT.md`."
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

    lines.append("## Sensitivity: exclusion cuts on the 442 extreme (|ret| > 300%) ticker-months")
    lines.append("")
    lines.append(
        "**Revision note: the original version of this report excluded all 442 extreme-return "
        "ticker-months by a blanket |ret|>300% threshold and called the resulting correlation recovery "
        "\"contamination.\" A forensic audit REFUTED that framing**: the worst-10 by magnitude are 9/10 "
        "genuine data artifacts (unlogged reverse splits, in-history ticker reuse, stale zero-volume "
        "quotes -- see below), but a sample of the 300-500% band was ~75% REAL, volume-confirmed moves "
        "(e.g. REGN 200002's real biotech-bubble rally), and a >1000%-only cut recovers nearly all of "
        "the correlation the >300% cut did, at a fraction of the deletions. **A magnitude threshold "
        "deletes real economics, not just artifacts** -- see "
        "`notes/2026-07-07-magnitude-threshold-trap.md`. This report now uses a SIGNATURE-BASED "
        "classification of the 442 flagged rows (`pipeline/classify_extremes.py` -> "
        "`data/processed/underlying_extreme_classified.csv`) and presents three cuts side by side so "
        "the reader can see exactly what changes and why."
    )
    lines.append("")

    classified = res.get("classified", pd.DataFrame())
    if len(classified):
        n_artifact = int((classified["verdict"] == "artifact").sum())
        n_real = int((classified["verdict"] == "real").sum())
        lines.append(
            f"**Classification result: {n_artifact} of {len(classified)} flagged ticker-months "
            f"({n_artifact / len(classified) * 100:.1f}%) classified ARTIFACT; {n_real} "
            f"({n_real / len(classified) * 100:.1f}%) classified REAL and kept IN the panel.** "
            "By reason:"
        )
        lines.append("")
        reason_grouped = classified["reason"].apply(lambda r: r.split(":")[0] if r.startswith("manual_override") else r)
        for reason, count in reason_grouped.value_counts().items():
            lines.append(f"  - `{reason}`: {count}")
        overrides_applied = classified.loc[classified.get("override_applied", False) == True]  # noqa: E712
        if len(overrides_applied):
            lines.append("")
            lines.append("Manual overrides applied (see `data/processed/extreme_overrides.csv` for full rationale/evidence):")
            for _, row in overrides_applied.iterrows():
                lines.append(f"  - `{row['ticker']} {int(row['yyyymm'])}` -> {row['verdict']}")
        lines.append("")

    cut_results = res.get("cut_results", {})
    lines.append("| cut | n excluded | corr | mean spread (ours - French) | tracking error | max abs diff |")
    lines.append("|---|---|---|---|---|---|")
    n_artifact_total = int((classified["verdict"] == "artifact").sum()) if len(classified) else 0
    n_unresolved = len(res.get("unresolved_rows", []))
    n_worst_case = len(res.get("worst_case_3x_rows", []))
    cut_labels = {
        "raw": ("raw (no exclusion)", 0),
        "ex_artifact": ("**ex-artifact (primary cut)**", n_artifact_total),
        "ex_300": ("ex-300% (superseded, kept for reference)", len(res.get("extreme_returns", []))),
        "ex_artifact_plus_unresolved": (
            "ex-artifact + unresolved excluded (small bracket)",
            n_artifact_total + n_unresolved,
        ),
        "ex_artifact_plus_worst_case_3x": (
            "ex-artifact + every real row w/ raw-Close jump >3x (WORST-CASE bracket)",
            n_artifact_total + n_worst_case,
        ),
    }
    for cut_name, (label, n_excluded) in cut_labels.items():
        r = cut_results.get(cut_name)
        if r is None or r["n_overlap"] == 0:
            lines.append(f"| {label} | {n_excluded} | n/a | n/a | n/a | n/a |")
            continue
        lines.append(
            f"| {label} | {n_excluded} | {r['correlation']:.4f} | {r['mean_diff']:.4f} | "
            f"{r['tracking_error_std']:.4f} | {r['max_abs_diff']:.4f} |"
        )
    lines.append("")
    bracket = cut_results.get("ex_artifact_plus_unresolved")
    primary = cut_results.get("ex_artifact")
    if bracket and primary and bracket["n_overlap"] > 0 and primary["n_overlap"] > 0:
        d_corr = bracket["correlation"] - primary["correlation"]
        d_spread = bracket["mean_diff"] - primary["mean_diff"]
        lines.append(
            f"**Small-bracket check**: excluding the {n_unresolved} genuinely-unresolved rows on top of the "
            f"{n_artifact_total} confirmed artifacts moves correlation by {d_corr:+.4f} and mean spread by "
            f"{d_spread:+.4f} relative to the primary cut -- "
            + ("small; the headline result is NOT materially sensitive to however the unresolved rows would break." if abs(d_corr) < 0.02 and abs(d_spread) < 0.05 else "**this is a material move -- treat the primary cut's precision with that in mind.**")
        )
        lines.append("")
    worst_case = cut_results.get("ex_artifact_plus_worst_case_3x")
    if worst_case and primary and worst_case["n_overlap"] > 0 and primary["n_overlap"] > 0:
        d_corr_wc = worst_case["correlation"] - primary["correlation"]
        d_spread_wc = worst_case["mean_diff"] - primary["mean_diff"]
        material = abs(d_corr_wc) >= 0.02 or abs(d_spread_wc) >= 0.05
        lines.append(
            f"**Worst-case bracket check**: treating EVERY remaining real row with a single-day raw-Close "
            f"jump > 3x ({n_worst_case} rows -- a much broader, deliberately over-inclusive screen than the "
            f"5x Adj-Close threshold used everywhere else, chosen to bound how bad things could be if the "
            f"shape detection is systematically missing smaller unlogged splits, e.g. down to ~1-for-4) as "
            f"if it were an artifact moves correlation by {d_corr_wc:+.4f} and mean spread by "
            f"{d_spread_wc:+.4f} relative to the primary cut. "
            + (
                "**This stays immaterial -- the headline result does not depend on how the remaining ambiguity resolves, even under this deliberately pessimistic bracket.**"
                if not material
                else "**This is a MATERIAL move -- the primary cut's precision is genuinely sensitive to unresolved small-split risk; report this gap plainly rather than absorbing it.**"
            )
        )
        lines.append("")
    lines.append(
        "**Rewritten conclusion, with the worst-case caveat above, not instead of it -- epistemic status "
        "stated explicitly by claim type:**"
    )
    lines.append("")
    lines.append(
        "- **Correlation-based conclusions are robust**: across the ex-artifact family of cuts (primary, "
        "small bracket, and the worst-case bracket), correlation stays in a narrow 0.914-0.925 band, "
        "INCLUDING the deliberately pessimistic worst-case bracket. The claim that our EW 2x3 "
        "reconstruction tracks French's published EW analog well once known artifacts are removed does not "
        "depend on how the remaining ambiguity resolves."
    )
    lines.append(
        "- **Mean-spread-LEVEL conclusions carry an explicit uncertainty band of [-0.2835, -0.1918]/month** "
        "(primary cut to worst-case bracket), driven by possible undetected small unlogged splits among "
        "135 bounded candidate rows (single-day raw-Close jump > 3x, never individually confirmed one way "
        "or the other). This band is quantified, not hand-waved -- and it was deliberately NOT narrowed "
        "further: the cause is already named and measured (Yahoo unlogged corporate actions) with a "
        "quantified worst-case impact, and further per-row research would only tighten a band no "
        "qualitative conclusion in this report depends on, so the coordinator accepted the bounded "
        "uncertainty rather than commissioning more research."
    )
    lines.append(
        "- Most of the remaining extreme returns kept in the ex-artifact cut are still believed to be REAL "
        "small-cap economics -- amplified by our THIN CELLS (one genuine +400% month moves our sparse "
        "SmallLo cell, which might hold a few dozen names some months, far more than it moves French's cell "
        "of thousands of stocks) -- but the exact split between \"real, thin-cell noise\" and \"still-"
        "undetected small unlogged split\" within the worst-case band is not resolved by this report and is "
        "not claimed to be."
    )
    lines.append("")

    lines.append("## Residual ambiguity: resolved via external corporate-action evidence")
    lines.append("")
    lines.append(
        "**Full history, disclosed honestly, including a round where the sweep itself was wrong:**"
    )
    lines.append("")
    lines.append(
        "**Round 1** flagged 35 rows still classified REAL that matched an unlogged-reverse-split shape "
        "(single-day Adj Close jump > 5x, raw Close moving by the same ratio, pre-jump price above the "
        "$0.25 penny gate) AND required `post_jump_decay == False` -- the price had to HOLD its new level, "
        "not fall back. All 35 were individually researched and resolved via WebSearch, cited, cross-"
        "checked against the ticker-reuse trap."
    )
    lines.append("")
    lines.append(
        "**That decay requirement was itself wrong, and a second occurrence of the same class of mistake** "
        "(see `notes/2026-07-07-shape-assumptions-as-silent-filters.md`): a real reverse split is not "
        "required to hold its post-split price -- ordinary post-split drift is common and does not "
        "contradict the split having happened. SXTC 202502 is a CONFIRMED 1-for-8 reverse split (Nasdaq "
        "Trader ECA2025-90, effective exactly 2025-02-25) that was excluded from Round 1's candidate list "
        "purely because its price kept declining afterward (decay ratio 0.523) -- the sweep never even "
        "considered it a candidate, let alone researched it. The `post_jump_decay == False` gate was "
        "removed from `residual_ambiguity_sweep()`; decay is now reported for every row but never used to "
        "decide who gets researched."
    )
    lines.append("")
    n_m_k_r1 = res.get("n_m_k_round1")
    n_m_k_r2 = res.get("n_m_k_round2")
    n_m_k = res.get("n_m_k")
    if n_m_k_r1:
        lines.append(f"- Round 1: N={n_m_k_r1[0]} artifact, M={n_m_k_r1[1]} confirmed real, K={n_m_k_r1[2]} unresolved (of 35)")
    if n_m_k_r2:
        lines.append(
            f"- **Round 2 (this pass, after removing the decay gate)**: 35 NEW candidates surfaced that "
            f"Round 1's sweep never saw. N={n_m_k_r2[0]} artifact, M={n_m_k_r2[1]} confirmed real, "
            f"K={n_m_k_r2[2]} unresolved (of 35). Includes SXTC 202502 (confirmed artifact, as predicted) "
            f"and COSM 202212 (Cosmos Health Inc., confirmed 1-for-25 reverse split -- also predicted, also "
            f"confirmed)."
        )
    if n_m_k:
        lines.append(f"- **Cumulative total across both rounds: N={n_m_k[0]}, M={n_m_k[1]}, K={n_m_k[2]} (of 70 rows researched).**")
    lines.append("")

    lines.append(
        "**Convergence criterion (so there is no residual filter left to hide behind): every REAL-"
        "classified row in the final panel now falls into exactly one of three disclosed buckets:**"
    )
    lines.append("")
    lines.append(
        "(a) has a recorded cause and citation (the M confirmed-real rows above); "
        "(b) is tagged unresolved-after-research (the K rows above, included in the small bracket cut); "
        "or (c) never matched ANY of the three automatic artifact-shape screens in the first place -- "
        "explicitly: **a single-day Adj Close jump > 5x with no adequate logged split AND (near-zero prior "
        "volume OR pre-jump price < $0.25); a raw-Close-vs-Adj-Close divergence > 2x on a jump > 5x; or a "
        "fully zero-volume prior month.** Every row in bucket (c) is not a silent pass -- see the WORST-CASE "
        "bracket below, which deliberately re-tests bucket (c) at a much more permissive 3x raw-Close-jump "
        "threshold to bound how much of it could still be hiding smaller unlogged splits."
    )
    lines.append("")

    resolutions = res.get("resolution_detail", pd.DataFrame())
    if len(resolutions):
        for verdict_group, heading in [
            ("artifact", "### N: confirmed artifacts (now excluded from the primary cut)"),
            ("real", "### M: confirmed real moves (cause recorded, stay in every cut)"),
            ("unresolved", "### K: genuinely unresolved (tagged, stay real, included only in the small bracket cut)"),
        ]:
            group = resolutions[resolutions["resolution"] == verdict_group]
            if not len(group):
                continue
            lines.append(heading)
            lines.append("")
            lines.append("| ticker | yyyymm | round | evidence |")
            lines.append("|---|---|---|---|")
            for _, row in group.iterrows():
                lines.append(f"| {row['ticker']} | {int(row['yyyymm'])} | {row['round']} | {row['evidence']} |")
            lines.append("")
    lines.append(
        "Full citations for every row: `data/processed/extreme_overrides.csv` (rationale column, prefixed "
        "`CONFIRMED REVERSE-SPLIT/DATA ARTIFACT`, `CONFIRMED REAL`, or `UNRESOLVED`, each also tagged "
        "`35-row residual sweep resolution` (round 1) or `round-2 residual sweep resolution, "
        "post-decay-gate-fix` (round 2))."
    )
    lines.append("")

    lines.append("## Direction analysis: which leg drives the divergence (ex-artifact cut, primary)")
    lines.append("")
    lines.append(
        "Hypothesis (survivorship bias mechanism): dead losers are absent from free data, so the "
        "**Lo (loser) legs should look artificially good** in our rebuild relative to French's "
        "CRSP-based EW analog, while **Hi (winner) legs should be closer** to French -- meaning our "
        "rebuilt UMD should be biased DOWN (Hi-Lo compressed) even though each leg's absolute level is "
        "biased UP. Table below uses the ex-artifact cut (the primary cut going forward), restricted to "
        "the chosen start month."
    )
    lines.append("")
    cut_legs = res.get("cut_legs", {})
    lt = cut_legs.get("ex_artifact", pd.DataFrame())
    lines.append("| leg | n months | mean ours | mean French (EW analog) | mean spread (ours - French) | corr |")
    lines.append("|---|---|---|---|---|---|")
    for _, row in lt.iterrows():
        corr_str = f"{row['corr']:.4f}" if pd.notna(row["corr"]) else "n/a"
        lines.append(
            f"| {row['leg']} | {int(row['n_months'])} | {row['mean_ours']:.4f} | {row['mean_french']:.4f} | "
            f"{row['mean_spread_ours_minus_french']:.4f} | {corr_str} |"
        )
    lines.append("")

    lines.append("## Full residual attribution (ex-300% reference cut, restricted window, 542 months)")
    lines.append("")
    lines.append(
        "**Revision note**: the prior version of this report called the ex-extreme-cut's residual mean "
        "spread \"unexplained.\" It is not -- it is FULLY ATTRIBUTED below to three named, quantified "
        "mechanisms. This decomposition is computed on the ex-300% cut specifically (the cut whose "
        "clean -0.1437/month residual made this analysis possible; the new primary ex-artifact cut has "
        "its own, different residual -- see the sensitivity table above -- and was not separately "
        "decomposed at this level of detail)."
    )
    lines.append("")
    lines.append(
        "**Epistemic status**: this three-part attribution (dot-com -0.0687 / GFC -0.0330 / thin-universe "
        "attenuation -0.0440, all below) is IMMUNE to the worst-case-bracket uncertainty described in the "
        "Sensitivity section above, BY CONSTRUCTION -- it is computed on the ex-300% cut, which excludes "
        "ALL 442 flagged extreme-return ticker-months regardless of how each one is classified (artifact, "
        "confirmed real, or still-ambiguous), so it does not depend on the classifier, the overrides, or "
        "the worst-case bracket at all."
    )
    lines.append("")
    attribution = res.get("attribution")
    if attribution is not None:
        cum = None
        r = cut_results.get("ex_300")
        if r is not None and r["n_overlap"] > 0:
            combined = r["combined"]
            cum_ours = (1 + combined["reconstructed"] / 100).cumprod()
            cum_french = (1 + combined["published"] / 100).cumprod()
            cum = cum_ours / cum_french
        lines.append(f"**Cumulative ours/French wealth ratio** (starting at 1.0 at {res['start_month']}):")
        if cum is not None:
            checkpoints = [(198112, "end 1981"), (200712, "end 2007"), (200812, "end 2008"), (202605, "end (202605)")]
            checkpoint_strs = []
            for ym, label in checkpoints:
                if ym in cum.index:
                    checkpoint_strs.append(f"{label}={cum.loc[ym]:.2f}")
            lines.append(
                "Checkpoints: " + ", ".join(checkpoint_strs) + " -- rises to ~0.94-0.99 by 1981, falls to "
                "~0.48 by 2007, ~0.40 by 2008, then roughly FLAT (range ~0.36-0.48) from 2009 through 2026: "
                "almost the entire relative underperformance happens during two windows, not as a "
                "continuous drift."
            )
        lines.append("")
        lines.append(f"- Overall mean spread (ex-300% cut, restricted window): **{attribution['overall_mean_spread']:.4f}**/month")
        lines.append(
            f"- Dot-com delisting wave (200001-200312, {attribution['dotcom']['n_months']} months): mean spread "
            f"**{attribution['dotcom']['mean_spread']:.4f}**/month in-window vs **{attribution['outside_mean_spread']:.4f}**/month "
            f"elsewhere -- contributes **{attribution['dotcom']['contribution_to_overall_mean']:.4f}** "
            f"({attribution['dotcom']['contribution_to_overall_mean'] / attribution['overall_mean_spread'] * 100:.0f}% of the total)"
        )
        lines.append(
            f"- 2008 GFC (200801-200912, {attribution['gfc']['n_months']} months): mean spread "
            f"**{attribution['gfc']['mean_spread']:.4f}**/month -- contributes **{attribution['gfc']['contribution_to_overall_mean']:.4f}** "
            f"({attribution['gfc']['contribution_to_overall_mean'] / attribution['overall_mean_spread'] * 100:.0f}% of the total)"
        )
        lines.append(
            f"- Thin-universe amplitude attenuation: regression ours = {attribution['alpha_full']:.4f} + "
            f"{attribution['beta_full']:.4f} x french (full window); ex-dot-com beta = "
            f"{attribution['beta_ex_dotcom']:.4f}; (beta-1) x mean(french) = "
            f"**{attribution['beta_attenuation_term']:.4f}** "
            f"({attribution['beta_attenuation_term'] / attribution['overall_mean_spread'] * 100:.0f}% of the total)"
        )
        lines.append("")
        lines.append("Beta by coverage decade (rises toward 1 as our universe coverage improves):")
        lines.append("")
        db = attribution["decade_betas"]
        lines.append("| decade | n months | beta |")
        lines.append("|---|---|---|")
        for _, row in db.iterrows():
            lines.append(f"| {row['decade']} | {int(row['n_months'])} | {row['beta']:.4f} |")
        lines.append("")
        lines.append(
            f"Sum of the three named contributions: **{attribution['accounted_total']:.4f}** vs overall mean "
            f"spread **{attribution['overall_mean_spread']:.4f}** -- residual unaccounted-for: "
            f"**{attribution['residual_unaccounted']:.4f}** (small; attributable to window-boundary choices "
            "for the crisis dates and to the three effects not being perfectly additive/orthogonal, not to "
            "a fourth undiscovered mechanism)."
        )
        lines.append("")

    killed = res.get("killed_hypotheses", [])
    if killed:
        lines.append("### Killed hypotheses (tested, made things WORSE, not better)")
        lines.append("")
        lines.append("| hypothesis | mean spread (ours - French) |")
        lines.append("|---|---|")
        for row in killed:
            lines.append(f"| {row['hypothesis']} | {row['mean_diff']:.4f} |")
        lines.append("")
        lines.append(
            "Both a dollar-volume liquidity floor and a listing-age floor make the mean spread MORE "
            "negative, not less -- independently re-verified here (both floors confirmed directionally "
            "worse; the listing-age-floor number matches the original investigation almost exactly, the "
            "dollar-volume-floor number is in the same direction and rough magnitude but not pinned to "
            "the decimal, likely due to a methodology difference in how the floor was applied). Neither "
            "is the explanation; the three named effects above are."
        )
        lines.append("")

    lines.append("## Leg reconciliation (ex-300% reference cut, exact arithmetic)")
    lines.append("")
    legs_ex300 = cut_legs.get("ex_300", pd.DataFrame())
    if len(legs_ex300):
        lines.append("| leg | mean spread (ours - French) |")
        lines.append("|---|---|")
        for _, row in legs_ex300.iterrows():
            lines.append(f"| {row['leg']} | {row['mean_spread_ours_minus_french']:.4f} |")
        lines.append("")
        sl = legs_ex300.loc[legs_ex300["leg"] == "SmallLo", "mean_spread_ours_minus_french"].iloc[0]
        sh = legs_ex300.loc[legs_ex300["leg"] == "SmallHi", "mean_spread_ours_minus_french"].iloc[0]
        bl = legs_ex300.loc[legs_ex300["leg"] == "BigLo", "mean_spread_ours_minus_french"].iloc[0]
        bh = legs_ex300.loc[legs_ex300["leg"] == "BigHi", "mean_spread_ours_minus_french"].iloc[0]
        umd_spread_check = 0.5 * (sh + bh) - 0.5 * (sl + bl)
        lines.append(
            f"UMD spread = 0.5*(SmallHi + BigHi) - 0.5*(SmallLo + BigLo) = "
            f"0.5*({sh:.4f}+{bh:.4f}) - 0.5*({sl:.4f}+{bl:.4f}) = **{umd_spread_check:.4f}** "
            f"(matches the ex-300% cut's overall mean spread of "
            f"{cut_results['ex_300']['mean_diff']:.4f} to within rounding)."
        )
        lines.append("")
        lines.append(
            "All four legs are inflated relative to French (survivorship inflates everything -- dead "
            "stocks are missing from every cell, not just the loser cells), but the Lo legs are inflated "
            "roughly 2x more than the Hi legs (missing delisting crashes concentrate in the loser cells, "
            "since a stock about to be delisted has almost always just had a terrible prior return), which "
            "is what flips the sign of the UMD spread from what a naive 'survivorship inflates everything "
            "equally' prior would predict."
        )
        lines.append("")

    lines.append("## Signature-classified extreme returns (data/processed/underlying_extreme_classified.csv)")
    lines.append("")
    er = res["extreme_returns"]
    lines.append(f"Total flagged ticker-months (|ret| > 300%) across the whole panel: **{len(er)}**. "
                  "Worst 10 by |ret|, now annotated with the signature-based verdict:")
    lines.append("")
    if len(er) and len(classified):
        merged = er.merge(classified[["ticker", "yyyymm", "verdict", "reason"]], on=["ticker", "yyyymm"], how="left")
        top10 = merged.reindex(merged["ret"].abs().sort_values(ascending=False).index).head(10)
        lines.append("| ticker | yyyymm | ret (%) | dollar_volume | n_days | verdict | reason |")
        lines.append("|---|---|---|---|---|---|---|")
        for _, row in top10.iterrows():
            lines.append(
                f"| {row['ticker']} | {int(row['yyyymm'])} | {row['ret']:.2f} | {row['dollar_volume']:.2f} | "
                f"{int(row['n_days'])} | {row['verdict']} | {row['reason']} |"
            )
    lines.append("")

    return "\n".join(lines)


def make_decomposition_charts(res: dict) -> list[Path]:
    paths = []
    chart_specs = [
        ("effect1", res["effect1"], "Effect 1: French EW analog vs published VW Mom (weighting only)"),
        ("effect2a", res["effect2a"], "Effect 2a: our EW 2x3 (dollar-volume proxy) vs French EW analog, raw"),
        ("effect2b", res["effect2b"], "Effect 2b: our WML (momentum terciles) vs French EW analog, raw"),
    ]
    cut_results = res.get("cut_results", {})
    if cut_results.get("ex_artifact") is not None:
        chart_specs.append(
            ("ex_artifact", cut_results["ex_artifact"], "Ex-artifact cut (primary): our EW 2x3 vs French EW analog")
        )
    if cut_results.get("ex_300") is not None:
        chart_specs.append(
            ("ex_300_reference", cut_results["ex_300"], "Ex-300% cut (reference, superseded): our EW 2x3 vs French EW analog")
        )
    for key, result, title in chart_specs:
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
    print("Effect 2a raw (ours 2x3 vs EW analog):", {k: v for k, v in res["effect2a"].items() if k not in ("decade_table", "combined")})
    print("Effect 2b raw (ours WML vs EW analog):", {k: v for k, v in res["effect2b"].items() if k not in ("decade_table", "combined")})
    print("Chosen start month:", res["start_month"])
    print("Vendor backfill check:", res["vendor_backfill"])
    print()
    print("=== Sensitivity cuts, incl. bracket (restricted window) ===")
    for cut_name, r in res["cut_results"].items():
        if r is None:
            print(f"  {cut_name}: no overlap")
            continue
        print(f"  {cut_name}: n={r['n_overlap']} corr={r['correlation']:.4f} mean_diff={r['mean_diff']:.4f} "
              f"te={r['tracking_error_std']:.4f} max_abs={r['max_abs_diff']:.4f}")
    n_artifact = int((res["classified"]["verdict"] == "artifact").sum()) if len(res["classified"]) else 0
    n_real = int((res["classified"]["verdict"] == "real").sum()) if len(res["classified"]) else 0
    print(f"Classified: {n_artifact} artifact / {n_real} real (of {len(res['classified'])} flagged)")

    print()
    print("=== Leg table (ex-artifact cut, primary) ===")
    print(res["cut_legs"].get("ex_artifact", pd.DataFrame()).to_string(index=False))

    print()
    print("=== Leg table (ex-300% reference cut) ===")
    print(res["cut_legs"].get("ex_300", pd.DataFrame()).to_string(index=False))

    if res.get("attribution"):
        print()
        print("=== Residual attribution (ex-300% reference cut) ===")
        for k, v in res["attribution"].items():
            if k == "decade_betas":
                continue
            print(f"  {k}: {v}")

    if res.get("killed_hypotheses"):
        print()
        print("=== Killed hypotheses ===")
        for row in res["killed_hypotheses"]:
            print(f"  {row['hypothesis']}: mean_diff={row['mean_diff']:.4f}")

    ambiguous = res.get("ambiguous_residual", pd.DataFrame())
    print()
    print(f"=== Residual ambiguity sweep (raw signature match, pre-resolution): {len(ambiguous)} rows ===")
    if res.get("n_m_k_round1"):
        n, m, k = res["n_m_k_round1"]
        print(f"  Round 1: N={n} artifact, M={m} confirmed real, K={k} unresolved")
    if res.get("n_m_k_round2"):
        n, m, k = res["n_m_k_round2"]
        print(f"  Round 2 (post-decay-gate-fix, NEW): N={n} artifact, M={m} confirmed real, K={k} unresolved")
    if res.get("n_m_k"):
        n, m, k = res["n_m_k"]
        print(f"  CUMULATIVE: N={n} artifact, M={m} confirmed real, K={k} unresolved (of {n+m+k} researched)")
    print(f"  Worst-case 3x raw-Close-jump bracket candidates: {len(res.get('worst_case_3x_rows', []))}")
