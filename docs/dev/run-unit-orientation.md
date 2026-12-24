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

1. `python scripts/run_queue.py show`. The session-start hook printed the same queue with the
   newest card only; read it again, it may have changed. Your unit is the one marked **Active**
   (the loop started it). `show` prints every **card**, the notes the units before you left,
   oldest first; the last is from the unit just before you.
2. The approved plan the queue names: read its owner's answers, what the approval covers, the
   method and stop rules, what is not in the run, and your unit's own section. Not the rest.
3. `git status` and `git log --oneline -8`. The tree must be clean; if it is not, stop (step 6).
4. The run's brief `docs/dev/diagnosis/run-<run>.md`: your unit's section only. The entry of
   the unit your unit depends on (the queue's `[after …]`), in `docs/dev/diagnosis/run-<run>/`,
   if your unit has one.
5. Do **not** read the last handoff whole. The plan quoted what the run needs from it.

## 2. Branch

Your unit's branch is in the queue. If it exists, check it out. If not, create it from the tip
of the unit it depends on (its `@head` in the queue), or from `main` when it depends on none.
A branch that will be pushed comes from `main`: a pull request stacked on another branch gets
no CI (item 224), so it can never reach `green`. The first Edit or Write after the prompt
pauses once (the item-87 witness); re-run the identical call.

## 3. Work

Do what your unit's section of the plan says, under every repo rule: evidence before a fix
(C-7), consumers before a shared change (C-10), tests red first, a hook refusal named and not
bypassed. Write each hard-won fact to its durable home in the turn you learn it (C-8): you may be
compacted, and nothing else will carry it.

Tool notes, each from run loop-2026-12-15 (unenforced except where named):

- Call `python -m ruff` and `python -m mypy .`, never a bare `ruff` (`verify-binary-on-path`
  refuses it) and never `mypy` on a file list: b2's two-file mypy missed an error in a test, and
  its gate failed on it. The fast gate in step 4 enforces the whole-tree run.
- Edit a gated surface (`scripts/enforcement/blast_radius.py`) only with Edit or Write, never
  with a script run through the shell: `require-consumer-enumeration` cannot see a shell write
  (b1 did it once and reverted).
- When a reviewer finds that a change rests on behaviour the run cannot observe (what
  Dependabot, GitHub or another service will do once merged), take the narrower setting, or
  park the unit with the finding as the note. Do not merely reword a comment. c-218 reworded
  one, and Dependabot then proposed python 3.15.
- A stop rule in the plan names the harm it prevents. If that harm cannot happen in this run
  (no unit merges, for one), say so in your entry and do not park on it alone. When the rule
  names no harm, it binds as written.

A unit that turns out larger than one context should end early as `done` at a commit, with a
card that says exactly what is left. The next unit picks it up; that is the design, not a
failure.

## 4. Gate: the fast gate for `done`, the full gate for `gated`

Every unit gates. A unit that ends `done` passes the **fast gate**, `python -m scripts.gate
--fast` (every step but the UX tier); a unit the plan pushes passes the **full gate**,
`python -m scripts.gate`. `run_queue.py` refuses `done` without a fast pass (or a full one) on
the committed tree. Run loop-2026-12-15's b1 ended `done` on its own files' tests; the
repo-wide test it broke parked the next two units.

Nothing else runs beside a gate (`unattended-runs.md`, "The build order"). The gate outlasts the
tool's foreground limit, so:

1. Commit first: the work **and your entry** (§5 step 1), written up to the gate. The gate binds
   the commit it ran on, so the order is fixed by `run_queue.py`, not by taste:
   - `mark done` checks the fast gate against HEAD. Nothing may be committed after a fast gate;
     its result lines go in your card (§5 step 4), not the entry. Run loop-2026-12-17's u177
     committed its entry after the gate and had to gate twice.
   - Between a full gate and `mark pushed`, `run_log_paths` admits only your own entry and the
     queue export. A `gated` unit may add the gate lines to its entry then, nothing else. A
     close-out writes and commits its handoff **before** the full gate.

   (Owner's answer, 2026-12-17: "Docs-only reorder"; the check itself is unchanged.) Then start
   the gate from a foreground call, its log in your scratchpad:
   `nohup python -m scripts.gate --fast > <log> 2>&1 &` (no `--fast` for the full gate).
   Detach it that way, never the harness's `run_in_background`, which can kill the gate
   partway. The method is Gate #1 in [`n1-baseline-pipeline.md`](n1-baseline-pipeline.md).
2. Wait in the **foreground**: `python scripts/run_queue.py wait-gate <log>` (exit 0 passed, 1
   failed, 2 still running; repeat on 2). Never end your turn to wait for a notification.
3. On a pass, mark the unit:
   - `python scripts/run_queue.py mark <unit> done` checks `gate --result --fast`;
   - `mark <unit> gated` checks `gate --result`, which refuses a fast run.
4. A harness memory stop: the plan's memory-stop rule applies.

## 5. Record, push, and wait for CI

1. `python scripts/run_queue.py entry <unit>` creates your own entry file,
   `docs/dev/diagnosis/run-<run>/<unit>.md`. Write in it what was done, the commits, the gate's
   result lines (a `gated` unit only; §4 step 1), free memory at the gate's start, every stop
   and refusal, and what was **not** seen. Commit it on your branch **before the gate** (§4
   step 1). Never edit the brief or another unit's entry.
2. Push and open a pull request only if the plan's approval covers it, and only for a `gated`
   unit. Then `mark <unit> pushed`. It checks the remote tip, a clean tree, and that nothing but
   your own entry was committed after the gated commit (anything else needs a new gate).
3. **A pushed unit is not finished until CI is green.**
   1. Start `python -m scripts.ci_wait <pr>` in the background, its output to a log.
   2. Wait in the foreground with `python scripts/run_queue.py wait-ci <log>` (exit 0 green, 1
      not green, 2 still running; repeat on 2).
   3. On green, `mark <unit> green --pr <pr>`. It re-checks the PR's head and `ci_wait` itself.
   4. On anything else (a failed check; exit 3, a rerun or a stall; exit 4, a base that is
      not `main`, so no CI will run; exit 8, the deadline; exit 2, an error), read the log's
      tail. Exit 1 allows **one fix round**: fix, commit, full gate, `mark <unit> gated`,
      push, `mark <unit> pushed`, wait again. Exits 2, 3, 4 and 8, and a second red, park the
      unit with the verdict as the note.
   5. Do not commit after `green`. The verdict lives in the queue's event; the owner's
      `export` keeps it.
4. `python scripts/run_queue.py card "<text>" --by <unit>`: what the next unit must know (what
   is half-done, what to read first, what you ruled out). Short; it is printed into the next
   context.

## 6. End

Mark your unit, exactly once, and end the session with a summary of at most ten lines:

- `done` (committed, clean tree, fast gate passed), `gated`, or `green` (a pushed unit), when
  the work is finished. A unit left at `pushed` is stopped by the loop, and the run ends;
- `parked --note "<why>"`, for a stop rule that leaves the run able to go on (a second memory
  stop, two failed attempts, a second red CI, a measurement that contradicts the plan). Only
  the units that depend on yours wait; the rest of the run goes on;
- `stopped --note "<why>"`, when no unit should run after you (a hook refusal on something the
  run depends on, a fault in the run's own machinery, anything that needs the owner).

A status you cannot reach is itself the finding: `run_queue.py` refuses a status its evidence
does not back. Do not work around a refusal; park or stop with its message as the note. If you
end without marking, the loop marks you `stopped` and the run ends.

Never run `close` or `export`: the loop closes a run whose units all finished, and the owner
closes a stopped or parked one after reading it, with `run_queue.py export` first to keep the
queue as a record beside the run log.
