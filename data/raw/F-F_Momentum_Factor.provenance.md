# F-F_Momentum_Factor_CSV.zip

- **Source URL**: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Momentum_Factor_CSV.zip
- **Download date**: 2026-07-06
- **SHA-256 (zip)**: `37baf72ae4eace9715e8746413d0122334c63aa4083fd1c3cf2060fa04e4bd28`
- **Extracted file**: `F-F_Momentum_Factor.csv`
- **Vintage note**: "This file was created using the 202605 CRSP database."

## Contents

Column: `Mom` — the published Fama-French momentum factor. This is the
**ground-truth series for the mechanical-truth gate**.

Definition (from file header): average of returns on two (big and small) value-weight
high-prior-return portfolios minus average of returns on two low-prior-return
portfolios. Prior return measured from month -12 to -2. Portfolios formed monthly on
independent sorts of size (NYSE median) and prior return (NYSE 30th/70th percentiles),
NYSE/AMEX/NASDAQ universe.

## Structural notes

- Lines 1-10: free-text methodology description.
- Line 11: blank.
- Lines 12-13: blank / spacer (two blank lines before the header in this file).
- Line 14: column header row (`,Mom`).
- Lines 15-1207: **monthly** data, `YYYYMM` key. First row `192701`, last row `202605`.
- Line 1208: blank.
- Line 1209: section header `Annual Factors:`.
- Lines 1210-1310: **annual** data, `YYYY` key.
- Line 1311: blank.
- Line 1312: `Copyright 2026 Eugene F. Fama and Kenneth R. French`.
- Only two stacked sections (monthly, annual) — no EW/firm-count sections in this file.

## Date range (monthly section)

192701 to 202605 (1192 months of non-missing data out of 1193 rows in range — see
missing-value note below).

## Units

Returns in **percent**.

## Missing-value codes

`-99.99` and `-999` both occur in the raw file as French's missing-data sentinels
(confirmed present via grep). Downstream parsing MUST treat these as NaN, not as
literal returns.

## Sanity check

Values (excluding missing-code sentinels) range from -52.61 to 18.02 percent across
1927-01 to 2026-05. The -52.61 value is at `193208` (August 1932) — this coincides
with the sharp 1932 Depression-era market rebound/reversal and is a known extreme
month in the momentum series (the "momentum crash" literature discusses 1932-33 and
2009 as the canonical crash episodes), not a data artifact.

**Cross-check performed**: reconstructed Mom_t = 0.5*(SMALL HiPRIOR + BIG HiPRIOR) -
0.5*(SMALL LoPRIOR + BIG LoPRIOR) from `6_Portfolios_ME_Prior_12_2.csv` value-weighted
monthly section and compared to this file's `Mom` column for all 1193 overlapping
months (192701-202605). Max absolute difference: 0.01 (one unit in the last reported
decimal place, i.e. rounding only); mean absolute difference 0.0028. This confirms
the published Mom series is mechanically reconstructable from the 6 portfolios file
as expected.

## Known caveats

- Same revision/CRSP/copyright caveats as F-F_Research_Data_Factors (French revises
  historical data between vintages; derived from CRSP but redistributed as
  aggregates only; copyright Kenneth R. French / Eugene F. Fama).
- This file has an extra blank line (two blank lines, lines 11 and 13) before the
  header compared to F-F_Research_Data_Factors.csv (one blank line) — minor
  structural difference to account for in any generic parser.
