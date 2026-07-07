# factor-zoo

An empirical-finance replication project. The goal is to reproduce published Ken
French factor series to the decimal before making any new claim, then re-run
contested price-based anomalies with adversarial bias-hunting (look-ahead bias,
survivorship bias, data-snooping). Only free, publicly available data is used, and
every dataset in `data/raw/` carries a provenance note (source URL, fetch date,
checksum) so results can be traced back to exact bytes.

## Layout

- `data/raw/` — raw downloaded files, one provenance note per file
- `data/processed/` — parsed, cleaned series derived from `data/raw/`
- `pipeline/` — data loading/parsing code
- `factors/` — factor construction code (French factor reproductions, anomaly re-implementations)
- `checks/` — verification scripts and reproduction tests (decimal-match against published series)
- `reports/` — generated reports, tables, charts
- `notes/` — lessons log, one lesson per file

## Data

This repo does **not** commit the raw upstream data files, because we don't have the
right to redistribute them:

- **Ken French Data Library files** (`data/raw/*.csv`, `data/raw/*_CSV.zip` — the
  Fama/French factor and portfolio-sort files) are copyright Kenneth R. French (and
  Eugene F. Fama for `F-F_Research_Data_Factors`). Fetch them with:

  ```bash
  uv run python pipeline/fetch_french.py
  ```

  This re-downloads the 7 zips, unzips them into `data/raw/`, and checks each one's
  SHA-256 against the hash recorded in `data/raw/<name>.provenance.md` when this repo
  was built. A mismatch means French has published a newer vintage since then (he
  periodically revises historical values), not necessarily a bug — reproducing this
  repo's exact committed numbers requires the **202605** vintage specifically.

- **Yahoo Finance-derived bulk price data** (`data/processed/underlying_monthly.parquet`,
  `data/processed/fixture_panel.csv`) also cannot be redistributed in bulk. Rebuild it
  from scratch:

  ```bash
  # 1. fetch per-ticker daily price history into data/raw/underlying/prices/
  uv run python data/raw/underlying/fetch_prices.py
  # 2. rebuild the monthly panel used by gate2/phase3
  uv run python pipeline/underlying.py
  # 3. rebuild the small fixture panel used by tests
  uv run python pipeline/fetch_fixture_panel.py
  ```

Everything else — code, `reports/`, `notes/`, every `*.provenance.md`,
`data/raw/README.md`, the `data/raw/underlying/` manifests (`universe.csv`,
`fetch_log.csv`, `survivorship_probe.csv`, NASDAQ Trader symbol directories, which are
public data), and our own computed outputs under `data/processed/`
(`phase3_*.csv`, `underlying_extreme_*.csv`, `extreme_overrides.csv`) — is committed
as normal.

Note: the git history of this repo was rewritten before public release to strip the
files above out of every past commit, not just the working tree, since they were
committed early on before this restriction was identified.

## Environment

Python environment is pinned with [uv](https://docs.astral.sh/uv/) (`pyproject.toml` +
`uv.lock`). To set up and activate:

```bash
uv sync                 # installs the exact pinned versions from uv.lock
source .venv/bin/activate
# or, without activating:
uv run python your_script.py
```

Pinned dependencies: pandas, numpy, matplotlib, statsmodels, requests. See
`pyproject.toml` for version floors and `uv.lock` for the fully resolved, reproducible
set (Python 3.13.5 at time of writing).
