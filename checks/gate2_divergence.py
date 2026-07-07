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

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
REPORTS = ROOT / "reports"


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
    # Decade of the CALENDAR YEAR, not of the raw yyyymm integer: yyyymm encodes
    # year*100+month, so naively doing `yyyymm // 10 * 10` zeroes out only the last
    # digit of the whole number (mixing year and month digits together) and produces
    # nonsense buckets like "201200s"/"201210s" instead of "2010s"/"2020s". Extract
    # the year first, then bucket that.
    year = combined.index // 100
    decade = (year // 10 * 10)
    decade_groups = combined.assign(decade=decade)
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


if __name__ == "__main__":
    from factors.momentum_underlying import build_umd

    fixture_path = ROOT / "data" / "processed" / "fixture_panel.csv"
    if not fixture_path.exists():
        print(f"No fixture at {fixture_path}. Run `uv run python pipeline/fetch_fixture_panel.py` first.")
        sys.exit(1)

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
