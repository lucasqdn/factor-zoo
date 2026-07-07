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
