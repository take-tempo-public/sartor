```toml
schema = 1
id = 207
kind = "item"
title = "recommend_summary returns invalid JSON on about a quarter of first replies"
status = "open"
decision_owner = "user"
branches = ["chore/board-picks-2026-12"]
refs = [
  "docs/dev/diagnosis/eval-calibration-run.md",
  "docs/dev/diagnosis/owner-options-2026-12.md",
]
summary = "31 of 132 recommend_summary and 14 of 132 recommend first replies were invalid JSON; retries passed; replies unread."
```

Filed on 2026-12-11 at the owner's direction, from the golden-v1 calibration run of 2026-12-10
(`docs/dev/diagnosis/eval-calibration-run.md`, assemble mode, 132 fixtures, `PROMPT_VERSION` `2026-12-10.2`).

**Observed** (the `rejection` field item 203 added to the call log)

| Call | First replies | Not valid JSON |
|---|---|---|
| `recommend_summary` | 132 | 31 |
| `recommend` | 132 | 14 |
| `analyze_synthesis` | 132 | 3 |

- Every one of these retries was accepted, so no fixture failed. The cost is a second call on about a quarter of
  runs, and the wait for it.
- Both `recommend` calls run on the Haiku pin.

**Not known**

- **What the invalid replies look like.** The call log keeps no reply text, by design, so the cause is unread:
  a code fence, a trailing sentence, a cut-off reply and an unescaped quote are all possible and none was seen.
- Whether the rate is the same in product use. Only eval runs were measured.
- Whether this is new. The 2026-11-01 subset run's rows carried no rejection reason.

**Proposed first step (needs the owner's spend approval):** a first-reply probe that keeps the raw replies, as the
item 140 probe did. That probe cost about $0.25 a pass. Read the replies before proposing any prompt change; a
change needs its own branch and a `PROMPT_VERSION` bump.

## Updates

### 2026-12-11 -- filed on `chore/board-picks-2026-12`

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:16 UTC: "Read the replies in a later run, then report". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded only. Nothing was read in this session.
