Twice now, a plausible-sounding shape assumption ("real artifacts look like X") got encoded as a hard filter and silently hid genuine artifacts from view — once inside the classifier itself, once inside the sweep that finds candidates FOR the classifier to research. The lesson generalizes: a shape assumption is a hypothesis, and hypotheses belong in reported fields, not in gates that decide what gets looked at.

## Occurrence 1: "artifacts decay" as a hard gate in `classify_one`

When the signature-based classifier was first built (see
`notes/2026-07-07-magnitude-threshold-trap.md`), its penny-price branch initially
required `post_jump_decay == True` to call something an artifact: the intuition
being that a fake reverse-split pop should fade, while a genuine re-rating holds.
That assumption broke immediately on the calibration set: CHRD and AMPY -- 2 of the
coordinator's own named worst-10 artifacts -- do NOT decay (both hold or keep
climbing after the jump, because they're in-history ticker reuse cases where the
price series silently switches to a different, stable company, not a reverse-split
pop that fades). The fix at the time was to make decay a REPORTED, diagnostic field
(`post_jump_decay`, `post_jump_decay_ratio`) rather than a gate on the verdict.

## Occurrence 2: the SAME assumption, reintroduced one layer up, in `residual_ambiguity_sweep`

Fixing occurrence 1 did not prevent occurrence 2. `residual_ambiguity_sweep()` --
the function that decides which still-REAL rows get sent to a human/agent for
external research -- was written with its OWN copy of essentially the same
assumption: it required `post_jump_decay == False` to add a row to the research
queue, on the theory that a row needing external confirmation of "is this an
unlogged split" should be one that HOLDS its new price level (matching what a real
split typically does), and that a row which decays afterward is "probably just a
real volatile move, not worth researching."

That reasoning is backwards. Ordinary post-split price drift is extremely common
-- a reverse split changes the nominal share price and share count but does
nothing to the underlying business, and thinly-traded post-split stocks routinely
continue trading down from whatever level the split mechanically produced. Decay
after a jump is NOT evidence against a split having happened; it is uninformative
either way. Requiring `post_jump_decay == False` silently excluded every genuinely
decaying jump from the research queue, regardless of whether it was an artifact or
a real move.

**Proof this was a real gap, not a theoretical one**: SXTC 202502 -- a CONFIRMED
1-for-8 reverse split (Nasdaq Trader Equity Corporate Actions Alert ECA2025-90,
effective exactly 2025-02-25) -- has a post-jump decay ratio of 0.523 (the price
fell back to about half its post-split level over the following weeks, ordinary
drift for a thinly-traded post-split micro-cap). The old sweep never so much as
considered SXTC a candidate for research, let alone flagged it. Removing the decay
gate surfaced 35 MORE candidate rows that Round 1's sweep had silently excluded;
researching them found 11 more confirmed artifacts and 24 more confirmed real
moves (0 unresolved) -- see `reports/gate2_divergence.md`'s "Residual ambiguity"
section for the full breakdown.

## The general lesson (stated once, now that it has happened twice)

**A shape assumption used to decide what gets INCLUDED in an investigation is far
more dangerous than the same assumption used to decide a VERDICT**, because a
verdict-level mistake is at least visible in the output (a wrongly-classified row
can be audited and caught, as occurrence 1 was, by a fresh forensic sweep of "real"
rows). A candidate-selection-level mistake is invisible by construction: the
excluded rows never appear anywhere for anyone to question. Nobody re-derives "did
this sweep miss anything" by re-running the sweep with a different filter unless
they specifically suspect the filter itself, which is exactly what round 2 of this
process had to do here.

**Going forward in this project**: any field computed as a DIAGNOSTIC signal
(decay, volume, price level, whatever) is reportable and inspectable, but must
never gate which rows get investigated further, only what gets reported ABOUT the
rows that are already being investigated for an independent, disclosed reason
(here: jump_ratio > 5x, close_ratio matching, price above the penny gate). If a
future pass wants to broaden the disclosed reason itself (as this remediation did,
adding the "raw-Close jump > 3x" worst-case bracket), that broadening must be
stated explicitly as a change to the SCREEN, not layered in as a silent additional
gate on top of it.

Once round 2's fix still left 135 candidates under the broadened 3x screen, the
next question was whether to keep chasing an ever-wider net (2.5x? 2x? every
extreme-return row regardless of shape?) with a third round of classification.
**The terminating device for an unbounded classification hunt is a worst-case
bracket, not another round of classification**: quantify the outer bound of what
the remaining ambiguity could do to the headline numbers (here: correlation stays
in a narrow 0.914-0.925 band even in the worst case, but mean spread carries an
explicit [-0.2835, -0.1918]/month uncertainty band), and accept that bound once
tightening it further would cost real research effort while changing no
qualitative conclusion. Chasing full resolution of every last candidate has no
natural stopping point; a disclosed worst-case bound does.
