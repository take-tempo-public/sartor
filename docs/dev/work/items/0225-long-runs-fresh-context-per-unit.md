```toml
schema = 1
id = 225
kind = "item"
title = "Long unattended runs compact about once an hour; give each unit a fresh context that reads its state from a checked queue"
status = "closed"
resolution = "Each unit of a long run gets a fresh headless session that reads its state from the checked run queue (scripts/run_loop.py, scripts/run_queue.py). Second measurement, run loop-2026-12-16: 5 unit sessions, 0 compactions. Closed on the owner's pick, 2026-12-16."
verified_by = [
  "tests/test_run_loop.py",
  "tests/test_run_queue.py",
  "docs/dev/diagnosis/run-loop-2026-12-16.queue.json",
]
decision_owner = "user"
branches = ["feat/run-queue-loop", "chore/handoff-ledger-shrink"]
refs = [
  "scripts/run_queue.py",
  "scripts/run_loop.py",
  "docs/dev/run-unit-orientation.md",
  "scripts/enforcement/adapters/claude_context_hook.py",
  "docs/dev/unattended-runs.md",
  "docs/dev/diagnosis/handoff-ledger-shrink-proposal.md",
  "docs/governance/charter.md",
]
summary = "Runs compact about hourly. Queue, loop, /clear replay built; headless loop adopted as a method; first real run pending."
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

- **A `compacted` row is stamped when PreCompact fires, and the rebuild can land minutes later from a summary
  that is already stale** (seen 2026-12-15 in this session). The row `"trigger": "auto", "ts":
  "2026-12-15T04:54:33Z"` was written to `docs/dev/ledger/3283f461-....jsonl`; the session's `precompact.json`
  (under `~/.claude/projects/C--Dev-sartor/3283f461-.../`) holds the summary, `createdAt 2026-12-15T04:55:44Z`,
  `preCompactTokens 326029`; the session kept working on its whole context, and the transcript's
  `compact_boundary` record is at `2026-12-15T05:04:43Z` with `"precomputed": true, "preTokens": 367487,
  "postTokens": 46153`. So the rebuilt context began from a summary about 9 minutes older than the moment it
  was applied: it called the reviewer's findings "NOT yet acted on" when they had been fixed and committed
  (`8c7a5034`) in between; only the few verbatim messages kept after it showed that. (An earlier version of
  this note, in `8c7a5034`, said no rebuild happened: it was written in those 9 minutes, from a `grep -c` that
  found no boundary yet.) What follows: the ledger row's time is not the rebuild's time, and work done
  between the two is exactly the work the summary misses; a unit should record its state through
  `run_queue.py` and commits, never trust a summary's "pending" list.

## Built on `feat/run-queue-loop`

The queue (`scripts/run_queue.py`, statuses checked against their evidence), the loop driver (`scripts/run_loop.py`),
the orientation (`docs/dev/run-unit-orientation.md`), and the hook change (`clear` in the matcher; plan replay on
`clear`; the active run's queue view on every start).

Rehearsed on 2026-12-15: the headless loop passed criteria (a) to (f) on its second attempt (the first failed on
permission mode `default`; the loop now passes `--permission-mode auto --permission-prompts none`), recorded in
`docs/dev/diagnosis/run-rehearsal-loop-2026-12-14.md`; the conductor shape worked but its context grew per unit and
its builders moved the plan approval (`docs/dev/diagnosis/run-rehearsal-conductor-2026-12-14.md`). The owner picked
"Headless loop (Recommended)"; it is written into `docs/dev/unattended-runs.md` as a second method. The plan gate no
longer lets a subagent's edit move the approval's branch stamp.

## Open

- The first real run on the loop: whether a night of real units stays clear of compaction is not shown by toy units.
  The item closes on that run's record.
- Not probed: why a `claude -p` unit ignored `.claude/settings.local.json`'s `defaultMode: bypassPermissions`
  (rehearsal attempt 1, init `permissionMode: "default"`). The loop no longer depends on it; the answer matters only if
  a run ever needs a mode the flag does not give.
- Not shown live: a unit marking itself `parked` or `stopped`, and the loop's behaviour after it (unit tests only).
- The handoff shrink: **built in part on `chore/handoff-ledger-shrink` (2026-12-15, session `8c2927c4`).** Charter
  W-1.4 amended, the template's carried section reshaped, and `scripts/verify_doc_template.py` bounds it at 150
  non-blank lines. The owner list is consolidated in
  `docs/dev/diagnosis/handoff-ledger-shrink-migration.md`. Owner's words: "Rule + owner list now (Recommended)";
  "Yes, 150 lines (Recommended)". **Still owed, unit A3:** the 398 "declared, not filed" bullets frozen in
  `docs/dev/handoffs/run-queue-loop.md` (range and hash in the migration record), each to be filed on an item,
  added to one, or closed with a reason, with the counts reconciled.
- Not addressed by this item: the harness memory stop (item 221) and stacked PRs without CI (item 224).

## Updates

### 2026-12-15 -- from the frozen "declared, not filed" lines (run loop-2026-12-15, unit a3-1)

**A git call on every session start, not acted on.** `docs/dev/handoffs/run-queue-loop.md@0b449e16`:114 (session `3283f461`) records a reviewer finding the
build left as it was: "one not acted on: a git call on every session start". Still true at `003aed45`:
`run_replay` (`scripts/enforcement/adapters/claude_context_hook.py:445-460`) calls `run_queue.runs_root`, which runs
`git rev-parse --path-format=absolute --git-common-dir` (`scripts/run_queue.py:104`, 5 s timeout) on every session
start, whether or not a run is active. The docstring (`claude_context_hook.py:450`) calls it "one small file read".
Not measured. Status unchanged; the owner closes this item.

### 2026-12-15 -- the run's compaction record (run loop-2026-12-15, unit h)

**Zero compactions in seven units.** `compacted` rows per unit session, counted in `docs/dev/ledger/<session>.jsonl`
on `main`, `chore/a3-frozen-lines-migration`, `chore/dependabot-docker-entry` and `feat/wiki-coverage-ledger`, and in
the spool `.claude/state/ledger/`: a3-1 `93af7e33` 0; a3-2 `406f34bb` 0; a3-3 `9905d86e` 0; c-218 `18ff1a39` 0; b1
`518f58b8` 0; b2 `6a09b20d` 0; h `b610bbc0` 0 when counted. No unit session has a shard. The stream logs
`logs/runs/loop-2026-12-15/<unit>.jsonl` (local, gitignored) agree: no `compact_boundary` system event in any. Unit
lengths from `loop.log`: 10.9, 12.7, 28.6, 22.4, 22.4 and 53.8 minutes; the longest is under an hour.

- **Seen live for the first time** (the "Open" list above had it as unit-tested only): b2 marked itself `parked`
  and the loop launched the next unit, h (`loop.log`, 23:18:16Z).
- **Not seen:** whether the PreCompact hook fires in a headless `claude -p` session; no unit compacted, so nothing
  exercised it. The zero rests on the stream logs as much as on the ledger.
- Outcomes: a3-3 and c-218 `pushed` (PRs #275, #276), b2 `parked` (its gate fails one classification test; the
  owner's call), h's own end is in the run log. Status unchanged; the owner closes this item.
- **Seen at the run's close:** `run_queue.py export` wrote the plan's absolute path, account name included, and
  `block-personal-detail` refused the commit. The name was replaced with `<acct>` by hand. Every export will meet this
  until the command writes a placeholder.

### 2026-12-15 -- the loop hardened from the first run's record (`feat/run-loop-hardening`, item 233)

The owner chose to build four mechanisms attended, before the next run. Item 233 holds the work: `done` needs
`gate --fast`; a pushed unit must reach `green` (`ci_wait` exit 0); units name `after`, so a park holds back only
its dependents; one run-log entry file per unit. Status unchanged; the owner closes this item (owner line 3 of
`docs/dev/handoffs/run-loop-2026-12-15.md`).

### 2026-12-15 -- watching, by the owner's pick (`chore/run-brief-loop-2026-12-16`)

Asked at the scope sitting for run `loop-2026-12-16` (session `0c15a064`, question dialog). The owner's pick, label: "Watching, after this run (Recommended)"; the option's text: "Move to watching now, and let this run's record count as the second measurement; close it at the next sitting if this run also shows no compaction." The label and the text differ on timing; this follows the text and moves it now. Status `open` to `watching`. The Open list above stays as written; run `loop-2026-12-16`'s compaction count is the second measurement.

### 2026-12-16 -- closed: the second measurement shows no compaction (`chore/close-run-loop-2026-12-16`)

Run `loop-2026-12-16` ran 5 units, each in its own headless session (`logs/runs/loop-2026-12-16/loop.log`, 07:28Z to
09:38Z). The count, taken at the morning close-out:
- The 5 unit transcripts (`logs/runs/loop-2026-12-16/{r194,i209,xpath,r207,board}.jsonl`, sessions `2eefe2a1`,
  `c5beccbc`, `aabf023e`, `967e83f6`, `1720bf2c`) hold **0** `compact_boundary` lines between them.
- No `compacted` row exists for those 5 sessions in `docs/dev/ledger/` or in the spool `.claude/state/ledger/`.

The run sitting's pick (session `0c15a064`): "close it at the next sitting if this run also shows no compaction."
Asked again at this close-out (session `dba396da`), the owner's answer: "Close it (Recommended)". Status `watching` to
`closed`. The run's exported record is `docs/dev/diagnosis/run-loop-2026-12-16.queue.json`. Not seen: the transcripts
under `logs/` are untracked, so the count can be re-taken only on this machine.
