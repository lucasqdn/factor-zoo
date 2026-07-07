"""Compute coverage stats from fetch_log.csv: ticker count, and how many tickers
have data reaching back before 2010/2000/1990."""
import csv

with open("fetch_log.csv") as f:
    rows = list(csv.DictReader(f))

ok_rows = [r for r in rows if r["status"] == "ok"]
print(f"total universe attempted: {len(rows)}")
print(f"status=ok (file written): {len(ok_rows)}")
print(f"status=empty (no data / rate-limited / genuinely unavailable): {sum(1 for r in rows if r['status']=='empty')}")

def before(year):
    cutoff = f"{year}-01-01"
    return sum(1 for r in ok_rows if r["first_date"] and r["first_date"] < cutoff)

for y in (1990, 2000, 2010, 2020):
    n = before(y)
    print(f"tickers with first_date before {y}-01-01: {n} ({n/len(ok_rows):.1%} of ok tickers)")

# min/max first_date for sanity
dates = sorted(r["first_date"] for r in ok_rows if r["first_date"])
print(f"earliest first_date in dataset: {dates[0]}")
print(f"most recent first_date in dataset: {dates[-1]}")
