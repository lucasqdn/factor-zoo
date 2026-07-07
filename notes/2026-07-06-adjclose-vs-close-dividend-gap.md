Using raw `Close` instead of `Adj Close` for momentum returns understates true returns by the dividend yield and fakes a price crash at every stock split — independently re-measured on KO: 82.8% vs 149.8% cumulative over 10 years, a 3.37 percentage-point/year CAGR gap.

## What was checked, and independently re-verified (not just trusted from the data agent's note)

`data/raw/underlying/prices/US/<TICKER>.csv` carries both `Close` (raw, unadjusted
traded price) and `Adj Close` (Yahoo's split-AND-dividend-adjusted total-return
proxy). The data agent's `FORMAT.md`/`provenance.md` claimed a specific measured
gap for Coca-Cola (`KO`) over 2016-07-08 to 2026-07-06. I recomputed it myself
directly from `KO.csv` rather than taking the claim on faith:

```
Close-only cumulative return:  82.81%   (CAGR 6.22%/yr)
Adj Close cumulative return:  149.79%   (CAGR 9.59%/yr)
CAGR gap:                       3.37 percentage points / year
```

This matches the data agent's claimed 82.8% / 149.8% / 3.37pp exactly. KO's
historical dividend yield has hovered around 3%/yr for this period, so the gap
is the right order of magnitude for a mature, high-yield dividend payer -- this
is not a data artifact, it is dividends compounding.

## Why this matters for momentum specifically, not just "total return is bigger"

Two separate, compounding failure modes if raw `Close` were used instead of
`Adj Close` for `factors/momentum_underlying.py`'s return series:

1. **Systematic understatement of return level for dividend payers.** A 3.37pp/yr
   gap for one large-cap dividend stock is not a rounding error -- across a
   universe with many payers, using `Close` would systematically understate
   returns for higher-yield names relative to non-payers (growth stocks, which
   pay little or no dividend), which would distort BOTH the size sort (dividend
   payers tend to be larger, more mature companies) and the momentum sort itself
   (a stock's measured "prior return" would be biased down specifically because
   it paid a dividend, which has nothing to do with its price momentum).
2. **Fake crashes at every stock split.** `Close` is not split-adjusted. A 4-for-1
   split shows up in raw `Close` as an overnight ~75% price drop that never
   happened to a shareholder's actual position value. Feeding that into a monthly
   return series would inject an extreme, entirely fictitious return into
   whatever month contains the split date -- which is exactly the kind of
   corrupting outlier this project already had to build extreme-return
   counting/logging for for OTHER reasons (see `pipeline/underlying.py`'s
   `EXTREME_RET_THRESHOLD` handling) -- using `Close` would manufacture more of
   exactly that problem, self-inflicted rather than a genuine data-quality issue.

`pipeline/underlying.py` uses `Adj Close` exclusively for return computation
(`_ticker_monthly`'s `monthly_adj = valid_adj.groupby("yyyymm")["Adj Close"].last()`)
and only touches raw `Close` for the `dollar_volume` proxy, where the ask is
specifically for actual dollars traded that day (see the module docstring for
why `Adj Close` would be wrong there too, for the opposite reason: it would not
equal the real historical traded price).

## The general lesson

When a data source offers both a raw price and a total-return-adjusted price,
default to the adjusted series for ANY return computation, and verify -- don't
assume -- that "adjusted" in that source's specific vocabulary means what you
need (here: split AND dividend, confirmed in `FORMAT.md` and re-verified above,
not just split-only, which some other data adjustments-conventions use as the
default and would still misstate total returns for dividend payers).
