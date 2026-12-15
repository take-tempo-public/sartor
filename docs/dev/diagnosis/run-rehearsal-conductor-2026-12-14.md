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
