French's CSVs stack multiple sections at different, file-specific line offsets — parse by matching banner/header TEXT, never by a hardcoded line number.

## The gotcha

Ken French's data-library CSVs are not single flat tables. A file like
`6_Portfolios_ME_Prior_12_2.csv` stacks SEVEN sections one after another in a single
file: value-weighted monthly returns, equal-weighted monthly returns, VW annual, EW
annual, number of firms, average firm size, and two "average of prior returns"
sections. The single-factor files (`F-F_Momentum_Factor.csv` etc.) stack only two:
monthly, then annual.

The trap: these sections do NOT start at the same line number across files. The VW
monthly section starts at line 11 in `6_Portfolios_ME_Prior_12_2.csv`, but at a
different line in `6_Portfolios_ME_Prior_1_0.csv` and `6_Portfolios_ME_Prior_60_13.csv`
(different because the underlying date ranges/section lengths differ). A parser
written against one file's line numbers will silently read the wrong rows — or the
wrong SECTION entirely — when pointed at another file. Worse: if you hardcode an
offset that happens to land inside the equal-weighted section instead of the
value-weighted one, you get a number back with no error, just the wrong series. That
is exactly the kind of invisible bias this whole project exists to catch.

## The fix

Locate sections by matching banner text (e.g. `"Average Value Weighted Returns --
Monthly"`, `"Annual Factors:"`, `"Number of Firms in Portfolios"`), not by line
number. Concretely (see `pipeline/french.py`):

1. Find every line that looks like a CSV column-header row (regex `^,\S`: a leading
   comma — the date column has no name — followed by real header text). These mark
   where a data block begins.
2. For each such header line, walk backwards collecting contiguous non-blank lines
   directly above it, stopping at the first blank line. That's the section's banner
   (possibly empty — see below).
3. Match the requested section identifier's regex against that banner text. Only
   act on the header line whose banner actually matches.
4. Data rows run from just after the header line to the next blank line (or EOF).

One extra subtlety: the single-factor files' MONTHLY section has NO banner text at
all — it's just whatever comes right after the free-text preamble, with nothing
between the last blank line and the column-header row. Only the ANNUAL section in
those files gets an explicit `"Annual Factors:"` banner. So "monthly" in those files
has to be treated as the implicit/bannerless first section, a distinct rule from the
banner-regex lookup used for every other section identifier.

## Make the match auditable, not just correct

Don't just return the DataFrame — return (or log) which banner line, which header
line, and which row range were matched, e.g.:

```
section='vw_monthly' matched via banner at line 11 ('Average Value Weighted Returns -- Monthly');
header line 12 (',SMALL LoPRIOR,...'); data rows 13-1205 (1193 rows)
```

That single log line is what lets a human (or another agent) catch a
value-weighted-vs-equal-weighted mixup in five seconds instead of discovering it three
analysis steps downstream as an unexplained discrepancy.
