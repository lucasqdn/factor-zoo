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

**Classification result: 111 of 442 flagged ticker-months (25.1%) classified ARTIFACT; 331 (74.9%) classified REAL and kept IN the panel.** By reason:

  - `no_artifact_signature_matched`: 312
  - `single_day_jump_no_adequate_split_record`: 70
  - `manual_override`: 37
  - `stale_zero_volume_prior_month`: 22
  - `adjustment_factor_artifact`: 1

Manual overrides applied (see `data/processed/extreme_overrides.csv` for full rationale/evidence):
  - `ATLX 202101` -> real
  - `SMX 202511` -> artifact
  - `SSM 202312` -> real
  - `NVR 199310` -> artifact
  - `DFNS 202412` -> real
  - `DRIO 201911` -> artifact
  - `WBX 202507` -> artifact
  - `ASTC 202605` -> real
  - `HAO 202501` -> artifact
  - `DFDV 202504` -> real
  - `VNDA 200905` -> real
  - `TRON 202506` -> real
  - `PSHG 202011` -> artifact
  - `SSII 202409` -> real
  - `SPRB 202510` -> real
  - `ASST 202505` -> real
  - `UBXG 202411` -> artifact
  - `JL 202412` -> artifact
  - `DKI 202605` -> artifact
  - `GMM 202411` -> artifact
  - `SXTC 202205` -> artifact
  - `SLXN 202411` -> artifact
  - `NGNE 201508` -> real
  - `ABTS 202503` -> artifact
  - `NYC 202301` -> artifact
  - `IGC 201902` -> real
  - `OMH 202503` -> artifact
  - `NXTT 202505` -> real
  - `OPAD 202606` -> artifact
  - `ENLT 202302` -> artifact
  - `MLGO 202503` -> real
  - `EVTV 202601` -> real
  - `PROK 202507` -> real
  - `WLDS 202509` -> real
  - `AUC 202108` -> artifact
  - `BGI 201607` -> real
  - `MTC 202511` -> real

| cut | n excluded | corr | mean spread (ours - French) | tracking error | max abs diff |
|---|---|---|---|---|---|
| raw (no exclusion) | 0 | 0.0432 | -3.3162 | 62.1803 | 1444.2138 |
| **ex-artifact (primary cut)** | 111 | 0.9140 | -0.2905 | 1.7530 | 13.5801 |
| ex-300% (superseded, kept for reference) | 442 | 0.9273 | -0.1437 | 1.5883 | 8.7333 |
| ex-artifact + unresolved excluded (bracket, worst case) | 114 | 0.9141 | -0.2820 | 1.7519 | 13.5801 |

**Bracket check**: excluding the 3 genuinely-unresolved rows on top of the 111 confirmed artifacts moves correlation by +0.0001 and mean spread by +0.0085 relative to the primary cut -- small; the headline result is NOT materially sensitive to however the unresolved rows would break.

**Rewritten conclusion**: the correlation recovery is driven by a SMALL, PROVABLE subset of artifacts (the ex-artifact cut excludes well under half of the 442 flagged rows, not all of them, and still recovers most of the ex-300% cut's correlation gain). The remaining extreme returns kept in the ex-artifact cut are REAL small-cap economics -- amplified by our THIN CELLS (one genuine +400% month moves our sparse SmallLo cell, which might hold a few dozen names some months, far more than it moves French's cell of thousands of stocks). That residual noise is tracking error from coverage thinness, not contamination, and should not be filtered away.

## Residual ambiguity: resolved via external corporate-action evidence

The 35 rows that remained ambiguous after all three automatic signatures (a price shape no price-only test can resolve without external data) were each individually researched: WebSearch for a reverse split around the jump date, cross-checked against the ticker-reuse trap (the company holding a ticker TODAY is not always who held it on the historical date -- confirmed cases below). Every row required a citation; none were guessed.

**Result: N=16 confirmed corporate-action artifacts (reclassified), M=16 confirmed real moves with cause recorded, K=3 genuinely unresolved (tagged, left real, included in the bracket cut above).**

### N: confirmed artifacts (now excluded from the primary cut)

