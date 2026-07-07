"""
Build a filtered "common stock" universe from the NASDAQ Trader symbol directory
files (nasdaqlisted.txt, otherlisted.txt), excluding ETFs/ETNs, warrants, rights,
units, preferred/depositary shares, and test issues where identifiable from the
Security Name / ETF flag / ticker-suffix convention.

Source files: ftp://ftp.nasdaqtrader.com/SymbolDirectory/{nasdaqlisted,otherlisted}.txt
Downloaded 2026-07-06.
"""
import csv
import re

EXCLUDE_NAME_RE = re.compile(
    r"\bWarrant|\bRight|\bUnit|\bPreferred|Depositary|Depository|\bNotes\b|"
    r"Trust Pref|\bDebentures\b|Convertible Pref|Perpetual Pref",
    re.IGNORECASE,
)
# Nasdaq ticker-suffix convention for non-common-stock issue types.
EXCLUDE_SUFFIX_RE = re.compile(r"[WRUP]$")


def load(fname):
    rows = []
    with open(fname, encoding="latin-1") as f:
        r = csv.DictReader(f, delimiter="|")
        for row in r:
            rows.append(row)
    if rows and rows[-1].get(list(rows[-1].keys())[0], "").startswith("File Creation"):
        rows = rows[:-1]
    return rows


def is_common_stock(symbol, name, etf_flag, test_flag):
    if test_flag == "Y":
        return False
    if etf_flag == "Y":
        return False
    if EXCLUDE_NAME_RE.search(name or ""):
        return False
    # only apply the suffix heuristic to symbols with a suffix letter beyond
    # a plain root ticker (avoid rejecting genuine 1-letter tickers like "W" is rare)
    if len(symbol) >= 4 and EXCLUDE_SUFFIX_RE.search(symbol):
        return False
    return True


def main():
    nas = load("nasdaqlisted.txt")
    oth = load("otherlisted.txt")

    universe = []
    for row in nas:
        sym = row["Symbol"]
        name = row["Security Name"]
        if is_common_stock(sym, name, row["ETF"], row["Test Issue"]):
            universe.append({
                "symbol": sym,
                "name": name,
                "source_list": "nasdaqlisted",
                "exchange_field": row["Market Category"],
                "financial_status": row["Financial Status"],
            })
    for row in oth:
        sym = row["ACT Symbol"]
        name = row["Security Name"]
        if is_common_stock(sym, name, row["ETF"], row["Test Issue"]):
            universe.append({
                "symbol": sym,
                "name": name,
                "source_list": "otherlisted",
                "exchange_field": row["Exchange"],
                "financial_status": "",
            })

    # de-dupe by symbol (a handful of symbols can appear in both files)
    seen = set()
    deduped = []
    for u in universe:
        if u["symbol"] in seen:
            continue
        seen.add(u["symbol"])
        deduped.append(u)

    print(f"nasdaqlisted raw rows: {len(nas)}")
    print(f"otherlisted raw rows: {len(oth)}")
    print(f"combined raw rows: {len(nas) + len(oth)}")
    print(f"filtered common-stock candidates: {len(universe)}")
    print(f"after de-dup: {len(deduped)}")

    with open("universe.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["symbol", "name", "source_list", "exchange_field", "financial_status"])
        w.writeheader()
        for u in deduped:
            w.writerow(u)

    return deduped


if __name__ == "__main__":
    main()
