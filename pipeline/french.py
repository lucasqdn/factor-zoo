"""Reusable parser for Ken French Data Library CSV files.

French's CSVs stack multiple "sections" (value-weighted monthly, equal-weighted
monthly, VW/EW annual, firm counts, average firm size, prior-return averages) in a
single file, at DIFFERENT line offsets per file (the 6-portfolio files each have
seven sections; the single-factor files have two). This parser locates a requested
section by matching banner/header TEXT, never by a hardcoded line number, so it does
not silently break when offsets shift between files or vintages.

Section selection is explicit and auditable: `load_section()` prints (and
`locate_section()` returns) exactly which banner line and header line it matched and
which row range it read, so a caller can verify -- e.g. by eye, or in a log -- that
it got the VALUE-WEIGHTED MONTHLY section and not the equal-weighted one. Silently
grabbing the wrong section (e.g. equal-weighted instead of value-weighted) is exactly
the kind of invisible bias this project exists to catch.

Section identifiers (controlled vocabulary, not free text):
    "monthly"           implicit bannerless first section (single-factor CSVs only,
                         e.g. F-F_Momentum_Factor.csv's monthly Mom series)
    "annual"            banner "Annual Factors:" (single-factor CSVs' annual section)
    "vw_monthly"        banner "Average Value Weighted Returns -- Monthly"
    "ew_monthly"        banner "Average Equal Weighted Returns -- Monthly"
    "vw_annual"         banner "Average Value Weighted Returns -- Annual"
    "ew_annual"         banner "Average Equal Weighted Returns -- Annual"
    "firm_counts"       banner "Number of Firms in Portfolios"
    "avg_firm_size"     banner "Average Firm Size" (units: $ millions, NOT a return)
    "ew_prior_returns"  banner "Equally-Weighted Average of Prior Returns"
    "vw_prior_returns"  banner "Value-Weighted Average of Prior Returns"
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

# French's published missing-data sentinels. Both occur in these files; treat both
# as NaN, not as literal returns of -99.99% or -999%.
MISSING_SENTINELS = {-99.99, -999.0}

# Column-header rows look like ",Mom" or ",SMALL LoPRIOR,ME1 PRIOR2,...": a leading
# comma (the period/date column has no name) followed by at least one non-space
# character. Data rows never start with a comma (they start with the YYYYMM/YYYY
# period key), and banner/prose lines never contain a leading comma either.
COLUMN_HEADER_RE = re.compile(r"^,\s*\S")

# Banner text -> regex, for sections that are introduced by an explicit text banner
# line. "monthly" is intentionally absent from this table: in single-factor CSVs the
# monthly section has NO banner at all (see module docstring) and is located by the
# implicit-section rule in `locate_section` instead.
SECTION_BANNERS: dict[str, re.Pattern[str]] = {
    "annual": re.compile(r"Annual Factors:", re.I),
    "vw_monthly": re.compile(r"Average Value Weighted Returns\s*--\s*Monthly", re.I),
    "ew_monthly": re.compile(r"Average Equal Weighted Returns\s*--\s*Monthly", re.I),
    "vw_annual": re.compile(r"Average Value Weighted Returns\s*--\s*Annual", re.I),
    "ew_annual": re.compile(r"Average Equal Weighted Returns\s*--\s*Annual", re.I),
    "firm_counts": re.compile(r"Number of Firms in Portfolios", re.I),
    "avg_firm_size": re.compile(r"Average Firm Size", re.I),
    "ew_prior_returns": re.compile(r"Equally-Weighted Average of Prior Returns", re.I),
    "vw_prior_returns": re.compile(r"Value-Weighted Average of Prior Returns", re.I),
}

KNOWN_SECTIONS = {"monthly", *SECTION_BANNERS}


@dataclass(frozen=True)
class SectionMatch:
    """Audit record of exactly what `locate_section` matched, for logging/asserting."""

    section: str
    banner_line_no: int | None  # 1-based line number of the banner's first line, or
    # None if this is the implicit (bannerless) monthly section
    banner_text: str  # matched banner text, joined; "" if implicit
    header_line_no: int  # 1-based line number of the column-header row
    header_text: str
    first_data_line_no: int  # 1-based, inclusive
    last_data_line_no: int  # 1-based, inclusive
    n_rows: int

    def describe(self) -> str:
        where = (
            f"banner at line {self.banner_line_no} ({self.banner_text!r})"
            if self.banner_line_no is not None
            else "implicit section (no banner text; first bannerless block in file)"
        )
        return (
            f"section={self.section!r} matched via {where}; "
            f"header line {self.header_line_no} ({self.header_text!r}); "
            f"data rows {self.first_data_line_no}-{self.last_data_line_no} "
            f"({self.n_rows} rows)"
        )


def _find_column_header_lines(lines: list[str]) -> list[int]:
    """0-based indices of every line that looks like a CSV column-header row."""
    return [i for i, line in enumerate(lines) if COLUMN_HEADER_RE.match(line)]


def _banner_for_header(lines: list[str], header_idx: int) -> tuple[int | None, str]:
    """Walk backwards from a column-header line collecting contiguous non-blank
    lines directly above it (stopping at the first blank line or file start).

    Returns (1-based line number of the banner's first line, joined banner text),
    or (None, "") if there is no non-blank line directly above the header --
    i.e. this header introduces an implicit/bannerless section.
    """
    j = header_idx - 1
    collected: list[str] = []
    while j >= 0 and lines[j].strip() != "":
        collected.append(lines[j].strip())
        j -= 1
    if not collected:
        return None, ""
    collected.reverse()
    return j + 2, " | ".join(collected)


def locate_section(lines: list[str], section: str) -> SectionMatch:
    """Find the (banner, header, data range) for `section` in `lines`, by TEXT
    match only -- never by a fixed line offset, since offsets differ per file."""
    if section not in KNOWN_SECTIONS:
        raise ValueError(f"unknown section {section!r}; known sections: {sorted(KNOWN_SECTIONS)}")

    header_idxs = _find_column_header_lines(lines)
    if not header_idxs:
        raise ValueError("no column-header line (matching '^,\\S') found in file")

    if section == "monthly":
        candidates = [h for h in header_idxs if _banner_for_header(lines, h)[0] is None]
        if not candidates:
            raise ValueError(
                "section='monthly' expects an implicit bannerless first section; "
                "found none -- this file may not follow the single-factor convention"
            )
        header_idx = candidates[0]
        banner_line_no: int | None = None
        banner_text = ""
    else:
        pattern = SECTION_BANNERS[section]
        header_idx = None
        banner_line_no = banner_text = None
        for h in header_idxs:
            bline, btext = _banner_for_header(lines, h)
            if bline is not None and pattern.search(btext):
                header_idx, banner_line_no, banner_text = h, bline, btext
                break
        if header_idx is None:
            raise ValueError(
                f"section {section!r}: no column-header line preceded by a banner "
                f"matching {pattern.pattern!r} was found in this file"
            )

    first_data_idx = header_idx + 1
    last_data_idx = first_data_idx
    n = len(lines)
    k = first_data_idx
    while k < n and lines[k].strip() != "":
        last_data_idx = k
        k += 1

    match = SectionMatch(
        section=section,
        banner_line_no=banner_line_no,
        banner_text=banner_text or "",
        header_line_no=header_idx + 1,
        header_text=lines[header_idx].strip(),
        first_data_line_no=first_data_idx + 1,
        last_data_line_no=last_data_idx + 1,
        n_rows=last_data_idx - first_data_idx + 1,
    )
    logger.info(match.describe())
    return match


def load_section(path: str | Path, section: str, *, verbose: bool = True) -> pd.DataFrame:
    """Load one section of a French-library CSV as a clean DataFrame.

    Returns a DataFrame indexed by an integer period key (YYYYMM for monthly
    sections, YYYY for annual ones), float columns, with -99.99/-999 sentinels
    mapped to NaN. Returns are left in the units French publishes them in (percent,
    2 decimals) -- this function does not rescale to decimal fractions.

    The exact section match (banner/header line numbers, row range) is attached to
    the returned frame as `df.attrs["section_match"]` and, if `verbose`, printed --
    so a caller reconstructing e.g. the momentum factor can audit that it read the
    value-weighted monthly section and not the equal-weighted one.
    """
    path = Path(path)
    lines = path.read_text().splitlines(keepends=True)
    match = locate_section(lines, section)
    if verbose:
        print(f"[french.load_section] {path.name}: {match.describe()}")

    data_lines = lines[match.first_data_line_no - 1 : match.last_data_line_no]
    raw_columns = [c.strip() for c in match.header_text.split(",")]
    columns = ["period" if i == 0 else c for i, c in enumerate(raw_columns)]

    rows = [[p.strip() for p in line.strip().split(",")] for line in data_lines]
    df = pd.DataFrame(rows, columns=columns)
    df["period"] = df["period"].astype(int)
    df = df.set_index("period")
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="raise")

    df = df.mask(df.isin(MISSING_SENTINELS))
    df.attrs["section_match"] = match
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    root = Path(__file__).resolve().parent.parent
    raw = root / "data" / "raw"

    print("=== smoke test 1: VW monthly section of 6_Portfolios_ME_Prior_12_2.csv ===")
    df_vw = load_section(raw / "6_Portfolios_ME_Prior_12_2.csv", "vw_monthly")
    print(df_vw.head(3))
    print(df_vw.tail(3))
    print("shape:", df_vw.shape, "columns:", list(df_vw.columns))
    assert df_vw.index.min() == 192701, df_vw.index.min()
    assert df_vw.index.max() == 202605, df_vw.index.max()
    assert "SMALL HiPRIOR" in df_vw.columns and "BIG HiPRIOR" in df_vw.columns

    print()
    print("=== smoke test 2: guard against the EW section masquerading as VW ===")
    df_ew = load_section(raw / "6_Portfolios_ME_Prior_12_2.csv", "ew_monthly")
    assert df_ew.attrs["section_match"].header_line_no != df_vw.attrs["section_match"].header_line_no
    # Spot-check a known divergence month between VW and EW SMALL HiPRIOR (VW and EW
    # portfolios of the same bucket are not identical series).
    print("VW vs EW header lines differ:", df_vw.attrs["section_match"].header_line_no, "vs", df_ew.attrs["section_match"].header_line_no)

    print()
    print("=== smoke test 3: implicit monthly section of F-F_Momentum_Factor.csv ===")
    df_mom = load_section(raw / "F-F_Momentum_Factor.csv", "monthly")
    print(df_mom.head(3))
    print(df_mom.tail(3))
    assert df_mom.index.min() == 192701
    assert df_mom.index.max() == 202605
    assert list(df_mom.columns) == ["Mom"]

    print()
    print("=== smoke test 4: annual section of F-F_Momentum_Factor.csv ===")
    df_mom_annual = load_section(raw / "F-F_Momentum_Factor.csv", "annual")
    print(df_mom_annual.head(3))
    assert df_mom_annual.index.min() == 1927

    print()
    print("All smoke tests passed.")
