# F-F_LT_Reversal_Factor_CSV.zip

- **Source URL**: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_LT_Reversal_Factor_CSV.zip
- **Download date**: 2026-07-06
- **SHA-256 (zip)**: `e2d061587e14eb24040515f4d35d0fb75b7e407e0d6063080911ba54acc7ac8a`
- **Extracted file**: `F-F_LT_Reversal_Factor.csv`
- **Vintage note**: "This file was created using the 202605 CRSP database."

## Contents

Column: `LT_Rev` — published long-term reversal factor.

Definition (from file header, note: the file's own prose mislabels it "a momentum
factor" in its first descriptive sentence, but the formula sentence correctly
describes reversal): average of returns on two (big and small) value-weight
**low**-prior-return portfolios minus average of returns on two **high**-prior-return
portfolios. Prior return measured from month -60 to -13 (i.e. long-horizon reversal
window). Same independent-sort construction, NYSE/AMEX/NASDAQ universe.

## Structural notes

- Lines 1-10: free-text methodology description (see mislabeling note above).
- Line 11: blank; lines 12-13: blank/spacer.
- Line 14: column header row (`,LT_Rev`).
- Lines 15-1159: **monthly** data, `YYYYMM` key. First row `193101`, last row `202605`.
- Line 1160: blank.
- Line 1161: section header `Annual Factors:`.
- Lines 1162-1258: **annual** data, `YYYY` key.
- Line 1259: blank.
- Line 1260: `Copyright 2026 Eugene F. Fama and Kenneth R. French`.

## Date range (monthly section)

193101 to 202605 (1145 rows in range; series starts later than Mom/ST_Rev because
the -60 to -13 month prior-return window needs 5 years of history before the first
portfolio can be formed).

## Units

Returns in **percent**.

## Missing-value codes

`-99.99` and `-999` both occur in the raw file (grep-confirmed) — treat as NaN
downstream.

## Sanity check

Non-missing monthly values range from -13.04 to 37.16 percent, 1931-01 to 2026-05.
The 37.16 high (and other >|30|% months in a broader scan of the underlying
`6_Portfolios_ME_Prior_60_13.csv` portfolios) cluster around July-Sept 1932, the
well-documented Depression-era market-bottom rebound — plausible historical
volatility, not a parsing error.

## Known caveats

- Component portfolios (`6_Portfolios_ME_Prior_60_13_CSV.zip`) were also downloaded
  and can mechanically reconstruct LT_Rev the same way as ST_Rev (Low minus High
  average). Not reconstructed by this agent — reserved for the pipeline/parsing
  stage per task scope.
- File's own prose header calls this "a momentum factor" in its opening sentence,
  which is a copy-paste artifact from French's momentum file template; the
  subsequent sentence and the column name `LT_Rev` correctly identify it as a
  reversal factor (low minus high). Flagging so downstream code doesn't key off the
  first line of the description.
- Same revision/CRSP/copyright caveats as the other French files.
