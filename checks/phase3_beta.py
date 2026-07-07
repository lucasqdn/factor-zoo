"""Phase 3, factor 4: low-beta / "BAB-lite" effect, rebuilt from underlying data.

No published French series exists for this factor's exact construction (French
does not publish a low-beta/BAB factor; the closest public series, Frazzini &
Pedersen's own BAB, is not part of this project's French-data corpus and is a
DIFFERENT construction anyway -- beta-weighted and leveraged, not an EW tercile
spread, see `factors/low_beta.py`'s module docstring), so this report has no
French-comparison section, same as MAX.

Produces reports/phase3_beta.md + data/processed/phase3_beta.csv + a cumulative-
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
from factors.low_beta import BETA_MIN_PERIODS, BETA_WINDOW, build_beta_factor  # noqa: E402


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
        result = build_beta_factor(cut_panel)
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

    chart_path = REPORTS / "phase3_beta_cumulative_return.png"
    cumulative_return_chart(primary_series, chart_path, "Low-beta / BAB-lite: cumulative long-short return (ex-artifact cut)")

    divergences = [
        "EW only, never VW -- no free historical shares-outstanding source exists.",
        "30th/70th percentile breakpoints on the whole eligible universe, not NYSE-only.",
        f"Signal is a rolling {BETA_WINDOW}-month (minimum {BETA_MIN_PERIODS} months) CAPM beta vs Mkt-RF, "
        "computed via the covariance/variance-ratio identity on wide (period x ticker) frames -- see "
        "`factors/low_beta.py`'s module docstring for the exact vectorized formula and the per-ticker "
        "moment-masking fix used to keep the covariance and variance estimates aligned to the same set of "
        "valid periods when a ticker has gaps inside its 60-month window (thin history or artifact "
        "exclusion).",
        "**THIS IS NOT FRAZZINI-PEDERSEN'S BAB.** This is an EQUAL-WEIGHTED, UNLEVERED tercile spread "
        "(bottom 30% beta minus top 30% beta, each leg equal-weighted, no leverage, no beta-"
        "neutralization). The published BAB factor is beta-weighted and leveraged so each leg has beta "
        "exactly 1 at formation -- a market-neutral construction this project cannot build without a "
        "leverage/borrowing-cost assumption this project has no data to support. Referred to as "
        "\"low-beta/BAB-lite\" throughout, never as \"BAB,\" to keep this distinction visible.",
        "No published French series exists for this factor's exact construction, so there is no "
        "French-comparison section here (unlike STR/LTR).",
        "Artifact-classified ticker-months are excluded from `ret` BEFORE beta is computed (not just from "
        "the final long-short return), so an artifact month cannot corrupt a ticker's rolling beta "
        "estimate for up to 60 months after it occurs the way an unexcluded artifact would.",
    ]

    ex_art = cut_stats["ex_artifact"]
    sign_word = "POSITIVE (matches the published low-beta anomaly's predicted direction)" if ex_art["mean"] > 0 else "NEGATIVE (opposite of the published low-beta anomaly's predicted direction)"
    verdict = (
        f"**Does the anomaly show up at all?** "
        f"{'Yes' if ex_art['t_nw'] > 2 else ('No -- and the sign is reversed' if ex_art['t_nw'] < -2 else 'Weakly/ambiguously')} "
        f"in our ex-artifact reconstruction: mean {ex_art['mean']:.3f}%/month ({sign_word}), NW t-stat "
        f"{ex_art['t_nw']:.2f} over {ex_art['n']} months from {primary_start_month}. Remember this is the "
        "BAB-lite (EW, unlevered, non-beta-neutral) construction, not Frazzini-Pedersen's actual BAB -- a "
        "weak or absent result here does not speak to whether the true, beta-weighted, leveraged BAB "
        "factor would replicate, since that construction actively neutralizes market beta and this one "
        "does not (this reconstruction's long-short return still has nonzero exposure to Mkt-RF, reported "
        "as CAPM alpha above/below the raw mean specifically to separate the two). "
        "**Does it survive the robustness cuts?** See the raw/ex-artifact/worst-case row above. "
        "**Named biases most relevant to BETA specifically**: (1) survivorship bias affects this factor "
        "differently than the others: high-beta stocks that crashed hard and delisted are disproportionately "
        "missing from a free survivor-biased dataset, which would understate the high-beta leg's true "
        "downside and bias our measured spread DOWN relative to the true population (same direction of "
        "concern as MAX's high-lottery leg, for the same underlying reason -- delisted extreme-return names "
        "vanish from free data). (2) The 60-month (min 36) rolling-window requirement is itself a real, "
        "if less severe than LTR's, survivor filter -- a stock needs 36 non-gap months of return history "
        "before it gets a beta estimate at all, which the eligible-count table below quantifies. (3) Unlike "
        "STR/MAX (1-month signals) or even LTR (a single 48-month compounding), a 60-month ROLLING window "
        "means one artifact month, if NOT excluded, would corrupt the beta estimate for every one of the "
        "following ~60 months rather than just one -- this is exactly why artifact exclusion is applied to "
        "the return panel BEFORE beta estimation here, not after (see divergences above); this is a "
        "materially larger correction burden than the other three factors carry. (4) Because this is an "
        "unlevered, non-beta-neutral spread, part of any measured long-short return here could reflect "
        "ordinary market-beta exposure rather than a true low-beta anomaly -- the CAPM alpha row above is "
        "the more relevant number for judging the anomaly specifically, not the raw mean. **This report "
        "does not and cannot prove a low-beta anomaly is real in the true population of US stocks, and it "
        "explicitly cannot speak to whether the ACTUAL published BAB factor (beta-weighted, leveraged, "
        "beta-neutral) would replicate -- it can only show whether, and how strongly, an EW unlevered "
        "tercile-spread analog appears in this specific survivorship-biased reconstruction, under "
        "quantified bias conditions stated above.**"
    )

    res = {
        "name": "beta",
        "title": "Low-beta / \"BAB-lite\" effect",
        "description": (
            f"Signal for holding month t: rolling {BETA_WINDOW}-month (minimum {BETA_MIN_PERIODS} months) "
            "CAPM beta vs Mkt-RF, estimated through month t-1 and shift(1)-ed for no-lookahead alignment. "
            "Long the bottom 30% (low beta), short the top 30% (high beta), equal-weighted, monthly "
            "rebalance. Published anomaly: low-beta stocks earn higher risk-adjusted returns than high-beta "
            "stocks. **This is an unlevered, EW-tercile approximation, not a reconstruction of Frazzini-"
            "Pedersen's actual beta-weighted, leveraged BAB factor** -- see the divergences below."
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
    report_path = REPORTS / "phase3_beta.md"
    report_path.write_text(report_text)

    csv_path = PROCESSED / "phase3_beta.csv"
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
