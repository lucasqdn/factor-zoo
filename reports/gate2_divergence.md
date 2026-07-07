# Gate 2: momentum divergence decomposition (real underlying data)

Built from `data/raw/underlying/prices/US/*.csv` (5,009 real tickers, Yahoo Finance, via `pipeline/underlying.py` -> `data/processed/underlying_monthly.parquet`). **Honest value weights are impossible from this data** -- there is no free historical shares-outstanding series (see `data/raw/underlying/FORMAT.md`), so every underlying-data variant below is EQUAL-WEIGHTED; the `dollar_volume` column (trailing ~63-trading-day median of Close x Volume) is used ONLY as a size-bucket-split proxy in variant A, never as a portfolio weight.

This is a MEASUREMENT, not a match/no-match gate. Each comparison below isolates ONE named effect, so a large divergence can be attributed to a specific mechanism rather than reported as one undifferentiated miss. A big, ugly, honestly-attributed divergence is success, not failure, for this gate.

## Effect 1: weighting only (pure French vs French, no data-quality issues)

French published VW Mom vs French's own EW analog of the same 2x3 sort (`ew_monthly` section).

- Overlapping months: **1193** (192701-202605)
- Correlation: **0.9577**
- Mean (series A): **0.6149**  |  Mean (series B): **0.6232**
- Mean spread (A - B): **-0.0083**
- Tracking error (std of A - B): **1.3648**
- Max abs diff: **8.8650**

Per-decade (A = EW analog, B = published VW Mom):

| decade | n months | mean EW analog | mean VW Mom | corr |
|---|---|---|---|---|
| 1920s | 36 | 1.5565 | 1.9122 | 0.7844 |
| 1930s | 120 | -0.2202 | -0.0295 | 0.9794 |
| 1940s | 120 | 0.6724 | 0.5531 | 0.9093 |
| 1950s | 120 | 0.8685 | 0.8822 | 0.9582 |
| 1960s | 120 | 0.9303 | 0.9159 | 0.9524 |
| 1970s | 120 | 0.7049 | 0.8181 | 0.9590 |
| 1980s | 120 | 0.8326 | 0.7516 | 0.9541 |
| 1990s | 120 | 0.8859 | 1.1209 | 0.9116 |
| 2000s | 120 | 0.1337 | 0.0802 | 0.9752 |
| 2010s | 120 | 0.4505 | 0.2653 | 0.9346 |
| 2020s | 77 | 0.6036 | 0.4112 | 0.8574 |

## Effect 2: universe + survivorship + size-proxy (the effect this phase measures)

### 2a. French EW analog vs our variant A (EW 2x3, dollar-volume size proxy)

- Overlapping months: **760** (196302-202605)
- Correlation: **0.0567**
- Mean (series A): **-1.6312**  |  Mean (series B): **0.6432**
- Mean spread (A - B): **-2.2744**
- Tracking error (std of A - B): **52.5464**
- Max abs diff: **1444.2138**

Per-decade (A = our EW 2x3, B = French EW analog):

| decade | n months | mean ours (2x3) | mean French EW analog | corr |
|---|---|---|---|---|
| 1960s | 83 | 1.4093 | 0.9809 | 0.6389 |
| 1970s | 120 | 0.9556 | 0.7049 | 0.8113 |
| 1980s | 120 | 0.7126 | 0.8326 | 0.8792 |
| 1990s | 120 | 0.4585 | 0.8859 | 0.6982 |
| 2000s | 120 | -0.5986 | 0.1337 | 0.9406 |
| 2010s | 120 | -0.4805 | 0.4505 | 0.3548 |
| 2020s | 77 | -19.2522 | 0.6036 | -0.0307 |

### 2b. French EW analog vs our variant B (EW momentum-only terciles, WML)

- Overlapping months: **760** (196302-202605)
- Correlation: **0.0371**
- Mean (series A): **-2.5187**  |  Mean (series B): **0.6432**
- Mean spread (A - B): **-3.1618**
- Tracking error (std of A - B): **71.9442**
- Max abs diff: **1979.7467**

Per-decade (A = our WML, B = French EW analog):

