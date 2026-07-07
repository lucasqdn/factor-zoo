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

## Sensitivity: exclusion cuts on the 442 extreme (|ret| > 300%) ticker-months

**Revision note: the original version of this report excluded all 442 extreme-return ticker-months by a blanket |ret|>300% threshold and called the resulting correlation recovery "contamination." A forensic audit REFUTED that framing**: the worst-10 by magnitude are 9/10 genuine data artifacts (unlogged reverse splits, in-history ticker reuse, stale zero-volume quotes -- see below), but a sample of the 300-500% band was ~75% REAL, volume-confirmed moves (e.g. REGN 200002's real biotech-bubble rally), and a >1000%-only cut recovers nearly all of the correlation the >300% cut did, at a fraction of the deletions. **A magnitude threshold deletes real economics, not just artifacts** -- see `notes/2026-07-07-magnitude-threshold-trap.md`. This report now uses a SIGNATURE-BASED classification of the 442 flagged rows (`pipeline/classify_extremes.py` -> `data/processed/underlying_extreme_classified.csv`) and presents three cuts side by side so the reader can see exactly what changes and why.

**Classification result: 122 of 442 flagged ticker-months (27.6%) classified ARTIFACT; 320 (72.4%) classified REAL and kept IN the panel.** By reason:

  - `no_artifact_signature_matched`: 277
  - `manual_override`: 72
  - `single_day_jump_no_adequate_split_record`: 70
  - `stale_zero_volume_prior_month`: 22
  - `adjustment_factor_artifact`: 1

Manual overrides applied (see `data/processed/extreme_overrides.csv` for full rationale/evidence):
  - `DRUG 202410` -> real
  - `ATLX 202101` -> real
  - `SMX 202511` -> artifact
  - `SSM 202312` -> real
  - `NVR 199310` -> artifact
  - `SBET 202505` -> real
  - `QMMM 202509` -> real
  - `DFNS 202412` -> real
  - `TOP 202304` -> real
  - `KOSS 202101` -> real
  - `LPA 202405` -> real
  - `CELZ 202012` -> real
  - `DRIO 201911` -> artifact
  - `WBX 202507` -> artifact
  - `ASTC 202605` -> real
  - `HAO 202501` -> artifact
  - `DFDV 202504` -> real
  - `VNDA 200905` -> real
  - `NIVF 202502` -> artifact
  - `TRON 202506` -> real
  - `TPST 202310` -> real
  - `PSHG 202011` -> artifact
  - `SSII 202409` -> real
  - `SPRB 202510` -> real
  - `ASST 202505` -> real
  - `UBXG 202411` -> artifact
  - `JL 202412` -> artifact
  - `DKI 202605` -> artifact
  - `SXTC 202502` -> artifact
  - `GMM 202411` -> artifact
  - `SXTC 202205` -> artifact
  - `MLGO 202406` -> real
  - `SLXN 202411` -> artifact
  - `NGNE 201508` -> real
  - `BCTX 202501` -> artifact
  - `FLZH 202603` -> real
  - `PHOE 202601` -> real
  - `IMTE 201805` -> real
  - `BVC 202601` -> artifact
  - `COSM 202212` -> artifact
  - `VVOS 202311` -> artifact
  - `PED 201806` -> real
  - `ABTS 202503` -> artifact
  - `GLSI 202012` -> real
  - `NYC 202301` -> artifact
  - `IGC 201902` -> real
  - `OMH 202503` -> artifact
  - `NXTT 202505` -> real
  - `OPAD 202606` -> artifact
  - `ENLT 202302` -> artifact
  - `ORBS 202509` -> real
  - `AFJK 202512` -> real
  - `MLGO 202503` -> real
  - `APM 202403` -> real
  - `EVTV 202601` -> real
  - `ZKIN 202501` -> artifact
  - `MSGM 202301` -> real
  - `MPU 202012` -> real
  - `HOLO 202402` -> artifact
  - `RETO 202503` -> artifact
  - `BVC 202410` -> real
  - `PROK 202507` -> real
  - `PHUN 202110` -> real
  - `WLDS 202509` -> real
  - `AUC 202108` -> artifact
  - `MBOT 201608` -> real
  - `LUCY 202405` -> real
  - `POCI 200904` -> artifact
  - `BGI 201607` -> real
  - `SCKT 202102` -> real
  - `MTC 202511` -> real
  - `IDAI 202501` -> artifact

| cut | n excluded | corr | mean spread (ours - French) | tracking error | max abs diff |
|---|---|---|---|---|---|
| raw (no exclusion) | 0 | 0.0432 | -3.3162 | 62.1803 | 1444.2138 |
| **ex-artifact (primary cut)** | 122 | 0.9140 | -0.2835 | 1.7523 | 13.5801 |
| ex-300% (superseded, kept for reference) | 442 | 0.9273 | -0.1437 | 1.5883 | 8.7333 |
| ex-artifact + unresolved excluded (small bracket) | 125 | 0.9141 | -0.2750 | 1.7512 | 13.5801 |
| ex-artifact + every real row w/ raw-Close jump >3x (WORST-CASE bracket) | 257 | 0.9246 | -0.1918 | 1.6249 | 8.7620 |

**Small-bracket check**: excluding the 3 genuinely-unresolved rows on top of the 122 confirmed artifacts moves correlation by +0.0001 and mean spread by +0.0085 relative to the primary cut -- small; the headline result is NOT materially sensitive to however the unresolved rows would break.

**Worst-case bracket check**: treating EVERY remaining real row with a single-day raw-Close jump > 3x (135 rows -- a much broader, deliberately over-inclusive screen than the 5x Adj-Close threshold used everywhere else, chosen to bound how bad things could be if the shape detection is systematically missing smaller unlogged splits, e.g. down to ~1-for-4) as if it were an artifact moves correlation by +0.0107 and mean spread by +0.0917 relative to the primary cut. **This is a MATERIAL move -- the primary cut's precision is genuinely sensitive to unresolved small-split risk; report this gap plainly rather than absorbing it.**

**Rewritten conclusion, with the worst-case caveat above, not instead of it -- epistemic status stated explicitly by claim type:**

- **Correlation-based conclusions are robust**: across the ex-artifact family of cuts (primary, small bracket, and the worst-case bracket), correlation stays in a narrow 0.914-0.925 band, INCLUDING the deliberately pessimistic worst-case bracket. The claim that our EW 2x3 reconstruction tracks French's published EW analog well once known artifacts are removed does not depend on how the remaining ambiguity resolves.
- **Mean-spread-LEVEL conclusions carry an explicit uncertainty band of [-0.2835, -0.1918]/month** (primary cut to worst-case bracket), driven by possible undetected small unlogged splits among 135 bounded candidate rows (single-day raw-Close jump > 3x, never individually confirmed one way or the other). This band is quantified, not hand-waved -- and it was deliberately NOT narrowed further: the cause is already named and measured (Yahoo unlogged corporate actions) with a quantified worst-case impact, and further per-row research would only tighten a band no qualitative conclusion in this report depends on, so the coordinator accepted the bounded uncertainty rather than commissioning more research.
- Most of the remaining extreme returns kept in the ex-artifact cut are still believed to be REAL small-cap economics -- amplified by our THIN CELLS (one genuine +400% month moves our sparse SmallLo cell, which might hold a few dozen names some months, far more than it moves French's cell of thousands of stocks) -- but the exact split between "real, thin-cell noise" and "still-undetected small unlogged split" within the worst-case band is not resolved by this report and is not claimed to be.

## Residual ambiguity: resolved via external corporate-action evidence

**Full history, disclosed honestly, including a round where the sweep itself was wrong:**

**Round 1** flagged 35 rows still classified REAL that matched an unlogged-reverse-split shape (single-day Adj Close jump > 5x, raw Close moving by the same ratio, pre-jump price above the $0.25 penny gate) AND required `post_jump_decay == False` -- the price had to HOLD its new level, not fall back. All 35 were individually researched and resolved via WebSearch, cited, cross-checked against the ticker-reuse trap.

**That decay requirement was itself wrong, and a second occurrence of the same class of mistake** (see `notes/2026-07-07-shape-assumptions-as-silent-filters.md`): a real reverse split is not required to hold its post-split price -- ordinary post-split drift is common and does not contradict the split having happened. SXTC 202502 is a CONFIRMED 1-for-8 reverse split (Nasdaq Trader ECA2025-90, effective exactly 2025-02-25) that was excluded from Round 1's candidate list purely because its price kept declining afterward (decay ratio 0.523) -- the sweep never even considered it a candidate, let alone researched it. The `post_jump_decay == False` gate was removed from `residual_ambiguity_sweep()`; decay is now reported for every row but never used to decide who gets researched.

- Round 1: N=16 artifact, M=16 confirmed real, K=3 unresolved (of 35)
- **Round 2 (this pass, after removing the decay gate)**: 35 NEW candidates surfaced that Round 1's sweep never saw. N=11 artifact, M=24 confirmed real, K=0 unresolved (of 35). Includes SXTC 202502 (confirmed artifact, as predicted) and COSM 202212 (Cosmos Health Inc., confirmed 1-for-25 reverse split -- also predicted, also confirmed).
- **Cumulative total across both rounds: N=27, M=40, K=3 (of 70 rows researched).**

**Convergence criterion (so there is no residual filter left to hide behind): every REAL-classified row in the final panel now falls into exactly one of three disclosed buckets:**

(a) has a recorded cause and citation (the M confirmed-real rows above); (b) is tagged unresolved-after-research (the K rows above, included in the small bracket cut); or (c) never matched ANY of the three automatic artifact-shape screens in the first place -- explicitly: **a single-day Adj Close jump > 5x with no adequate logged split AND (near-zero prior volume OR pre-jump price < $0.25); a raw-Close-vs-Adj-Close divergence > 2x on a jump > 5x; or a fully zero-volume prior month.** Every row in bucket (c) is not a silent pass -- see the WORST-CASE bracket below, which deliberately re-tests bucket (c) at a much more permissive 3x raw-Close-jump threshold to bound how much of it could still be hiding smaller unlogged splits.

### N: confirmed artifacts (now excluded from the primary cut)

| ticker | yyyymm | round | evidence |
|---|---|---|---|
| ABTS | 202503 | round1 | 1-for-15 reverse split effective Mon 2025-03-10, exact jump date match; 0.252x15=3.78 vs post 3.732 |
| AUC | 202108 | round1 | ATIF Holdings Limited (Nasdaq: AUC) Board approved a 5-for-1 reverse stock split on 2021-08-12 to regain Nasdaq minimum-bid-price compliance; split-adjusted trading began 2021-08-30 -- the exact jump date, and the ~6.1x price ratio is close to the 5x split ratio (rest attributable to normal price action) |
| DKI | 202605 | round1 | DarkIris Inc 1-for-16 reverse stock split effective 2026-05-11, exact jump date match; observed ratio 5.61/0.336=16.7x vs announced 16x |
| DRIO | 201911 | round1 | DarioHealth Corp 1-for-20 reverse stock split effective 2019-11-18, exact jump date match; observed ratio 86.00/4.14=20.8x vs announced 20x |
| ENLT | 202302 | round1 | Enlight Renewable Energy began trading on Nasdaq 2023-02-10 after US IPO priced at $18.00/share; post-jump price $17.75 matches IPO almost exactly, while pre-jump $2.60 is a stale/non-comparable pre-listing data point -- this is a listing-discontinuity data splice in Yahoo's series, not a genuine 6.8x return or a real reverse split |
| GMM | 202411 | round1 | Global Mofy AI Ltd 1-for-15 reverse stock split effective 2024-11-26, exact jump date match; observed ratio 179.50/11.45=15.7x vs announced 15x |
| HAO | 202501 | round1 | Haoxi Health Technology Ltd 1-for-25 reverse share split effective 2025-01-27, exact jump date match; observed ratio 321.28/13.184=24.4x vs announced 25x |
| JL | 202412 | round1 | Confirmed 1-for-10 reverse stock split effective Dec 9 2024, trading on split-adjusted basis from Dec 10 2024 (jump date); price ratio 9.87x matches 10x split |
| NYC | 202301 | round1 | Ticker-reuse note: NYC was New York City REIT Inc (REIT terminating REIT status), not todays American Strategic Investment Co in name only (same entity, renamed later). Confirmed 1-for-8 reverse stock split effective 5pm Jan 11 2023, post-split trading began Jan 12 2023 (jump date); ratio 9.16x close to nominal 8x |
| OMH | 202503 | round1 | Confirmed 1-for-10 reverse stock split effective March 10 2025 (jump date), shares reduced from ~24M to ~2.4M; price ratio 9.78x matches 10x split |
| OPAD | 202606 | round1 | Offerpad enacted confirmed 1-for-10 reverse split effective June 8 2026 (trading resumed split-adjusted June 9); June5 close was 0.617 unadjusted vs prior close 0.740, and 0.617x10=6.17 exactly matches the panel post-jump price, indicating a split-adjustment backfill anomaly rather than a real move on June5 |
| PSHG | 202011 | round1 | 1-for-10 reverse split effective 2020-11-02, exact jump date match; 6.45x10=64.5 vs post 63.75 |
| SLXN | 202411 | round1 | Confirmed 1-for-9 reverse share split effective after close Nov 27 2024, trading post-split from Nov 29 2024 (jump date); price ratio 9.79x matches 9x split |
| SMX | 202511 | round1 | Confirmed reverse split: SMX effected an 8:1 reverse stock split, trading on an adjusted basis beginning exactly 2025-11-18 (the jump date), reducing shares outstanding from 8,404,581 to 1,050,572. This was one of three reverse splits SMX executed in 2025 (Aug 7, Oct 23, Nov 18) to prop up share price and avoid delisting. Yahoo's raw price series was evidently not split-adjusted, producing the apparent jump. |
| SXTC | 202205 | round1 | China SXT Pharmaceuticals Inc 1-for-20 reverse share split, trading split-adjusted from 2022-05-19, exact jump date match; observed ratio 7125/423.75=16.8x vs announced 20x |
| UBXG | 202411 | round1 | 1-for-16 reverse split effective 2024-11-27, exact jump date match; 29.7M to ~1.9M shares |
| BCTX | 202501 | round2 | 1-for-15 reverse split (share consolidation), effective Jan 24 2025, trading post-split from Jan 29 2025; shares outstanding cut from 44.2M to 2.9M |
| BVC | 202601 | round2 | Price jump coincides exactly with Jan 5 2026 ADS-deposit-agreement termination and share consolidation (every 20 ordinary shares combined into 1; ADSs cancelled and exchanged for consolidated ordinary shares at 1-for-10), which mechanically repriced the stock upward by roughly an order of magnitude on the listing-substitution date; a coincident real bitcoin-mining pivot announcement likely added genuine incremental demand explaining why decay only fell to 0.60x rather than fully round-tripping |
| COSM | 202212 | round2 | Cosmos Holdings renamed to Cosmos Health and executed 1-for-25 reverse stock split effective open of trading Dec 16 2022, approved by board Dec 15 2022, to regain Nasdaq bid price compliance |
| HOLO | 202402 | round2 | 1-for-10 reverse split effective Feb 2 2024 to meet Nasdaq $1 min bid rule; shares outstanding cut from 59.4M to 5.9M |
| IDAI | 202501 | round2 | 1-for-15 reverse split effective Jan 6 2025 to meet Nasdaq $1 bid price rule; shareholder-approved Nov 2024 |
| NIVF | 202502 | round2 | 1-for-20 reverse split effective Feb 11 2025 to regain Nasdaq  min bid compliance; shares outstanding dropped from ~27.07M to ~1.35M |
| POCI | 200904 | round2 | Precision Optics Corp (CIK 0000867840, same continuous entity) effected a confirmed 1-for-25 reverse stock split effective Dec 11 2008, shrinking shares outstanding from 25,458,212 to 1,018,411; ticker was renamed POCI.OB->PEYE.OB on the OTCBB at that time (later uplisted to Nasdaq and reclaimed POCI). Stock was extremely thin/illiquid OTCBB penny stock, consistent with the ~4-month lag between the Dec 2008 effective date and the Apr 2009 print of the split-adjusted price jump in Yahoo's monthly series |
| RETO | 202503 | round2 | ReTo Eco-Solutions executed a confirmed 10-for-1 reverse stock split effective 2025-03-07, exactly matching the jump month; par value changed $0.01 to $1.00, CUSIP changed to G75271307 |
| SXTC | 202502 | round2 | Confirmed 1-for-8 reverse stock split effective Feb 25 2025, CUSIP changed to G2161P157; separate/later event from the prior confirmed 1-for-20 split in May 2022 |
| VVOS | 202311 | round2 | Vivos Therapeutics executed a 1-for-25 reverse stock split effective Oct 27 2023 (shares 29.9M to 1.2M), right at month boundary of the Nov 2023 jump; Yahoo split-adjustment timing likely caused the observed price jump |
| ZKIN | 202501 | round2 | ZK International Group executed a 1-for-7 reverse stock split effective Jan 31 2025 (shares 36.1M to 5.2M) to meet Nasdaq $1 min bid requirement, matching the jump month |

### M: confirmed real moves (cause recorded, stay in every cut)

| ticker | yyyymm | round | evidence |
|---|---|---|---|
| ASST | 202505 | round1 | Asset Entities Inc (ticker ASST at the time, renamed Strive Inc. after the merger closed) announced a definitive merger agreement with Strive Asset Management on 2025-05-07 to form a public Bitcoin Treasury company; shares spiked on the announcement day. ASST later did a 1-for-20 reverse split but not until Feb 2026 |
| ASTC | 202605 | round1 | Shares surged from $2.47 to $13.81 on 2026-05-27 after 1st Detect subsidiary won EU/ECAC G1 aviation-security certification for its TRACER 1000 and Astrotech announced a strategic pivot toward lunar resource development; no reverse split (last one was 1-for-30 in Nov 2022) |
| DFDV | 202504 | round1 | Ticker-reuse/rename trap: on 2025-04-07 the company traded as Janover Inc (JNVR); DFDV symbol only began trading May 5 2025 (Yahoo backfilled old JNVR prices under DFDV). No split occurred near this date (prior reverse split was 1-for-8 effective Dec 30 2024; later forward 7-for-1 split effective ~May 21 2025). Jump matches real news: board approved new Solana crypto-treasury policy Apr 4 2025, and company announced 42M raise for Solana treasury strategy on Apr 7 2025 (jump date), causing genuine price surge |
| DFNS | 202412 | round1 | NUKK (T3 Defense predecessor) surged 653-930pct on Dec 17 2024 after announcing 26M dollar acquisition of majority stake in Star 26 Capital/RIMON an Iron Dome supplier for Israel; not near the Oct 24 2024 1-for-8 reverse split date |
| EVTV | 202601 | round1 | Envirotech Vehicles shares surged (>100%) on 2026-01-12 after announcing a non-binding LOI to acquire AZIO AI (~$480M deal) tied to a large GPU order and ~$107M projected revenue, pivoting the company toward AI infrastructure. The company's only reverse split (1-for-10) was effective Aug 6 2025, unrelated to this January 2026 move |
| IGC | 201902 | round1 | Real move, not a split. On 2019-02-20 an NYSE American review panel unanimously set aside the Exchange's prior Oct 29 2018 decision to delist India Globalization Capital's common stock, a major short-squeeze catalyst two days before the 2019-02-22 jump; this coincided with a broader Jan-Feb 2019 cannabis/marijuana stock rally and IGC's own touted CBD/Hyalolex product news (claims later found misleading, subject of a Dec 2020 SEC settled enforcement action against IGC and its CEO). Only reverse split found in company history was 1-for-10 in April 2013, unrelated to Feb 2019. |
| MLGO | 202503 | round1 | MicroAlgo shares jumped roughly 321-455% intraday on 2025-03-24 after announcing a plan to settle a $20M convertible bond via new share issuance at $0.80/share plus quantum-algorithm (Grover search) news; retail called it a short squeeze. No reverse split occurred on this date (splits were 20-for-1 effective ~Dec 11 2024 and 30-for-1 effective Jul 18 2025) |
| MTC | 202511 | round1 | MMTec short squeeze: stock rocketed over 600pct on Nov5 2025 (0.31 to 3.89 across two sessions) on no material news, triggered by an Oct27 2025 Nasdaq delisting determination (ineligible for cure period since it already did a 1-for-8 split in Dec 2024); reversed -44.8pct the next day |
| NGNE | 201508 | round1 | Ticker-reuse trap confirmed: SEC CIK 0001404644 (todays Neurogene Inc./NGNE) was named Aquinox Pharmaceuticals Inc. (ticker AQXP) in 2015, later Neoleukin Therapeutics (NLTX) in 2020, then renamed Neurogene/NGNE via reverse merger in Dec 2023 -- same legal entity/CIK carried through all renames. On 2015-08-06 Aquinox announced positive Phase 2 LEADERSHIP trial results for AQX-1125 in bladder pain syndrome; stock (low float) spiked 279.82% by 2015-08-10 to $39.51, consistent with the $35.80 to $208.40 panel jump -- a genuine trial-news-driven spike, not a reverse split |
| NXTT | 202505 | round1 | NXTT surged 706pct to 2.50 on May 9 2025 (pre-split terms) after disclosing 5833 BTC holdings worth 481.7M; panel prices 62 to 472 are the same move retroactively rescaled by the later 200-for-1 reverse split (effective Sept16 2025, 2.50x200=500 approx 472); confirmed real news-driven move, not a dating artifact of that split |
| PROK | 202507 | round1 | ProKidney Corp (Nasdaq: PROK) reported Phase 2 REGEN-007 trial results on 2025-07-08 showing its rilparencel therapy stabilized kidney function in CKD patients; stock skyrocketed over 500-600% on the news, from ~$0.61 to $3.73, genuine trial-driven rally not a split |
| SPRB | 202510 | round1 | FDA Breakthrough Therapy Designation for TA-ERT (Sanfilippo Syndrome MPS IIIB) announced 2025-10-06, stock surged >1300pct intraday from under 10 to ~130-240 with repeated trading halts |
| SSII | 202409 | round1 | Dr Fredric Moll (Intuitive Surgical founder, father of surgical robotics) appointed Vice Chairman announced 2024-09-10; his Form 4 shows he bought shares at exactly 3.99 confirming real traded price, no split found in any 2024 filing (only prior 2023 1-for-10 split) |
| TRON | 202506 | round1 | SRM Entertainment (Nasdaq: SRM, later renamed Tron Inc./ticker TRON) announced a $100M PIPE and pivot to a TRON (TRX) treasury strategy on 2025-06-16, with advisor Justin Sun (TRON founder) joining; stock rose from $1.45 (6/13) to $10.84 intraday, closing $9.19 on 6/16, a genuine 533% news-driven rally, not a split. Yahoo appears to have relabeled the historical SRM series under the new TRON ticker |
| VNDA | 200905 | round1 | FDA approved Vanda's schizophrenia drug Fanapt on May6 2009; shares surged nearly tenfold from 1.08 to 10.00 on the news, matching the panel jump to 7.84 on May7 2009 (next trading day); Vanda has held the VNDA ticker continuously since its 2006 IPO so no ticker-reuse issue |
| WLDS | 202509 | round1 | Real move: WLDS surged on a US patent grant for gesture/voice-controlled interface tech plus a $4M direct offering announced ~Sept 9-10 2025, combined with a very low float (~840K shares) triggering a short squeeze; stock jumped 64.67% intraday Thu Sept 11 and continued climbing to a 52-week high near $45, consistent with the $46.62 post-jump price. No reverse split occurred around this date (splits were Oct 2024 1-for-20, Mar 2025 1-for-4, next not until 2026). |
| AFJK | 202512 | round2 | Stock rocketed from prior close $8.00 to intraday high $98.15 (closed $88.50) on Dec 9 2025 after 13th merger-deadline extension announcement (SPAC merging with United Hydrogen Group); thin float (~6.1M shares) amplified momentum-trader/meme buying, not a split |
| APM | 202403 | round2 | Aptorum stock spiked 346.5% on March 6 2024 after announcing reverse merger agreement with YOOV Group Holding (YOOV shareholders to own ~90% of combined co); trading volume surged to ~38M shares vs ~6500 avg |
| BVC | 202410 | round2 | Ticker-reuse trap: in Oct 2024 this company traded as Santech Holdings Ltd (STEC), only renamed BitVentures/BVC in Dec 2025; no reverse split was executed in 2024 (company only discussed a possible future split for Nasdaq bid-price compliance, not yet done as of Dec 2024 filings); STEC stock spiked ~700%% on 2024-10-15 amid reports of the CEO's detention, matching the ~7x jump ratio, a classic penny-stock news-driven spike distinct from the other BVC row (202410 different month/company context noted) |
| CELZ | 202012 | round2 | No reverse split found near Dec 2020 (splits were 1-for-150 in Dec 2019, 1-for-500 in Nov 2021, 1-for-10 in Jun 2023 -- none in Dec 2020); company was thinly-traded OTC Pink penny stock in Dec 2020 and issued a press release Dec 29 2020 announcing new preclinical data and a patent filing for ImmoCelz reversing liver failure, a plausible catalyst for a penny-stock spike right at month-end |
| DRUG | 202410 | round2 | No reverse split found; stock rocketed from $1.07 (Oct9) to $38.49 (Oct15 2024, +1445% in a day) driven by short squeeze (float only 2.5M shares) plus BMB-201 preclinical pain-drug data hype; later $35M private placement at $21.70 |
| FLZH | 202603 | round2 | Ticker-continuity note: in March 2026 this entity traded as urban-gro Inc (UGRO); the FLZH ticker/name only took effect in June 2026 after shareholder approval, so Yahoo backfilled history under FLZH. Low-float speculative rally, not an unlogged split: urban-gro had just done a real 1-for-25 reverse split effective Feb 9 2026 for Nasdaq bid-price compliance (which cut shares out to ~684569), then jumped 182pct in a single day on Mar 23 2026 to 6.15 on regained-compliance news plus the Flash Sports and Media/cricket-league pivot announcement, consistent with a monthly return near 5x for a thinly-floated post-split microcap. |
| GLSI | 202012 | round2 | GLSI soared 998% (Bloomberg headline: up 2941% vs Nov low) on Dec 9 2020, day-trader driven short squeeze/share crunch after trading chatrooms lit up over a poster presentation of promising breast cancer vaccine data; unrelated to the company's earlier June 2020 2.67:1 reverse split |
| IMTE | 201805 | round2 | IMTE spiked ~1400% intraday on May 2-3 2018 (ATH $440 May 3) purely on low-float speculative trading (238,370-share float, volume 884k vs 400 avg), stock halted 10x on circuit breakers; company explicitly told Nasdaq on May 4 2018 it had NOT taken any corporate action (i.e. no split) that would explain the activity; split-history records show IMTE reverse splits only in Aug 2000 (1-for-7) and Oct 2023 (1-for-10), none in 2018 |
| KOSS | 202101 | round2 | Koss Corp became a WallStreetBets/Reddit short-squeeze target alongside GameStop and AMC in late Jan 2021, given its ~35%+ short interest; shares rocketed from ~$3.34 to a high of $127, with a +480% single-day move on Jan 26 2021; family/insiders sold $44M during the rally |
| LPA | 202405 | round2 | No reverse split found; LPA is a newly de-SPACed (TWOA merger closed Mar 27 2024, NYSE American listing Mar 28 2024) extremely low-float name that spiked to an all-time-high close of $525 on May 31 2024 around its NYSE bell-ringing ceremony, then crashed -- consistent with documented low-float/short-squeeze-candidate volatility, not a split |
| LUCY | 202405 | round2 | Speculative low-float pump, not a split: LUCY (Innovative Eyewear) jumped over 400pct on May 24 2024 for no clear catalyst per InvestorPlace, attributed to its tiny 8.32M share float and possible pump/short-squeeze activity; stock ranged from a 0.1681 low (May 16) to a 27.20 high (May 29) within the same month, showing genuine extreme volatility. The company DID later do a 1-for-20 reverse split, but that was effective July 18 2024, two months after this jump, so it cannot explain the May 2024 move. |
| MBOT | 201608 | round2 | Ticker-reuse trap: in Aug 2016 this CIK (0000883975) was StemCells Inc trading as STEM (renamed Microbot Medical/MBOT only after merger closed Nov 28 2016); STEM stock soared ~600%% on 2016-08-15 news of the definitive reverse-merger agreement with Israel's Microbot Medical Ltd, matching the ~7x jump ratio; STEM had already done its own 1-for-12 reverse split back in May 2016, unrelated to this jump |
| MLGO | 202406 | round2 | No split logged near June 2024 (confirmed splits only 2024-03-22 1-for-10, 2024-12-13 1-for-20, 2025-07-18 1-for-30); stock surged 288.6% intraday to $15 on 2024-06-24 on WiMi quantum-consciousness research center JV announcement (2024-06-04) and an equity stake purchase by Masaya Otsuka, a documented speculative pump distinct from the already-resolved 202503 squeeze |
| MPU | 202012 | round2 | Ticker-continuity note: in Dec 2020 this entity (SEC CIK 1036848) traded as AeroCentury Corp under ticker ACY, an aircraft lessor in financial distress (2020 net loss 42.2M, NYSE American deficiency letter); it later reorganized through Chapter 11 (filed Mar 2021) and was eventually renamed Mega Matrix and given ticker MPU, same legal entity. On Dec 28 2020 NYSE halted trading and AeroCentury issued a press release stating it was unaware of any undisclosed business development explaining the unusual market activity in its stock, consistent with a real speculative/short-squeeze-style spike (echoing the Dec 2020 retail-mania period) rather than a split. Only stock-split event found for this entity near that era is a 5-for-1 FORWARD split effective Jan 2022, over a year later and in the opposite direction, so it does not explain this jump. |
| MSGM | 202301 | round2 | No split near Jan 2023 (last reverse split was 1-for-10 in Nov 2022, 2 months earlier); stock spiked +181.8% in a single day in Jan 2023 on news of a debt-for-equity exchange agreement with majority shareholder Motorsport Network |
| ORBS | 202509 | round2 | Stock jumped from $1.45 to as high as $45.08 (up ~5632%% intraday) after announcing $270M private placement to fund a first-of-its-kind Worldcoin (WLD) crypto treasury strategy, $20M funding from BitMine, and naming Wall Street analyst Dan Ives as chairman; later gave back ~two-thirds of gains to ~$12, matching observed post-jump decay |
| PED | 201806 | round2 | No reverse split near June 2018 (confirmed PED reverse splits only 2012-08-03 1-for-112, 2017-04-10 1-for-10, 2026-03-13 1-for-20); stock rallied as much as 1,000%% in the weeks around 2018-06-26 after PEDEVCO announced a balance-sheet restructuring where SK Energy LLC (Dr. Simon Kukes) provided a $7.7M loan converting ~$75M of distressed debt into equity, matching the ~7.6x jump ratio from ~$6.24 |
| PHOE | 202601 | round2 | PHOE up 732% in January 2026 reaching all-time-high $133.12 on Jan 30 2026, driven by announced all-stock acquisition of ACEA Pharma ($1B deal, 100M new shares) pivoting the construction firm into pharma; no split found in split-history data |
| PHUN | 202110 | round2 | Phunware stock closed up 471% on Oct 22 2021 (intraday +1000%, peak $24.04, prior close $1.53) on rumor it would work with Trump Media & Technology Group on the Truth Social app, given Phunware's prior ties to the Trump 2020 campaign tech; trading halted multiple times for volatility |
| QMMM | 202509 | round2 | Stock rocketed from ~$6.50-$11 to an all-time high of $207 (rally cited as 959%%-2000%%+) after Sept 9 2025 announcement of a $100M diversified crypto treasury (BTC/ETH/SOL) plus AI/blockchain pivot; SEC suspended trading Sept 29-Oct 10 2025 over suspected social-media pump-and-dump manipulation, and Nasdaq separately opened an information request. No reverse split occurred |
| SBET | 202505 | round2 | Real fundamental catalyst: SharpLink Gaming (now Sharplink Inc) closed a 425M dollar PIPE led by Consensys/Joseph Lubin on May 27 2025 to fund an Ethereum treasury strategy; shares soared 420-433% intraday, matching pre-jump ~6.72 and ~5.3x ratio to reach the mid-30 dollar range. Company pivoted from affiliate marketing/sports betting to an ETH treasury platform; later renamed to Sharplink Inc in Feb 2026, same entity throughout, no split involved. |
| SCKT | 202102 | round2 | Stock hit genuine all-time high $20.68 on Feb 16 2021 (matches ~6.4x jump from $3.24 pre-jump price) after strong Q4 2020 earnings beat (EPS $0.23 vs $0.01 prior year) reported after-hours; volume surged to ~19M shares vs ~4.6M avg, amid broader Jan/Feb 2021 retail meme-stock speculative trading wave |
| TOP | 202304 | round2 | Short-squeeze/meme rally in thinly-floated ADR: shares rose 441% on Apr 28 2023 (float only 2.56M shares, >12% short) from ~$20 to $108.21; SEC later suspended trading for unusual unexplained activity. Matches pre-jump ~$20 and ~5.4x ratio exactly. No reverse split found for TOP around this date; company had IPO'd on Nasdaq in June 2022 so ticker was already this company. |
| TPST | 202310 | round2 | Stock surged ~3973%% (best week on record) after positive Phase 1b/2 liver cancer trial data for TPST-1120 combined with Roche atezolizumab+bevacizumab (30%% overall response rate); no reverse split occurred in Oct 2023 (TPST's actual 1-for-13 reverse split was authorized Dec 2024, over a year later) |

### K: genuinely unresolved (tagged, stay real, included only in the small bracket cut)

| ticker | yyyymm | round | evidence |
|---|---|---|---|
| ATLX | 202101 | round1 | Ticker ATLX did not exist in Jan 2021 (Nasdaq listing began Jan 2023); company was then Brazil Minerals Inc (BMIX, OTC), same CIK 1540684, renamed Atlas Lithium Oct 2022. Only reverse split found was 1-for-500 in Jan 2017, not near this date. No news/8-K found for BMIX around 2021-01-25 explaining a 5.4x jump; only CEO comp restructuring 8-K filed 2021-01-07 (unrelated, non-cash salary swapped for options). |
| BGI | 201607 | round1 | Confirmed same company then as now (Birks Group Inc, jeweler; renamed from Birks & Mayors Inc in Sept 2013, so no ticker-reuse issue). Stock split history shows zero splits ever for BGI (per macrotrends), ruling out a reverse split as the cause. No specific news, 8-K/6-K, financing, M&A, or corporate action found around 2016-07-05 across 8+ distinct queries. All-time low of $0.19 was set Mar 2 2016, consistent with a thinly-traded AMEX micro-cap; jump may be an illiquid single-print anomaly but no source confirms this. |
| SSM | 202312 | round1 | Ticker-reuse trap: SSM was NOT Sono Group N.V.'s ticker in Dec 2023 - it only became Sono's ticker at its Sept 5 2025 Nasdaq uplisting. In Dec 2023 Sono's old Nasdaq ticker SEV was suspended from trading (since Jul 21 2023, delisting finalized by Nasdaq Hearings Panel Dec 11 2023) and its OTCQB relisting as SEVCF did not start until Jul 2 2024; its only reverse split (1-for-75) was implemented Jan 6 2025. So no confirmed Sono Group trading or split explains a 2023-12-27 jump; could not identify who/what actually held or traded under SSM on that date after 6+ distinct searches |

Full citations for every row: `data/processed/extreme_overrides.csv` (rationale column, prefixed `CONFIRMED REVERSE-SPLIT/DATA ARTIFACT`, `CONFIRMED REAL`, or `UNRESOLVED`, each also tagged `35-row residual sweep resolution` (round 1) or `round-2 residual sweep resolution, post-decay-gate-fix` (round 2)).

## Direction analysis: which leg drives the divergence (ex-artifact cut, primary)

Hypothesis (survivorship bias mechanism): dead losers are absent from free data, so the **Lo (loser) legs should look artificially good** in our rebuild relative to French's CRSP-based EW analog, while **Hi (winner) legs should be closer** to French -- meaning our rebuilt UMD should be biased DOWN (Hi-Lo compressed) even though each leg's absolute level is biased UP. Table below uses the ex-artifact cut (the primary cut going forward), restricted to the chosen start month.

| leg | n months | mean ours | mean French (EW analog) | mean spread (ours - French) | corr |
|---|---|---|---|---|---|
| SmallLo | 542 | 1.7164 | 0.7561 | 0.9604 | 0.9255 |
| SmallHi | 542 | 2.0436 | 1.4990 | 0.5446 | 0.9453 |
| BigLo | 542 | 1.1350 | 0.8332 | 0.3018 | 0.9663 |
| BigHi | 542 | 1.3715 | 1.2210 | 0.1505 | 0.9755 |

## Full residual attribution (ex-300% reference cut, restricted window, 542 months)

**Revision note**: the prior version of this report called the ex-extreme-cut's residual mean spread "unexplained." It is not -- it is FULLY ATTRIBUTED below to three named, quantified mechanisms. This decomposition is computed on the ex-300% cut specifically (the cut whose clean -0.1437/month residual made this analysis possible; the new primary ex-artifact cut has its own, different residual -- see the sensitivity table above -- and was not separately decomposed at this level of detail).

**Epistemic status**: this three-part attribution (dot-com -0.0687 / GFC -0.0330 / thin-universe attenuation -0.0440, all below) is IMMUNE to the worst-case-bracket uncertainty described in the Sensitivity section above, BY CONSTRUCTION -- it is computed on the ex-300% cut, which excludes ALL 442 flagged extreme-return ticker-months regardless of how each one is classified (artifact, confirmed real, or still-ambiguous), so it does not depend on the classifier, the overrides, or the worst-case bracket at all.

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
