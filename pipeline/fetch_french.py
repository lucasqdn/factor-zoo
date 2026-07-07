"""Fetch the Ken French Data Library files this project depends on.

The 7 zips below are copyright Kenneth R. French (and Eugene F. Fama for
F-F_Research_Data_Factors) and are NOT committed to this repo -- see the "Data"
section of the top-level README for why. This script re-downloads them from the
Ken French Data Library, unzips each into `data/raw/`, and verifies the SHA-256
of every zip against the hash recorded when we originally fetched them (see the
corresponding `data/raw/<Name>.provenance.md` file for the source URL, fetch
date, and hash -- the EXPECTED_SHA256 table below is just those hashes copied
out so this script doesn't have to parse markdown).

A hash mismatch is NOT necessarily an error: French periodically revises these
files (restated delisting returns, corporate actions, newly appended months),
so a different hash usually just means a newer vintage than the one this repo
was built against. This script warns loudly rather than failing, because a
mismatch is informative either way. Reproducing this repo's exact published
numbers (gate1/gate2/gate3 reports, phase3 tables) requires the exact 202605
vintage recorded in the provenance notes -- a newer vintage may shift results
by rounding-scale amounts at the margins even though it isn't a bug.

Usage:
    uv run python pipeline/fetch_french.py [--out-dir DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import requests

BASE_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp"

# Browser User-Agent: the Dartmouth server has been observed to reject/hang on
# requests with no User-Agent or Python's default one.
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

# Expected SHA-256 of each zip, as fetched 2026-07-06 -- copied from
# data/raw/<name>.provenance.md (grep 'SHA-256' in that file to re-derive; kept
# hardcoded here so this script has no runtime dependency on parsing markdown).
EXPECTED_SHA256: dict[str, str] = {
    # from data/raw/F-F_Research_Data_Factors.provenance.md
    "F-F_Research_Data_Factors": "80b88699a18ac408e2456d25b1004e340f3f7f8d41d5b476a0285bc53c6f0436",
    # from data/raw/F-F_Momentum_Factor.provenance.md
    "F-F_Momentum_Factor": "37baf72ae4eace9715e8746413d0122334c63aa4083fd1c3cf2060fa04e4bd28",
    # from data/raw/F-F_ST_Reversal_Factor.provenance.md
    "F-F_ST_Reversal_Factor": "e0fc1859c8b7e56ac17d06239de231fb33d28c8537b3f59fa378d4d704110e21",
    # from data/raw/F-F_LT_Reversal_Factor.provenance.md
    "F-F_LT_Reversal_Factor": "e2d061587e14eb24040515f4d35d0fb75b7e407e0d6063080911ba54acc7ac8a",
    # from data/raw/6_Portfolios_ME_Prior_12_2.provenance.md
    "6_Portfolios_ME_Prior_12_2": "486c246aef32e8656588092fbb5560406258cb2f2d9d22c5db03708fa93028bf",
    # from data/raw/6_Portfolios_ME_Prior_1_0.provenance.md
    "6_Portfolios_ME_Prior_1_0": "0a8f8e882a142434c923dbeef86f4a27ed2b53fd703360d5aa8cfa8547eeafc8",
    # from data/raw/6_Portfolios_ME_Prior_60_13.provenance.md
    "6_Portfolios_ME_Prior_60_13": "b0372f7c4c4b0d9598ba8016dec96541a2338f4daf62bb78788c745a56a709bc",
}

# Vintage this repo's committed reports/tables were reproduced against (see
# provenance notes: "This file was created using the 202605 CRSP database").
EXPECTED_VINTAGE = "202605"

DEFAULT_OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def fetch_zip_bytes(name: str) -> bytes:
    url = f"{BASE_URL}/{name}_CSV.zip"
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=60)
    resp.raise_for_status()
    return resp.content


def fetch_one(name: str, out_dir: Path) -> tuple[str, bool]:
    """Download, save, unzip, and hash-check one French file.

    Returns (name, hash_matched).
    """
    print(f"[fetch_french] fetching {name}_CSV.zip ...")
    zip_bytes = fetch_zip_bytes(name)

    actual_hash = hashlib.sha256(zip_bytes).hexdigest()
    expected_hash = EXPECTED_SHA256[name]
    hash_matched = actual_hash == expected_hash

    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{name}_CSV.zip"
    zip_path.write_bytes(zip_bytes)

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        zf.extractall(out_dir)

    if hash_matched:
        print(f"[fetch_french] {name}: SHA-256 matches provenance ({actual_hash}).")
    else:
        print(
            f"[fetch_french] WARNING: {name}: SHA-256 MISMATCH.\n"
            f"    expected (from provenance note, fetched 2026-07-06): {expected_hash}\n"
            f"    actual  (just downloaded):                          {actual_hash}\n"
            "    Ken French revises historical values between vintages (restated\n"
            "    delisting returns, corporate actions, newly appended months) --\n"
            "    a hash mismatch means you got a NEWER VINTAGE than this repo was\n"
            "    built against, not necessarily an error. Reproducing this repo's\n"
            f"    exact committed numbers requires the {EXPECTED_VINTAGE} vintage; check\n"
            "    the file's own header line for its vintage note and compare against\n"
            f"    data/raw/{name}.provenance.md."
        )

    return name, hash_matched


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help=f"directory to download+unzip into (default: {DEFAULT_OUT_DIR})",
    )
    args = parser.parse_args()

    results = [fetch_one(name, args.out_dir) for name in EXPECTED_SHA256]

    n_matched = sum(1 for _, ok in results if ok)
    n_total = len(results)
    print()
    print(f"[fetch_french] done: {n_matched}/{n_total} files matched the recorded provenance hash.")
    if n_matched < n_total:
        print(
            f"[fetch_french] {n_total - n_matched} file(s) did not match -- see WARNING(s) above. "
            "This is expected if French has published a newer vintage since 2026-07-06."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
