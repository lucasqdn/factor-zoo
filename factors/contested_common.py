"""Shared infrastructure for phase-3 contested-factor rebuilds (short-term reversal,
long-term reversal, MAX/lottery effect, low-beta/BAB-lite), all built from
`data/processed/underlying_monthly.parquet` (and, for MAX, the raw daily CSVs).

This module intentionally does NOT touch French's own published ST_Rev/LT_Rev
reconstruction (that is a separate agent's namespace: `factors/st_reversal.py`,
`factors/lt_reversal.py`, `checks/gate3_*rev_match.py`). It only READS the published
series and the French EW component files (via `pipeline/french.py`, a shared,
already-built utility) for comparison, exactly as `checks/gate2_divergence.py`
already does for momentum.

## Shared conventions (carried over from phase 2, not reinvented here)

- Calendar-correct lag: every wide (period x ticker) frame is built by reindexing to
  a FULL `pd.period_range`, then `.shift(k)` -- never by row position on a sparse
  index. See `notes/2026-07-06-lag-alignment-convention.md`.
- EW only, never VW: there is no free historical shares-outstanding source (see
  `notes/2026-07-06-no-free-shares-outstanding.md`), so every factor here is
  equal-weighted within its long/short buckets. No column here is ever weighted by
  `dollar_volume` or any other proxy and called "value-weighted."
- Breakpoints (30th/70th percentile) are computed on the WHOLE eligible universe for
  the month, not NYSE-only (documented divergence, same as phase 2 momentum).
- Artifact exclusion reuses `data/processed/underlying_extreme_classified.csv`
  (`pipeline/classify_extremes.py`'s output) via three sensitivity cuts: "raw" (no
  exclusion), "ex_artifact" (exclude classified-artifact ticker-months -- the
  primary cut), and "worst_case" (ex_artifact PLUS every remaining REAL row with a
  single-day raw-Close jump > 3x -- the same worst-case bracket gate 2 used).
- A single sign convention across all four factors: **long_short = mean return of
  the BOTTOM 30% by signal minus mean return of the TOP 30% by signal.** For every
  factor here, the published anomaly predicts LOW signal outperforms HIGH signal
  (reversal: prior losers beat prior winners; MAX: low-lottery-appeal beats
  high-lottery-appeal; low beta beats high beta), so a POSITIVE long_short mean is
  "the anomaly shows up," consistently, across all four reports.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from factors.momentum_underlying import _period_to_yyyymm, _to_period_index  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

CLASSIFIED_PATH = PROCESSED / "underlying_extreme_classified.csv"
MIN_ELIGIBLE_FOR_START = 300
NW_LAGS = 6  # Newey-West lag length, per the task spec
SUBPERIOD_CUTOFF = 200401  # pre/post-2004 split: the reversal-literature publication-decay era


# ============================================================================
# Panel -> wide-frame plumbing (calendar-correct, shared across all 4 factors)
# ============================================================================


def pivot_wide(panel: pd.DataFrame, value_col: str, *, full_range: pd.PeriodIndex | None = None) -> pd.DataFrame:
    """Pivot `panel` to a (period x ticker) wide frame for `value_col`, reindexed to
    a full monthly PeriodIndex so `.shift(k)` is calendar-correct. `dropna=False` in
    the pivot (see `factors/momentum_underlying.py`'s comment on why this matters --
    the eligibility-mask NaN-poisoning bug this project already found and fixed).
    """
    p = panel.copy()
    p["period"] = _to_period_index(p["yyyymm"])
    if full_range is None:
        full_range = pd.period_range(p["period"].min(), p["period"].max(), freq="M")
    wide = p.pivot_table(index="period", columns="ticker", values=value_col, aggfunc="first", dropna=False)
    return wide.reindex(full_range)


def full_calendar_range(panel: pd.DataFrame) -> pd.PeriodIndex:
    periods = _to_period_index(panel["yyyymm"])
    return pd.period_range(periods.min(), periods.max(), freq="M")


# ============================================================================
# Generic tercile long-short EW portfolio builder
# ============================================================================


def build_tercile_long_short(
    signal_wide: pd.DataFrame,
    ret_wide: pd.DataFrame,
    *,
    lo_label: str = "bottom30",
    hi_label: str = "top30",
) -> pd.DataFrame:
    """For each period (row) shared by `signal_wide` and `ret_wide`: take tickers
    with both a non-null signal and a non-null holding-month return, split into
    bottom-30% / top-30% by signal (30th/70th percentile breakpoints on the whole
    eligible cross-section, not NYSE-only), equal-weight each bucket's return, and
    report long_short = bottom30_ret - top30_ret (see module docstring for the sign
    convention: positive means "the anomaly shows up").

    Returns a DataFrame indexed by yyyymm (int) with columns: n_eligible,
    <lo_label>_ret, <hi_label>_ret, long_short.
    """
    common_cols = signal_wide.columns.intersection(ret_wide.columns)
    common_index = signal_wide.index.intersection(ret_wide.index)
    sig = signal_wide.loc[common_index, common_cols]
    ret = ret_wide.loc[common_index, common_cols]

    records = []
    for t in common_index:
        sig_t = sig.loc[t]
        ret_t = ret.loc[t]
        eligible = sig_t.notna() & ret_t.notna()
        tickers_t = eligible[eligible].index
        yyyymm_t = _period_to_yyyymm(t)

        if len(tickers_t) == 0:
            records.append({"yyyymm": yyyymm_t, "n_eligible": 0, f"{lo_label}_ret": np.nan, f"{hi_label}_ret": np.nan, "long_short": np.nan})
            continue

        s = sig_t.loc[tickers_t]
        r = ret_t.loc[tickers_t]
        q30, q70 = s.quantile(0.30), s.quantile(0.70)

        lo_tickers = tickers_t[s <= q30]
        hi_tickers = tickers_t[s > q70]

        lo_ret = float(r.loc[lo_tickers].mean()) if len(lo_tickers) else np.nan
        hi_ret = float(r.loc[hi_tickers].mean()) if len(hi_tickers) else np.nan
        long_short = lo_ret - hi_ret if not (np.isnan(lo_ret) or np.isnan(hi_ret)) else np.nan

        records.append(
            {
                "yyyymm": yyyymm_t,
                "n_eligible": int(len(tickers_t)),
                f"{lo_label}_ret": lo_ret,
                f"{hi_label}_ret": hi_ret,
                "long_short": long_short,
            }
        )

    return pd.DataFrame(records).set_index("yyyymm").sort_index()


# ============================================================================
# Statistics: mean / annualized / t-stats (simple + Newey-West) / CAPM alpha
# ============================================================================


def compute_stats(series: pd.Series, mkt_rf: pd.Series | None = None, *, nw_lags: int = NW_LAGS) -> dict:
    """`series` and `mkt_rf` are in PERCENT, indexed by yyyymm. Returns a dict with
    n, mean, annualized (=mean*12, the standard simple-annualization convention in
    this literature), std, t_simple, t_nw (Newey-West, lag `nw_lags`), and, if
    `mkt_rf` is given, capm_alpha / capm_alpha_t / capm_beta / capm_n (all from an
    OLS of the long-short series on Mkt-RF with HAC/Newey-West standard errors,
    same lag length).
    """
    s = series.dropna()
    n = len(s)
    if n < 2:
        return {"n": n, "mean": np.nan, "annualized": np.nan, "std": np.nan, "t_simple": np.nan, "t_nw": np.nan}

    mean = float(s.mean())
    std = float(s.std())
    t_simple = float(mean / (std / np.sqrt(n))) if std > 0 else np.nan

    X = np.ones((n, 1))
    nw_model = sm.OLS(s.values, X).fit(cov_type="HAC", cov_kwds={"maxlags": nw_lags})
    t_nw = float(nw_model.tvalues[0])

    result = {
        "n": n,
        "mean": mean,
        "annualized": mean * 12,
        "std": std,
        "t_simple": t_simple,
        "t_nw": t_nw,
    }

    if mkt_rf is not None:
        combined = pd.concat([s.rename("y"), mkt_rf.rename("x")], axis=1, join="inner").dropna()
        if len(combined) >= 2:
            X2 = sm.add_constant(combined["x"].values)
            capm_model = sm.OLS(combined["y"].values, X2).fit(cov_type="HAC", cov_kwds={"maxlags": nw_lags})
            result.update(
                {
                    "capm_alpha": float(capm_model.params[0]),
                    "capm_alpha_t": float(capm_model.tvalues[0]),
                    "capm_beta": float(capm_model.params[1]),
                    "capm_n": int(len(combined)),
                }
            )
    return result


def _decade_of(yyyymm_index: pd.Index) -> pd.Index:
    """Real calendar decade from a YYYYMM index -- see checks/gate2_divergence.py's
    identically-named helper and the bug it fixed (`yyyymm // 10 * 10` zeroes the
    wrong digit). Reimplemented locally to keep this module self-contained rather
    than importing from gate2_divergence.py."""
    year = yyyymm_index // 100
    return year // 10 * 10


def decade_table(series: pd.Series, mkt_rf: pd.Series | None = None) -> pd.DataFrame:
    s = series.dropna()
    decade = _decade_of(s.index)
    rows = []
    for dec, grp in s.groupby(decade):
        stats = compute_stats(grp, mkt_rf)
        rows.append({"decade": f"{int(dec)}s", "n_months": stats["n"], "mean": stats["mean"], "annualized": stats["annualized"], "t_nw": stats["t_nw"]})
    return pd.DataFrame(rows)


def subperiod_table(series: pd.Series, mkt_rf: pd.Series | None = None, cutoff: int = SUBPERIOD_CUTOFF) -> pd.DataFrame:
    s = series.dropna()
    pre = s[s.index < cutoff]
    post = s[s.index >= cutoff]
    rows = []
    for label, grp in [(f"pre-{cutoff}", pre), (f"post-{cutoff}", post)]:
        stats = compute_stats(grp, mkt_rf)
        rows.append({"period": label, "n_months": stats["n"], "mean": stats["mean"], "annualized": stats["annualized"], "t_nw": stats["t_nw"]})
    return pd.DataFrame(rows)


# ============================================================================
# Robustness cuts: raw / ex_artifact / worst_case (reusing classify_extremes.py)
# ============================================================================


def artifact_mask(panel: pd.DataFrame, classified_path: Path = CLASSIFIED_PATH) -> pd.Series:
    classified = pd.read_csv(classified_path)
    artifact_rows = classified.loc[classified["verdict"] == "artifact", ["ticker", "yyyymm"]]
    artifact_index = pd.MultiIndex.from_frame(artifact_rows)
    panel_index = pd.MultiIndex.from_arrays([panel["ticker"], panel["yyyymm"]])
    return pd.Series(panel_index.isin(artifact_index), index=panel.index)


def worst_case_mask(panel: pd.DataFrame, classified_path: Path = CLASSIFIED_PATH) -> pd.Series:
    """Rows still classified REAL whose raw Close jumped > 3x on their own
    already-identified peak single-day-move date -- the same worst-case bracket
    gate 2 used (`checks/gate2_divergence.py::_worst_case_3x_keys`)."""
    classified = pd.read_csv(classified_path)
    real = classified[classified["verdict"] == "real"]
    worst = real[real["close_ratio"] > 3.0]
    worst_index = pd.MultiIndex.from_frame(worst[["ticker", "yyyymm"]])
    panel_index = pd.MultiIndex.from_arrays([panel["ticker"], panel["yyyymm"]])
    return pd.Series(panel_index.isin(worst_index), index=panel.index)


def build_exclusion_cuts(panel: pd.DataFrame, classified_path: Path = CLASSIFIED_PATH) -> dict[str, pd.DataFrame]:
    """"raw" (no exclusion), "ex_artifact" (exclude classified-artifact ticker-
    months' `ret` -- the primary cut), "worst_case" (ex_artifact PLUS every
    remaining real row with a raw-Close jump > 3x, the outer worst-case bound)."""
    mask_artifact = artifact_mask(panel, classified_path)
    panel_ex_artifact = panel.copy()
    panel_ex_artifact.loc[mask_artifact.to_numpy(), "ret"] = float("nan")

    mask_worst = worst_case_mask(panel, classified_path)
    panel_worst_case = panel_ex_artifact.copy()
    panel_worst_case.loc[mask_worst.to_numpy(), "ret"] = float("nan")

    return {"raw": panel, "ex_artifact": panel_ex_artifact, "worst_case": panel_worst_case}


# ============================================================================
# French published-series loaders (READ-ONLY; does not touch the other agent's
# reconstruction files)
# ============================================================================


def load_french_published(csv_name: str, column: str) -> pd.Series:
    from pipeline.french import load_section

    df = load_section(RAW / csv_name, "monthly", verbose=False)
    s = df[column].copy()
    s.name = "published"
    return s


def load_french_ew_reversal_analog(portfolios_csv: str) -> pd.Series:
    """French's EW analog of a reversal factor (Lo minus Hi, per French's own
    definition: 'the average of the returns on two low prior-return portfolios
    minus the average of the returns on two high prior-return portfolios' --
    opposite sign from momentum's Hi-minus-Lo). Local, read-only computation from
    the EW-monthly section of the 6-portfolio component file; does not touch
    `factors/st_reversal.py` / `factors/lt_reversal.py` (the other agent's
    namespace) even though the formula is conceptually related."""
    from pipeline.french import load_section

    df = load_section(RAW / portfolios_csv, "ew_monthly", verbose=False)
    analog = 0.5 * (df["SMALL LoPRIOR"] + df["BIG LoPRIOR"]) - 0.5 * (df["SMALL HiPRIOR"] + df["BIG HiPRIOR"])
    analog.name = "french_ew_analog"
    return analog


def load_french_mkt_rf() -> tuple[pd.Series, pd.Series]:
    """Returns (Mkt-RF, RF) monthly series in percent, indexed by yyyymm."""
    from pipeline.french import load_section

    df = load_section(RAW / "F-F_Research_Data_Factors.csv", "monthly", verbose=False)
    return df["Mkt-RF"].copy(), df["RF"].copy()


# ============================================================================
# Eligible-count / start-month helper (same >=300 floor rule as gate 2, unless a
# factor's own report explicitly justifies a different one)
# ============================================================================


def choose_start_month(n_eligible: pd.Series, floor: int = MIN_ELIGIBLE_FOR_START) -> int | None:
    candidates = n_eligible[n_eligible >= floor]
    return int(candidates.index.min()) if len(candidates) else None


# ============================================================================
# Shared report rendering: one generic renderer used by all four phase-3 factors
# so the report structure (and any future fix) stays consistent across them.
# ============================================================================


def _fmt_stats(stats: dict) -> list[str]:
    lines = [
        f"- n months: **{stats['n']}**",
        f"- Mean monthly return: **{stats['mean']:.4f}%**  |  Annualized (mean x 12): **{stats['annualized']:.4f}%**",
        f"- t-stat (simple): **{stats['t_simple']:.3f}**  |  t-stat (Newey-West, lag {NW_LAGS}): **{stats['t_nw']:.3f}**",
    ]
    if "capm_alpha" in stats:
        lines.append(
            f"- CAPM alpha vs Mkt-RF: **{stats['capm_alpha']:.4f}%/month** (t={stats['capm_alpha_t']:.3f}, "
            f"NW lag {NW_LAGS}), beta={stats['capm_beta']:.3f}, n={stats['capm_n']}"
        )
    return lines


def _fmt_table(df: pd.DataFrame, cols: list[str], headers: list[str], fmts: list[str]) -> list[str]:
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for _, row in df.iterrows():
        cells = [fmt.format(row[c]) if pd.notna(row[c]) else "n/a" for c, fmt in zip(cols, fmts)]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def cumulative_return_chart(long_short: pd.Series, out_path: Path, title: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    s = long_short.dropna().sort_index()
    cum = (1 + s / 100).cumprod()
    fig, ax = plt.subplots(figsize=(9, 5))
    x = cum.index.astype(str)
    ax.plot(x, cum.values, linewidth=1.3, color="tab:blue")
    ax.set_title(title)
    ax.set_ylabel("cumulative growth of $1 (long-short)")
    ax.set_xlabel("yyyymm")
    n = len(x)
    step = max(1, n // 12)
    ax.set_xticks(range(0, n, step))
    ax.set_xticklabels([x[i] for i in range(0, n, step)], rotation=45, ha="right")
    ax.grid(alpha=0.3)
    ax.axhline(1.0, color="gray", linewidth=0.8, linestyle="--")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=130)
    plt.close(fig)


def render_phase3_report(res: dict) -> str:
    """`res` keys (all required unless noted):
    name, title, description (markdown-ready prose block explaining the signal/lag),
    divergences (list[str] of named-divergence bullets),
    start_month, min_eligible_floor,
    eligible_series (pd.Series, full history, for the eligibility table),
    cut_stats: dict[cut_name -> stats dict] for "raw"/"ex_artifact"/"worst_case",
        each restricted to start_month,
    cut_series: dict[cut_name -> pd.Series] (same cuts, for the chart),
    decade_table, subperiod_table (pd.DataFrame, computed on the ex_artifact/primary series),
    french (optional dict): {"published": stats dict comparing primary vs published,
        "published_combined": df, "ew_analog": stats dict, "ew_analog_combined": df}
    verdict (str, the honest verdict paragraph),
    chart_path (Path),
    """
    lines = [f"# Phase 3: {res['title']}", ""]
    lines.append(res["description"])
    lines.append("")
    lines.append("## Named divergences from a literal replication")
    lines.append("")
    for d in res["divergences"]:
        lines.append(f"- {d}")
    lines.append("")

    lines.append("## Eligible universe over time and chosen start month")
    lines.append("")
    lines.append(
        f"**Rule**: first month the eligible-stock count reaches >= {res['min_eligible_floor']}. "
        "Full per-decade eligible-count history is in the coverage table below, including the thin "
        "early decades, so nothing is hidden by this floor."
    )
    lines.append("")
    elig = res["eligible_series"]
    elig_decade = elig.groupby(_decade_of(elig.index)).agg(["mean", "min", "max", "count"])
    lines.append("| decade | mean eligible | min | max | n months |")
    lines.append("|---|---|---|---|---|")
    for dec, row in elig_decade.iterrows():
        lines.append(f"| {int(dec)}s | {row['mean']:.1f} | {int(row['min'])} | {int(row['max'])} | {int(row['count'])} |")
    lines.append("")
    lines.append(f"**Chosen start month: {res['start_month']}**")
    lines.append("")

    lines.append("## Headline statistics (primary cut: ex-artifact, restricted to start month)")
    lines.append("")
    lines.extend(_fmt_stats(res["cut_stats"]["ex_artifact"]))
    lines.append("")

    lines.append("## Robustness cuts: raw / ex-artifact (primary) / worst-case bracket")
    lines.append("")
    lines.append("| cut | n | mean | annualized | t (simple) | t (NW6) | CAPM alpha | alpha t (NW6) |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for cut_name in ("raw", "ex_artifact", "worst_case"):
        st = res["cut_stats"].get(cut_name)
        if st is None or st["n"] < 2:
            lines.append(f"| {cut_name} | n/a | n/a | n/a | n/a | n/a | n/a | n/a |")
            continue
        alpha_str = f"{st['capm_alpha']:.4f}%" if "capm_alpha" in st else "n/a"
        alpha_t_str = f"{st['capm_alpha_t']:.3f}" if "capm_alpha_t" in st else "n/a"
        lines.append(
            f"| {cut_name} | {st['n']} | {st['mean']:.4f}% | {st['annualized']:.4f}% | "
            f"{st['t_simple']:.3f} | {st['t_nw']:.3f} | {alpha_str} | {alpha_t_str} |"
        )
    lines.append("")
    verdicts = {c: (abs(res["cut_stats"][c]["t_nw"]) > 2 if res["cut_stats"].get(c) and res["cut_stats"][c]["n"] >= 2 else None) for c in ("raw", "ex_artifact", "worst_case")}
    if len(set(v for v in verdicts.values() if v is not None)) > 1:
        lines.append(
            f"**The significance verdict (|t-NW| > 2) FLIPS across cuts: {verdicts}.** That flip is itself "
            "part of the finding for this factor -- see the verdict paragraph below."
        )
    else:
        lines.append(f"The significance verdict (|t-NW| > 2) is CONSISTENT across cuts: {verdicts}.")
    lines.append("")

    if res.get("french"):
        fr = res["french"]
        lines.append("## Comparison vs published French series")
        lines.append("")
        if fr.get("published"):
            p = fr["published"]
            lines.append(
                f"- vs **published** factor: n={p['n_overlap']}, corr={p['correlation']:.4f}, "
                f"mean spread (ours - published)={p['mean_diff']:.4f}"
            )
        if fr.get("ew_analog"):
            e = fr["ew_analog"]
            lines.append(
                f"- vs French **EW analog** (component file, same formula, EW instead of VW): "
                f"n={e['n_overlap']}, corr={e['correlation']:.4f}, mean spread (ours - EW analog)={e['mean_diff']:.4f}"
            )
        lines.append("")

    lines.append("## Per-decade table (primary cut)")
    lines.append("")
    lines.extend(_fmt_table(
        res["decade_table"], ["decade", "n_months", "mean", "annualized", "t_nw"],
        ["decade", "n", "mean", "annualized", "t (NW6)"],
        ["{}", "{:.0f}", "{:.4f}%", "{:.4f}%", "{:.3f}"],
    ))
    lines.append("")

    lines.append(f"## Pre/post-{SUBPERIOD_CUTOFF} sub-period table (primary cut) -- the verdict-relevant split")
    lines.append("")
    lines.extend(_fmt_table(
        res["subperiod_table"], ["period", "n_months", "mean", "annualized", "t_nw"],
        ["period", "n", "mean", "annualized", "t (NW6)"],
        ["{}", "{:.0f}", "{:.4f}%", "{:.4f}%", "{:.3f}"],
    ))
    lines.append("")

    lines.append("## Honest verdict")
    lines.append("")
    lines.append(res["verdict"])
    lines.append("")

    if res.get("chart_path"):
        lines.append("## Chart")
        lines.append("")
        lines.append(f"![cumulative long-short return]({res['chart_path'].name})")
        lines.append("")

    return "\n".join(lines)
