```toml
schema = 1
id = 184
kind = "item"
title = "Eval redesign step 4: call evals for ingest and analyze kinds"
status = "blocked"
blocked_on = "item 194 is open: the full calibration run, tier sizes, retiring evals/fixtures/synthetic/ and the freeze of golden-v1"
depends_on = [183, 191, 194]
decision_owner = "agent"
epic = 180
branches = ["feat/eval-calls-ingest-analyze"]
refs = ["docs/dev/eval-redesign-design.md"]
summary = "Call evals: extract_experiences, analyze_*, clarify, iterate_clarify, generate*. Deterministic part blocks v1.1.0."
```

Step 4 of the eval redesign build order: docs/dev/eval-redesign-design.md section 9, row 4. Scope lives there.
Per owner decision 2, the deterministic-check eval for each kind blocks the v1.1.0 cut; judged parts may follow.
In scope as well (owner, 2026-10-22, epic 180): a single-call eval of `generate` and one of `generate_cover_letter`, each taking a captured `context_set` as input, so tuning either prompt does not re-run `analyze`.

## Updates

### 2026-12-09 -- blocked_on corrected after items 183 and 191 closed

Items 183 and 191 are closed (191 on the owner's decision of 2026-12-09), so the old `blocked_on` was false. What still blocks this item is item 194 (open): the full calibration run, tier sizes, retiring `evals/fixtures/synthetic/` and the freeze of golden-v1.

### 2026-10-20 -- filed during docs/eval-redesign-decisions

### 2026-12-15 -- from the frozen declared-not-filed lines (run `loop-2026-12-15`, unit a3-3, `chore/a3-frozen-lines-migration`)

An output property of `analyze_extraction` that nothing checks. A call eval for the analyze kinds is
where a quoted-phrase fidelity check would live. Status unchanged.

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:695 (session `extraction-placement-handle-leak`): **4 of 222 quoted bullet phrases in the after arm are not word for word** (a dropped comma, a tense change, two rewordings). Nothing downstream checks a quoted phrase; `keyword_placement` is passed as JSON into the synthesis, clarify and generate prompts and shown in the UI. Not measured further; not filed.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-52` (round 1, "The owner's picks, 2026-12-18"): "Yes, code first, paid runs after the freeze" (rec.). The card is handoff line 52, not item 52: the doc's handoff-line table routes "52 | `a1-52`", and that line asks "May item 184's run-size flags start before golden-v1 is frozen?"
- **Run:** B ("step 4's run-size flags"; "184's scope") and G (184), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-26 -- scope text brought up to date (run `b-evalprep`, unit `tiers`)

The two single-call evals the owner added on 2026-10-22 (`generate`, `generate_cover_letter`) were in the design doc's
section 9 row 4 and on epic 180, but not here. They are now. Status unchanged.

### 2026-12-26 -- the run-size flags are built (run `b-evalprep`, unit `flags`)

`--eval`, `--group`, `--affected-by` and `--full` work in `evals/runner.py`, tested without a paid call. They select
from the catalog, so each call eval this item adds is picked up when its entry turns `covered`. Until then a covered
kind is scored through the finished document. What this item still has to settle for them:

- How a single-call case is run: today `resolve_selection` hands cases and rubrics to the whole pipeline.
- `sentinel` membership (one case per kind); the group is empty and `--group sentinel` is refused.
- Whether `--full` should run both the generate and the assemble flow; it runs one mode and names what it left out.

Details: `docs/dev/diagnosis/run-b-evalprep/flags.md`. Status unchanged: the call evals wait for item 194.
