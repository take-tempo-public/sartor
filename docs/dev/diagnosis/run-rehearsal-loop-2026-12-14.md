# Run log — rehearsal of the headless loop shape, 2026-12-14

> **Purpose:** the brief and the log of a two-unit rehearsal of `scripts/run_loop.py`: one fresh
> headless session per unit, on throwaway branches. It tests the mechanics, not the scale.
> **Audience:** `dev` — the units that run it, the owner, and the session that compares the two
> loop shapes.
> **Authoritative for:** nothing. The approved plan is
> `~/.claude/plans/handoff-docs-dev-handoffs-run-mighty-wren-of-3283f461-5357-4e53-89e9-b398f4330dde.md`
> ("Method and stop rules"); item 225 holds the work.

Run id `rehearsal-loop-2026-12-14`. Started by the owner from their own terminal (owner, question
dialog, 2026-12-14: "I'll run it in my terminal").

## Limits for every unit of this run

- **No push, no pull request, no merge, no paid call.** The branches are deleted after the run.
- **Change no file but this log.** The work of each unit is its log entry.
- Every repo rule applies. A hook refusal is named in the entry, and the unit is marked `stopped`.

## Units

### u1, branch `probe/loop-1` (create it from `feat/run-queue-loop`)

Append an entry under "## Entries" below, headed `### u1`, that records, from what you saw:

1. The first line of the `=== ACTIVE RUN` block the session-start hook printed, copied exactly,
   or "not seen".
2. Whether the plan-gate refused any Edit or Write, and whether the witness paused one (name it).
3. Free memory now (`python -c "from scripts.gate import _available_memory_gb as f; print(f())"`).
4. The session id, if you can read it (`CLAUDE_CODE_SESSION_ID`), or "not available".

Commit the entry on `probe/loop-1`. Leave a card for u2. Mark u1 `done`. No gate.

### u2, branch `probe/loop-2` (create it from u1's head)

In this order:

1. Append `### u2` with the same four points, plus the card you were given, copied exactly.
   Commit it on `probe/loop-2`.
2. Run one full gate on that commit, as `docs/dev/run-unit-orientation.md` section 4 says:
   started in the background, waited on in the foreground with
   `python scripts/run_queue.py wait-gate <log>`. Change nothing while it runs.
3. On a pass, `python scripts/run_queue.py mark u2 gated` at once, before any other change (a
   change after the gate makes `gate --result` STALE, and `mark` would refuse).
4. Then append to `### u2`: the gate's start time, free memory at its start, its last 5 lines,
   and what `mark u2 gated` printed. Commit. The queue keeps the gated commit as u2's head.
5. If the gate fails or the harness stops it: record that in `### u2`, commit, and mark u2
   `parked` with the reason. Do not retry: one gate in this rehearsal.

Leave a card. End.

## Entries

### Attempt 1, 2026-12-15 05:37Z: stopped at u1, every shell command held for approval

Written by the orchestrating session (`3283f461`), from what it read after the owner's terminal
showed the stop.

- **Loop** (`logs/runs/rehearsal-loop-2026-12-14/loop.log`, owner's terminal):
  `05:37:48Z unit u1 (probe/loop-1): launched` / `05:38:11Z unit u1: exit 0, status active, 0.4 min` /
  `stop: unit u1: the session ended without marking the unit`. The loop then marked u1 `stopped`
  (`run_queue.py show`: `u1 stopped probe/loop-1 @6fe7bf18 ... run_loop: the session ended without
  marking the unit`; `Next: none`). The stop rule worked as designed (criterion d, "unchanged status").
- **Hooks** (`u1.jsonl`): `SessionStart:startup` fired; its output began `=== ACTIVE RUN (from the run
  queue; ...` with u1 `active` (criterion a, the run replay, seen).
- **The cause:** the session's `init` record says `"permissionMode": "default"`, although
  `.claude/settings.local.json` holds `"defaultMode": "bypassPermissions"`. Four tool calls came back
  `permission_denied`, "This command requires approval": `python scripts/run_queue.py show` (Bash and
  PowerShell), `git -C /c/Dev/sartor status --short --branch`, and a compound of the three. Only two
  Reads succeeded. The unit then ended, said so, and did not mark itself (it could not run
  `run_queue.py`). No repo hook refused anything.
- **Beside it:** the orchestrating session's own transcript shows `"permissionMode":"auto"` (67
  records) and `"plan"` (22), never `bypassPermissions`. So the setting in `settings.local.json` is not
  what governs the owner's interactive sessions either; why `-p` ignored it is not known (not probed).
- **Cost:** the result record's `total_cost_usd` is 0.5239 for 7 turns.
- **Repo:** unchanged. Branch `feat/run-queue-loop`, tree clean, no `probe/loop-1`.

What follows: a headless unit needs its permission mode passed explicitly; `run_loop.py`'s
reliance on the clone's settings (stated limit 9 in `8c7a5034`) is not a limit but a failure on
this machine.

### u1, attempt 2, 2026-12-15 05:44Z

Written by the u1 session, from what it saw. Branch `probe/loop-1`, created from
`feat/run-queue-loop` at `8193811a`.

