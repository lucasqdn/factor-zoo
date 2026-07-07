A reconstruction that comes back weak, insignificant, or wrong-signed is a valid, reportable outcome — it is not evidence the code is broken, and it should not be rewritten, re-parameterized, or softened in the writeup until it "looks right."

## What happened

Of phase 3's four contested factors, two came back looking nothing like the
textbook anomaly:

- **MAX** (`reports/phase3_max.md`): the ex-artifact long-short mean is
  **-0.47%/month (NW t=-1.84)** — negative, i.e. the WRONG SIGN relative to
  the published low-MAX-beats-high-MAX effect, though not statistically
  significant in either direction. All three robustness cuts (raw,
  ex-artifact, worst-case) are negative and none clear |t_nw|>2.
- **Low-beta/BAB-lite** (`reports/phase3_beta.md`): the ex-artifact raw mean
  is also negative (-0.40%/month, NW t=-1.79), though the CAPM alpha (which
  strips out the spread's own market-beta exposure — relevant here because
  this is an unlevered, non-beta-neutral construction, see
  `factors/low_beta.py`'s BAB-vs-BAB-lite distinction) is positive but also
  insignificant (t=1.40).

Both results were left as computed. No signal definition, breakpoint rule, or
cut was adjusted after seeing these numbers to try to recover the textbook
sign or significance.

## Why that's the correct call, not a missed opportunity to "fix" the factor

Three separate things could explain a non-replicating result, and this
project's own construction cannot distinguish between them from the numbers
alone:

1. The published anomaly doesn't hold in this specific dataset (free,
   survivorship-biased, EW-only, incompletely artifact-guarded).
2. The published anomaly is real but this project's construction differs from
   the original paper's in ways that matter (no NYSE-only breakpoints, no VW
   leg, an unlevered non-beta-neutral BAB-lite instead of true BAB, an
   incompletely-guarded daily signal for MAX).
3. The published anomaly is real, this construction is a reasonable analog,
   and the estimate is simply imprecise (both t-stats here are in the -1.8 to
   -2.2 range — close to, not decisively past, conventional significance).

Silently adjusting the construction until the sign flipped positive would
launder outcome (3)-shaped noise into a false confirmation, and would hide a
real, useful (2)-shaped disclosure (e.g. "this is BAB-lite, not BAB") behind a
number that looks more textbook than the actual construction supports. The
honest move, and the one both `reports/phase3_max.md` and
`reports/phase3_beta.md` take, is to report the number, name which of the
three explanations the report's own named divergences and bias arguments can
and cannot rule out, and stop there.

## Precedent: this is the same shape as phase 2's "verdict flips across cuts"
finding

`reports/phase3_str.md`'s raw-vs-ex-artifact significance flip (raw: not
significant, t_nw=1.55; ex-artifact: significant, t_nw=6.39) is the same
underlying principle from the other direction — the robustness-cut machinery
in `factors/contested_common.py::render_phase3_report` auto-detects and
surfaces cut-to-cut significance flips specifically so a flip can't be
buried in a single headline number. MAX and BETA's negative/ambiguous
headline results are the same kind of "report what actually came out,
including when it's inconvenient" discipline, just showing up as a sign/
significance question about the PRIMARY cut itself rather than a
consistency question ACROSS cuts.

## The general lesson

**When a replication comes back wrong-signed or insignificant, that is
itself the deliverable, not a bug to chase.** Write the verdict paragraph to
state the actual number, the actual sign, whether it's statistically
distinguishable from zero, and which of the project's own named,
already-quantified biases could plausibly explain the gap from the published
result — then stop. Do not re-run with adjusted parameters looking for the
textbook answer. The instruction that "the data can only show whether an
anomaly appears under quantified-bias conditions, not prove it's real" cuts
both ways: it also means the data can show an anomaly does NOT appear, and
that is exactly as reportable.