| ticker | yyyymm | evidence |
|---|---|---|
| ABTS | 202503 | 1-for-15 reverse split effective Mon 2025-03-10, exact jump date match; 0.252x15=3.78 vs post 3.732 |
| AUC | 202108 | ATIF Holdings Limited (Nasdaq: AUC) Board approved a 5-for-1 reverse stock split on 2021-08-12 to regain Nasdaq minimum-bid-price compliance; split-adjusted trading began 2021-08-30 -- the exact jump date, and the ~6.1x price ratio is close to the 5x split ratio (rest attributable to normal price action) |
| DKI | 202605 | DarkIris Inc 1-for-16 reverse stock split effective 2026-05-11, exact jump date match; observed ratio 5.61/0.336=16.7x vs announced 16x |
| DRIO | 201911 | DarioHealth Corp 1-for-20 reverse stock split effective 2019-11-18, exact jump date match; observed ratio 86.00/4.14=20.8x vs announced 20x |
| ENLT | 202302 | Enlight Renewable Energy began trading on Nasdaq 2023-02-10 after US IPO priced at $18.00/share; post-jump price $17.75 matches IPO almost exactly, while pre-jump $2.60 is a stale/non-comparable pre-listing data point -- this is a listing-discontinuity data splice in Yahoo's series, not a genuine 6.8x return or a real reverse split |
| GMM | 202411 | Global Mofy AI Ltd 1-for-15 reverse stock split effective 2024-11-26, exact jump date match; observed ratio 179.50/11.45=15.7x vs announced 15x |
| HAO | 202501 | Haoxi Health Technology Ltd 1-for-25 reverse share split effective 2025-01-27, exact jump date match; observed ratio 321.28/13.184=24.4x vs announced 25x |
| JL | 202412 | Confirmed 1-for-10 reverse stock split effective Dec 9 2024, trading on split-adjusted basis from Dec 10 2024 (jump date); price ratio 9.87x matches 10x split |
| NYC | 202301 | Ticker-reuse note: NYC was New York City REIT Inc (REIT terminating REIT status), not todays American Strategic Investment Co in name only (same entity, renamed later). Confirmed 1-for-8 reverse stock split effective 5pm Jan 11 2023, post-split trading began Jan 12 2023 (jump date); ratio 9.16x close to nominal 8x |
| OMH | 202503 | Confirmed 1-for-10 reverse stock split effective March 10 2025 (jump date), shares reduced from ~24M to ~2.4M; price ratio 9.78x matches 10x split |
| OPAD | 202606 | Offerpad enacted confirmed 1-for-10 reverse split effective June 8 2026 (trading resumed split-adjusted June 9); June5 close was 0.617 unadjusted vs prior close 0.740, and 0.617x10=6.17 exactly matches the panel post-jump price, indicating a split-adjustment backfill anomaly rather than a real move on June5 |
| PSHG | 202011 | 1-for-10 reverse split effective 2020-11-02, exact jump date match; 6.45x10=64.5 vs post 63.75 |
| SLXN | 202411 | Confirmed 1-for-9 reverse share split effective after close Nov 27 2024, trading post-split from Nov 29 2024 (jump date); price ratio 9.79x matches 9x split |
| SMX | 202511 | Confirmed reverse split: SMX effected an 8:1 reverse stock split, trading on an adjusted basis beginning exactly 2025-11-18 (the jump date), reducing shares outstanding from 8,404,581 to 1,050,572. This was one of three reverse splits SMX executed in 2025 (Aug 7, Oct 23, Nov 18) to prop up share price and avoid delisting. Yahoo's raw price series was evidently not split-adjusted, producing the apparent jump. |
| SXTC | 202205 | China SXT Pharmaceuticals Inc 1-for-20 reverse share split, trading split-adjusted from 2022-05-19, exact jump date match; observed ratio 7125/423.75=16.8x vs announced 20x |
| UBXG | 202411 | 1-for-16 reverse split effective 2024-11-27, exact jump date match; 29.7M to ~1.9M shares |

### M: confirmed real moves (cause recorded, stay in every cut)

