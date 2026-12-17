```toml
schema = 1
id = 205
kind = "item"
title = "Internal handles still ship in clarify reasoning and recommend rationales"
status = "closed"
resolution = "The deterministic strip (hardening.strip_prose_handles) runs inside clarify, clarify_iteration and recommend_bullets, so every caller gets clean text. The model still writing handles is item 235, the owner's."
verified_by = [
  "tests/test_handle_strip.py::TestTheCallsReturnCleanText (all 3 fail with the wiring replaced by identity, pass with it; run loop-2026-12-17, unit picks)",
]
decision_owner = "agent"
branches = ["chore/board-picks-2026-12", "fix/handle-strip", "chore/run-loop-2026-12-17"]
refs = [
  "docs/dev/diagnosis/eval-calibration-run.md",
  "docs/dev/work/items/0140-llm-output-leaks-bullet-ids-and-invents-letter-date.md",
]
summary = "Handles in clarify.reasoning (40 of 132 cells) and in recommend rationales (15 of 132 first replies, one shipped)."
```

Filed on 2026-12-11 by the owner's pick ("Close + file narrow item") when item 140 closed. Item 140 holds the
history; this item holds only what the golden-v1 calibration run of 2026-12-10 still measured
(`docs/dev/diagnosis/eval-calibration-run.md`, `PROMPT_VERSION` `2026-12-10.2`, assemble mode, 132 fixtures).

**Observed in that run**

- **`clarify.reasoning`:** `q1`-style handles in the shipped text of 40 of 132 cells (182 handles). No guard rejects
  this field, so nothing was retried.
- **`recommend` rationales:** 15 of 132 first replies were rejected by the handle guard for a handle in
  `recommendations[].rationale`. 14 retries were clean. One retry leaked again and was accepted as a soft leak, so
  that cell shipped 7 handles in its rationales.
- **`analyze_synthesis`:** 1 of 132 first replies rejected for a handle in `comparison.gaps[]`; the retry was clean.

**Not known**

- Whether a user ever sees `clarify.reasoning`. Item 140 records the field as shipped; where the UI shows it was not
  checked for this item.
- Why `recommend` leaks. The replies were not read: the call log keeps no reply text.
- The rate in generate mode and in product use. Only assemble-mode eval runs were measured.

**Before any prompt change:** it needs its own branch, a `PROMPT_VERSION` bump in the same commit, and a paid
before-and-after probe (the item 140 probe cost $0.87). The spend is the owner's to approve.

## Updates

### 2026-12-11 -- filed on `chore/board-picks-2026-12`

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:29 UTC: "Build a strip in the next run after this". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded only. Not built in this session.

### 2026-12-14 -- the strip, built on `fix/handle-strip` (unattended run)

Measured first, for free, from the leak reports the 2026-12-10 records keep
(`docs/dev/diagnosis/handle-strip.md`): the page shows `clarify.reasoning` (`static/app.js:1585-1590`,
`:3514-3519`) and the recommend rationale (`static/app.js:9588-9591`), so the "Not known" line above is answered.
Of 189 leaked handles, 181 sat in parentheses; 8, in 4 sentences, were part of the sentence. Owner, question dialog,
2026-12-14: "Ordinals for bare question ids (Recommended)".

Built: a deterministic strip after the reply is parsed (`hardening.strip_prose_handles`), for `clarify`,
`clarify_iteration` and `recommend_bullets`. No prompt change and no `PROMPT_VERSION` bump. Replayed over the 188
kept snippets: no handle left in any, and every output read by hand. A read-only reviewer found eight more shapes by reading the code; each was run, confirmed and fixed
(`docs/dev/diagnosis/handle-strip.md`, "The review").

Left open: the model still writes the handles, so `recommend` still pays a retry when a rationale leaks, and the
eval leak report now counts the cleaned `clarify.reasoning` and recommend rationales (the call log still records
each rationale the guard rejected). Changing the model's behaviour needs a prompt change
and a paid probe, which is the owner's call.

### 2026-12-17 -- closed on `chore/run-loop-2026-12-17` (unattended run, unit `picks`)

Owner, scope sitting of 2026-12-16 (session `dba396da`), question dialog: "Close 205 + file remainder", and for the
test, "Write it, red first (Rec.)". The row is `docs/dev/diagnosis/board-reduction-options-2026-12-16.md:60`.

No new test was needed: the three tests in `tests/test_handle_strip.py::TestTheCallsReturnCleanText` already go
through `analyzer.clarify`, `analyzer.clarify_iteration` and `analyzer.recommend_bullets`. Run with
`analyzer._strip_clarify_reasoning` and `analyzer._strip_shown_handles` replaced by identity functions (a scratch
script that patches the module, so no production file changed; the wiring is the calls at `analyzer.py:3273`, `:3411`
and `:4421`): `3 failed`, each an `AssertionError` showing the handle still in the text (`'Design reviews (b301)
fit.' == 'Design reviews fit.'`). Run unpatched: `3 passed`.

The remainder (the model still writes the handles; `recommend` pays a retry when a rationale leaks) is filed as item
235, `deferred` on a paid before-and-after probe of a prompt change.
