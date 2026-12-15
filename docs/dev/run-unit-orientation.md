# Run unit orientation — what one unit of a long run does, start to end

> **Purpose:** the fixed instructions every unit of a long unattended run follows: how a fresh
> context orients itself from the run queue, does exactly one unit, records it, and hands over to
> the next. `scripts/run_loop.py` points each headless session here; a conductor gives the same
> file to each builder.
> **Audience:** `dev` — an agent session started as one unit of a run, and the owner who reads
> what it did.
> **Authoritative for:** the order of a unit's steps and what it leaves behind. The rules a unit
> works under are the repo's own (`AGENTS.md`, `maintainer-lane.md`, the charter); the run's
> scope, landing and stop rules are the run's approved plan; the statuses are
> `scripts/run_queue.py`. This page cites them and restates none.

You are one unit. You have no memory of the units before you; what they did is in the queue, in
git and in the run log, and nowhere else (charter C-12). Do this one unit, leave the record, and
end. Never start a second unit.

## 1. Orient (read only)

1. `python scripts/run_queue.py show`. The session-start hook printed the same view; read it
   again, it may have changed. Your unit is the one marked **Active** (the loop started it), and
   the **card** is the note the unit before you left.
2. The approved plan the queue names: read its owner's answers, what the approval covers, the
   method and stop rules, what is not in the run, and your unit's own section. Not the rest.
3. `git status` and `git log --oneline -8`. The tree must be clean; if it is not, stop (step 6).
4. The run log `docs/dev/diagnosis/run-<run>.md`, its last entry only.
5. Do **not** read the last handoff whole. The plan quoted what the run needs from it.

## 2. Branch

Your unit's branch is in the queue. If it exists, check it out. If not, create it from the tip
the unit before you left (its `@head` in the queue), or from `main` when your unit is marked
independent. The first Edit or Write after the prompt pauses once (the item-87 witness); re-run
the identical call.

## 3. Work

Do what your unit's section of the plan says, under every repo rule: evidence before a fix
(C-7), consumers before a shared change (C-10), tests red first, a hook refusal named and not
bypassed. Write each hard-won fact to its durable home in the turn you learn it (C-8): you may be
compacted, and nothing else will carry it.

A unit that turns out larger than one context should end early as `done` at a commit, with a
card that says exactly what is left. The next unit picks it up; that is the design, not a
failure.

## 4. Gate, when the plan asks for one on this unit

Nothing else runs beside a gate (`unattended-runs.md`, "The build order"). The gate outlasts the
tool's foreground limit, so:

1. Start `python -m scripts.gate` in the background, its output to a log file in your scratchpad.
2. Wait in the **foreground**: `python scripts/run_queue.py wait-gate <log>` (exit 0 passed, 1
   failed, 2 still running; repeat on 2). Never end your turn to wait for a notification.
3. On a pass: `python scripts/run_queue.py mark <unit> gated`. It checks
   `python -m scripts.gate --result` itself and refuses otherwise.
4. A harness memory stop: the plan's memory-stop rule applies.

## 5. Record

1. Append an entry to the run log `docs/dev/diagnosis/run-<run>.md`: what was done, commits,
   the gate's result lines, free memory at the gate's start, every stop and refusal, and what
   was **not** seen. Commit it on your branch.
2. Push and open a pull request only if the plan's approval covers it, and only for a `gated`
   unit; then `mark <unit> pushed`. It checks the remote tip, a clean tree, and that nothing
   but this run log was committed after the gated commit (anything else needs a new gate).
3. `python scripts/run_queue.py card "<text>" --by <unit>`: what the next unit must know (what
   is half-done, what to read first, what you ruled out). Short; it is printed into the next
   context.

## 6. End

Mark your unit, exactly once, and end the session with a summary of at most ten lines:

- `done` (committed, clean tree), `gated` or `pushed`, when the work is finished;
- `parked --note "<why>"`, for a stop rule that leaves the run able to go on (a second memory
  stop, two failed attempts, a measurement that contradicts the plan);
- `stopped --note "<why>"`, when no unit should run after you (a hook refusal on something the
  run depends on, a fault in the run's own machinery, anything that needs the owner).

A status you cannot reach is itself the finding: `run_queue.py` refuses a status its evidence
does not back. Do not work around a refusal; park or stop with its message as the note. If you
end without marking, the loop marks you `stopped` and the run ends.

Never run `close` or `export`: the loop closes a run whose units all finished, and the owner
closes a stopped or parked one after reading it, with `run_queue.py export` first to keep the
queue as a record beside the run log.
