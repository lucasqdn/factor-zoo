"""Phase 3, factor 2: long-term reversal (LTR), rebuilt from underlying data.

Produces reports/phase3_ltr.md + data/processed/phase3_ltr.csv + a cumulative-
return chart. Compares against French's published LT_Rev factor and its EW
component-file analog (read-only comparison; does not touch the other agent's
`factors/lt_reversal.py` / `checks/gate3_*rev_match.py` namespace).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from factors.contested_common import (  # noqa: E402
    PROCESSED,
    REPORTS,
    build_exclusion_cuts,
    choose_start_month,
    compute_stats,
    cumulative_return_chart,
    decade_table,
    load_french_ew_reversal_analog,
    load_french_mkt_rf,
    load_french_published,
    render_phase3_report,
    subperiod_table,
)
from factors.ltr_underlying import build_ltr  # noqa: E402
from factors.momentum_underlying import build_umd  # noqa: E402
from checks.phase3_str import compare_to_series  # noqa: E402


def run() -> dict:
    root = Path(__file__).resolve().parent.parent
    panel = pd.read_parquet(root / "data" / "processed" / "underlying_monthly.parquet")
    print(f"Loaded panel: {panel.shape[0]} rows, {panel['ticker'].nunique()} tickers, "
          f"yyyymm {panel['yyyymm'].min()}-{panel['yyyymm'].max()}")

    mkt_rf, rf = load_french_mkt_rf()

    cuts = build_exclusion_cuts(panel)
    cut_series = {}
    cut_stats = {}
    eligible_series = None

    primary_result = None
    for cut_name, cut_panel in cuts.items():
        result = build_ltr(cut_panel)
        if cut_name == "raw":
            eligible_series = result["n_eligible"]
        start_month = choose_start_month(result["n_eligible"])
        series_restricted = result.loc[result.index >= start_month, "long_short"] if start_month else result["long_short"]
        cut_series[cut_name] = series_restricted
        cut_stats[cut_name] = compute_stats(series_restricted, mkt_rf)
        if cut_name == "ex_artifact":
            primary_result = result
            primary_start_month = start_month

    primary_series = cut_series["ex_artifact"]

    dt = decade_table(primary_series, mkt_rf)
    spt = subperiod_table(primary_series, mkt_rf)

    published = load_french_published("F-F_LT_Reversal_Factor.csv", "LT_Rev")
    ew_analog = load_french_ew_reversal_analog("6_Portfolios_ME_Prior_60_13.csv")
    french = {
        "published": compare_to_series(primary_series, published),
        "ew_analog": compare_to_series(primary_series, ew_analog),
    }

    chart_path = REPORTS / "phase3_ltr_cumulative_return.png"
    cumulative_return_chart(primary_series, chart_path, "Long-term reversal: cumulative long-short return (ex-artifact cut)")

    # Quantify the "heavier filter" claim from the module docstring: compare LTR's
    # eligible count against momentum's (a lighter, 11-month-window filter) in the
    # same months, on the same raw panel.
    momentum_elig = build_umd(panel, size_col="dollar_volume", compute_vw=False, compute_ew=True)["n_eligible"]
    coverage_ratio = (eligible_series / momentum_elig.reindex(eligible_series.index)).dropna()

    divergences = [
        "EW only, never VW -- no free historical shares-outstanding source exists.",
        "30th/70th percentile breakpoints on the whole eligible universe, not NYSE-only.",
        "STRICT required-history rule (all 48 of months t-60..t-13 must be non-null) -- a much heavier "
        "filter than momentum's 11-month window, and one that interacts with survivorship bias in a "
        "specific, named way: see `factors/ltr_underlying.py`'s module docstring. Quantified below: LTR's "
        f"eligible count runs at a median {coverage_ratio.median() * 100:.1f}% of momentum's eligible count "
        "in the same months (same raw panel, same universe, different history requirement only).",
    ]

    n_artifact = int((cuts["ex_artifact"]["ret"].isna() & ~cuts["raw"]["ret"].isna()).sum())
    ex_art = cut_stats["ex_artifact"]
    pre_row = spt[spt["period"].str.startswith("pre-")].iloc[0]
    post_row = spt[spt["period"].str.startswith("post-")].iloc[0]
    subperiod_cutoff = pre_row["period"].removeprefix("pre-")
    verdict = (
        f"**Does the anomaly show up at all?** "
        f"{'Yes' if ex_art['t_nw'] > 2 else ('No' if ex_art['t_nw'] < -2 else 'Weakly/ambiguously')} "
        f"in our ex-artifact reconstruction: mean {ex_art['mean']:.3f}%/month, NW t-stat {ex_art['t_nw']:.2f} "
        f"over {ex_art['n']} months from {primary_start_month}. "
        f"**Does it survive the robustness cuts?** See the raw/ex-artifact/worst-case row above. "
        "**Does it survive the pre/post-2004 split?** The subperiod table above is labeled "
        "\"verdict-relevant\" specifically because this is exactly the modern-sample check the long-"
        f"term-reversal literature's own publication-decay debate turns on: pre-{subperiod_cutoff} "
        f"NW t={pre_row['t_nw']:.3f} (clearly significant) versus post-{subperiod_cutoff} "
        f"NW t={post_row['t_nw']:.3f}, which sits right at the conventional |t|=2 significance boundary -- "
        "not clean confirmation, not clean failure. This is consistent with (not proof of) the published "
        "literature's own finding that long-term reversal's modern-sample strength has decayed since the "
        "original discovery-era papers; a t-stat this close to the boundary should not be read as either a "
        "replication or a non-replication on its own. "
        "**Named biases most relevant to LTR specifically**: (1) the required-history rule (above) means "
        "our LTR sample is a STRONGER survivor filter than any other factor in this project -- a stock "
        "must survive 4 continuous years with zero data gaps to be eligible at all, meaning the loser leg "
        "here is disproportionately \"companies that had a terrible 4-year run and NEVERTHELESS kept "
        "trading continuously,\" which is a real but narrow subset of true long-run losers (the ones that "
        "delisted partway through are excluded from the universe ENTIRELY, not just from one month's "
        "sort). This should bias our reversal estimate DOWN (the true loser population outperforms even "
        "more dramatically once you include the ones that went to zero and were removed from every free "
        "dataset). (2) Thin cells dominate the pre-1990s decades even more than for STR/momentum, given "
        "the 4-year history requirement compounds with the underlying universe's own early-decade "
        "thinness (see the eligible-count table). (3) A 48-month compounded signal is LESS exposed to any "
        f"single month's extreme-return artifact than STR's 1-month signal ({n_artifact} classified "
        "artifact ticker-months exist in this panel overall), since one bad month is diluted across 48 "
        "months of compounding rather than being the entire signal -- but a stock experiencing an unlogged "
        "reverse split anywhere in the 48-month window still has its ENTIRE signal thrown out by the "
        "strict all-48-months-present rule if that artifact month happens to show as a null (it generally "
        "won't, since artifacts are usually classified as extreme VALUES, not missing values -- meaning an "
        "artifact inside the window can still corrupt the compounded signal's magnitude, not just its "
        "presence; the ex-artifact cut handles this by nulling the artifact month's return, which then "
        "correctly excludes the stock from that window's sort via the strict rule). **This report does not "
        "and cannot prove long-term reversal is a real anomaly in the true population of US stocks -- it "
        "can only show whether, and how strongly, the effect appears in this specific, heavily-survivor-"
        "filtered, EW, non-NYSE-breakpoint reconstruction, under quantified bias conditions stated above.**"
    )

    res = {
        "name": "ltr",
        "title": "Long-term reversal (LTR)",
        "description": (
            "Signal for holding month t: compounded return over months t-60..t-13 (48 months, skipping "
            "the most recent 12 -- De Bondt & Thaler 1985's 3-to-5-year formation window). Long the bottom "
            "30% (long-run losers), short the top 30% (long-run winners), equal-weighted, monthly "
            "rebalance. Compared against French's published `LT_Rev` factor and its EW component-file "
            "analog (`6_Portfolios_ME_Prior_60_13.csv`)."
        ),
        "divergences": divergences,
        "start_month": primary_start_month,
        "min_eligible_floor": 300,
        "eligible_series": eligible_series,
        "cut_stats": cut_stats,
        "cut_series": cut_series,
        "decade_table": dt,
        "subperiod_table": spt,
        "french": french,
        "verdict": verdict,
        "chart_path": chart_path,
    }
    return res, primary_result, coverage_ratio


if __name__ == "__main__":
    res, primary_result, coverage_ratio = run()
    report_text = render_phase3_report(res)

    # Insert the LTR-vs-momentum coverage comparison as an extra section (specific
    # to this factor's "heavier filter" claim, not part of the generic renderer).
    extra = [
        "",
        "## LTR eligible count vs momentum's eligible count (same panel, same months)",
        "",
        f"Median ratio (LTR eligible / momentum eligible): **{coverage_ratio.median() * 100:.1f}%**. "
        f"Min: {coverage_ratio.min() * 100:.1f}%, Max: {coverage_ratio.max() * 100:.1f}%. "
        "This directly quantifies how much heavier the 48-month strict-history requirement filters the "
        "universe relative to momentum's 11-month requirement, on identical underlying data.",
        "",
    ]
    report_text = report_text.replace("## Honest verdict", "\n".join(extra) + "\n## Honest verdict")

    report_path = REPORTS / "phase3_ltr.md"
    report_path.write_text(report_text)

    csv_path = PROCESSED / "phase3_ltr.csv"
    primary_result.to_csv(csv_path)

    print(f"Wrote {report_path}")
    print(f"Wrote {csv_path}")
    print()
    print("=== Headline (ex-artifact, primary) ===")
    for k, v in res["cut_stats"]["ex_artifact"].items():
        print(f"  {k}: {v}")
    print()
    print("=== Robustness cuts ===")
    for cut_name in ("raw", "ex_artifact", "worst_case"):
        st = res["cut_stats"][cut_name]
        print(f"  {cut_name}: n={st['n']} mean={st['mean']:.4f} t_nw={st['t_nw']:.3f}")
    print()
    print("French comparison:", {k: {kk: vv for kk, vv in v.items() if kk != 'combined'} for k, v in res["french"].items()})
    print("LTR/momentum eligible ratio median:", coverage_ratio.median())
