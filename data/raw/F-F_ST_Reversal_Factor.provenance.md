# F-F_ST_Reversal_Factor_CSV.zip

- **Source URL**: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_ST_Reversal_Factor_CSV.zip
- **Download date**: 2026-07-06
- **SHA-256 (zip)**: `e0fc1859c8b7e56ac17d06239de231fb33d28c8537b3f59fa378d4d704110e21`
- **Extracted file**: `F-F_ST_Reversal_Factor.csv`
- **Vintage note**: "This file was created using the 202605 CRSP database."

## Contents

Column: `ST_Rev` — published short-term reversal factor.

Definition (from file header): average of returns on two (big and small) value-weight
**low**-prior-return portfolios minus average of returns on two **high**-prior-return
portfolios (note: sign convention is reversed vs. Mom — reversal is Low minus High).
Prior return here is the **most recent month's return** (i.e. -1,-1 window). Same
size/prior-return independent-sort construction as momentum, NYSE/AMEX/NASDAQ
universe.

## Structural notes

- Lines 1-10: free-text methodology description.
- Line 11: blank; lines 12-13: blank/spacer (two blank lines before header, same
  pattern as the Momentum file).
- Line 14: column header row (`,ST_Rev`).
- Lines 15-1218: **monthly** data, `YYYYMM` key. First row `192602`, last row `202605`.
- Line 1219: blank.
- Line 1220: section header `Annual Factors:`.
- Lines 1221-1321: **annual** data, `YYYY` key.
- Line 1322: blank.
- Line 1323: `Copyright 2026 Eugene F. Fama and Kenneth R. French`.

## Date range (monthly section)

192602 to 202605 (1204 rows in range).

## Units

Returns in **percent**.

## Missing-value codes

`-99.99` and `-999` both occur in the raw file (grep-confirmed) — treat as NaN
downstream.

## Sanity check

Non-missing monthly values range from -19.69 to 23.80 percent, 1926-02 to 2026-05 —
within the expected range for a monthly reversal factor; no anomalous outliers
observed (unlike Momentum/LT-Rev, this series did not show a >|40|% month in a spot
scan of the 1932 rebound period).

## Known caveats

- Component portfolios for this factor (`6_Portfolios_ME_Prior_1_0_CSV.zip`) were
  also downloaded in this batch and can be used to mechanically reconstruct ST_Rev
  as 0.5*(SMALL LoPRIOR+BIG LoPRIOR) - 0.5*(SMALL HiPRIOR+BIG HiPRIOR) — note the
  sign flip relative to Mom's construction. This reconstruction was NOT performed by
  this agent (only Mom was spot-checked per the acquisition task); do this check in
  the parsing/pipeline stage.
- Same revision/CRSP/copyright caveats as the other French files: historical
  revisions between vintages, CRSP-derived aggregates only, copyright Kenneth R.
  French / Eugene F. Fama.
