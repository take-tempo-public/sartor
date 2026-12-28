# Unattended runs — one way a multi-hour session works while the owner is away

> **Purpose:** one method, the one used so far, for an agent session that builds and lands
> several branches with nobody watching: what is decided before the owner leaves, the order the
> work is built in, what stops a branch, and what the owner finds in the morning. Written after
> the runs of 2026-12-08, 2026-12-09, 2026-12-13 and 2026-12-14. It is **a** method, not **the**
> method: other approaches are expected for other kinds of work and other machines, and the
> section "Other ways to run" names the ones already seen. A second method, one fresh session
> per unit for runs longer than one context, has its own section. Each rule that nothing
> enforces is marked unenforced.
> **Audience:** `dev` — the owner and any agent session planning or running an unattended
> session in this repo. An outside contributor never needs it.
> **Authoritative for:** the sitting's required questions, the build order, the memory-kill
> rule, the paid-run rule and the run log. The close-out steps are in
> [`maintainer-lane.md`](maintainer-lane.md), the clauses in
> [`../governance/charter.md`](../governance/charter.md), the gate in
> [`scripts/gate.py`](../../scripts/gate.py). This page cites them and restates none.

An unattended run is an ordinary session in the owner's lane with one difference: every
question that would stop the work has to be answered before it starts.
[`maintainer-lane.md`](maintainer-lane.md) binds it. Three things are done differently from a
one-branch session, each only on the owner's word in that run's plan:

- **The confirmation to push and merge is given in advance,** at the sitting, where the lane
  asks for it at the time.
- **One handoff covers the run,** written on the last branch, where the lane writes one per
  branch.
- **Merges wait until all building is done,** where the lane lands each branch as it closes.

A plan that does not say these in the owner's words does not have them.

## When this method fits

The owner's words of 2026-12-14: "make sure that it's documented as A method and not THE method
to do this. i supect we will develop some different approaches depending on context". This one
was shaped by its conditions, and it fits while they hold:

- **One laptop shared with other work,** where the session harness stops a background gate for
  low memory. Most of the build order below exists to make that stop cheap.
- **A small number of mostly independent items,** each of which fits on one branch.
- **Work that is free to verify:** no paid call, no prompt change, nothing that needs the
  owner's eyes on a screen.
- **One orchestrating session** that holds the plan, with subagents for reading and review.

When a condition changes, the method should be re-read, not stretched. A homelab machine with
memory to spare, or a run of paid evals, would likely want a different order.

## Other ways to run

Seen or discussed so far, none adopted as a default:

- **One pull request per stack instead of one per branch.** Used for the first phase of the
  2026-12-14 run (#268, two branches). One CI run and one merge, and the plan's approval is not
  retired until the end. The cost: one red check blocks every branch in it, a failure is harder
  to place, and a revert takes the whole stack. It also departs from
  [`maintainer-lane.md`](maintainer-lane.md) step 4, so the owner says so in the plan.
- **A local gate only at the stack's tip.** Fewer gates, so fewer memory stops. The cost: no
  local gate on each branch's own tree, and CI runs Linux only, so Windows-only behaviour is
  seen once.
- **An attended sprint session,** one branch at a time with the owner present for each merge:
  the lane as written, with no advance answers needed.
- **Larger planning or orchestration on a stronger model** and the build on Opus, or Opus for
  both. The owner's note of 2026-12-14 is under "Model use".
- **One fresh session per unit, started by a script.** Adopted on 2026-12-15 as a second method;
  the next section.
- **A conductor session that dispatches a builder subagent per unit.** Rehearsed on 2026-12-15
  and not adopted (the owner's pick: "Headless loop (Recommended)"). It worked, but the
  conductor's own context grew 5,000 to 7,000 tokens a unit, the builders got no session-start
  block and no witness pause, a builder's edit moved the plan approval (fixed since in the plan
  gate), and charter W-1 Posture says "no multi-agent conductor". The record:
  [`diagnosis/run-rehearsal-conductor-2026-12-14.md`](diagnosis/run-rehearsal-conductor-2026-12-14.md).

## A second method: one fresh session per unit

For a run longer than one context window. A run on the method above compacts about once an
hour, and three runs did so 16 to 21 minutes in (the ledger rows are counted in item 225,
[`work/items/0225-long-runs-fresh-context-per-unit.md`](work/items/0225-long-runs-fresh-context-per-unit.md)).
Here no session carries the run: a script starts one fresh headless Claude Code session per
unit, and each one reads the run's state from files, does one unit, records it, and ends.

- **The queue.** `scripts/run_queue.py` holds each unit's status under the git directory (so a
  status change never makes `gate --result` stale) and changes it only on evidence:
  - `done` needs `gate --fast` (every step but the UX tier) to have passed;
  - `gated` needs the full gate;
  - `pushed` needs the remote tip, and nothing but the unit's own entry committed since the gate;
  - `green` needs the PR's head and `ci_wait` exit 0.

  A unit that ends at `pushed` is stopped by the loop. Each unit names the earlier units it
  builds on (`after`), so a park holds back only its dependents. Its module docstring is the
  reference.