| ticker | yyyymm | evidence |
|---|---|---|
| ASST | 202505 | Asset Entities Inc (ticker ASST at the time, renamed Strive Inc. after the merger closed) announced a definitive merger agreement with Strive Asset Management on 2025-05-07 to form a public Bitcoin Treasury company; shares spiked on the announcement day. ASST later did a 1-for-20 reverse split but not until Feb 2026 |
| ASTC | 202605 | Shares surged from $2.47 to $13.81 on 2026-05-27 after 1st Detect subsidiary won EU/ECAC G1 aviation-security certification for its TRACER 1000 and Astrotech announced a strategic pivot toward lunar resource development; no reverse split (last one was 1-for-30 in Nov 2022) |
| DFDV | 202504 | Ticker-reuse/rename trap: on 2025-04-07 the company traded as Janover Inc (JNVR); DFDV symbol only began trading May 5 2025 (Yahoo backfilled old JNVR prices under DFDV). No split occurred near this date (prior reverse split was 1-for-8 effective Dec 30 2024; later forward 7-for-1 split effective ~May 21 2025). Jump matches real news: board approved new Solana crypto-treasury policy Apr 4 2025, and company announced 42M raise for Solana treasury strategy on Apr 7 2025 (jump date), causing genuine price surge |
| DFNS | 202412 | NUKK (T3 Defense predecessor) surged 653-930pct on Dec 17 2024 after announcing 26M dollar acquisition of majority stake in Star 26 Capital/RIMON an Iron Dome supplier for Israel; not near the Oct 24 2024 1-for-8 reverse split date |
| EVTV | 202601 | Envirotech Vehicles shares surged (>100%) on 2026-01-12 after announcing a non-binding LOI to acquire AZIO AI (~$480M deal) tied to a large GPU order and ~$107M projected revenue, pivoting the company toward AI infrastructure. The company's only reverse split (1-for-10) was effective Aug 6 2025, unrelated to this January 2026 move |
| IGC | 201902 | Real move, not a split. On 2019-02-20 an NYSE American review panel unanimously set aside the Exchange's prior Oct 29 2018 decision to delist India Globalization Capital's common stock, a major short-squeeze catalyst two days before the 2019-02-22 jump; this coincided with a broader Jan-Feb 2019 cannabis/marijuana stock rally and IGC's own touted CBD/Hyalolex product news (claims later found misleading, subject of a Dec 2020 SEC settled enforcement action against IGC and its CEO). Only reverse split found in company history was 1-for-10 in April 2013, unrelated to Feb 2019. |
| MLGO | 202503 | MicroAlgo shares jumped roughly 321-455% intraday on 2025-03-24 after announcing a plan to settle a $20M convertible bond via new share issuance at $0.80/share plus quantum-algorithm (Grover search) news; retail called it a short squeeze. No reverse split occurred on this date (splits were 20-for-1 effective ~Dec 11 2024 and 30-for-1 effective Jul 18 2025) |
| MTC | 202511 | MMTec short squeeze: stock rocketed over 600pct on Nov5 2025 (0.31 to 3.89 across two sessions) on no material news, triggered by an Oct27 2025 Nasdaq delisting determination (ineligible for cure period since it already did a 1-for-8 split in Dec 2024); reversed -44.8pct the next day |
| NGNE | 201508 | Ticker-reuse trap confirmed: SEC CIK 0001404644 (todays Neurogene Inc./NGNE) was named Aquinox Pharmaceuticals Inc. (ticker AQXP) in 2015, later Neoleukin Therapeutics (NLTX) in 2020, then renamed Neurogene/NGNE via reverse merger in Dec 2023 -- same legal entity/CIK carried through all renames. On 2015-08-06 Aquinox announced positive Phase 2 LEADERSHIP trial results for AQX-1125 in bladder pain syndrome; stock (low float) spiked 279.82% by 2015-08-10 to $39.51, consistent with the $35.80 to $208.40 panel jump -- a genuine trial-news-driven spike, not a reverse split |
| NXTT | 202505 | NXTT surged 706pct to 2.50 on May 9 2025 (pre-split terms) after disclosing 5833 BTC holdings worth 481.7M; panel prices 62 to 472 are the same move retroactively rescaled by the later 200-for-1 reverse split (effective Sept16 2025, 2.50x200=500 approx 472); confirmed real news-driven move, not a dating artifact of that split |
| PROK | 202507 | ProKidney Corp (Nasdaq: PROK) reported Phase 2 REGEN-007 trial results on 2025-07-08 showing its rilparencel therapy stabilized kidney function in CKD patients; stock skyrocketed over 500-600% on the news, from ~$0.61 to $3.73, genuine trial-driven rally not a split |
| SPRB | 202510 | FDA Breakthrough Therapy Designation for TA-ERT (Sanfilippo Syndrome MPS IIIB) announced 2025-10-06, stock surged >1300pct intraday from under 10 to ~130-240 with repeated trading halts |
| SSII | 202409 | Dr Fredric Moll (Intuitive Surgical founder, father of surgical robotics) appointed Vice Chairman announced 2024-09-10; his Form 4 shows he bought shares at exactly 3.99 confirming real traded price, no split found in any 2024 filing (only prior 2023 1-for-10 split) |
| TRON | 202506 | SRM Entertainment (Nasdaq: SRM, later renamed Tron Inc./ticker TRON) announced a $100M PIPE and pivot to a TRON (TRX) treasury strategy on 2025-06-16, with advisor Justin Sun (TRON founder) joining; stock rose from $1.45 (6/13) to $10.84 intraday, closing $9.19 on 6/16, a genuine 533% news-driven rally, not a split. Yahoo appears to have relabeled the historical SRM series under the new TRON ticker |
| VNDA | 200905 | FDA approved Vanda's schizophrenia drug Fanapt on May6 2009; shares surged nearly tenfold from 1.08 to 10.00 on the news, matching the panel jump to 7.84 on May7 2009 (next trading day); Vanda has held the VNDA ticker continuously since its 2006 IPO so no ticker-reuse issue |
| WLDS | 202509 | Real move: WLDS surged on a US patent grant for gesture/voice-controlled interface tech plus a $4M direct offering announced ~Sept 9-10 2025, combined with a very low float (~840K shares) triggering a short squeeze; stock jumped 64.67% intraday Thu Sept 11 and continued climbing to a 52-week high near $45, consistent with the $46.62 post-jump price. No reverse split occurred around this date (splits were Oct 2024 1-for-20, Mar 2025 1-for-4, next not until 2026). |