| decade | n months | mean ours (WML) | mean French EW analog | corr |
|---|---|---|---|---|
| 1960s | 83 | 1.3071 | 0.9809 | 0.6591 |
| 1970s | 120 | 0.7567 | 0.7049 | 0.8194 |
| 1980s | 120 | 0.6238 | 0.8326 | 0.8890 |
| 1990s | 120 | 0.3154 | 0.8859 | 0.6981 |
| 2000s | 120 | -0.7707 | 0.1337 | 0.9401 |
| 2010s | 120 | -0.8143 | 0.4505 | 0.3214 |
| 2020s | 77 | -26.4415 | 0.6036 | -0.0409 |

## Chosen comparison start month

**Rule**: first month our variant-A eligible-stock count reaches >= 300 stocks. Below that floor, the cross-sectional median/30th/70th breakpoints are estimated from too few names to be a meaningful sort, and a single stock's return can swing an equal-weighted cell average substantially. This is a coverage-quality floor, not a cherry-pick of a favorable period -- full per-decade tables above and below already show ALL decades, including the thin early ones, so nothing is hidden by this choice.

**Caveat (confirmed): the 173->383 eligible-count jump that produces this exact start month is itself a vendor-data artifact, not organic coverage growth.** 200 of the panel's tickers -- including BRK.A, ADP, AMD -- share the IDENTICAL first-trading-date `1980-03-17` in the raw Yahoo data. That is a Yahoo/vendor backfill cutoff, not 200 real companies coincidentally IPO'ing on the same day. Because our momentum signal needs 12 months of history before a ticker is eligible, this single-day batch of 200 tickers becomes eligible in a single subsequent month, which is exactly why eligibility jumps 173->383 at precisely 198104 rather than growing smoothly. The start month is KEPT as the comparison floor below (it is still a reasonable coverage-quality gate -- 383 stocks is a meaningfully more usable cross-section than 173, vendor-artifact-caused or not), but the reader should not interpret the 198104 date itself as marking some organic milestone in market coverage. See `notes/2026-07-07-vendor-backfill-start-date.md` and the addendum in `data/raw/underlying/FORMAT.md`.

**Chosen start month: 198104**

Restricted-window statistics (from the chosen start month onward):

- Effect 2a (our EW 2x3 vs French EW analog), restricted:
  - Overlapping months: **542** (198104-202605)
  - Correlation: **0.0432**
  - Mean (series A): **-2.7508**  |  Mean (series B): **0.5654**
  - Mean spread (A - B): **-3.3162**
  - Tracking error (std of A - B): **62.1803**
  - Max abs diff: **1444.2138**

- Effect 2b (our WML vs French EW analog), restricted:
  - Overlapping months: **542** (198104-202605)
  - Correlation: **0.0257**
  - Mean (series A): **-3.9286**  |  Mean (series B): **0.5654**
  - Mean spread (A - B): **-4.4939**
  - Tracking error (std of A - B): **85.1579**
  - Max abs diff: **1979.7467**

## Coverage: our eligible-stock count vs French's firm-count total, per decade

French's `firm_counts` section sums to the total number of stocks placed into ANY of the 6 size x prior-return cells that month (its point-in-time, NYSE-breakpoint-based, CRSP-sourced eligible universe). `ours_2x3` is variant A's eligible count (needs 11 months of signal + a holding return + `dollar_volume` at t-1); `ours_wml` is variant B's (needs only the signal + holding return, no size proxy -- expected to be larger).

| decade | n months | mean ours (2x3) | mean ours (WML) | mean French | coverage ratio (2x3/French) |
|---|---|---|---|---|---|
| 1920s | 36 | n/a | n/a | 523.7 | n/a |
| 1930s | 120 | n/a | n/a | 679.1 | n/a |
| 1940s | 120 | n/a | n/a | 810.5 | n/a |
| 1950s | 120 | n/a | n/a | 999.0 | n/a |
| 1960s | 120 | 23.9 | 23.9 | 1618.7 | 0.015 |
| 1970s | 120 | 103.1 | 103.1 | 3515.2 | 0.029 |
| 1980s | 120 | 468.7 | 468.7 | 4856.1 | 0.097 |
| 1990s | 120 | 961.3 | 961.3 | 5784.4 | 0.166 |
| 2000s | 120 | 1720.1 | 1720.1 | 4707.3 | 0.365 |
| 2010s | 120 | 2545.2 | 2545.2 | 3444.1 | 0.739 |
| 2020s | 79 | 3849.0 | 3849.0 | 3518.8 | 1.094 |

