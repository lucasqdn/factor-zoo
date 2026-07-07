# 6_Portfolios_ME_Prior_60_13_CSV.zip

Value-weighted 2x3 (size x prior return[-60,-13]) portfolios — the LT reversal
components.

- **Source URL**: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/6_Portfolios_ME_Prior_60_13_CSV.zip
- **Download date**: 2026-07-06
- **SHA-256 (zip)**: `b0372f7c4c4b0d9598ba8016dec96541a2338f4daf62bb78788c745a56a709bc`
- **Extracted file**: `6_Portfolios_ME_Prior_60_13.csv`
- **Vintage note**: "This file was created by using the 202605 CRSP database."

## Contents

6 portfolios from an independent 2 (size) x 3 (prior return[-60,-13]) sort:
`SMALL LoPRIOR, ME1 PRIOR2, SMALL HiPRIOR, BIG LoPRIOR, ME2 PRIOR2, BIG HiPRIOR`.
Note: PRIOR_RET window here is "-60 to -13", matching
`F-F_LT_Reversal_Factor.csv`'s construction.

## Structural notes — file has SEVEN stacked sections (7102 total lines)

1. Lines 1-6: free-text description (PRIOR_RET is from -60 to -13; missing data
   -99.99/-999).
2. Lines 7-10: blank/spacer.
3. Line 11: ` Average Value Weighted Returns -- Monthly`; line 12: column header.
   **Lines 13-1157: monthly VW data**, `YYYYMM` key, `193101` to `202605`. This is
   the section that reconstructs LT_Rev.
4. Line 1160: ` Average Equal Weighted Returns -- Monthly` (not used).
5. Line 2309: ` Average Value Weighted Returns -- Annual`; line 2408:
   ` Average Equal Weighted Returns -- Annual`.
6. Line 2507: ` Number of Firms in Portfolios`; line 3656: ` Average Firm Size`
   ($ millions); line 4805: ` Equally-Weighted Average of Prior Returns`; line 5954:
   ` Value-Weighted Average of Prior Returns`.
7. Final line (7102): `Copyright 2026 Eugene F. Fama and Kenneth R. French`.

VW-monthly section here starts later (193101 vs 192602/192701 in the other two
portfolio files) because the -60 to -13 formation window requires 5 years of prior
return history — this is expected, matching the later start of
`F-F_LT_Reversal_Factor.csv` (also 193101).

## Date range (VW monthly section)

193101 to 202605 (1145 months).

## Units

Returns in **percent** for VW/EW sections; "Average Firm Size" is in **$ millions**;
"Number of Firms" is a raw count.

## Missing-value codes

`-99.99` / `-999` (header-documented, grep-confirmed present in file body).

## Sanity check

VW monthly returns (excluding missing sentinels) range from -41.26 (`193109`) to
95.04 (`193305`) percent across the 6 columns, 1931-01 to 2026-05. Extremes cluster
in the 1931-33 Depression era (Sept 1931 UK gold-standard-exit crash; 1932-33 market
rebound) — consistent with known historical volatility, not a parsing error. Row-level
spot check also found `193207` with values in the +40s-to-+60s range (e.g. 60.39 for
BIG LoPRIOR), same episode.

**Not** cross-checked against `F-F_LT_Reversal_Factor.csv` numerically by this agent
(only the Mom / ME_Prior_12_2 pair was spot-checked, per task scope) — recommend the
pipeline stage perform the same reconstruction test
(`LT_Rev_t = 0.5*(SMALL LoPRIOR+BIG LoPRIOR) - 0.5*(SMALL HiPRIOR+BIG HiPRIOR)`)
before relying on it as a gate.

## Known caveats

- Same revision/CRSP/copyright caveats as the other French files.
- Same "must locate section by header text, not fixed offset" caveat as the other
  two 6-portfolio files.
