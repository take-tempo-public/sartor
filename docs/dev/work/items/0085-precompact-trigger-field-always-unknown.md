```toml
schema = 1
id = 85
kind = "item"
title = "PreCompact payload's trigger field reads 'unknown' in 100% of historical ledger rows despite correct code handling"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-19"]
refs = [
  "scripts/enforcement/adapters/claude_context_hook.py:208-214",
  "tests/test_c12_disclosure_gate.py:156-168",
]
summary = "trigger is 'unknown' in all 52 ledger rows; the code round-trips it correctly when present -- the payload may lack it."
verified_by = [
  "tests/test_c12_disclosure_gate.py::TestM3CompactionDisclosure::test_receipt_is_written_and_counted",
  "docs/dev/ledger/: 38 compacted rows with trigger auto in 23 files, the first 2026-10-10T22:40:23Z",
]
resolution = "Real PreCompact payloads now carry trigger: every compacted row since 2026-10-10 reads auto. The stale comment in claude_context_hook.py is corrected."
```

**The observation.** Every `compacted` receipt ever written to
`docs/dev/ledger/*.jsonl` (52 rows, all history, checked this session) carries
`"trigger": "unknown"`. This looked, at first read, like the same class of
bug as D1 (the `session` field's missing environment fallback, fixed this
session in `claude_context_hook.py`) — but it is not the same bug, and was
**not** fixed alongside D1.

**Why this is a distinct, unverified finding rather than a guessed fix.**
`record_compaction()`'s handling of `trigger` is already correct and already
tested: `tests/test_c12_disclosure_gate.py:156-168` constructs a literal
payload `{"session_id": "sess-1", "cwd": ..., "trigger": "auto"}`, calls
`record_compaction()`, and asserts `record["trigger"] == "auto"` — which
passes. The code round-trips whatever value it's given correctly. Unlike
`session_id`, there is no adjacent function with a working environment-variable
fallback to copy (`_ledger_shard()` falls back to `CLAUDE_CODE_SESSION_ID`;
there is no known equivalent env var for `trigger`).

**The honest conclusion, stated rather than guessed past (C-12):** if the
code's own handling is correct and every real row is still "unknown," the
defect — if real — is upstream of this file: either real PreCompact
invocations in this harness never carry a `trigger` key in their payload at
all, or it arrives under a different name than the one `.claude/settings.json`'s
`auto|manual` matcher configuration implies. Verifying which requires
inspecting a live PreCompact payload's actual stdin content, not reasoning
from the settings.json matcher string or guessing a fallback with nothing
established to fall back to.

**No mechanism authored here.** `decision_owner = "agent"` — this is an
engineering investigation (does the payload carry the field or not, and
under what name), not a product or governance call.

## Updates

### 2026-08-11 — filed during the pre-Epic-B robustness design pass

Filed alongside the D1 fix (`session` field) in the same file, after
confirming this is a distinct, not-yet-diagnosed finding rather than the
same bug.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-fixed` (round 1, "The owner's picks, 2026-12-18"): "Close all" (rec.). This item is on the card's list ("Close as already fixed").
- **Run:** A1, close as fixed (unit `closes`), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-20 -- closed (run `loop-2026-12-19`, unit `closes`)

The owner's pick `a1-b-fixed`: "Close all" (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, "Close as already fixed"; recorded on this item by unit `picks`). Re-read at `223050db`. Where a bullet says the test fails, that was run with the fix mutated out in memory (the repo untouched). Evidence: `docs/dev/diagnosis/run-loop-2026-12-19/closes.md`, "Item 85".

- Counted over every `compacted` row in `docs/dev/ledger/`: 134 `unknown` (the last 2026-10-04T21:21:17Z), 38 `auto` (the first 2026-10-10T22:40:23Z, in 23 files). No `manual` row exists; that path is seen only in the test.
- The comment at `scripts/enforcement/adapters/claude_context_hook.py` still called this a known gap over 52 rows. Rewritten to the observation; comment only.
- Why the key appeared is not established: the line is unchanged since `1524ad75`, and the hooks went Python-direct on 2026-10-07 (`0fd590f8`), between the two dates.
- No test was made red: a comment has no behaviour. The round-trip test shows the code keeps the key; the ledger rows are the live payloads this item asked to see.
