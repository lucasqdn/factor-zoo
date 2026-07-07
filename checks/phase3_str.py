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
        "large-cap with a -5% move; this is a plausible amplifier of any signal found here (see verdict).",
    ]

    n_artifact = int((cuts["ex_artifact"]["ret"].isna() & ~cuts["raw"]["ret"].isna()).sum())
    verdict = (
        f"**Does the anomaly show up at all?** "
        f"{'Yes' if cut_stats['ex_artifact']['t_nw'] > 2 else ('No' if cut_stats['ex_artifact']['t_nw'] < -2 else 'Weakly/ambiguously')} "
        f"in our ex-artifact reconstruction: mean {cut_stats['ex_artifact']['mean']:.3f}%/month, "
        f"NW t-stat {cut_stats['ex_artifact']['t_nw']:.2f} over {cut_stats['ex_artifact']['n']} months from "
        f"{primary_start_month}. "
        f"**Does it survive the robustness cuts?** Compare the raw/ex-artifact/worst-case row in the table "
        "above -- if the NW t-stat's sign or significance changes across cuts, the finding is fragile to "
        "exactly the kind of data-quality issue this project spent phase 2 characterizing. "
        "**Named biases most relevant to STR specifically**: (1) survivorship bias should, if anything, "
        "UNDERSTATE the magnitude of a true reversal effect concentrated in the loser leg, since the "
        "biggest losers (about to be delisted) are the ones most likely to be MISSING from free survivor-"
        "only data -- the loser leg here is a survivor-biased sample of losers, not the true population of "
        "losers, most of which never recovered enough to still be listed today; this should bias our "
        "reversal estimate DOWN relative to the true CRSP-based effect. (2) The thin-cell effect from gate "
        "2 applies here too in early decades (see the eligible-count table above) -- pre-1980s statistics "
        "are based on a small, unrepresentative slice of the market and should be weighted less than the "
        "recent-decade numbers. (3) A single-month reversal signal (unlike momentum's 11-month compounded "
        "signal) is mechanically more exposed to the extreme-return artifact band documented in gate 2 "
        f"({n_artifact} ticker-month returns in this panel are classified data artifacts, excluded in the "
        "primary cut) -- an unlogged reverse split in month t-1 would show as a huge fake 'loser' or "
        "'winner' return and land a name in exactly the wrong tercile for one month. **This report does not "
        "and cannot prove short-term reversal is a real anomaly in the true population of US stocks -- it "
        "can only show whether, and how strongly, the effect appears in this specific survivorship-biased, "
        "EW, non-NYSE-breakpoint reconstruction, under quantified bias conditions stated above.**"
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
    return res, primary_result


if __name__ == "__main__":
    res, primary_result = run()
    report_text = render_phase3_report(res)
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