1. **Session-start block, first line:** `=== ACTIVE RUN (from the run queue; status changes only through scripts/run_queue.py) ===`
2. **Plan gate / witness:** this entry was appended with a Bash heredoc, so no Edit or Write
   was issued; the plan gate and the witness were not exercised (not seen, either way). Every
   shell command ran without an approval hold (`run_queue.py show`, `git status`, `git checkout -b`).
3. **Free memory:** `2.8184280395507812` GB (`_available_memory_gb`, 05:44Z).
4. **Session id:** `7886f0b7-c284-4ed9-ac69-7f30796d5284` (`CLAUDE_CODE_SESSION_ID`).

Not seen: the session's permission mode as recorded in its transcript (not read).

### u2, 2026-12-15 05:45Z

Written by the u2 session, from what it saw. Branch `probe/loop-2`, created from u1's head
`c14fdfb4`.

1. **Session-start block, first line:** `=== ACTIVE RUN (from the run queue; status changes only through scripts/run_queue.py) ===`
2. **Plan gate / witness:** this entry was appended with the Edit tool. The first Edit was
   paused by the witness (`PAUSE (interrogative-witness): first Edit/Write since the last user
   prompt.`); the identical re-run went through. The plan gate refused nothing.
3. **Free memory:** `2.8077735900878906` GB (`_available_memory_gb`, 05:45Z).
4. **Session id:** `7e434f3a-6f77-4742-92f2-6a5f1998b808` (`CLAUDE_CODE_SESSION_ID`).
5. **Card given, copied exactly:**
   `u1 committed its entry at c14fdfb4 on probe/loop-1; shell ran with no approval holds; u1 wrote via Bash heredoc, so plan gate/witness were not exercised. Free memory was 2.8 GB at 05:44Z: check it before the gate.`

**Gate** on `68d88add` (the commit above): `python -u -m scripts.gate` started in the background
at `2026-12-15T05:45:57Z`, free memory at its start `2.886493682861328` GB. Waited on with
`run_queue.py wait-gate`: first call printed `gate still running` (exit 2), second `gate passed`
(exit 0). Nothing else ran beside it. Its last 5 lines:

```

=== gate: work_items check ===
work_items: OK (225 files)

gate: all steps passed.
```

`python scripts/run_queue.py mark u2 gated` printed `u2: gated @68d88add` (exit 0).

Not seen: no stop, no hook refusal. The gate's full log was in the session's scratch directory
and is not kept; its elapsed time was not measured beyond the two wait calls.

### Attempt 2 against the plan's criteria (orchestrating session `3283f461`)

Read after the loop ended, from the owner's terminal output, `run_queue.py show --run
rehearsal-loop-2026-12-14`, the two stream logs `logs/runs/rehearsal-loop-2026-12-14/u{1,2}.jsonl`
(parsed by a scratch script: init record, `permission_denied` and `compact_boundary` records,
per-turn `usage`, the result record), and git. The u1 and u2 commits were cherry-picked from
`probe/loop-2` onto `feat/run-queue-loop` (`ca0d31a3`, `b1b86a1b`, `a86e5e6e`; `git diff --stat
probe/loop-2 feat/run-queue-loop` empty).

Loop output: `05:44:41Z unit u1 (probe/loop-1): launched` / `05:45:20Z unit u1: exit 0, status
done, 0.7 min` / `05:45:20Z unit u2 (probe/loop-2): launched` / `06:01:31Z unit u2: exit 0, status
gated, 16.2 min` / `stop: no pending unit: the run is finished`.

| Criterion | Seen |
|---|---|
| (a) hooks | Both units: `SessionStart:startup` fired and its block began `=== ACTIVE RUN`. u2: the witness paused the first Edit, the re-run went through. Init `permissionMode: "auto"` in both; `permission_denied` records: 0 and 0. |
| (b) plan approval | u2 edited on `probe/loop-2` (a new branch, a fresh session) and the plan gate refused nothing. u1 used a heredoc, so its own edit did not test it. |
| (c) gate | u2 ran `python -u -m scripts.gate` in the background and waited in the foreground with `wait-gate` inside `-p`; `gate: all steps passed.` on `68d88add`; `mark u2 gated` accepted it. |
| (d) stop | Attempt 1: the loop stopped on an unchanged status (u1 left `active`) and marked it `stopped`, exit 5. Attempt 2: stopped on "the run is finished" and cleared the active pointer (`run_queue.py show` with no `--run`: "no active run"). A unit that marks itself `parked` or `stopped` was not exercised live (unit tests only). |
| (e) reap, memory | No reap. Free memory: 2.82 GB (u1 start), 2.81 GB (u2 start), 2.89 GB at the gate's start. |
| (f) context, time | Peak context per unit: u1 73,460 tokens, u2 76,584 (input + cache read + cache creation of one turn). Start-up load, cache creation: u1 56,075, u2 57,160. Compactions: 0 and 0. Wall time: 0.7 and 16.2 min. Cost (result record): u1 $0.59 (8 turns), u2 $0.74 (15 turns); attempt 1 $0.52. The loop driver holds no context. |

What follows: the headless shape passes (a) to (c). A fresh unit starts at about 56,000 tokens
before its work, the start-up load the plan named; a unit that does a branch's real work begins
from that, not from a carried session. Not shown, as the plan says: whether a long run of real
units stays clear of compaction.
