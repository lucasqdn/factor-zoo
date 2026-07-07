"""Phase 3, factor 3: MAX (lottery-demand effect, Bali-Cakici-Whitelaw 2011),
rebuilt from underlying data. No published French series exists for this factor
(French does not publish a MAX factor), so this report has no French comparison
section -- everything here is this project's own construction.

Produces reports/phase3_max.md + data/processed/phase3_max.csv + a cumulative-
return chart.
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
    load_french_mkt_rf,
    render_phase3_report,
    subperiod_table,
)
from factors.max_effect import build_max  # noqa: E402


def run() -> dict:
    root = Path(__file__).resolve().parent.parent
    panel = pd.read_parquet(root / "data" / "processed" / "underlying_monthly.parquet")
    print(f"Loaded panel: {panel.shape[0]} rows, {panel['ticker'].nunique()} tickers, "
          f"yyyymm {panel['yyyymm'].min()}-{panel['yyyymm'].max()}")

    mkt_rf, rf = load_french_mkt_rf()

    cuts = build_exclusion_cuts(panel)  # return-leg cuts
    cut_series = {}
    cut_stats = {}
    eligible_series = None

    primary_result = None
    for cut_name, cut_panel in cuts.items():
        result = build_max(cut_panel, guard=cut_name)  # signal-leg guard, paired 1:1 with return-leg cut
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

    chart_path = REPORTS / "phase3_max_cumulative_return.png"
    cumulative_return_chart(primary_series, chart_path, "MAX (lottery effect): cumulative long-short return (ex-artifact cut)")

    max_daily = pd.read_parquet(PROCESSED / "underlying_max_daily.parquet")
    n_extreme_daily = int((max_daily["max_daily_ret"] > 300).sum())
    daily_classified = pd.read_csv(PROCESSED / "underlying_max_daily_classified.csv")
    n_daily_artifact = int((daily_classified["verdict"] == "artifact").sum())
    n_daily_real_unverified = int((daily_classified["verdict"] == "real_or_unverified").sum())

    divergences = [
        "EW only, never VW.",
        "30th/70th percentile breakpoints on the whole eligible universe, not NYSE-only.",
        f"Signal-leg artifact guard is a TWO-LAYER extension of the monthly classifier that is CONFIRMED "
        f"TO UNDERCOUNT: {n_extreme_daily} ticker-months have max_daily_ret > 300%, of which only "
        f"{n_daily_artifact} are classified artifact (monthly classifier + a daily adjustment-divergence "
        f"extension applied to all {n_extreme_daily}) and {n_daily_real_unverified} remain "
        "'real_or_unverified'. A spot-check of the 5 largest 'real_or_unverified' rows by magnitude (NCPL "
        "202011, SRXH 201211, ORLA 201812, TII 202104, JXG 201412) found all 5 to be near-certain artifacts "
        "on direct inspection of the daily price/volume series (e.g. NCPL: $0.21 to $476-599.90 on 27 "
        "shares of volume; SRXH: $4.62 to $4,622.22 on ZERO volume) -- a stale/zero-volume price-re-mark "
        "mechanism the adjustment-divergence signature structurally cannot detect (Close and Adj Close move "
        "identically in both cases, since no adjustment factor is involved). See `factors/max_effect.py`'s "
        "module docstring for the full correction and why this report's conclusion does not depend on this "
        "guard's coverage despite the confirmed undercount.",
        "No published French MAX series exists for comparison (French does not publish this factor); "
        "this report has no French-comparison section, unlike STR/LTR.",
    ]

    ex_art = cut_stats["ex_artifact"]
    all_cuts_negative = all(cut_stats[c]["mean"] < 0 for c in ("raw", "ex_artifact", "worst_case"))
    if all_cuts_negative:
        sign_consistency_note = (
            f"This sign reversal is consistent across all three robustness cuts (raw "
            f"{cut_stats['raw']['mean']:.2f}%, ex-artifact {ex_art['mean']:.2f}%, worst-case "
            f"{cut_stats['worst_case']['mean']:.2f}% -- all negative)"
        )
    else:
        sign_consistency_note = "The sign is not consistent across all cuts"
    verdict = (
        f"**Does the anomaly show up at all? No -- and the sign is the wrong way round.** "
        f"Our ex-artifact reconstruction's long-short mean is **{ex_art['mean']:.3f}%/month "
        f"({'NEGATIVE' if ex_art['mean'] < 0 else 'positive'})**, NW t-stat {ex_art['t_nw']:.2f}, over "
        f"{ex_art['n']} months from {primary_start_month}. Published MAX literature (Bali-Cakici-Whitelaw "
        "2011) predicts low-MAX beats high-MAX, i.e. a POSITIVE long_short mean under this report's sign "
        "convention (bottom30_ret - top30_ret, bottom = low MAX). Our point estimate is negative: in this "
        "reconstruction, high-MAX stocks on average slightly OUTPERFORMED low-MAX stocks, the opposite of "
        f"the published lottery-demand effect. {sign_consistency_note}. "
        "That said, **none of the three cuts reach conventional 5% two-tailed NW significance** "
        "(|t_nw| < 2 in every cut), so the honest reading is \"our reconstruction does not find a "
        "statistically reliable effect in either direction,\" not \"our reconstruction proves the anomaly "
        "is reversed.\" The decade table below shows the wrong-sign point estimate is driven mainly by the "
        "1990s (the only single decade that clears |t_nw|>2, and it is negative, i.e. wrong-signed); other "
        "decades are directionally mixed and individually insignificant. "
        "**Does the cut sequence change the story?** Going from raw to ex-artifact shrinks the point "
        f"estimate's magnitude a great deal -- raw mean {cut_stats['raw']['mean']:.2f}%/month vs "
        f"ex-artifact {ex_art['mean']:.2f}%/month -- meaning the single confirmed daily-adjustment "
        "artifact excluded by that cut was distorting the raw estimate substantially (consistent with "
        "`pipeline/max_daily.py`'s known ABVC-style extreme value: one huge fake number in a small "
        "eligible universe swings a monthly mean hard). The worst-case cut (excluding all "
        f"{n_extreme_daily} extreme-daily-return ticker-months, confirmed artifact or not) shrinks the "
        f"mean further, to {cut_stats['worst_case']['mean']:.2f}%/month -- still negative, still not "
        "significant. No cut in this sequence produces a statistically significant result, and no cut "
        "flips the sign to positive (matching the published anomaly's predicted direction). "
        "**Why this conclusion holds despite the confirmed artifact-guard undercount (see divergences "
        "above)**: the ex-artifact cut's guard is known, via spot-check, to miss real artifacts (stale/"
        "zero-volume price re-marks that the adjustment-divergence signature cannot see), so the primary "
        "cut's own artifact count should be read as a floor, not a precise figure. This report's conclusion "
        "does not lean on that guard being precise: the WORST-CASE cut excludes all 435 flagged ticker-"
        f"months regardless of classification status, and it still lands at {cut_stats['worst_case']['mean']:.2f}%/month, "
        f"NW t={cut_stats['worst_case']['t_nw']:.2f} -- wrong-signed and not significant, the same "
        "qualitative result as the primary cut. Because the worst-case bracket requires no assumption about "
        "how many of the remaining 'real_or_unverified' rows are actually artifacts, the non-replication "
        "finding is robust to the guard's known imprecision. "
        "**Named biases most relevant to MAX specifically**: (1) survivorship bias should be pushing our "
        "measured result IN THE PUBLISHED ANOMALY'S DIRECTION (positive), not away from it -- stocks that "
        "have a huge speculative single-day spike and then crater to delisting are exactly the kind of "
        "name missing from free survivor-only data, so the true high-MAX (short) leg's underperformance in "
        "the real population is probably worse than what we measure here, which would make the true "
        "long_short mean MORE positive than our estimate, not less. That our estimate is negative despite "
        "this bias pushing the other way is notable: it suggests the sign reversal found here is not "
        "simply an artifact of survivorship bias, though a small-sample/non-significant result could still "
        "flip under a true, unbiased population. (2) The daily-artifact guard is CONFIRMED to undercount "
        "(see divergences above) -- some fraction of either leg's measured extremity is likely still "
        "contaminated by undetected daily artifacts of the stale/zero-volume-price-re-mark type, which "
        "would bias the spread in an unpredictable direction and could itself explain part of the "
        "discrepancy with the published literature (which uses full CRSP coverage and professional-grade "
        "adjustment data, not this project's free daily CSVs) -- this is why the worst-case bracket, not "
        "the ex-artifact primary cut, is what this report's conclusion actually rests on. (3) Thin cells "
        "affect the early decades as everywhere else in this project. **This report "
        "does not and cannot prove the MAX effect is real, fake, or reversed in the true population of US "
        "stocks -- it can only show that in this specific survivorship-biased, EW, incompletely-daily-"
        "artifact-guarded reconstruction, the measured effect is statistically indistinguishable from zero "
        "and, if anything, points the opposite direction from the published anomaly. That is a genuine "
        "non-replication in this dataset, not a confirmation of reversal.**"
    )

    res = {
        "name": "max",
        "title": "MAX -- lottery-demand effect (Bali-Cakici-Whitelaw 2011)",
        "description": (
            "Signal for holding month t: the stock's maximum single-day return realized within month t-1 "
            "(`pipeline/max_daily.py`). Long the bottom 30% (low MAX), short the top 30% (high MAX), "
            "equal-weighted, monthly rebalance. Published anomaly: low-MAX beats high-MAX (lottery-demand "
            "overpricing of high-MAX names)."
        ),
        "divergences": divergences,
        "start_month": primary_start_month,
        "min_eligible_floor": 300,
        "eligible_series": eligible_series,
        "cut_stats": cut_stats,
        "cut_series": cut_series,
        "decade_table": dt,
        "subperiod_table": spt,
        "french": None,
        "verdict": verdict,
        "chart_path": chart_path,
    }
    return res, primary_result


if __name__ == "__main__":
    res, primary_result = run()
    report_text = render_phase3_report(res)
    report_path = REPORTS / "phase3_max.md"
    report_path.write_text(report_text)

    csv_path = PROCESSED / "phase3_max.csv"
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
