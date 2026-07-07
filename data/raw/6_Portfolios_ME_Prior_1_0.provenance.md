# 6_Portfolios_ME_Prior_1_0_CSV.zip

Value-weighted 2x3 (size x prior return[-1,-1]) portfolios — the ST reversal
components.

- **Source URL**: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/6_Portfolios_ME_Prior_1_0_CSV.zip
- **Download date**: 2026-07-06
- **SHA-256 (zip)**: `0a8f8e882a142434c923dbeef86f4a27ed2b53fd703360d5aa8cfa8547eeafc8`
- **Extracted file**: `6_Portfolios_ME_Prior_1_0.csv`
- **Vintage note**: "This file was created using the 202605 CRSP database."

## Contents

6 portfolios from an independent 2 (size) x 3 (prior return[-1,-1]) sort:
`SMALL LoPRIOR, ME1 PRIOR2, SMALL HiPRIOR, BIG LoPRIOR, ME2 PRIOR2, BIG HiPRIOR`.
Note: PRIOR_RET window here is "-1 to -1" (most recent month's return), matching
`F-F_ST_Reversal_Factor.csv`'s construction.

## Structural notes — file has SEVEN stacked sections (7464 total lines)

1. Lines 1-6: free-text description (PRIOR_RET is from -1 to -1; missing data
   -99.99/-999).
2. Lines 7-10: blank/spacer.
3. Line 11: ` Average Value Weighted Returns -- Monthly`; line 12: column header.
   **Lines 13-1216: monthly VW data**, `YYYYMM` key, `192602` to `202605`. This is
   the section that reconstructs ST_Rev.
4. Line 1219: ` Average Equal Weighted Returns -- Monthly` (not used).
5. Line 2427: ` Average Value Weighted Returns -- Annual`; line 2530:
   ` Average Equal Weighted Returns -- Annual`.
6. Line 2633: ` Number of Firms in Portfolios`; line 3841: ` Average Firm Size`
   ($ millions); line 5049: ` Equally-Weighted Average of Prior Returns`; line 6257:
   ` Value-Weighted Average of Prior Returns`.
7. Final line (7463/7464): `Copyright 2026 Eugene F. Fama and Kenneth R. French`.

Section offsets differ from the other two 6-portfolio files (e.g. VW-monthly here
ends at line 1216 vs. 1204 for ME_Prior_12_2 and 1156 for ME_Prior_60_13) because
the prior-return formation window changes how many months of history are needed
before the first portfolio can be formed — do not hardcode a shared line offset
across the three files.

## Date range (VW monthly section)

192602 to 202605 (1204 months).

## Units

Returns in **percent** for VW/EW sections; "Average Firm Size" is in **$ millions**;
"Number of Firms" is a raw count.

## Missing-value codes

`-99.99` / `-999` (header-documented, grep-confirmed present in file body).

## Sanity check

VW monthly returns (excluding missing sentinels) range from -35.61 (`193803`) to
80.79 (`193305`) percent across the 6 columns, 1926-02 to 2026-05. The 80.79 extreme
sits in the same 1932-33 Depression-market-rebound window flagged in the other
portfolio files (May 1933 here vs. Jul/Aug 1932 in ME_Prior_12_2/ME_Prior_60_13) —
consistent historical volatility cluster, not a parsing artifact.

**Not** cross-checked against `F-F_ST_Reversal_Factor.csv` numerically by this agent
(only the Mom / ME_Prior_12_2 pair was spot-checked, per task scope) — recommend the
pipeline stage perform the same reconstruction test
(`ST_Rev_t = 0.5*(SMALL LoPRIOR+BIG LoPRIOR) - 0.5*(SMALL HiPRIOR+BIG HiPRIOR)`)
before relying on it as a gate.

## Known caveats

- Same revision/CRSP/copyright caveats as the other French files.
- Same "must locate section by header text, not fixed offset" caveat as the other
  two 6-portfolio files.
