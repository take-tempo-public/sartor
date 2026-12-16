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
