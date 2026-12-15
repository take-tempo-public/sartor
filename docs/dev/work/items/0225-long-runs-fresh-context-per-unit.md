```toml
schema = 1
id = 225
kind = "item"
title = "Long unattended runs compact about once an hour; give each unit a fresh context that reads its state from a checked queue"
status = "open"
decision_owner = "user"
branches = ["feat/run-queue-loop"]
refs = [
  "scripts/run_queue.py",
  "scripts/run_loop.py",
  "docs/dev/run-unit-orientation.md",
  "scripts/enforcement/adapters/claude_context_hook.py",
  "docs/dev/unattended-runs.md",
  "docs/dev/diagnosis/handoff-ledger-shrink-proposal.md",
  "docs/governance/charter.md",
]
summary = "Runs compact about hourly, some within 20 min. Queue, loop and /clear replay built; rehearse both shapes, owner picks."
```

Filed on 2026-12-14 (session `3283f461`) from the owner's question: "i want to be able to run longer sessions and
manage context. what changes can we make that creates a durable plan for a long session that each branch in the long
run can use as a reference to orient itself and that is updated by each branch session. then reset the context to
reclaim space". The owner then: "only interested in unattended sessions for this work"; "Probe both, then decide";
"Loop + probe only".

## Seen

- **Compactions per run**, from the `compacted` rows in `docs/dev/ledger/*.jsonl`, 2026-12-09 to 2026-12-14:
  `596a34f4` 12 branches, 3; `713a6468` 2 branches, 4, all on one branch; `e265219a` 4 branches, 3, the first 16 min
  after the `consumed` row; `105db186` 1, 18 min in; `e14eb9d9` 2, the first 21 min in; `cf8dcd44` 2; `e0b1aaa3` 2.
- **The load before any work:** AGENTS.md, CLAUDE.md, maintainer-lane.md, CLAUDE.local.md and MEMORY.md, about 74 KB,
  auto-loaded; the incoming handoff `run-picks-2026-12-14.md` 233,691 bytes, 1,407 lines; the template's read-first
  list about 1.1 MB.
- **A rebuilt context reports itself whole** (`docs/dev/diagnosis/unattended-run-2026-12-14.md`, branch A and C
  entries).
- **The SessionStart matcher had no `clear`** (`.claude/settings.json`, `startup|resume|compact` before this branch).
- **Charter W-1 Posture** (`docs/governance/charter.md`, the paragraph after W-1.4): "one branch, one session,
  sequential — no multi-agent conductor". Builder subagents writing code would need it amended; a script that starts
  one session per unit fits it as written.

- **A `compacted` row is a PreCompact firing, not a proven rebuild** (seen 2026-12-15 in this session). The row
  `"trigger": "auto", "ts": "2026-12-15T04:54:33Z"` was written to `docs/dev/ledger/3283f461-....jsonl`, and the
  session's `precompact.json` (under `~/.claude/projects/C--Dev-sartor/3283f461-.../`) holds a summary prepared in the
  background (`createdAt 2026-12-15T04:55:44Z`, `preCompactTokens 326029`, `agentKey main`), but the session
  transcript has no `compact_boundary` record (a `grep -c` returned 0) and the session went on with its whole
  context. So the per-run counts above are an upper bound on rebuilds; the 2026-12-14 run log matched its two rows to
  real summaries, the others were not checked that way.

## Built on `feat/run-queue-loop`

The queue (`scripts/run_queue.py`, statuses checked against their evidence), the loop driver (`scripts/run_loop.py`),
the orientation (`docs/dev/run-unit-orientation.md`), and the hook change (`clear` in the matcher; plan replay on
`clear`; the active run's queue view on every start).

## Open

- The rehearsal of both shapes, then the owner's pick. Nothing is adopted as a method before it.
- The handoff shrink (charter W-1.4 draft, template change, size check, migration of the carried blocks): in the
  design, the owner's yes recorded, built in a later session.
- Not addressed by this item: the harness memory stop (item 221) and stacked PRs without CI (item 224).
