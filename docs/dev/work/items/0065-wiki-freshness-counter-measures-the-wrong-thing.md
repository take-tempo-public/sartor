```toml
schema = 1
id = 65
kind = "item"
title = "The wiki freshness counter measures \"files changed since checkpoint\", not \"coverage current\" — a scoped pass can never honestly advance it"
status = "closed"
decision_owner = "user"
branches = ["chore/run-loop-2026-12-19"]
refs = [
  "scripts/wiki_freshness.py",
  "scripts/wiki_relevance.py",
  "docs/wiki/.last_ingest_sha",
  "docs/dev/epic-a-chain-design-corrections.md",
]
summary = "Drift = files-since-checkpoint assumes periodic catch-up passes; under a per-branch workflow it self-perpetuates."
verified_by = [
  "tests/test_wiki_freshness_gate.py::TestCoverageLedger::test_recorded_path_is_covered",
]
resolution = "Option 1, built under item 98: the gate counts the paths no coverage record inspected at their current content, not commit distance."
```

**Full analysis: `docs/dev/epic-a-chain-design-corrections.md` §11.11.** Not restated
here (schema §3 — an item points, it does not copy).

**The class, in one paragraph.** `docs/wiki/.last_ingest_sha` is a single repo-wide
"everything up to here is ingested" marker, and the freshness gate computes drift as *files
changed since that marker*. That definition assumes periodic full catch-up passes. Item 35
(2026-08-04) made small per-branch incremental updates the norm instead — and under that
workflow a correctly-executed scoped pass **cannot honestly advance the checkpoint**,
because advancing it would assert that the whole backlog, not just this branch's slice, had
been ingested. So correctly-ingested work still inflates the counter, every honest agent
declines the advance, the backlog grows, and the next refusal is more certain. A ratchet
that is never zeroed cannot engage.

**Sprint A1b is the worked instance:** it wrote 7 pages, verified 3 no-edit, repaired 4
auditor findings — and correctly declined the advance under C-12, saying so in
`docs/wiki/log.md`. Its diligence and the growing counter were the same event.

**What this sprint did, and what it did not do.** A2's closer ran the pass widened to the
full `65b0f88`→HEAD delta and advanced `.last_ingest_sha` to `2a0b37a`, taking drift from
36 to 0. **That fixed the instance, not the class.** The counter will re-diverge the moment
a pass is scoped narrower than the checkpoint gap again — which is exactly what happens if
any single sprint's closer skips or scopes its pass, or if work lands outside the sprint
chain. Nothing structural prevents the recurrence; only the zeroed starting point and a
standing expectation that each sprint advances the checkpoint.

**No mechanism was authored (C-11, stated plainly).** A fix here means changing what the
gate *measures* — coverage currency rather than commit distance — which is a redesign of an
existing enforcement surface, not a note. Landing that at a sprint close-out is a flag stop
under the Epic A authorization envelope (`docs/dev/epic-a-chain-design-corrections.md`
§11.6.5): new or redesigned enforcement is the owner's decision, not a closer's.
`decision_owner = "user"` records that.

**Sketch of the options, for whoever takes it** (none evaluated, none endorsed):

1. Redefine drift as *wiki-relevant files changed since the checkpoint that no wiki page
   cites* — coverage-shaped, so an ingested file stops counting whether or not the marker
   moved.
2. Keep the commit-distance metric but make the checkpoint **per-path** rather than
   repo-wide, so a scoped pass can advance exactly the slice it covered, truthfully.
3. Keep everything and rely on the standing per-sprint expectation, accepting that the
   counter is a tripwire for "nobody has run a pass lately" rather than a coverage measure
   — and say so in the gate's own output, which currently reads as the latter.

## Updates

### 2026-08-09 — filed at `feat/compose-wait-ux` close-out (Epic A, sprint A2)

Filed by the A2 closer, per §11.11's own "to file as a work item" instruction. The
checkpoint advance to `2a0b37a` landed on this branch; this item tracks the structural
question that advance does not answer.

### 2026-10-19 — a window-wide pass ran on `chore/wiki-checkpoint-pass`

A pass over the whole `3798e2d`→`619549a` window advanced `.last_ingest_sha`; `wiki_freshness` went from 71 to 0. **This fixed the
instance, not the class**, as the 2026-08-09 pass did. What it measured: 33 merges in the window, 23 with their own wiki record, and
18 of 42 pages with a cited symbol touched by a merge whose record did not name the page (by a symbol-overlap method, `log.md`
entry "checkpoint-advancing pass"). That is close to option 1 above: a count built from the pages' own cites (18 pages) rather than from commit
distance (71 files), though it is not the same definition. **The method lives only in that session's scratch script and is not committed.**
The 24 pages the method did not flag rest on the per-branch records; for JS and HTML the method sees a change only by word match.
No mechanism was authored here (C-11); the redesign stays the owner's call.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-fixed` (round 1, "The owner's picks, 2026-12-18"): "Close all" (rec.). This item is on the card's list ("Close as already fixed").
- **Run:** A1, close as fixed (unit `closes`), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-20 -- closed (run `loop-2026-12-19`, unit `closes`)

The owner's pick `a1-b-fixed`: "Close all" (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, "Close as already fixed"; recorded on this item by unit `picks`). Re-read at `223050db`. Where a bullet says the test fails, that was run with the fix mutated out in memory (the repo untouched). Evidence: `docs/dev/diagnosis/run-loop-2026-12-19/closes.md`, "Item 65".

- `scripts/wiki_freshness.py` `_cover` subtracts covered paths, and the CLI prints `N relevant / M covered / K un-inspected`. With `_cover` covering nothing the test fails (`assert (3, 0, 3) == (3, 2, 1)`).
- `decision_owner = "user"`: closed on the owner's pick quoted above.