- **The loop.** The owner starts `python scripts/run_loop.py --run <run>` from their own
  terminal, not from a Claude session, whose idle background shells the harness can stop. It
  launches `claude -p` per unit with `--permission-mode auto --permission-prompts none`, logs to
  `logs/runs/<run>/`, and stops when the queue says nothing may start, when a session fails or
  times out, or when a unit ends without a status. Before each unit it runs a preflight on the
  plan approval and refuses (exit 6) a unit that could not edit under it (see "One approval
  covers one line of branches"). It also refuses to start (exit 6, nothing launched, `--dry-run`
  included) when more units are waiting than `--max-units` allows (default 12). Its exit codes
  are in its docstring.
- **What a unit does** is [`run-unit-orientation.md`](run-unit-orientation.md), the same for
  every unit. Each unit starts with the queue's view in its session-start block.
- **The sitting is the same,** plus the unit list: one unit per branch, or per phase of a branch
  that will not fit one context (a branch of 2026-12-10 compacted four times). Each unit's
  `after` is decided there; mark a unit `after: []` unless it truly builds on another, so a
  park does not end the night.
- **Every other session in the clone is closed before the loop starts.** On 2026-12-15 an idle
  session was compacted by the harness, and its PreCompact hook wrote a tracked ledger row into
  the shared tree beside a branch about to gate (item 233, "Seen while building"). During a
  unit's gate, that makes `gate --result` STALE, and the unit parks. The owner also turned off
  the harness's idle compaction (`"idleCompaction": false` in the user settings, 2026-12-15).
  Unenforced: nothing checks for other sessions; item 234 holds the hook fix.
- **The run log** is the brief, `docs/dev/diagnosis/run-<run>.md`, landed on `main` before the
  loop starts, and one entry file per unit, `docs/dev/diagnosis/run-<run>/<unit>.md`
  (`run_queue.py entry`). Branches never append to the same file, which is what made
  2026-12-15's morning merges conflict.
- **The monitor** is optional: a read-only Claude session that reports every 30 minutes, set up
  below.

### The monitor: a read-only status report every 30 minutes

Runs `loop-2026-12-16` and `loop-2026-12-17` were watched this way. The monitor runs in its own
git worktree, `C:/Dev/sartor-monitor` (a detached checkout of `main`), so its hooks and any
compaction write into that tree, not the one the units gate in. Its prompt forbids every write;
it reads only the queue, the loop's log, git and the PR list.

1. Check the setup, then start the loop from its own terminal:
   `python scripts/run_loop.py --run <run> --dry-run` (last line `preflight: ok`), then
   `python scripts/run_loop.py --run <run>`.
2. In a second terminal: `cd C:\Dev\sartor-monitor`, `git checkout --detach main`, then `claude`.
   Close the previous run's monitor session first; a fresh one carries no old context. If the
   worktree does not exist, create it from the main clone:
   `git worktree add --detach ../sartor-monitor main`.
3. Paste the prompt below as the first message, with `<run>` replaced by the run id (such as
   `loop-2026-12-18`) everywhere. The first report comes about 30 minutes later; to get one at
   once, send "run a status check now".

