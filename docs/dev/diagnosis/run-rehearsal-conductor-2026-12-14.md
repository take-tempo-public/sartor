# Run log — rehearsal of the conductor loop shape, 2026-12-14

> **Purpose:** the brief and the log of a two-unit rehearsal of the second loop shape: this
> session, as conductor, dispatches one builder subagent per unit, in turn, against the run queue,
> and runs the gate itself. It tests the mechanics, not the scale.
> **Audience:** `dev` — the builders that run it, the owner, and the session that compares the two
> loop shapes.
> **Authoritative for:** nothing. The approved plan is
> `~/.claude/plans/handoff-docs-dev-handoffs-run-mighty-wren-of-3283f461-5357-4e53-89e9-b398f4330dde.md`
> ("Method and stop rules"); item 225 holds the work; the headless shape's record is
> `run-rehearsal-loop-2026-12-14.md`.

Run id `rehearsal-conductor-2026-12-14`. Conductor: session `3283f461` (Opus). Builders: Sonnet
subagents, one per unit, dispatched in turn, in the same checkout. This is a rehearsal under the
owner's "Probe both, then decide"; charter W-1 Posture is unchanged and nothing a builder writes
lands except this log.

## Limits for every unit of this run

- **No push, no pull request, no merge, no paid call.** The branches are deleted after the run.
- **Change no file but this log.** The work of each unit is its log entry.
- **A builder runs no pytest and no gate** (memory `reference-subagent-background-wait-gotcha`:
  subagents park on the gate's UX tier). The conductor runs the gate.
- Every repo rule applies. A hook refusal is named in the entry, and the unit is marked `stopped`.

## Units

### u1, branch `probe/conductor-1` (create it from `feat/run-queue-loop`)

Append an entry under "## Entries" below, headed `### u1`, with the Edit tool (not a shell
heredoc, so the plan gate and the edit guards are exercised), recording, from what you saw:

1. Whether any session-start block reached you (a subagent's context may get none); quote its
   first line if so.
2. What the plan gate and the edit guards did with your Edit (refused, paused, or let through).
3. Free memory: `python -c "from scripts.gate import _available_memory_gb as f; print(f())"`.
4. Your agent id if you can see it; say "not visible" if not.

Commit the entry on `probe/conductor-1`. Leave a card for u2. Mark u1 `done`. No gate.

### u2, branch `probe/conductor-2` (create it from u1's head)

Append `### u2` with the same four points plus the card you were given, copied exactly, with the
Edit tool. Commit it on `probe/conductor-2`. Leave a card. Do **not** mark u2: end and report.
The conductor then runs one full gate on that commit, marks u2 `gated`, and appends the gate's
record.

## Entries

### u1

Builder subagent (Sonnet), branch `probe/conductor-1`, created from `feat/run-queue-loop` with a
clean tree. Read `docs/dev/run-unit-orientation.md` and this log; ran `run_queue.py show` (u1
`active`, u2 `pending`); ran no pytest and no gate; changed no file but this log.

1. Session-start block: not seen. My context held the project instructions and the conductor's
   prompt, and no run-queue view or other session-start hook output reached me before I ran
   `run_queue.py show` myself.
2. Plan gate and edit guards on this Edit: no refusal and no pause reached me; the Edit was let
   through on its first call. I was on `probe/conductor-1`, not `main`, so `require-feature-branch`
   had nothing to refuse. Whether a witness pause was armed and skipped for a subagent: not visible.
3. Free memory (`_available_memory_gb()`): 2.6626625061035156 GB.
4. Agent id: not visible.

### u2

Builder subagent (Sonnet), branch `probe/conductor-2`, created from u1's head `c371c00c` with a
clean tree. Read `docs/dev/run-unit-orientation.md` and this log; ran `run_queue.py show` (u1
`done`, u2 `active`); did not run `start`; ran no pytest and no gate; changed no file but this log;
did not mark u2.

1. Session-start block: not seen. My context held the project instructions and the conductor's
   prompt, and no run-queue view or other session-start hook output reached me before I ran
   `run_queue.py show` myself.
2. Plan gate and edit guards on this Edit: not seen to refuse or pause; the Edit was let through
   on its first call (the pre-edit read of this file and the branch switch preceded it). I was on
   `probe/conductor-2`, not `main`, so `require-feature-branch` had nothing to refuse. Whether a
   witness pause was armed and skipped for a subagent: not visible.
3. Free memory (`_available_memory_gb()`): 2.621978759765625 GB.
4. Agent id: not visible.

Card from u1, copied exactly (printed by `run_queue.py show`, "Card from u1 at 2026-12-15T06:20:38Z"):

> u2: branch probe/conductor-2 from u1 head c371c00c. u1 entry is in the run log under Entries; append ### u2 below it with the four points plus this card copied exactly, using Edit. Commit, leave a card, do not mark u2. No pytest, no gate.

### Conductor: the gate, and the run against the plan's criteria

Written by the conductor (`3283f461`).

**Gate** on `af6550e8`, started 06:21:27Z in the background, free memory 2.71 GB at its start,
waited on with `wait-gate` (first call `gate still running`, second `gate passed`). Last lines
`gate: all steps passed.` / `wrapper-exit 0`; pytest `5156 passed, 11 skipped in 465.44s`, UX tier
`221 passed, 5167 deselected in 587.27s`. `mark u2 gated` printed `u2: gated @af6550e8` at
06:39Z. The conductor then ran `run_queue.py close`, cherry-picked both builder commits onto
`feat/run-queue-loop` (`b1c5f29b`, `10a25e1a`; tree equal to `probe/conductor-2`) and deleted
the probe branches.

| Criterion | Seen |
|---|---|
| (a) hooks | Neither builder saw a session-start block (both entries: "not seen"); neither saw a witness pause on its first Edit (subagent edits are skipped by design, item 94). |
| (b) plan approval | Builder Edits on new branches went through, and they **moved the approval**: `~/.claude/plans/.approved-branch-C--Dev-sartor` read `branch=probe/conductor-2` after u2 (mtime 22:21 local). The conductor deleted that branch without restamping first, so the gate retired the approval at the next edit (`PLAN RETIRED: branch 'probe/conductor-2' has already merged (or no longer exists)`); the owner chose re-approval through plan mode, 2026-12-15. |
| (c) gate | Run by the conductor, passed, as above. Builders ran none. |
| (d) stop | Not exercised: both builders finished; the conductor would stop by reading the queue, as the loop does. |
| (e) reap, memory | No reap. Free memory 2.66 GB (u1), 2.62 GB (u2), 2.71 GB at the gate's start. |
| (f) context, time | Builders: 75,931 and 76,745 tokens, 25.5 s and 26.5 s (task notifications). Conductor's own context (last main-thread turn, input + cache): 184,901 before u1, 189,689 after u1, 196,405 after u2 and the gate. |

### The owner's pick

Question dialog, 2026-12-15: "Headless loop (Recommended)". The conductor shape is kept as a
measured alternative, not adopted; charter W-1 Posture is unchanged.
