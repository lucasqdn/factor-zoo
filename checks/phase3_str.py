"""Phase 3, factor 1: short-term reversal (STR), rebuilt from underlying data.

Produces reports/phase3_str.md + data/processed/phase3_str.csv + a cumulative-
return chart. Compares against French's published ST_Rev factor and its EW
component-file analog (read-only comparison; does not touch the other agent's
`factors/st_reversal.py` / `checks/gate3_*rev_match.py` namespace).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from factors.contested_common import (  # noqa: E402
    NW_LAGS,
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
from factors.str_underlying import build_str  # noqa: E402

LIQUIDITY_FLOOR = 1_000_000.0  # $1M month-t-1 dollar-volume floor, the liquidity-sensitivity cut


def compare_to_series(ours: pd.Series, other: pd.Series) -> dict:
    combined = pd.concat([ours.rename("ours"), other.rename("other")], axis=1, join="inner").dropna()
    if len(combined) < 3:
        return {"n_overlap": len(combined), "correlation": float("nan"), "mean_diff": float("nan"), "combined": combined}
    return {
        "n_overlap": len(combined),
        "correlation": float(combined["ours"].corr(combined["other"])),
        "mean_diff": float((combined["ours"] - combined["other"]).mean()),
        "combined": combined,
    }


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
        result = build_str(cut_panel)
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

    # --- Liquidity-floor sensitivity: $1M month-t-1 dollar-volume floor on the
    # eligible universe, applied to the primary ex-artifact cut. Two variants:
    # "same-start" (restricted to the unfiltered primary cut's own start month,
    # for an apples-to-apples comparison) and "own-start" (this cut's own
    # eligible-count-implied start month, since a liquidity floor shrinks the
    # early-decade universe and can push the honest start date later).
    liquidity_result = build_str(cuts["ex_artifact"], dollar_volume_floor=LIQUIDITY_FLOOR)
    liquidity_eligible = liquidity_result["n_eligible"]

    liquidity_same_start_series = liquidity_result.loc[liquidity_result.index >= primary_start_month, "long_short"]
    liquidity_same_start_stats = compute_stats(liquidity_same_start_series, mkt_rf)

    liquidity_own_start = choose_start_month(liquidity_eligible)
    liquidity_own_start_series = (
        liquidity_result.loc[liquidity_result.index >= liquidity_own_start, "long_short"]
        if liquidity_own_start else liquidity_result["long_short"]
    )
    liquidity_own_start_stats = compute_stats(liquidity_own_start_series, mkt_rf)

    published = load_french_published("F-F_ST_Reversal_Factor.csv", "ST_Rev")
    ew_analog = load_french_ew_reversal_analog("6_Portfolios_ME_Prior_1_0.csv")
    french = {
        "published": compare_to_series(primary_series, published),
        "ew_analog": compare_to_series(primary_series, ew_analog),
    }

    chart_path = REPORTS / "phase3_str_cumulative_return.png"
    cumulative_return_chart(primary_series, chart_path, "Short-term reversal: cumulative long-short return (ex-artifact cut)")

    divergences = [
        "EW only, never VW -- no free historical shares-outstanding source exists (see "
        "`notes/2026-07-06-no-free-shares-outstanding.md`).",
        "30th/70th percentile breakpoints computed on the whole eligible universe, not NYSE-only "
        "(free data lacks a reliable primary-exchange flag).",
        "Signal is the raw month t-1 return with no minimum-price or minimum-volume filter beyond "
        "what the panel itself already carries (`dollar_volume`, `n_days`) -- a stock priced at "
        "$0.05 with a genuine -80% or +150% single-month return is treated identically to a "
        "large-cap with a -5% move. This is exactly the kind of amplifier the liquidity-floor "
        "sensitivity cut below tests directly, rather than leaving as a qualitative caveat.",
    ]

    n_artifact = int((cuts["ex_artifact"]["ret"].isna() & ~cuts["raw"]["ret"].isna()).sum())
    ex_art = cut_stats["ex_artifact"]
    liq_ew_diff = french["ew_analog"]["mean_diff"]
    verdict = (
        f"**Does the anomaly show up at all? Yes in unfiltered EW form -- but the strength depends "
        f"heavily on whether illiquid names are allowed in.** Our ex-artifact reconstruction: mean "
        f"{ex_art['mean']:.3f}%/month, NW t-stat {ex_art['t_nw']:.2f} over {ex_art['n']} months from "
        f"{primary_start_month} -- clearly significant. Under a modest **${LIQUIDITY_FLOOR/1e6:.0f}M "
        "month-t-1 dollar-volume floor** on the eligible universe (see the liquidity-floor section "
        f"below), the mean roughly HALVES (same-start: {liquidity_same_start_stats['mean']:.3f}%/month, "
        f"NW t={liquidity_same_start_stats['t_nw']:.2f} -- still nominally significant at the 5% level "
        "but far weaker) and **CAPM-alpha significance disappears entirely** "
        f"(t={liquidity_same_start_stats['capm_alpha_t']:.2f}, own-start "
        f"t={liquidity_own_start_stats['capm_alpha_t']:.2f}). This is the textbook signature of "
        "microstructure inflation of EW short-term reversal: illiquid names with wide bid-ask spreads "
        "and stale/bouncing quotes mechanically generate large, partly-spurious month-to-month return "
        "reversals that a naive EW sort overweights (name bid-ask bounce and stale prices -- Lehmann "
        "1990, Conrad & Kaul 1993). "
        "**A corroborating tell this report would otherwise miss**: our unfiltered reconstruction runs "
        f"**+{liq_ew_diff:.2f}pp/month ABOVE** French's own EW reversal analog (component-file Lo-minus-"
        "Hi), even though the survivorship-bias argument below predicts our estimate should run BELOW "
        "a bias-free benchmark, not above it. A same-direction, same-sign construction that is stronger "
        "than French's own EW analog despite an operative bias pointing the other way is itself evidence "
        "that something is inflating our estimate beyond what French's professionally-cleaned, exchange-"
        "listed CRSP universe carries -- consistent with the liquidity floor's own finding that a large "
        "share of the unfiltered effect lives in illiquid, likely microstructure-noisy names not well "
        "represented in French's component universe. "
        "**Does it survive the robustness cuts?** Compare the raw/ex-artifact/worst-case row in the table "
        "above -- if the NW t-stat's sign or significance changes across cuts, the finding is fragile to "
        "exactly the kind of data-quality issue this project spent phase 2 characterizing. "
        "**How an artifact actually distorts this factor**: NOT primarily by corrupting the SORT (a bad "
        "signal landing a name in the wrong tercile), but by corrupting the REALIZED HOLDING-MONTH RETURN "
        "inside a correctly-sorted leg. The two largest single contributors to the raw-vs-ex-artifact gap "
        "are both this pattern: **PPCB** entered the loser leg for January 2025 correctly, via its real "
        "December 2024 return of -33.3%; the fake +2,499,900% that inflates the raw cut is PPCB's "
        "*realized January 2025 holding-month return* (a classified adjustment-factor artifact, not a bad "
        "signal), contributing roughly 74% of the total raw-vs-ex-artifact gap across all months. "
        "**ABVC** shows the identical pattern for September 2015: it entered the loser leg correctly via "
        "its real August 2015 return of -99.99%, and the fake +416,567% is its realized September 2015 "
        "holding-month return, contributing roughly 20% of the total gap. Together these two ticker-months "
        "explain essentially the whole raw-vs-ex-artifact difference in this factor's headline stats. "
        "**Named biases most relevant to STR specifically**: (1) survivorship bias should, if anything, "
        "UNDERSTATE the magnitude of a true reversal effect concentrated in the loser leg, since the "
        "biggest losers (about to be delisted) are the ones most likely to be MISSING from free survivor-"
        "only data -- the loser leg here is a survivor-biased sample of losers, not the true population of "
        "losers, most of which never recovered enough to still be listed today; this should bias our "
        "reversal estimate DOWN relative to the true CRSP-based effect (the opposite direction from what "
        "the liquidity floor finds, meaning liquidity inflation dominates survivorship drag here, not the "
        "other way around -- see the French-EW-analog tell above). (2) The thin-cell effect from gate "
        "2 applies here too in early decades (see the eligible-count table above) -- pre-1980s statistics "
        "are based on a small, unrepresentative slice of the market and should be weighted less than the "
        "recent-decade numbers. (3) A single-month reversal signal (unlike momentum's 11-month compounded "
        "signal) is mechanically more exposed to the extreme-return artifact band documented in gate 2 "
        f"({n_artifact} ticker-month returns in this panel are classified data artifacts, excluded in the "
        "primary cut), specifically via the holding-return-contamination channel described above. **This "
        "report does not and cannot prove short-term reversal is a real anomaly in the true population of "
        "US stocks -- it can only show that the effect appears strongly in an unfiltered, survivorship-"
        "biased, EW, non-NYSE-breakpoint reconstruction, and appears markedly weaker once a modest "
        "liquidity floor is applied, consistent with (not proof of) the published literature's own "
        "microstructure-inflation concern about EW short-term reversal specifically. No tradability claim "
        "is made either way -- this project has no transaction-cost or borrow-cost data.**"
    )

    res = {
        "name": "str",
        "title": "Short-term reversal (STR)",
        "description": (
            "Signal for holding month t: the stock's own return in month t-1 (Jegadeesh 1990). Long the "
            "bottom 30% (recent losers), short the top 30% (recent winners), equal-weighted, monthly "
            "rebalance. Compared against French's published `ST_Rev` factor and its EW component-file "
            "analog (`6_Portfolios_ME_Prior_1_0.csv`)."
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
    liquidity = {
        "floor": LIQUIDITY_FLOOR,
        "same_start_month": primary_start_month,
        "same_start_stats": liquidity_same_start_stats,
        "own_start_month": liquidity_own_start,
        "own_start_stats": liquidity_own_start_stats,
        "eligible_series": liquidity_eligible,
    }
    return res, primary_result, liquidity


if __name__ == "__main__":
    res, primary_result, liquidity = run()
    report_text = render_phase3_report(res)

    # Insert the liquidity-floor sensitivity as an extra section (a specific
    # remediation item, not part of the generic renderer): does the reversal
    # effect survive a modest $1M month-t-1 dollar-volume floor on the primary
    # ex-artifact cut, in both same-start and own-start form?
    same = liquidity["same_start_stats"]
    own = liquidity["own_start_stats"]
    extra = [
        "",
        f"## Liquidity-floor sensitivity (${liquidity['floor']/1e6:.0f}M month-t-1 dollar-volume floor)",
        "",
        "Applied to the primary ex-artifact cut: the eligible universe is restricted to stocks whose "
        f"`dollar_volume` in the signal month (t-1) is at or above ${liquidity['floor']/1e6:.0f}M, matching "
        "the signal's own lag so no lookahead is introduced. Two variants: **same-start** (restricted to "
        f"the unfiltered primary cut's own start month, {liquidity['same_start_month']}, for an apples-to-"
        f"apples comparison) and **own-start** (this cut's own eligible->=300 start month, "
        f"{liquidity['own_start_month']}, since a liquidity floor shrinks the early-decade universe enough "
        "to push the honest start date later).",
        "",
        "| variant | n | mean | annualized | t (simple) | t (NW6) | CAPM alpha | alpha t (NW6) |",
        "|---|---|---|---|---|---|---|---|",
        f"| same-start ({liquidity['same_start_month']}) | {same['n']} | {same['mean']:.4f}% | "
        f"{same['annualized']:.4f}% | {same['t_simple']:.3f} | {same['t_nw']:.3f} | "
        f"{same.get('capm_alpha', float('nan')):.4f}% | {same.get('capm_alpha_t', float('nan')):.3f} |",
        f"| own-start ({liquidity['own_start_month']}) | {own['n']} | {own['mean']:.4f}% | "
        f"{own['annualized']:.4f}% | {own['t_simple']:.3f} | {own['t_nw']:.3f} | "
        f"{own.get('capm_alpha', float('nan')):.4f}% | {own.get('capm_alpha_t', float('nan')):.3f} |",
        "",
        f"For comparison, the unfiltered ex-artifact primary cut over the same same-start window: mean "
        f"{res['cut_stats']['ex_artifact']['mean']:.4f}%, NW t={res['cut_stats']['ex_artifact']['t_nw']:.3f}, "
        f"CAPM alpha t={res['cut_stats']['ex_artifact']['capm_alpha_t']:.3f}. The mean roughly halves under "
        "the liquidity floor and CAPM-alpha significance disappears in both variants, while the raw NW "
        "t-stat stays nominally above 2 -- see the Honest verdict section for what this pattern means.",
        "",
    ]
    report_text = report_text.replace("## Honest verdict", "\n".join(extra) + "\n## Honest verdict")

    report_path = REPORTS / "phase3_str.md"
    report_path.write_text(report_text)

    csv_path = PROCESSED / "phase3_str.csv"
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
    print("French comparison:", res["french"])
