# F-F_Research_Data_Factors_CSV.zip

- **Source URL**: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip
  (library page: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html)
- **Download date**: 2026-07-06
- **SHA-256 (zip)**: `80b88699a18ac408e2456d25b1004e340f3f7f8d41d5b476a0285bc53c6f0436`
- **Extracted file**: `F-F_Research_Data_Factors.csv`
- **Vintage note**: file header states "This file was created using the 202605 CRSP database" (i.e. May 2026 vintage).

## Contents

Columns: `Mkt-RF, SMB, HML, RF` — monthly market excess return, size, value, and
risk-free rate factors.

## Structural notes

- Lines 1-3: free-text description (CRSP vintage note, T-bill rate source note).
- Line 4: blank.
- Line 5: column header row (`,Mkt-RF,SMB,HML,RF`).
- Lines 6-1204: **monthly** data, `YYYYMM` row key. First row `192607`, last row `202605`.
- Line 1205: blank.
- Line 1206: section header ` Annual Factors: January-December `.
- Lines 1207-1306: **annual** data, `YYYY` row key (1926-2025).
- Line 1307: blank.
- Line 1308: `Copyright 2026 Eugene F. Fama and Kenneth R. French`.
- Only two stacked sections in this file (monthly, then annual) — no equal-weighted
  or firm-count/size sections here (those live in the portfolio-sort files).

## Date range (monthly section)

192607 to 202605 (1198 months).

## Units

Returns in **percent** (e.g. `2.89` = 2.89%), to 2 decimal places.

## Missing-value codes

None observed in this file (`-99.99` / `-999` do not appear — market/SMB/HML/RF are
essentially always populated back to 1926).

## Sanity check

Opened with `head`/`sed`/python. Monthly values range from -28.74 to 38.81 (percent)
across the 4 columns, 1926-07 through 2026-05 — plausible for monthly equity/bond
factor returns.

## Known caveats

- Ken French periodically revises historical values as CRSP restates delisting
  returns / corporate actions; a re-download in the future may show small changes
  to old rows, not just new rows appended.
- Underlying data are derived from CRSP (and, for HML/SMB, COMPUSTAT) but
  redistributed here only as aggregated portfolio/factor returns — this project has
  no CRSP/Compustat microdata access.
- Data are copyright Kenneth R. French (and Eugene F. Fama for this file); provided
  for academic use via the Ken French Data Library.
- Risk-free rate series methodology changed over time: Ibbotson Associates 1-month
  T-bill through 202405, ICE BofA US 1-Month Treasury Bill Index from 202406 on
  (per the file's own header note).
