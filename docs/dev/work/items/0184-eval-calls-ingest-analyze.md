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
summary = "Call evals: extract_experiences, analyze_*, clarify, iterate_clarify. Deterministic part blocks v1.1.0."
```

Step 4 of the eval redesign build order: docs/dev/eval-redesign-design.md section 9, row 4. Scope lives there.
Per owner decision 2, the deterministic-check eval for each kind blocks the v1.1.0 cut; judged parts may follow.

## Updates

### 2026-12-09 -- blocked_on corrected after items 183 and 191 closed

Items 183 and 191 are closed (191 on the owner's decision of 2026-12-09), so the old `blocked_on` was false. What still blocks this item is item 194 (open): the full calibration run, tier sizes, retiring `evals/fixtures/synthetic/` and the freeze of golden-v1.

### 2026-10-20 -- filed during docs/eval-redesign-decisions

### 2026-12-15 -- from the frozen declared-not-filed lines (run `loop-2026-12-15`, unit a3-3, `chore/a3-frozen-lines-migration`)

An output property of `analyze_extraction` that nothing checks. A call eval for the analyze kinds is
where a quoted-phrase fidelity check would live. Status unchanged.

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:695 (session `extraction-placement-handle-leak`): **4 of 222 quoted bullet phrases in the after arm are not word for word** (a dropped comma, a tense change, two rewordings). Nothing downstream checks a quoted phrase; `keyword_placement` is passed as JSON into the synthesis, clarify and generate prompts and shown in the UI. Not measured further; not filed.
