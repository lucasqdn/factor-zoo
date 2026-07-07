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

## Direction analysis: which leg drives the divergence

Hypothesis (survivorship bias mechanism): dead losers are absent from free data, so the **Lo (loser) legs should look artificially good** in our rebuild relative to French's CRSP-based EW analog, while **Hi (winner) legs should be closer** to French (survivors dominate both the true winner leg and our universe) -- meaning our rebuilt UMD should be biased DOWN (Hi-Lo compressed) even though each leg's absolute level is biased UP. Table below reports each leg separately, restricted to the chosen start month, so the mechanism is visible rather than asserted.

| leg | n months | mean ours | mean French (EW analog) | mean spread (ours - French) | corr |
|---|---|---|---|---|---|
| SmallLo | 542 | 7.8513 | 0.7561 | 7.0952 | 0.0446 |
| SmallHi | 542 | 2.2603 | 1.4990 | 0.7613 | 0.8953 |
| BigLo | 542 | 1.2827 | 0.8332 | 0.4495 | 0.8706 |
| BigHi | 542 | 1.3720 | 1.2210 | 0.1510 | 0.9755 |

Observed: Lo-leg spreads (SmallLo +7.0952, BigLo +0.4495) vs Hi-leg spreads (SmallHi +0.7613, BigHi +0.1510). See the numbers above for whether the Lo legs are indeed more inflated than the Hi legs -- reported verbatim, not adjusted to fit the hypothesis.

## Robustness cut: how much of effect 2 is extreme-return contamination vs a real effect

The raw effect-2a correlation (0.057 whole-history / restricted-window value above) is extremely low and its tracking error and max-abs-diff are enormous -- both signs of something more than survivorship bias at work. To isolate the mechanism, this diagnostic rebuilds variant A with the 442 EXTREME-return ticker-months (|ret| > 300%, see below) excluded from `ret` (kept in the panel and still counted/logged -- this is a separate, clearly-labeled comparison, not a retroactive edit of the data-quality policy). This is NOT a claim that all 442 are data errors (some, like post-bankruptcy-reorg repricings, may be genuine); it isolates how much of the raw divergence they explain, whatever their cause.

| | corr | mean spread (ours - French) | tracking error | max abs diff |
|---|---|---|---|---|
| WITH extreme returns (restricted window) | 0.0432 | -3.3162 | 62.1803 | 1444.2138 |
| EXCLUDING extreme-return months (restricted window) | 0.9273 | -0.1437 | 1.5883 | 8.7333 |

Leg-level spreads with extreme-return months excluded (compare to the leg table above):

| leg | n months | mean ours | mean French | mean spread (ours - French) | corr |
|---|---|---|---|---|---|
| SmallLo | 542 | 1.3133 | 0.7561 | 0.5572 | 0.9481 |
| SmallHi | 542 | 1.9132 | 1.4990 | 0.4142 | 0.9482 |
| BigLo | 542 | 1.1238 | 0.8332 | 0.2906 | 0.9682 |
| BigHi | 542 | 1.3673 | 1.2210 | 0.1463 | 0.9763 |

## Extreme monthly returns (from the underlying-data pipeline, not dropped)

Total extreme ticker-months (|ret| > 300%) across the whole panel: **442**. Full list in `data/processed/underlying_extreme_returns.csv`. Worst 10 by |ret|:

| ticker | yyyymm | ret (%) | dollar_volume | n_days |
|---|---|---|---|---|
| PPCB | 202501 | 2499900.06 | 1107.45 | 20 |
| ABVC | 201509 | 416566.72 | 0.00 | 21 |
| HYFT | 201701 | 85800.00 | 0.00 | 20 |
| CHRD | 202011 | 30990.92 | 5027616.20 | 20 |
| BRTX | 202008 | 17050.00 | 1033.60 | 21 |
| AMPY | 201610 | 15525.00 | 2172.00 | 21 |
| LICN | 202503 | 10031.58 | 989911.98 | 21 |
| ALP | 201912 | 9300.00 | 0.00 | 21 |
| ATXG | 202208 | 8653.87 | 0.00 | 23 |
| MI | 202605 | 6503.38 | 54269.20 | 20 |

## Charts

### effect1 cumulative return

![effect1 cumulative return](gate2_divergence_effect1_cumulative_return.png)

### effect2a cumulative return

![effect2a cumulative return](gate2_divergence_effect2a_cumulative_return.png)

### effect2b cumulative return

![effect2b cumulative return](gate2_divergence_effect2b_cumulative_return.png)

### effect2a ex extreme cumulative return

![effect2a ex extreme cumulative return](gate2_divergence_effect2a_ex_extreme_cumulative_return.png)
