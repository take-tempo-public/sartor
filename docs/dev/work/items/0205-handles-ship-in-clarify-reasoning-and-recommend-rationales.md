```toml
schema = 1
id = 205
kind = "item"
title = "Internal handles still ship in clarify reasoning and recommend rationales"
status = "open"
decision_owner = "agent"
branches = ["chore/board-picks-2026-12"]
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
