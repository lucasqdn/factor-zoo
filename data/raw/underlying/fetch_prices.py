"""
Fetch daily price history for the filtered common-stock universe (universe.csv)
from Yahoo Finance via yfinance, and write one CSV per ticker under prices/US/.

This is the reproducible fetch script referenced in provenance.md / FORMAT.md.
Re-running it will refresh the data as of a new "today" (Yahoo Finance data is a
live feed, not a frozen historical vintage like Ken French's files).

Requires: pip install yfinance pandas  (tested with yfinance==1.5.1, pandas==3.0.3)

Usage: python3 fetch_prices.py [start_index] [end_index]
  optional start/end let you resume/chunk a run.
"""
import csv
import os
import sys
import time

import pandas as pd
import yfinance as yf

OUT_DIR = os.path.join(os.path.dirname(__file__), "prices", "US")
UNIVERSE_CSV = os.path.join(os.path.dirname(__file__), "universe.csv")
LOG_CSV = os.path.join(os.path.dirname(__file__), "fetch_log.csv")

BATCH_SIZE = 500


def load_universe():
    with open(UNIVERSE_CSV) as f:
        r = csv.DictReader(f)
        return [row["symbol"] for row in r]


def yf_symbol(sym):
    # yfinance/Yahoo uses '-' where Nasdaq Trader directory uses '.' for share
    # classes (e.g. BRK.B -> BRK-B).
    return sym.replace(".", "-")


def fetch_batch(symbols):
    yq_symbols = [yf_symbol(s) for s in symbols]
    data = yf.download(
        yq_symbols, period="max", interval="1d", group_by="ticker",
        auto_adjust=False, actions=True, threads=True, progress=False,
    )
    return data


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    universe = load_universe()

    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    end = int(sys.argv[2]) if len(sys.argv) > 2 else len(universe)
    universe = universe[start:end]

    log_rows = []
    t0 = time.time()
    for i in range(0, len(universe), BATCH_SIZE):
        batch = universe[i:i + BATCH_SIZE]
        try:
            data = fetch_batch(batch)
        except Exception as e:
            for s in batch:
                log_rows.append({"symbol": s, "status": "batch_error", "detail": str(e)[:200], "rows": 0})
            continue

        is_multi = isinstance(data.columns, pd.MultiIndex)
        for s in batch:
            yq = yf_symbol(s)
            try:
                sub = data[yq] if is_multi else data
            except KeyError:
                log_rows.append({"symbol": s, "status": "no_column", "detail": "", "rows": 0})
                continue
            sub = sub.dropna(how="all")
            if sub.empty:
                log_rows.append({"symbol": s, "status": "empty", "detail": "", "rows": 0})
                continue
            out_path = os.path.join(OUT_DIR, f"{s}.csv")
            sub.to_csv(out_path, index=True, date_format="%Y-%m-%d")
            log_rows.append({
                "symbol": s, "status": "ok", "detail": "",
                "rows": len(sub),
                "first_date": sub.index.min().strftime("%Y-%m-%d"),
                "last_date": sub.index.max().strftime("%Y-%m-%d"),
            })
        elapsed = time.time() - t0
        print(f"batch {i}-{i+len(batch)} done, elapsed {elapsed:.1f}s, total so far {i+len(batch)}/{len(universe)}")

    fieldnames = ["symbol", "status", "detail", "rows", "first_date", "last_date"]
    write_header = not os.path.exists(LOG_CSV) or start == 0
    mode = "w" if write_header else "a"
    with open(LOG_CSV, mode, newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            w.writeheader()
        for row in log_rows:
            for k in fieldnames:
                row.setdefault(k, "")
            w.writerow(row)

    n_ok = sum(1 for r in log_rows if r["status"] == "ok")
    n_empty = sum(1 for r in log_rows if r["status"] == "empty")
    n_err = len(log_rows) - n_ok - n_empty
    print(f"DONE range [{start}:{end}]: ok={n_ok} empty={n_empty} error={n_err} total_elapsed={time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
