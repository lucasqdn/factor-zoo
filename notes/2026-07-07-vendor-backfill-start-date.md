200 unrelated tickers — including Berkshire Hathaway, ADP, and AMD — share the exact same "first trading date" in the raw data, which is a Yahoo/vendor backfill cutoff, not a real listing date, and it silently drove the exact start month chosen for gate 2's comparison window.

## What was found

`data/raw/underlying/fetch_log.csv` records a `first_date` for every successfully
fetched ticker. Checking the distribution of that column directly:

```
first_date       count
1980-03-17         200
1973-02-21          70
1962-01-02          26
1973-05-03          22
2021-01-08          20
```

**200 of the panel's 5,009 tickers share the literal date `1980-03-17`**,
including `BRK.A` (Berkshire Hathaway), `ADP` (Automatic Data Processing), and
`AMD` (Advanced Micro Devices) -- three completely unrelated companies, at
wildly different points in their real corporate histories by 1980, with no
plausible shared reason to have all started trading on that exact day. (The
other clusters -- 70 tickers at `1973-02-21`, 26 at `1962-01-02`, etc -- are the
same phenomenon at smaller scale and were not individually re-verified here, but
the shape of the distribution, several large exact-date clusters instead of a
smooth spread, is itself the tell.)

This is a **vendor/Yahoo backfill artifact**: whatever batch process populated
Yahoo's historical data for these symbols evidently backfills from a fixed
cutoff date for a whole cohort of tickers at once, rather than each ticker
having its true, individually-verified IPO/listing date as its first record.

## Why this matters here, concretely: it silently set the comparison start month

`checks/gate2_divergence.py` chooses its comparison start month by a coverage
rule: the first month our momentum construction's eligible-stock count reaches
>= 300 (see `MIN_ELIGIBLE_FOR_START`). The eligible count jumps abruptly from
173 to 383 stocks in a single month, `198104` -- not a gradual climb.

The mechanism is now confirmed: a stock needs 12 months of prior-return history
before `factors/momentum_underlying.py`'s signal window is complete. If 200
tickers all share a fabricated "first trading day" of 1980-03-17, they all
become return-history-eligible in the same subsequent month too -- and 1980-03
plus roughly 13 months (12 months of signal window plus the first month with no
prior-month return to compute) lands almost exactly on 1981-04, i.e. `198104`.
The chosen start month is not marking any real, organic milestone in market
coverage -- it is the shadow of this specific 200-ticker vendor-backfill batch
becoming simultaneously usable.

## What this does NOT invalidate

The 300-stock coverage floor itself is still a reasonable choice: whatever
caused 383 stocks to become available at once, 383 names is still a meaningfully
more usable cross-section for a median/30th/70th-percentile sort than 173 names,
and the full per-decade tables in `reports/gate2_divergence.md` already show
every decade (including the thin pre-1981 ones) rather than hiding them behind
the chosen floor. The lesson is narrower and more specific: **don't read the
exact calendar date `198104` as meaningful on its own** (e.g. "coverage crossed
some real market-structure threshold in early 1981") -- it is an artifact of
how the vendor happened to batch its historical backfill, confirmed by checking
`fetch_log.csv`'s `first_date` distribution directly rather than assumed.

## The general lesson

When a free data vendor's historical coverage looks suspiciously clean at some
boundary (a big jump in eligible count, a round-looking cutover date), check
whether the DATA ITSELF explains it before attributing it to a real economic or
market-structure cause. A five-line `value_counts()` on a "first available date"
column is cheap insurance against building a whole start-month justification on
top of a vendor's batch-backfill implementation detail.
