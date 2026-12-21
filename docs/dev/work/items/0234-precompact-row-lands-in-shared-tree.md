```toml
schema = 1
id = 234
kind = "item"
title = "A PreCompact ledger row lands in whatever tree the session shares, on another session's branch"
status = "watching"
decision_owner = "user"
branches = ["feat/run-loop-hardening"]
refs = [
  "scripts/enforcement/adapters/claude_context_hook.py",
  "docs/dev/work/items/0233-run-loop-hardening-from-first-run.md",
]
summary = "An idle session's compaction wrote a tracked ledger row into a tree on another branch; a gate there goes STALE."
```

Filed 2026-12-15 by the owner's pick ("File an item for a hook fix") on `feat/run-loop-hardening`.

## Seen

Item 233, "Seen while building". Session `9d6a37fd` was idle in `C:\Dev\sartor` while
`feat/run-loop-hardening` was checked out by another session. The harness compacted it
("Compacted while idle, before the prompt cache expired", its transcript at 04:56:33Z). Its
PreCompact hook then appended `{"event": "compacted", ..., "branch": "feat/run-loop-hardening"}`
to the tracked `docs/dev/ledger/9d6a37fd-….jsonl`. The branch was not that session's. The
owner had the row committed on that branch, as a true record.

## Why it matters

A tracked write during another session's gate makes `python -m scripts.gate --result` read
STALE. On the headless loop, `mark gated` is then refused and the unit parks.

## Done so far (no mechanism in the repo)

- The owner turned off idle compaction on this machine (`"idleCompaction": false`, user
  settings, 2026-12-15). That removes the idle trigger only; a working session that compacts
  still writes the row.
- The sitting rule in `docs/dev/unattended-runs.md` closes every other session in the clone
  before a run. It is unenforced.

## Open

The hook fix is the owner's decision. One shape: when the session's own branch is not the
branch checked out, the hook writes the row to the untracked spool (`.claude/state/ledger/`, as
on `main`) and not to the tracked file. This is a guard change, built at a sitting.

## Updates

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-guards` (round 1, "The owner's picks, 2026-12-18"): "Yes, all, test first" (rec.).
- **Run:** A2 ("Guards"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

**Mapping basis, stated:** the card's id does not carry this item's number, and its text was not read (the run brief forbids reading the page). The doc's 2026-12-17 run A row groups "Guards that false-block or go quiet (53, 226, 227, 229, 234)" with the cards it waits on, `a1-guards` among them. That this card covers this item is this unit's reading of that row, not a quoted fact.