### K: genuinely unresolved (tagged, stay real, included only in the bracket cut)

| ticker | yyyymm | evidence |
|---|---|---|
| ATLX | 202101 | Ticker ATLX did not exist in Jan 2021 (Nasdaq listing began Jan 2023); company was then Brazil Minerals Inc (BMIX, OTC), same CIK 1540684, renamed Atlas Lithium Oct 2022. Only reverse split found was 1-for-500 in Jan 2017, not near this date. No news/8-K found for BMIX around 2021-01-25 explaining a 5.4x jump; only CEO comp restructuring 8-K filed 2021-01-07 (unrelated, non-cash salary swapped for options). |
| BGI | 201607 | Confirmed same company then as now (Birks Group Inc, jeweler; renamed from Birks & Mayors Inc in Sept 2013, so no ticker-reuse issue). Stock split history shows zero splits ever for BGI (per macrotrends), ruling out a reverse split as the cause. No specific news, 8-K/6-K, financing, M&A, or corporate action found around 2016-07-05 across 8+ distinct queries. All-time low of $0.19 was set Mar 2 2016, consistent with a thinly-traded AMEX micro-cap; jump may be an illiquid single-print anomaly but no source confirms this. |
| SSM | 202312 | Ticker-reuse trap: SSM was NOT Sono Group N.V.'s ticker in Dec 2023 - it only became Sono's ticker at its Sept 5 2025 Nasdaq uplisting. In Dec 2023 Sono's old Nasdaq ticker SEV was suspended from trading (since Jul 21 2023, delisting finalized by Nasdaq Hearings Panel Dec 11 2023) and its OTCQB relisting as SEVCF did not start until Jul 2 2024; its only reverse split (1-for-75) was implemented Jan 6 2025. So no confirmed Sono Group trading or split explains a 2023-12-27 jump; could not identify who/what actually held or traded under SSM on that date after 6+ distinct searches |

Full citations for every row: `data/processed/extreme_overrides.csv` (rationale column, prefixed `CONFIRMED REVERSE-SPLIT/DATA ARTIFACT`, `CONFIRMED REAL`, or `UNRESOLVED`).

## Direction analysis: which leg drives the divergence (ex-artifact cut, primary)

Hypothesis (survivorship bias mechanism): dead losers are absent from free data, so the **Lo (loser) legs should look artificially good** in our rebuild relative to French's CRSP-based EW analog, while **Hi (winner) legs should be closer** to French -- meaning our rebuilt UMD should be biased DOWN (Hi-Lo compressed) even though each leg's absolute level is biased UP. Table below uses the ex-artifact cut (the primary cut going forward), restricted to the chosen start month.

| leg | n months | mean ours | mean French (EW analog) | mean spread (ours - French) | corr |
|---|---|---|---|---|---|
| SmallLo | 542 | 1.7294 | 0.7561 | 0.9733 | 0.9255 |
| SmallHi | 542 | 2.0416 | 1.4990 | 0.5426 | 0.9453 |
| BigLo | 542 | 1.1341 | 0.8332 | 0.3009 | 0.9663 |
| BigHi | 542 | 1.3715 | 1.2210 | 0.1506 | 0.9755 |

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