## Sensitivity: three exclusion cuts on the 442 extreme (|ret| > 300%) ticker-months

**Revision note: the original version of this report excluded all 442 extreme-return ticker-months by a blanket |ret|>300% threshold and called the resulting correlation recovery "contamination." A forensic audit REFUTED that framing**: the worst-10 by magnitude are 9/10 genuine data artifacts (unlogged reverse splits, in-history ticker reuse, stale zero-volume quotes -- see below), but a sample of the 300-500% band was ~75% REAL, volume-confirmed moves (e.g. REGN 200002's real biotech-bubble rally), and a >1000%-only cut recovers nearly all of the correlation the >300% cut did, at a fraction of the deletions. **A magnitude threshold deletes real economics, not just artifacts** -- see `notes/2026-07-07-magnitude-threshold-trap.md`. This report now uses a SIGNATURE-BASED classification of the 442 flagged rows (`pipeline/classify_extremes.py` -> `data/processed/underlying_extreme_classified.csv`) and presents three cuts side by side so the reader can see exactly what changes and why.

**Classification result: 95 of 442 flagged ticker-months (21.5%) classified ARTIFACT; 347 (78.5%) classified REAL and kept IN the panel.** By reason:

  - `no_artifact_signature_matched`: 347
  - `single_day_jump_no_adequate_split_record`: 70
  - `stale_zero_volume_prior_month`: 22
  - `manual_override`: 2
  - `adjustment_factor_artifact`: 1

Manual overrides applied (see `data/processed/extreme_overrides.csv` for full rationale/evidence):
  - `NVR 199310` -> artifact
  - `WBX 202507` -> artifact

| cut | n excluded | corr | mean spread (ours - French) | tracking error | max abs diff |
|---|---|---|---|---|---|
| raw (no exclusion) | 0 | 0.0432 | -3.3162 | 62.1803 | 1444.2138 |
| **ex-artifact (new primary cut)** | 95 | 0.9137 | -0.3039 | 1.7578 | 13.5676 |
| ex-300% (superseded, kept for reference) | 442 | 0.9273 | -0.1437 | 1.5883 | 8.7333 |

**Rewritten conclusion**: the correlation recovery is driven by a SMALL, PROVABLE subset of artifacts (the ex-artifact cut excludes only ~21% of the 442 flagged rows, not all of them, and still recovers most of the ex-300% cut's correlation gain). The remaining extreme returns kept in the ex-artifact cut are REAL small-cap economics -- amplified by our THIN CELLS (one genuine +400% month moves our sparse SmallLo cell, which might hold a few dozen names some months, far more than it moves French's cell of thousands of stocks). That residual noise is tracking error from coverage thinness, not contamination, and should not be filtered away.

## Residual ambiguity sweep: REAL rows that LOOK like unlogged reverse splits

Among rows still classified REAL after all three automatic signatures AND the manual overrides, this counts rows matching the exact shape of an unlogged reverse split that NO price-only signature can distinguish from a real move without external shares-outstanding data: a single-day Adj Close jump > 5x, where raw Close moves by essentially the SAME ratio (so the adjustment-factor cross-check can't flag it -- Close and Adj Close agree, so if this is an artifact it isn't a bad-adjustment-factor one), the price HOLDS its new level afterward (no decay, ruling out a pump-and-dump-style read), and the pre-jump price is already above the $0.25 penny gate (so the single-day-jump signature's penny branch can't catch it either). These are explicitly NOT auto-reclassified -- this is a bounded, reported count of genuine ambiguity from what free price data alone can resolve, not a silent decision either way.

**Count: 35** -- MATERIAL (>10); flagged to the coordinator, not resolved unilaterally.

Top rows by jump ratio:

| ticker | yyyymm | jump ratio | pre-jump price | prior-month median volume |
|---|---|---|---|---|
| HAO | 202501 | 24.37x | $13.184 | 17058 |
| DRIO | 201911 | 20.77x | $4.140 | 1952 |
| SXTC | 202205 | 16.81x | $423.750 | 175 |
| DKI | 202605 | 16.70x | $0.336 | 77150 |
| GMM | 202411 | 15.68x | $11.450 | 26609 |
| ABTS | 202503 | 14.81x | $0.252 | 27700 |
| SPRB | 202510 | 14.78x | $8.820 | 171100 |
| UBXG | 202411 | 14.17x | $6.900 | 16290 |
| SSII | 202409 | 12.47x | $0.320 | 750 |
| PSHG | 202011 | 9.88x | $6.450 | 70226 |
| JL | 202412 | 9.87x | $0.317 | 86500 |
| SLXN | 202411 | 9.79x | $42.750 | 2790 |
| OMH | 202503 | 9.78x | $0.255 | 14800 |
| DFDV | 202504 | 9.42x | $0.571 | 2818900 |
| NYC | 202301 | 9.16x | $1.710 | 23100 |

These remain classified REAL and stay IN the ex-artifact cut. Each is EITHER a genuine (if extraordinary) price move, OR an unlogged corporate action indistinguishable from one using only Yahoo's free price series -- resolving which would require an external, per-ticker check (an SEC filing, a press release) the way WBX and NVR were resolved above, not a systematic signature. Full list: `data/processed/underlying_extreme_classified.csv`, filter `verdict == 'real'` and cross-reference against this sweep's criteria.

## Direction analysis: which leg drives the divergence (ex-artifact cut, primary)

Hypothesis (survivorship bias mechanism): dead losers are absent from free data, so the **Lo (loser) legs should look artificially good** in our rebuild relative to French's CRSP-based EW analog, while **Hi (winner) legs should be closer** to French -- meaning our rebuilt UMD should be biased DOWN (Hi-Lo compressed) even though each leg's absolute level is biased UP. Table below uses the ex-artifact cut (the primary cut going forward), restricted to the chosen start month.

| leg | n months | mean ours | mean French (EW analog) | mean spread (ours - French) | corr |
|---|---|---|---|---|---|
| SmallLo | 542 | 1.7547 | 0.7561 | 0.9986 | 0.9257 |
| SmallHi | 542 | 2.0401 | 1.4990 | 0.5410 | 0.9451 |
| BigLo | 542 | 1.1342 | 0.8332 | 0.3010 | 0.9662 |
| BigHi | 542 | 1.3718 | 1.2210 | 0.1508 | 0.9755 |

## Full residual attribution (ex-300% reference cut, restricted window, 542 months)

**Revision note**: the prior version of this report called the ex-extreme-cut's residual mean spread "unexplained." It is not -- it is FULLY ATTRIBUTED below to three named, quantified mechanisms. This decomposition is computed on the ex-300% cut specifically (the cut whose clean -0.1437/month residual made this analysis possible; the new primary ex-artifact cut has its own, different residual -- see the sensitivity table above -- and was not separately decomposed at this level of detail).

**Cumulative ours/French wealth ratio** (starting at 1.0 at 198104):
Checkpoints: end 1981=0.94, end 2007=0.48, end 2008=0.40, end (202605)=0.48 -- rises to ~0.94-0.99 by 1981, falls to ~0.48 by 2007, ~0.40 by 2008, then roughly FLAT (range ~0.36-0.48) from 2009 through 2026: almost the entire relative underperformance happens during two windows, not as a continuous drift.

- Overall mean spread (ex-300% cut, restricted window): **-0.1437**/month
- Dot-com delisting wave (200001-200312, 48 months): mean spread **-0.7759**/month in-window vs **-0.0484**/month elsewhere -- contributes **-0.0687** (48% of the total)
- 2008 GFC (200801-200912, 24 months): mean spread **-0.7444**/month -- contributes **-0.0330** (23% of the total)
- Thin-universe amplitude attenuation: regression ours = -0.0847 + 0.8956 x french (full window); ex-dot-com beta = 0.9211; (beta-1) x mean(french) = **-0.0440** (31% of the total)

Beta by coverage decade (rises toward 1 as our universe coverage improves):

| decade | n months | beta |
|---|---|---|
| 1980s | 105 | 0.8665 |
| 1990s | 120 | 0.7688 |
| 2000s | 120 | 0.8782 |
| 2010s | 120 | 0.9171 |
| 2020s | 77 | 1.0739 |

Sum of the three named contributions: **-0.1456** vs overall mean spread **-0.1437** -- residual unaccounted-for: **0.0020** (small; attributable to window-boundary choices for the crisis dates and to the three effects not being perfectly additive/orthogonal, not to a fourth undiscovered mechanism).

### Killed hypotheses (tested, made things WORSE, not better)

| hypothesis | mean spread (ours - French) |
|---|---|
| baseline (ex-300% cut, restricted window) | -0.1437 |
| dollar-volume floor >= $1M | -0.3671 |
| listing-age floor >= 36 months | -0.2371 |

Both a dollar-volume liquidity floor and a listing-age floor make the mean spread MORE negative, not less -- independently re-verified here (both floors confirmed directionally worse; the listing-age-floor number matches the original investigation almost exactly, the dollar-volume-floor number is in the same direction and rough magnitude but not pinned to the decimal, likely due to a methodology difference in how the floor was applied). Neither is the explanation; the three named effects above are.

## Leg reconciliation (ex-300% reference cut, exact arithmetic)

| leg | mean spread (ours - French) |
|---|---|
| SmallLo | 0.5572 |
| SmallHi | 0.4142 |
| BigLo | 0.2906 |
| BigHi | 0.1463 |

UMD spread = 0.5*(SmallHi + BigHi) - 0.5*(SmallLo + BigLo) = 0.5*(0.4142+0.1463) - 0.5*(0.5572+0.2906) = **-0.1437** (matches the ex-300% cut's overall mean spread of -0.1437 to within rounding).

All four legs are inflated relative to French (survivorship inflates everything -- dead stocks are missing from every cell, not just the loser cells), but the Lo legs are inflated roughly 2x more than the Hi legs (missing delisting crashes concentrate in the loser cells, since a stock about to be delisted has almost always just had a terrible prior return), which is what flips the sign of the UMD spread from what a naive 'survivorship inflates everything equally' prior would predict.

## Signature-classified extreme returns (data/processed/underlying_extreme_classified.csv)

Total flagged ticker-months (|ret| > 300%) across the whole panel: **442**. Worst 10 by |ret|, now annotated with the signature-based verdict:

| ticker | yyyymm | ret (%) | dollar_volume | n_days | verdict | reason |
|---|---|---|---|---|---|---|
| PPCB | 202501 | 2499900.06 | 1107.45 | 20 | artifact | single_day_jump_no_adequate_split_record |
| ABVC | 201509 | 416566.72 | 0.00 | 21 | artifact | single_day_jump_no_adequate_split_record |
| HYFT | 201701 | 85800.00 | 0.00 | 20 | artifact | single_day_jump_no_adequate_split_record |
| CHRD | 202011 | 30990.92 | 5027616.20 | 20 | artifact | single_day_jump_no_adequate_split_record |
| BRTX | 202008 | 17050.00 | 1033.60 | 21 | real | no_artifact_signature_matched |
| AMPY | 201610 | 15525.00 | 2172.00 | 21 | artifact | single_day_jump_no_adequate_split_record |
| LICN | 202503 | 10031.58 | 989911.98 | 21 | artifact | single_day_jump_no_adequate_split_record |
| ALP | 201912 | 9300.00 | 0.00 | 21 | artifact | single_day_jump_no_adequate_split_record |
| ATXG | 202208 | 8653.87 | 0.00 | 23 | artifact | single_day_jump_no_adequate_split_record |
| MI | 202605 | 6503.38 | 54269.20 | 20 | artifact | single_day_jump_no_adequate_split_record |

## Charts

### effect1 cumulative return

![effect1 cumulative return](gate2_divergence_effect1_cumulative_return.png)

### effect2a cumulative return

![effect2a cumulative return](gate2_divergence_effect2a_cumulative_return.png)

### effect2b cumulative return

![effect2b cumulative return](gate2_divergence_effect2b_cumulative_return.png)

### ex artifact cumulative return

![ex artifact cumulative return](gate2_divergence_ex_artifact_cumulative_return.png)

### ex 300 reference cumulative return

![ex 300 reference cumulative return](gate2_divergence_ex_300_reference_cumulative_return.png)
