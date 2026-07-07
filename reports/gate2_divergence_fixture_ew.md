# Gate 2 divergence report: fixture_ew

**MACHINERY TEST, NOT A RESEARCH RESULT.** Built from `data/processed/fixture_panel.csv`: 30 real, currently-listed large-cap US tickers pulled from Yahoo Finance (see `pipeline/fetch_fixture_panel.py`), i.e. maximal survivorship bias by construction (every name here is a long-lived winner still trading today), and the `mktcap` column is a real adjusted-close PRICE reused as a proxy -- not a true market capitalization, since no free anonymous source of historical shares-outstanding was available. This run exists only to prove the construction and comparator code execute end to end and align dates correctly. The statistics below are expected to look nothing like a real momentum factor and should not be interpreted as one.

This is a MEASUREMENT, not a match/no-match gate. Divergence from published French Mom is expected here -- gate 2 exists to characterize and attribute it, not to eliminate it.

## Summary statistics

- Overlapping months: **165** (201209-202605)
- Correlation (reconstructed vs published), full overlap: **0.6624**
- Mean monthly return, reconstructed: **0.5932**
- Mean monthly return, published: **0.2781**
- Tracking error (std of reconstructed - published): **4.2978**
- Mean difference (reconstructed - published): **0.3152**
- Max absolute difference: **17.6486**

## Per-decade table

| decade | n months | mean reconstructed | mean published | corr |
|---|---|---|---|---|
| 2010s | 88 | 0.4461 | 0.1622 | 0.5693 |
| 2020s | 77 | 0.7614 | 0.4105 | 0.7216 |

## Chart

![cumulative return](gate2_divergence_fixture_ew_cumulative_return.png)