```text
/loop 30m You are a READ-ONLY status reporter for the unattended run <run>. You run in the worktree C:/Dev/sartor-monitor; the run itself is in C:/Dev/sartor. Every unit of this run works on ONE branch, chore/run-<run>, and only the last unit (closeout) pushes and opens a PR. Hard rules: do not consume or act on any handoff; do not use Edit, Write, NotebookEdit, EnterPlanMode or ExitPlanMode at all (not even for scratch files); do not commit, check out, stash, push, pull, or run any gate, test or script other than the commands below; do not start, stop, restart or mark any unit or the loop. If anything looks wrong, REPORT it, never fix it. Each check, run only these (Bash):
1. date "+%Y-%m-%d %H:%M %Z" and date -u "+%H:%MZ"
2. python scripts/run_queue.py show --run <run>
3. tail -5 /c/Dev/sartor/logs/runs/<run>/loop.log
4. ls -t /c/Dev/sartor/logs/runs/<run>/*.jsonl | head -1   (the newest unit stream), then: tail -c 2500 <that file>   (read only the last tool call or text)
5. python -c "from scripts.gate import _available_memory_gb as f; print(round(f(),2))"
6. git -C /c/Dev/sartor status --short and git -C /c/Dev/sartor branch --show-current   (report only)
7. git -C /c/Dev/sartor log --oneline -3 chore/run-<run>   (the run's latest commits)
8. tasklist //FI "IMAGENAME eq claude.exe" //NH   (confirm the unit session is alive)
9. gh pr list --state open --head chore/run-<run>   (the closeout PR, once it exists)
Report format, at most 10 lines, starting with the time line:
TIME <local> (<UTC>)
Queue: one line per unit that is not pending (id status), plus "next: <id>"
Loop: the last loop.log line
Active unit: what it is doing now, in one sentence, and how long it has run
Memory: <GB> free
Tree: branch (expected chore/run-<run> while a unit runs), and clean / what changed
Commits: the run branch's newest commit
PR: number and CI state of the closeout PR, or "not yet"
Alerts: any park, stop, preflight refusal, hook refusal, "PLAN RETIRED", "STALE", permission denial, memory stop, gate failure, a unit past 120 minutes, or loop exit; otherwise "none"
If loop.log shows the loop has stopped, say so first with its exit reason, give each unit's final status and the PR, then use CronList and CronDelete to cancel this job. Do not report again after that.
```

The prompt assumes a run on one branch named `chore/run-<run>`, the shape since
`loop-2026-12-17`. Unenforced: the read-only rules are the prompt's words, not a permission
setting, and nothing checks that a monitor is running.

What the first real run showed (`loop-2026-12-15`, record in
[`diagnosis/run-loop-2026-12-15.md`](diagnosis/run-loop-2026-12-15.md)): no unit compacted and no
gate was stopped for memory, in 2 h 44 min. Four things cost the morning, and each now has a
mechanism (dossier [`blast-radius/run-loop-hardening.md`](blast-radius/run-loop-hardening.md)):
- A `done` unit with no repo-wide check broke a test that parked the next two units: `done`
  now needs the fast gate.
- Pushed units never waited on CI, and a required CodeQL check failed after the run: `green`.
- A park ended the run at the first unit not marked independent: `after`.
- Three branches appended to one log: the per-unit entries.

