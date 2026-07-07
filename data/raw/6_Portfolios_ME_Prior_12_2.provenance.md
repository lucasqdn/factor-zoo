# 6_Portfolios_ME_Prior_12_2_CSV.zip

**This is the most important file for the mechanical-truth gate**: it holds the
value-weighted 2x3 (size x prior return[-12,-2]) portfolios that Mom is built from.

- **Source URL**: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/6_Portfolios_ME_Prior_12_2_CSV.zip
- **Download date**: 2026-07-06
- **SHA-256 (zip)**: `486c246aef32e8656588092fbb5560406258cb2f2d9d22c5db03708fa93028bf`
- **Extracted file**: `6_Portfolios_ME_Prior_12_2.csv`
- **Vintage note**: "This file was created by using the 202605 CRSP database."

## Contents

6 portfolios from an independent 2 (size) x 3 (prior return[-12,-2]) sort:
`SMALL LoPRIOR, ME1 PRIOR2, SMALL HiPRIOR, BIG LoPRIOR, ME2 PRIOR2, BIG HiPRIOR`.
`ME1/ME2 PRIOR2` are the middle prior-return tercile (not used in Mom itself).

## Structural notes — file has SEVEN stacked sections (7398 total lines)

1. Lines 1-6: free-text description ("...2 ME portfolios and 3 prior return
   portfolios... PRIOR_RET is from -12 to -2... Missing data are indicated by
   -99.99 or -999.").
2. Lines 7-10: blank/spacer lines.
3. Line 11: section header ` Average Value Weighted Returns -- Monthly`.
   Line 12: column header. **Lines 13-1204: monthly VW data**, `YYYYMM` key,
   `192701` to `202605`. This is the section used to reconstruct Mom.
4. Line 1208: ` Average Equal Weighted Returns -- Monthly`. Lines 1210-2402: monthly
   EW data (not used by this project).
5. Line 2405: ` Average Value Weighted Returns -- Annual`; line 2508:
   ` Average Equal Weighted Returns -- Annual`.
6. Line 2611: ` Number of Firms in Portfolios`; line 3808: ` Average Firm Size` (in
   $ millions, not a return); line 5005: ` Equally-Weighted Average of Prior
   Returns`; line 6202: ` Value-Weighted Average of Prior Returns` (this last pair
   was missed by an initial grep pass that didn't match the hyphenated heading —
   confirmed present on a second pass).
7. Final line (7398): `Copyright 2026 Eugene F. Fama and Kenneth R. French`.

Only the "Average Value Weighted Returns -- Monthly" section (lines 11-1204) is
needed for reconstructing Mom; the rest is present in the raw file but out of scope
for this acquisition task.

## Date range (VW monthly section)

192701 to 202605 (1192 months).

## Units

Returns in **percent** for the VW/EW sections. The "Average Firm Size" section is in
**$ millions**, and "Number of Firms" is a raw count — neither is a percent return;
do not treat those sections as returns downstream.

## Missing-value codes

`-99.99` / `-999` (file header states this explicitly; both codes grep-confirmed
present in the file body).

## Sanity check

VW monthly returns (excluding missing sentinels) range from -39.26 to 93.88 percent
across the 6 columns, 1927-01 to 2026-05. The 93.88 max is at `193208`
(SMALL HiPRIOR, August 1932) — the well-known 1932 Depression-market-bottom rebound;
several other >|40|% cells cluster in July-Aug 1932 (row 79-80). Not a parsing
error — plausible for a small-cap, high-prior-return VW portfolio in that specific
historical month.

**Mechanical-truth cross-check performed**: reconstructed
`Mom_t = 0.5*(SMALL HiPRIOR + BIG HiPRIOR) - 0.5*(SMALL LoPRIOR + BIG LoPRIOR)` from
this file's VW-monthly section and compared to `F-F_Momentum_Factor.csv`'s `Mom`
column for all 1193 overlapping months. Max absolute difference 0.01 (rounding only),
mean absolute difference 0.0028 — confirms Mom is reconstructable from this file as
expected by the pipeline design.

## Known caveats

- Same revision/CRSP/copyright caveats as other French files.
- This file (like the other two 6-portfolio files) has 5 stacked sections vs. 2 in
  the single-factor files — any generic CSV loader written for the factor files will
  NOT work unmodified on these; the pipeline must locate the correct section header
  string rather than assume a fixed line offset, since offsets differ across the
  three 6-portfolio files (12_2 vs 1_0 vs 60_13 have different monthly-section
  lengths).
