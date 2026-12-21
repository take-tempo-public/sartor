```toml
schema = 1
id = 242
kind = "item"
title = "work_items check accepts an agent closing an item whose decision owner is the user"
status = "watching"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-19"]
refs = [
  "scripts/work_items.py:312-323",
  "docs/dev/handoffs/run-loop-2026-12-18.md",
  "docs/dev/diagnosis/run-loop-2026-12-19.md",
]
summary = "The closure bar reads verified_by or closure_exception and never decision_owner; a bare close of a user item passes."
```

Filed on 2026-12-20 on `chore/run-loop-2026-12-19` (unattended run `loop-2026-12-19`, unit `file`), by the owner's
pick `a1-b-file` "File them in run A", quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md` (line
245). The line is `docs/dev/handoffs/run-loop-2026-12-18.md` part 1 line 46, quoted: "**`work_items check` accepts
closing an item whose decision owner is the user:** worth a check? `e265219a` [540]". The owner's pick `a1-guards`
"Yes, all, test first" and the program's run A1 row ("line 46's closing check") answer the question: build it.

`watching`, not `open`: the board is at its ceiling, and unit `tools1` of this same run builds the check (the run's
brief, unit `tools1`, step 2). That unit closes or updates this item.

## Seen (2026-12-20, read at `ddb7e65a`)

`scripts/work_items.py:312-323`: a `status = "closed"` item outside the grandfathered list needs a non-empty
`verified_by` or `closure_exception`. `decision_owner` is not read there, so an agent can close a `user` item with a
test path alone and the check passes.

## The rule to build (from the brief, not decided here)

Refuse a close of a `decision_owner = "user"` item unless it carries the owner's word: a `closure_exception`, or a
`verified_by` beside an Updates entry that quotes the owner. The exact rule is set from how units `closes` and
`limits` of this run closed user-owned items (`closes`: 56, 65, 218, each by `verified_by` plus an entry quoting
`a1-b-fixed`; `limits`: 67, 73, 81, 83, 221, each by a `closure_exception`), so the check accepts
every close this run made and refuses a bare one. A test first, red.

## Updates

### 2026-12-20 -- filed on `chore/run-loop-2026-12-19` (unit `file`)