What the second run showed (`loop-2026-12-16`, its "Run record" in
[`diagnosis/run-loop-2026-12-16.md`](diagnosis/run-loop-2026-12-16.md)): five units from 07:28Z to
09:38Z, four `green` and one parked, and no compaction. Nothing stopped it, so it has no row in the
table under "What the records show", which lists what stopped a run. Its morning still cost a whole
session, and four changes follow from it. Run `loop-2026-12-17` is the first to use them:
- **One branch and one pull request per run.** Each unit pushed its own branch from `main`, so the
  morning held four run pull requests, then a fix (#287) and the close-out. `main`'s protection is
  strict, so each pull request after a merge needs a branch update and a fresh CI run before it can
  merge: six CI waits, one after another. Now the units commit in order to one run branch and one
  pull request carries the run. The cost is the one already named under "Other ways to run" for a
  pull request per stack: one red check holds back the whole night.
- **An overnight close-out unit, last in the queue.** The loop starts units in queue order, so a
  close-out placed last runs whatever the others ended as. It writes the run record, exports the
  queue, writes the handoff, pushes, opens the pull request and waits for `ci_wait` exit 0. It
  never merges; the owner merges in the morning.
- **The CHANGELOG is written once, by the close-out.** #284 and #287 each added an entry, and they
  conflicted (`1683cf93`). Units write no CHANGELOG line; their cards tell the close-out what to
  write.
- **A parked unit's record rides the shared branch.** i209 parked on a branch of its own, so its
  entry (`bc6142af`) had to be cherry-picked onto the close-out branch. On one shared branch a
  parked unit commits only its entry and leaves the tree clean for the next unit.

What the third run showed (`loop-2026-12-17`, record in
[`diagnosis/run-loop-2026-12-17/closeout.md`](diagnosis/run-loop-2026-12-17/closeout.md)): the
written step order disagreed twice with what `run_queue.py` checks. u177 committed its entry after
its fast gate and had to gate again, and the close-out had to commit its handoff before the full
gate, because `run_log_paths` admits only the entry and the export after it. The owner's answer of
2026-12-17 was "Docs-only reorder": [`run-unit-orientation.md`](run-unit-orientation.md) §4 now
puts the entry (and a close-out's handoff) before the gate, and the check is unchanged.

Unenforced: nothing checks that a run uses one branch, or that only the close-out edits the
CHANGELOG. The plan-gate order a run branch needs is under "One approval covers one line of
branches".

What the rehearsal showed (two toy units,
[`diagnosis/run-rehearsal-loop-2026-12-14.md`](diagnosis/run-rehearsal-loop-2026-12-14.md)):
every hook fired in each unit, a full gate ran and was waited on inside the headless session, and
each unit started at about 56,000 tokens and peaked near 75,000. The first attempt failed: with
no permission flag the unit started in mode `default` and every shell command was denied, which
is why the loop now passes the mode.

Stated limits (C-0): under `auto` a classifier decides each call, so a unit can be denied a
command it needs; it then stops or parks, and the queue shows it. A hand edit of the queue file
is not detected. Toy units show the mechanics, not the scale: whether a night of real units stays
clear of compaction is measured by the first real run. The memory stop above applies unchanged.

## What the records show

Read these before trusting any rule below. They are the evidence; this page is the reading of it.

| Run | Record | What stopped it |
|---|---|---|
| 2026-12-08 | [`diagnosis/overnight-run-2026-12-08.md`](diagnosis/overnight-run-2026-12-08.md) | The session harness stopped package 3's gate: "stopped because the system is running low on memory". Free memory read 1.70 GB afterwards. Branches 3 to 5 waited for the owner. |
| 2026-12-09 | [`diagnosis/unattended-run-2026-12-09.md`](diagnosis/unattended-run-2026-12-09.md) | The same stop, about a minute after a gate started with 2.82 GB free. The gate process outlived its wrapper and finished red. A later gate started at 2.21 GB and was not stopped: its default tier ran to the end and failed on one real test. |
| 2026-12-13 | [`handoffs/later-run-picks.md`](handoffs/later-run-picks.md) | The same stop on the second of three stacked branches. Branches 2 and 3 were committed without a gate and not pushed. |
| `loop-2026-12-18`, attempt 1 | [`diagnosis/run-loop-2026-12-18.md`](diagnosis/run-loop-2026-12-18.md), "Attempt 1" | Not memory: "PLAN RETIRED" at the first unit's first Write, 1.1 minutes in, nothing changed. The run branch had no commit of its own, so the brief's merge made it read as merged. The run-start commit and `run_loop.py`'s preflight now cover it. |

Three things follow, and this method is built on them:

- **The memory stop is the normal way a run ends early.** It is on record in the first three runs.
- **Free memory at the start does not predict it.** A gate was stopped at 2.82 GB and another
  ran unstopped from 2.21 GB. Two readings are a small sample. A start threshold above the gate's own floor delays work and is not
  shown to prevent anything.
- **A stopped wrapper is not a stopped gate.** On 2026-12-09 the gate kept running after its
  shell was killed. Check the process table before starting another.

## When not to run unattended

Leave the work for a sitting when it needs any of these:

- a design choice the owner has not made, or a walk-through the owner asked for;
- a spend the owner has not capped;
- a schema migration, a prompt or model-pin change, a tag or a release workflow;
- an edit to the plan gate or to a guard that governs the run itself. A fault there can stop
  the session with nobody to clear it.

## Paid runs: freeze the inputs first

The owner's rule, adopted on 2026-12-18 (pick `a2-calib`, "Adopt the rule; both modes once in
run C"; quoted in
[`diagnosis/alpha-readiness-program-2026-12-17.md`](diagnosis/alpha-readiness-program-2026-12-17.md),
"Round 2 picks"):

- **No full paid run starts until its inputs are frozen:** the cells read and fixed, and the
  rubric, the judge and the prompts settled.
- **Each full run's brief names what would make its results stale.**

It answers the owner's note on `a1-cap-calib` in the same doc: "why did we previously run
assemble if it needs run again? did more cells change? ... we need to get better at planning
these paid runs". The rule does not say what counts as a full run; a brief that is unsure asks
the owner at the sitting.

**Unenforced.** Nothing refuses a paid run on unfrozen inputs, and nothing checks a brief for its
staleness list. What would enforce it: `evals/runner.py` refusing a full paid run while the
dataset's manifest says `draft` (`evals/golden_set.py` already defines `STATUSES = ("draft",
"frozen")`), and `scripts/run_loop.py --dry-run` refusing a run whose plan allows spend when its
brief has no staleness section. Neither is built.

## The sitting, before the owner leaves

The session reviews the incoming handoff for the owner first, then asks every question below in
one sitting. Each option carries its gain, its risk and a recommendation. The answers are quoted
word for word in the plan file, and the plan is approved once through `ExitPlanMode`.

1. **Scope.** Which items, and which are named as out.
2. **Landing.** Whether approval covers each push, each PR, and each merge on
   `python -m scripts.ci_wait <n>` exit 0. The plan lists what the first push makes public.
3. **Spend.** A cap, or none. No cap means no paid call.
4. **Design defaults.** For each fork the work can reach, the owner's pick, and what the run
   does if a measurement rules the pick out. Two more for each unit:
   - **Each stop rule names the harm it prevents, and whether that harm can happen in this
     run.** On 2026-12-15 a rule meant to keep the merge guard's figure steady parked a correct
     fix, though no unit merged. The owner's answer the next morning was the fix the unit had
     found.
   - **Behaviour the run cannot observe gets the narrowest setting here,** or the unit parks
     on it. That covers what Dependabot, GitHub or a service does only after a merge. On
     2026-12-15 a Dependabot entry shipped with its tag-bump behaviour flagged and unverified,
     and Dependabot then proposed python 3.15.
5. **The memory stop.** What the run may do when the harness stops a gate. The answer of
   2026-12-14 is below.
6. **Status calls the last handoff left open.**

Unenforced: nothing checks that a plan carries these answers, the two added to question 4
included. The 2026-12-13 sitting left out question 5 although two earlier runs had hit the
stop.

**One approval covers one line of branches.** The plan gate stamps the approval to the branch
being edited and retires it when that branch merges
([`scripts/enforcement/plan_gate.py`](../../scripts/enforcement/plan_gate.py)). Any edit or
write by the main session on a branch stamps it, including a file outside the repo; a
subagent's edit stamps it only when no stamp exists, and never moves one (since 2026-12-15). So make the first edit on the
next branch before merging the one before it, or the merge retires the approval with nobody
there to give another. The run of 2026-12-14 caught this one step short of the merge; its
log has the detail. The morning close-out of `loop-2026-12-16` did not: its approval was bound
to the branch where it resolved #284's conflict, retired when #284 merged, and a second plan was
needed.

For a run on one branch the order at the sitting is: cut the brief's branch from `main` and land
the brief through its pull request, but **before merging it**:

1. cut the run branch from the brief's head;
2. **commit a run-start commit on it** (the session's own ledger file, or
   `git commit --allow-empty -m "chore(runs): start run <run>"`);
3. make the main session's first edit there (a memory file outside the repo is enough) and
   check that the stamp names the run branch;
4. then merge the brief.

The run branch then holds the brief's commits, which are on `main` once it merges, so the run's
pull request shows only the run's own. **The run-start commit is not optional.** The gate counts
a branch as merged once `main` holds its tip; a run branch with no commit of its own has its tip
in `main` the moment the brief merges, and the approval retires at the first unit's first Write.
That is how run `loop-2026-12-18`'s first attempt stopped 1.1 minutes in, while
`loop-2026-12-17`'s run branch survived on its start commit `26cf3a11`. **Enforced:**
`scripts/run_loop.py`'s preflight refuses to launch a unit whose branch has no commit beyond
`main`, has no live approval, or carries a stamp the gate would not honour (exit 6, the unit left
`pending`). Run `python scripts/run_loop.py --run <run> --dry-run` before leaving: its last line
is `preflight: ok` or the refusal.

## The build order

1. **Start.** Check the handoff pointer and record the `consumed` event, as
   [`maintainer-lane.md`](maintainer-lane.md) says. Read the handoff's own-session blocks, the
   git state and the owner's decisions page.
2. **Gate before the next branch.** Gate, push and open the pull request for a branch before
   building the one after it. A stop then leaves later work unbuilt, where it is easy to pick
   up, and not built on an ungated base.
3. **Nothing beside a gate.** While a gate runs, the session runs no reviewer, test, mutation
   script or benchmark. Those finish before the gate starts.
   [`scripts/gate.py`](../../scripts/gate.py) explains why the browser tier cannot share the
   machine.
4. **Stack, merge at the end.** Each branch is cut from the one before. Merges happen in order
   after all building, each only on `ci_wait` exit 0. Any other exit stops that pull request
   and every one behind it. **A pull request based on another branch gets no CI**
   (`.github/workflows/ci.yml` runs for pull requests to `main` only), and GitHub's move of its
   base to `main` after the merge below it starts no run either, so `ci_wait` exits 2. Close
   and reopen it to start CI (the owner's answer of 2026-12-14; item 224 holds the other options).
   On the headless loop a pushed unit must reach `green`, so **every branch a unit pushes is cut
   from `main`**, never stacked.
5. **Per code branch:** the evidence or reproduction first, the consumer list where a guard
   asks for one, one read-only reviewer told to refute, and a mutation check on each new
   assertion.
6. **One handoff, last,** on the last branch, after the results are known.

Steps 2 to 4 are prose for a single session. Unenforced there: no guard refuses a push of an
ungated tree or a build on one. The pull request's required checks are the only mechanism
behind them, and they run only once the pull request targets `main` (above). On the headless
loop, `run_queue.py` enforces what a status claims. It cannot refuse a push itself; it refuses
the `pushed` mark after an ungated push.

## Stop rules

- **A hook refusal:** name the hook and its message, and stop that branch.
- **A measurement that contradicts the plan:** record it, stop that branch, and go on only to
  work that does not depend on it.
- **Two failed attempts at one obstacle:** stop that branch with a record.
- **A compaction:** reconcile against git, the ledger and the plan file before anything else.
  After a compaction the session-start hook copies back the approved plan's decision sections
  ([`scripts/enforcement/adapters/claude_context_hook.py`](../../scripts/enforcement/adapters/claude_context_hook.py),
  `plan_replay`). It finds them by heading, so name the plan's sections as that file's
  `_PLAN_REPLAY_HEADINGS` lists them: the owner's answers, what the approval covers, the method
  and stop rules, and what is not in the run. A plan with other headings gets a pointer to the
  file and no text. Beside a `fix/*` evidence dossier the plan's share is smaller and may be
  cut. The hook adds context and blocks nothing; nothing forces the reconciliation.
  **A summary does not announce itself.** On 2026-12-14 the session wrote, after a compaction,
  that its context was still whole; it had been rebuilt from a summary. Compare the summary's
  last event with the ledger's `compacted` row before claiming anything about what survived.
- **A compaction during a gate makes it stale.** The hook appends a `compacted` row to the
  session's ledger file, a tracked file, so `python -m scripts.gate --result` then reads STALE
  although the gate passed. On 2026-12-14 the owner chose to push on such a gate once, with the
  pull request saying so; that was a one-time answer.
- **The owner's standing authority covers only what the plan names.** It never covers an escape
  hatch, a tag, a release workflow or a Dependabot pull request.

## When the harness stops a gate for low memory

The owner's answer of 2026-12-14, for the run of that night. A later run asks again.

1. Wait 10 minutes.
2. Confirm no process the session started is still running, the stopped gate's own included.
3. Retry once. The gate's own preflight decides whether it starts. Record free memory at both
   starts.
4. A second stop parks the branch: commit it with NOT GATED in the subject, leave it unpushed,
   and go on only with work that needs no gate.

The harness's notice says not to restart the command unless asked. This rule is the owner
asking, in advance, for one retry. It is not a licence to detach the gate from the harness or to
retry twice.

A mechanism in the repo for this machine's memory is out of scope by the owner's decision of
2026-10-04, recorded in
[`handoffs/chore-agent-doc-drift.md`](handoffs/chore-agent-doc-drift.md): the cause is the
shared laptop. So this page proposes no change to the gate.

**Unenforced, and accepted as a limit.** No guard checks this rule, and nothing in the repo can
stop the harness's stop; the two mechanisms item 221 proposed limit only what a stop leaves
behind (both under "Proposed, not adopted"). The owner accepted that as a limit on 2026-12-18,
and item 221 is closed on it.

## The run log

One file per run, `docs/dev/diagnosis/unattended-run-<date>.md`, appended as each step
finishes: exit codes, pull request numbers, free memory at each gate start, every stop and
what was done about it. It is created on the first branch and finished on the last. The 2026-12-13
run kept none, and its handoff had to carry the whole account.

Unenforced: nothing checks that the log exists or is current.

## What the owner finds in the morning

The handoff's own-session blocks, in this order: what the run was approved to do and whether it
finished; what landed, with commit and pull request numbers; what was seen and what was not
seen; what the owner still owes; what the session declares and did not file. A failure leads its
block. The handoff's shape is
[`AGENT_HANDOFF_TEMPLATE.md`](AGENT_HANDOFF_TEMPLATE.md).

## Model use

The owner's instruction of 2026-12-13, "be judicious with fable usage overnight", has been read
as: fixed scope, no polling turns while a gate or a check runs, bulk reading and review sent to
a cheaper model with an exact return format, and the session checking the cited lines. It is one
night's instruction, restated in each plan, and not a standing rule until the owner says so.

The owner on 2026-12-14: "continue with opus as orchestrating agent and rightsize model and effort
for the various tasks", and "we will return to fable for some larger planning and orchestrating
tasks, but opus mayb become the default depending on performnce over the next 2 days." That run
used Opus to orchestrate, Sonnet for the refuting reviewer and the wiki auditor, and Haiku for
mechanical reads. A reviewer without a shell reports reasoned findings: run each input before
acting on it. On 2026-12-14 all nine held, and two the session found while fixing them did not
come from the reviewer at all.

## Proposed, not adopted

- **A cap of three new branches a night** while the work is on this machine. Offered on
  2026-12-14 and not taken.
- **A push guard:** refuse a push unless `python -m scripts.gate --result` passes on the tree
  being pushed. The handoff commit always lands after the gate, so the guard needs a designed
  exemption first. See item 52.
- **A check that an unattended plan carries the sitting's answers.** It would live in the plan
  gate, so it is designed and built at a sitting.
- **A shorter carried ledger in the handoff.** Adopted on 2026-12-15: charter W-1.4 now asks
  for the owner's open decisions in full, a pointer to the board and this session's own
  block, within 150 lines (checked by `scripts/verify_doc_template.py`). What remains is
  migrating the earlier "declared, not filed" lines to items, a candidate unit for a run
  ([`diagnosis/handoff-ledger-shrink-migration.md`](diagnosis/handoff-ledger-shrink-migration.md)).
