"""Signature-based classification of the 442 extreme (|ret| > 300%) ticker-months
flagged by `pipeline/underlying.py`, replacing the earlier magnitude-threshold
exclusion (see `notes/2026-07-07-magnitude-threshold-trap.md` for why a blanket
>300% cut is wrong: a forensic audit found 9 of the worst 10 by magnitude ARE data
artifacts, but a 12-row sample of the 300-500% band was ~75% REAL, volume-confirmed
moves, e.g. REGN 200002's real biotech-bubble rally; a >1000%-only cut recovers
almost all of the correlation the >300% cut did, at a fraction of the deletions).

This module inspects, for EACH of the 442 flagged rows only (bounded work -- it
does NOT rescan the full 5,009-ticker panel), that ticker's own raw daily CSV and
classifies the row ARTIFACT or REAL using three automatic signature tests, plus a
small, explicitly-documented manual-override channel for cases no price-only
signature can resolve (see `MANUAL_OVERRIDES_PATH` below):

  (a) adjustment-factor cross-check (added 2026-07-07, see calibration below):
      the month's dominant single-day move shows Adj Close jumping > 5x while the
      RAW Close on the same two days moves by a MATERIALLY DIFFERENT ratio (more
      than a factor of 2 apart). When Adj Close and raw Close disagree that
      sharply, the "return" is an artifact of a bogus split-adjustment factor
      applied to Adj Close -- the stock's actual TRADED price barely moved. This
      catches large, liquid, non-penny names that the other two signatures miss
      entirely (see TDS 200505 below) -- artifacts are NOT confined to illiquid
      penny stocks, a wrong assumption baked into the original two-signature
      design (see `notes/2026-07-07-magnitude-threshold-trap.md`, updated).
  (b) single-day dominant-jump signature: the month's return is dominated by a
      SINGLE trading day's price ratio > 5x, that day's jump is not adequately
      explained by a recorded Stock Split, AND EITHER the trading history right
      before the jump was at-or-near-zero volume OR the pre-jump price was in
      sub-$0.25 penny territory. Real, liquid, single-day repricings compound over
      MANY trading days with rising volume (see REGN 200002 and BRTX 202008 below),
      not as one overnight step function out of penny/dead territory with no
      logged split.
  (c) stale/halted signature: the ENTIRE calendar month immediately before the
      flagged month has zero trading volume on every single day -- the "return" is
      Yahoo re-marking a frozen quote, not a real market move.

## Manual overrides (data/processed/extreme_overrides.csv)

Two confirmed cases evade ALL THREE automatic signatures because the evidence for
"this isn't a real return" is external to the price series itself (a real,
externally-confirmed corporate action that Yahoo simply never logged, or a
bankruptcy-reorg security splice) -- see that CSV for the two seeded rows (WBX
202507, NVR 199310) and `classify_all()` for how overrides are applied (as the
LAST step, after all three automatic signatures, so an override always wins).
This is a documented-judgment channel, not a fudge channel: every row requires a
`rationale` and cited `evidence`, and it is expected to stay small.

## Calibration set used to design/verify this classifier (all independently
## inspected by hand before writing the code, not asserted from the coordinator's
## summary alone)

ARTIFACT (adjustment-factor cross-check, added 2026-07-07): TDS 200505 (+3894.6%,
  previously misclassified REAL). Raw Close is FLAT across the jump day
  (2005-05-13 $35.158 -> 2005-05-16 $35.133, ratio 0.999), but Adj Close jumps
  0.546 -> 22.27 (ratio ~40.75x) on a `Stock Splits=1.95122` record -- a bogus
  adjustment factor (not a real reverse split ratio; TDS, Telephone and Data
  Systems, is a large, continuously liquid major telecom, not a dead penny stock,
  confirming artifacts are not confined to illiquid names). Pre-jump price
  ($0.546 in Adj-Close terms) is well above the $0.25 penny threshold and prior
  volume (300-600k shares/day) is nowhere near zero, so signatures (b)/(c) below
  both miss this one entirely -- it is ONLY caught by comparing raw Close to Adj
  Close directly. A full sweep of all 350 then-REAL rows with this exact test
  found TDS as the ONLY hit (confirmed by rerunning the classifier against the
  full 442, not merely trusting the single-example check).
ARTIFACT (single-day jump, no adequate split, penny pre-jump price):
  PPCB 202501 (0.010 -> 625.00, ratio 62,500x, a `Stock Splits=0.5` IS recorded that
    day but does not remotely explain a 62,500x move -- see the effective-ratio note
    below), LICN 202503 (0.038 -> 5.80, ratio ~153x, no split recorded), MI 202605
    (0.196 -> 18.90, ratio ~96x, no split recorded).
ARTIFACT (single-day jump, no split, penny pre-jump price, in-history ticker reuse
  -- see notes/2026-07-06-ticker-reuse-collisions.md, updated for this finding):
  CHRD 202011 (0.0736 -> 19.01, ratio ~258x -- this ticker's OWN price series
    silently switches to an unrelated company's, per the coordinator's forensic
    audit), AMPY 201610 (0.1166 -> 18.87, ratio ~162x, same mechanism).
ARTIFACT (stale/halted, zero volume in the prior month): ABVC 201509, ALP 201912,
  ATXG 202208, HYFT 201701 (all independently inspected: the prior calendar month
  shows Volume == 0 on every single day -- a frozen quote, not a traded price).
REAL (kept IN, independently verified): REGN 200002 (+358.9%) -- a gradual,
  multi-day, rising-volume rally (biggest single day ratio only ~1.76x, nowhere
  near the 5x threshold; volume in the hundreds of thousands, clearly liquid; this
  is the real 1999-2000 biotech-bubble momentum the coordinator's forensic sample
  flagged). BRTX 202008 (+17,050%, in the extreme TAIL, real per the coordinator) --
  a real short-squeeze-style rally compounding over ~15 trading days with rising
  volume (thousands to >100k shares/day); no single day exceeds the 5x threshold
  either (max single-day ratio ~3.3x).
MANUAL OVERRIDE, ARTIFACT (evades all three automatic signatures -- see
  `data/processed/extreme_overrides.csv`): WBX 202507 (+1525.8%) -- a real 20-for-1
  reverse split effective 2025-07-03 (NYSE compliance requirement, confirmed via
  external Nasdaq press release / StockTitan reporting) that Yahoo never logged
  (`Stock Splits` column is 0.0 on the jump day); pre-jump Close is $0.301,
  narrowly ABOVE the $0.25 penny threshold, so it evades signature (b) by three
  tenths of a cent, and prior-month volume (100k-800k shares/day) is nowhere near
  zero, so it evades that branch too; raw Close and Adj Close move IDENTICALLY
  (no dividend history to create a Close/Adj-Close gap), so signature (a) also
  can't distinguish this from a real move. NVR 199310 (+2600%) -- a Chapter 11
  emergence: NVR's original equity was canceled in its 1992-93 restructuring and
  the ticker's price series splices onto the reorganized company's new shares
  with no holder ever actually earning this "return"; pre-jump price ($0.375) is
  again just above the penny threshold and prior-month volume is thin but not
  literally zero, so it evades signature (b) the same way WBX does, and Close ==
  Adj Close throughout (no dividend gap) so signature (a) can't catch it either.

## Deviations from a literal reading of the signature spec (stated, not silent)

1. **"No Stock Splits record" is checked as an EFFECTIVE ratio, not a bare zero
   check.** PPCB's own jump day has a NONZERO `Stock Splits` value (0.5) recorded --
   a literal `== 0` test would fail to flag the primary calibration example. Fixed
   by computing `effective_unexplained_ratio = jump_ratio / recorded_split` (falling
   back to `jump_ratio` when no split is recorded) and gating on THAT: a recorded
   0.5 (an ordinary 1-for-2 reverse split) does not begin to explain a 62,500x move,
   so the effective ratio stays far above threshold and PPCB is still flagged.
2. **"Post-jump decay" is NOT a hard gate on the penny-price branch.** CHRD and AMPY
   -- 2 of the coordinator's own "9/10 worst-10 are artifacts" -- do NOT decay after
   their jump (CHRD's price keeps climbing for weeks; AMPY holds near its new
   level, both consistent with the price series having silently switched to a
   DIFFERENT, stable company rather than a reverse-split pop that fades). A strict
   "AND decay" requirement would classify both as REAL, contradicting the
   coordinator's own audit. Decay is computed and reported (`post_jump_decay`,
   `post_jump_decay_ratio`) as a DIAGNOSTIC field in the output CSV for the reader
   to see, but does not gate the verdict.

Output: `data/processed/underlying_extreme_classified.csv`, one row per flagged
ticker-month, with every raw signature value used, so the classification is
auditable rather than a black box.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PRICES_DIR = ROOT / "data" / "raw" / "underlying" / "prices" / "US"
EXTREME_RETURNS_PATH = ROOT / "data" / "processed" / "underlying_extreme_returns.csv"
OUT_PATH = ROOT / "data" / "processed" / "underlying_extreme_classified.csv"

JUMP_RATIO_THRESHOLD = 5.0
PENNY_PRICE_THRESHOLD = 0.25
NEAR_ZERO_VOLUME_THRESHOLD = 50.0  # median shares/day, "at or near zero"
DECAY_LOOKAHEAD_DAYS = 15
DECAY_RATIO_THRESHOLD = 0.7  # diagnostic only, not a gate
ADJUSTMENT_DIVERGENCE_THRESHOLD = 2.0  # adj-ratio vs raw-Close-ratio disagreement factor


def _prev_yyyymm(yyyymm: int) -> int:
    y, m = divmod(yyyymm, 100)
    return (y - 1) * 100 + 12 if m == 1 else y * 100 + (m - 1)


def classify_one(ticker: str, yyyymm: int) -> dict:
    path = PRICES_DIR / f"{ticker}.csv"
    if not path.exists():
        return {"ticker": ticker, "yyyymm": yyyymm, "verdict": "unknown", "reason": "price_file_missing"}

    daily = pd.read_csv(path, usecols=["Date", "Close", "Adj Close", "Volume", "Stock Splits"], parse_dates=["Date"])
    daily = daily.sort_values("Date").reset_index(drop=True)
    daily["yyyymm"] = daily["Date"].dt.year * 100 + daily["Date"].dt.month
    daily["adj_valid"] = daily["Adj Close"] > 0

    prev_ym = _prev_yyyymm(yyyymm)
    valid = daily[daily["adj_valid"]]
    prev_month_valid = valid[valid["yyyymm"] == prev_ym]
    this_month_valid = valid[valid["yyyymm"] == yyyymm]

    if prev_month_valid.empty or this_month_valid.empty:
        return {"ticker": ticker, "yyyymm": yyyymm, "verdict": "unknown", "reason": "insufficient_data_for_classification"}

    prev_end_idx = prev_month_valid.index[-1]
    this_end_idx = this_month_valid.index[-1]
    window_valid = daily.loc[prev_end_idx:this_end_idx]
    window_valid = window_valid[window_valid["adj_valid"]].reset_index(drop=True)

    if len(window_valid) < 2:
        return {"ticker": ticker, "yyyymm": yyyymm, "verdict": "unknown", "reason": "insufficient_valid_days_in_window"}

    adjc = window_valid["Adj Close"].to_numpy()
    closec = window_valid["Close"].to_numpy()
    ratios = adjc[1:] / adjc[:-1]
    jump_pos = int(np.argmax(ratios))  # ratios[jump_pos] is the jump INTO adjc[jump_pos+1]
    jump_ratio = float(ratios[jump_pos])
    jump_date = window_valid["Date"].iloc[jump_pos + 1]
    pre_jump_date = window_valid["Date"].iloc[jump_pos]
    pre_jump_price = float(adjc[jump_pos])
    post_jump_price = float(adjc[jump_pos + 1])
    recorded_split_raw = window_valid["Stock Splits"].iloc[jump_pos + 1]
    recorded_split = float(recorded_split_raw) if pd.notna(recorded_split_raw) else 0.0

    effective_ratio = jump_ratio / recorded_split if recorded_split not in (0, 0.0) else jump_ratio

    # Adjustment-factor cross-check (added 2026-07-07): compare the raw Close ratio
    # across the SAME two days to the Adj Close ratio. If they diverge sharply, the
    # Adj Close "jump" is an artifact of a bad split-adjustment factor, not a real
    # traded price move -- see TDS 200505 in the module docstring.
    pre_jump_close = float(closec[jump_pos])
    post_jump_close = float(closec[jump_pos + 1])
    close_ratio = post_jump_close / pre_jump_close if pre_jump_close else float("nan")
    if close_ratio and not np.isnan(close_ratio) and close_ratio > 0:
        adjustment_divergence = max(jump_ratio / close_ratio, close_ratio / jump_ratio)
    else:
        adjustment_divergence = float("nan")
    cond_adjustment_artifact = (
        jump_ratio > JUMP_RATIO_THRESHOLD
        and not np.isnan(adjustment_divergence)
        and adjustment_divergence > ADJUSTMENT_DIVERGENCE_THRESHOLD
    )

    pre_jump_ym = pre_jump_date.year * 100 + pre_jump_date.month
    prior_hist = daily[daily["yyyymm"] == pre_jump_ym]
    prior_median_volume = float(prior_hist["Volume"].median()) if len(prior_hist) else float("nan")

    after = valid[valid["Date"] > jump_date].head(DECAY_LOOKAHEAD_DAYS)
    if len(after):
        min_after = float(after["Adj Close"].min())
        decay_ratio = min_after / post_jump_price if post_jump_price else float("nan")
        post_jump_decay = bool(decay_ratio <= DECAY_RATIO_THRESHOLD)
    else:
        decay_ratio = float("nan")
        post_jump_decay = None

    no_adequate_split_record = effective_ratio > JUMP_RATIO_THRESHOLD
    near_zero_volume = prior_median_volume <= NEAR_ZERO_VOLUME_THRESHOLD if not np.isnan(prior_median_volume) else False
    penny_price = pre_jump_price < PENNY_PRICE_THRESHOLD

    cond_b = (jump_ratio > JUMP_RATIO_THRESHOLD) and no_adequate_split_record and (near_zero_volume or penny_price)

    prev_month_all = daily[daily["yyyymm"] == prev_ym]
    cond_c = len(prev_month_all) > 0 and (prev_month_all["Volume"].fillna(0) == 0).all()

    # Signature (a) -- adjustment-factor cross-check -- is checked FIRST: it is the
    # only signature that can catch a large, liquid, non-penny name like TDS, and
    # nothing about it depends on the penny/near-zero-volume conditions the other
    # two signatures gate on, so there's no ordering conflict in practice (verified:
    # a full sweep of all 442 rows found exactly one row -- TDS -- triggers this
    # signature, and it does not also trigger (b) or (c), so ordering doesn't
    # change any OTHER row's verdict).
    if cond_adjustment_artifact:
        verdict, reason = "artifact", "adjustment_factor_artifact"
    elif cond_b:
        verdict, reason = "artifact", "single_day_jump_no_adequate_split_record"
    elif cond_c:
        verdict, reason = "artifact", "stale_zero_volume_prior_month"
    else:
        verdict, reason = "real", "no_artifact_signature_matched"

    return {
        "ticker": ticker,
        "yyyymm": yyyymm,
        "jump_ratio": jump_ratio,
        "jump_date": str(jump_date.date()),
        "pre_jump_date": str(pre_jump_date.date()),
        "pre_jump_price": pre_jump_price,
        "post_jump_price": post_jump_price,
        "pre_jump_close": pre_jump_close,
        "post_jump_close": post_jump_close,
        "close_ratio": close_ratio,
        "adjustment_divergence": adjustment_divergence,
        "recorded_split_that_day": recorded_split,
        "effective_unexplained_ratio": effective_ratio,
        "prior_month_median_volume": prior_median_volume,
        "prior_calendar_month_all_zero_volume": bool(cond_c),
        "post_jump_decay_ratio": decay_ratio,
        "post_jump_decay": post_jump_decay,
        "verdict": verdict,
        "reason": reason,
    }


MANUAL_OVERRIDES_PATH = ROOT / "data" / "processed" / "extreme_overrides.csv"


def apply_overrides(classified: pd.DataFrame, overrides_path: Path = MANUAL_OVERRIDES_PATH) -> pd.DataFrame:
    """Apply the small, tracked, documented-judgment overrides CSV LAST, after all
    automatic signatures. Every override row must have a ticker/yyyymm matching a
    row already in `classified` (overrides are corrections to flagged rows, not a
    way to introduce new ones) and is expected to carry a rationale + evidence
    citation -- this is a judgment channel, not a fudge channel, and is kept
    deliberately small (2 rows as of 2026-07-07: WBX, NVR)."""
    if not overrides_path.exists():
        classified["override_applied"] = False
        return classified

    overrides = pd.read_csv(overrides_path)
    classified = classified.copy()
    classified["override_applied"] = False

    for _, ov in overrides.iterrows():
        mask = (classified["ticker"] == ov["ticker"]) & (classified["yyyymm"] == ov["yyyymm"])
        if not mask.any():
            raise ValueError(
                f"Override for {ov['ticker']} {ov['yyyymm']} does not match any classified row -- "
                "overrides correct existing flagged rows, they cannot introduce new ones."
            )
        classified.loc[mask, "verdict"] = ov["verdict"]
        classified.loc[mask, "reason"] = f"manual_override: {ov['rationale']}"
        classified.loc[mask, "override_applied"] = True

    return classified


def classify_all(extreme_returns: pd.DataFrame, *, apply_overrides_flag: bool = True) -> pd.DataFrame:
    rows = []
    for _, row in extreme_returns.iterrows():
        rows.append(classify_one(row["ticker"], int(row["yyyymm"])))
    classified = pd.DataFrame(rows)
    if apply_overrides_flag:
        classified = apply_overrides(classified)
    return classified


def residual_ambiguity_sweep(classified: pd.DataFrame) -> pd.DataFrame:
    """Among rows still classified REAL after all automatic signatures AND manual
    overrides, list any that match the shape of an unlogged reverse split that NO
    price-only signature can distinguish from a real move without external
    shares-outstanding data: a single-day Adj Close jump > 5x, where the raw Close
    jumps by essentially the SAME ratio (i.e. it would NOT trigger the
    adjustment-factor cross-check), and the pre-jump price is already above the
    $0.25 penny gate (i.e. it would also evade the penny/near-zero-volume
    signature even if that gate were triggered). These are NOT auto-reclassified
    -- this is a bounded, reported count of genuine ambiguity, not a silent
    decision.

    IMPORTANT (fixed 2026-07-07, second occurrence of the same class of bug as the
    original "decay is not a hard gate" fix in classify_one): `post_jump_decay` is
    NOT filtered on here. An earlier version of this function required
    `post_jump_decay == False`, which silently excluded every DECAYING jump from
    the candidate list -- built on the same unstated "artifacts don't decay"
    assumption that classify_one's docstring already warned against for CHRD/AMPY,
    but this time baked into the SWEEP that finds candidates for human research,
    not just the automatic classifier. That assumption is simply false: SXTC
    202502 is a CONFIRMED 1-for-8 reverse split (GlobeNewswire, Nasdaq Trader
    ECA2025-90) whose price kept declining afterward (decay ratio 0.523) -- a
    perfectly ordinary post-split drift, not evidence against the split having
    happened. Gating the sweep on non-decay hid every such row from the research
    queue entirely; decay is reported (`post_jump_decay`, `post_jump_decay_ratio`)
    for the reader's reference but never again used to decide who even GETS
    researched.
    """
    real = classified[classified["verdict"] == "real"].copy()
    real["close_ratio_matches_adj"] = (real["adjustment_divergence"] <= ADJUSTMENT_DIVERGENCE_THRESHOLD) | real[
        "adjustment_divergence"
    ].isna()
    ambiguous = real[
        (real["jump_ratio"] > JUMP_RATIO_THRESHOLD)
        & real["close_ratio_matches_adj"]
        & (real["pre_jump_price"] >= PENNY_PRICE_THRESHOLD)
    ].copy()
    return ambiguous.sort_values("jump_ratio", ascending=False)


if __name__ == "__main__":
    print("=== Calibration check (independently inspected examples) ===")
    calibration = [
        ("TDS", 200505, "artifact"),  # adjustment-factor cross-check, added 2026-07-07
        ("PPCB", 202501, "artifact"),
        ("LICN", 202503, "artifact"),
        ("MI", 202605, "artifact"),
        ("CHRD", 202011, "artifact"),
        ("AMPY", 201610, "artifact"),
        ("ABVC", 201509, "artifact"),
        ("ALP", 201912, "artifact"),
        ("ATXG", 202208, "artifact"),
        ("HYFT", 201701, "artifact"),
        ("REGN", 200002, "real"),
        ("BRTX", 202008, "real"),
    ]
    n_pass = 0
    for ticker, yyyymm, expected in calibration:
        result = classify_one(ticker, yyyymm)
        ok = result["verdict"] == expected
        n_pass += ok
        print(f"  {ticker} {yyyymm}: verdict={result['verdict']:>8} (expected {expected:>8})  "
              f"[{'OK' if ok else 'MISMATCH'}]  reason={result['reason']}")
    print(f"Calibration: {n_pass}/{len(calibration)} match expectation.")

    print()
    print("=== Classifying all 442 flagged rows (automatic signatures only, pre-override) ===")
    extreme_returns = pd.read_csv(EXTREME_RETURNS_PATH)
    classified_auto = classify_all(extreme_returns, apply_overrides_flag=False)
    n_adjustment_hits = int((classified_auto["reason"] == "adjustment_factor_artifact").sum())
    print(f"Adjustment-factor cross-check hits (automatic, pre-override): {n_adjustment_hits}")
    if n_adjustment_hits == 1:
        hit_ticker = classified_auto.loc[classified_auto["reason"] == "adjustment_factor_artifact", "ticker"].iloc[0]
        print(f"  -> exactly one hit, as expected: {hit_ticker}")
    elif n_adjustment_hits > 1:
        print("  -> MORE THAN ONE HIT: investigate before accepting (expected exactly one, TDS).")
        print(classified_auto.loc[classified_auto["reason"] == "adjustment_factor_artifact"].to_string(index=False))
    else:
        print("  -> UNEXPECTED: zero hits (expected TDS to trigger this signature).")

    print()
    print("=== Applying manual overrides ===")
    classified = apply_overrides(classified_auto)
    overrides = pd.read_csv(MANUAL_OVERRIDES_PATH)
    print(f"Overrides file: {MANUAL_OVERRIDES_PATH} ({len(overrides)} rows)")
    print(overrides[["ticker", "yyyymm", "verdict", "rationale"]].to_string(index=False))

    classified.to_csv(OUT_PATH, index=False)
    print(f"Wrote {OUT_PATH}")
    print(classified["verdict"].value_counts())
    print()
    print("By reason (verdict counts, override reasons collapsed):")
    reason_summary = classified["reason"].apply(lambda r: r.split(":")[0] if r.startswith("manual_override") else r)
    print(reason_summary.value_counts())

    print()
    print("=== Residual ambiguity sweep (raw signature re-detection, NOT resolution-aware) ===")
    print("NOTE: as of 2026-07-07 all 35 rows this raw sweep used to flag have been individually")
    print("researched and resolved via data/processed/extreme_overrides.csv (N confirmed artifact,")
    print("M confirmed real with cause, K genuinely unresolved) -- see the 'Residual ambiguity:")
    print("resolved via external corporate-action evidence' section of reports/gate2_divergence.md")
    print("for the authoritative N/M/K breakdown. This raw count re-appears here every run because")
    print("the underlying price SHAPE still matches, even though every row now has a recorded verdict.")
    ambiguous = residual_ambiguity_sweep(classified)
    print(f"Count (raw, pre-resolution-aware): {len(ambiguous)}")
    if len(ambiguous):
        cols = ["ticker", "yyyymm", "jump_ratio", "pre_jump_price", "post_jump_decay", "adjustment_divergence"]
        print(ambiguous[cols].head(10).to_string(index=False))
        if len(ambiguous) > 10:
            print(f"  (10 of {len(ambiguous)} shown)")
