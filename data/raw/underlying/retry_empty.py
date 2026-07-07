"""
Retry pass for tickers that came back 'empty' in fetch_log.csv from the first
fetch_prices.py run. Many of these were mid-run Yahoo rate-limit casualties
(confirmed: BAC, GE, GS, IBM, HD, DELL etc. all show status=empty despite being
obviously liquid, long-listed stocks) rather than genuine no-data tickers.
Uses smaller batches + inter-batch sleep to reduce rate-limit hits, and
rewrites fetch_log.csv rows for tickers that succeed this time.
"""
import csv
import os
import time

import pandas as pd
import yfinance as yf

BASE = os.path.dirname(__file__)
OUT_DIR = os.path.join(BASE, "prices", "US")
LOG_CSV = os.path.join(BASE, "fetch_log.csv")

BATCH_SIZE = 40
SLEEP_BETWEEN = 3.0


def yf_symbol(sym):
    return sym.replace(".", "-")


def main():
    with open(LOG_CSV) as f:
        rows = list(csv.DictReader(f))

    empty_symbols = [r["symbol"] for r in rows if r["status"] == "empty"]
    print(f"retrying {len(empty_symbols)} empty-status tickers")

    results = {}
    for i in range(0, len(empty_symbols), BATCH_SIZE):
        batch = empty_symbols[i:i + BATCH_SIZE]
        yq_batch = [yf_symbol(s) for s in batch]
        try:
            data = yf.download(yq_batch, period="max", interval="1d", group_by="ticker",
                                auto_adjust=False, actions=True, threads=True, progress=False)
        except Exception as e:
            for s in batch:
                results[s] = {"status": "empty", "detail": f"retry_batch_error:{e}", "rows": 0, "first_date": "", "last_date": ""}
            time.sleep(SLEEP_BETWEEN)
            continue

        is_multi = isinstance(data.columns, pd.MultiIndex)
        for s in batch:
            yq = yf_symbol(s)
            try:
                sub = data[yq] if is_multi else data
            except KeyError:
                results[s] = {"status": "empty", "detail": "retry_no_column", "rows": 0, "first_date": "", "last_date": ""}
                continue
            sub = sub.dropna(how="all")
            if sub.empty:
                results[s] = {"status": "empty", "detail": "retry_still_empty", "rows": 0, "first_date": "", "last_date": ""}
                continue
            out_path = os.path.join(OUT_DIR, f"{s}.csv")
            sub.to_csv(out_path, index=True, date_format="%Y-%m-%d")
            results[s] = {
                "status": "ok", "detail": "recovered_on_retry", "rows": len(sub),
                "first_date": sub.index.min().strftime("%Y-%m-%d"),
                "last_date": sub.index.max().strftime("%Y-%m-%d"),
            }
        done = min(i + BATCH_SIZE, len(empty_symbols))
        print(f"retry batch {i}-{done} done ({done}/{len(empty_symbols)})")
        time.sleep(SLEEP_BETWEEN)

    # merge results back into fetch_log.csv
    n_recovered = 0
    for r in rows:
        if r["symbol"] in results:
            new = results[r["symbol"]]
            if new["status"] == "ok":
                n_recovered += 1
            r.update(new)

    fieldnames = ["symbol", "status", "detail", "rows", "first_date", "last_date"]
    with open(LOG_CSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})

    print(f"DONE retry: recovered {n_recovered}/{len(empty_symbols)}")


if __name__ == "__main__":
    main()
