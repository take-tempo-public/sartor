# Run loop-2026-12-17, unit closeout

Branch `chore/run-loop-2026-12-17`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-17.md`.

This entry is the run record. The final status of `closeout` is the pull request's CI (`green` in the queue's
event); the exported queue in this branch holds `closeout` at `gated`, because it is committed before the push.

## The run

Four units on one branch, started by `scripts/run_loop.py` in queue order (times UTC, from the live queue's events).

| Unit | Status | Head | Started | Marked | Entry |
|---|---|---|---|---|---|
| `u177` | done | `482c6283` | 06:56:22 | 07:16:45 | `u177.md` |
| `picks` | done | `e832880a` | 07:16:58 | 07:28:45 | `picks.md` |
| `runsdoc` | done | `b86c5ab5` | 07:28:57 | 07:38:17 | `runsdoc.md` |
| `closeout` | see the queue | | 07:38:28 | | this file |

- **u177** (`2af56ce9`): `python -m scripts.check_doc_links` runs (test red first, then the `sys.path` fix);
  `evals/README.md` says seven rubrics. Six other scripts with the same import, and two more "four" lines in the
  README, listed on item 177, unfixed. Fast gate "5293 passed, 12 skipped", run twice (below).
- **picks** (`e832880a`): item 205 closed on an existing test class shown red with the wiring replaced (no new test
  was needed); item 235 filed for the remainder (`deferred`, the owner's); item 19 to `watching`; item 50 to
  `deferred`. Board: Open 22 to 19.
- **runsdoc** (`02212533`): the second run's lessons in `docs/dev/unattended-runs.md`; no table row for
  `loop-2026-12-16`, because that table lists what stopped a run.

## What closeout did

1. Read the three entries. CHANGELOG: one entry under `[Unreleased]`, u177's fix (the brief and runsdoc both say
   the other units have no user-visible change). Commit `35712880`.
2. Wiki pass, scoped to `29ca0bb8..b86c5ab5`. Wiki-relevant (`is_wiki_relevant()`): `docs/dev/unattended-runs.md`,
   `evals/README.md`, `scripts/check_doc_links.py`. No page cites the changed text (grep over `docs/wiki/pages/`,
   details in `docs/wiki/log.md`), so verified no-edit: no scribe or auditor ran. `wiki_cites.py --base HEAD`:
   "OK (0 violation(s), 0 removed cite(s) listed)". One coverage record appended:
   "wiki_freshness record: appended 3 path(s) at b86c5ab5". Commit `35712880`.
3. This record and the handoff `docs/dev/handoffs/run-loop-2026-12-17.md` (with its `generated` ledger file),
   committed **before** the full gate. See the deviation below.
4. Full gate, `mark closeout gated`, `run_queue.py export`, push, pull request, `ci_wait`, `mark green`, `close`.
   The gate's lines and the PR are added below after the gate, as the last commit before the push.

## Gate

`python -m scripts.gate` (full), started on `fd5078ad` with 3.24 GB free physical memory:
- non-UX: "5293 passed, 12 skipped in 557.23s";
- UX: "221 passed, 5305 deselected in 501.58s"; pre-drain "2 stall(s) in 115 reach(es)", both in the tests that
  stall on purpose (`test_diagnostic_p1_stalled_live_preview_iframe_vs_compose_reload_networkidle`,
  `test_predrain_stall_is_bounded_and_swallowed`);
- "gate: all steps passed."

`gate --result`: "PASSED on this tree -- exit 0, failed step None, finished 2026-12-16T23:59:59-0800, HEAD fd5078a".
`mark closeout gated`: "closeout: gated @fd5078ad". `run_queue.py export` then wrote
`docs/dev/diagnosis/run-loop-2026-12-17.queue.json` (`closeout` at `gated`). This section and the export are the
only commits after the gate. The pull request number and the CI verdict are in the queue's `green` event and the
card, not here: nothing is committed after the push.

## Deviation from the plan, and why

The plan (closeout step 5) and the brief say the handoff is written after the gate and committed with the entry and
the export. `scripts/run_queue.py:389-393` (`run_log_paths`) allows only this unit's entry and the queue export
between the gated commit and `mark pushed`; a handoff committed there makes `mark pushed` refuse ("committed since
the gate, and not this unit's run-log entry ... gate again"), and a second full gate would follow. So the handoff
was written and committed first, and the gate binds it. Read in the code, not triggered. Its gate figures are not in
the handoff; they are here.

The same family as u177's finding: `run-unit-orientation.md` orders the gate (step 4) before the entry (step 5),
while `mark done` binds the fast gate to the commit that holds the entry. Both are put to the owner in the
handoff's part 1 line 1.

## Stops and refusals

- The item-87 witness paused the first Edit once; re-run, as designed. No other refusal so far.
- No unit parked or stopped. No memory stop.

## Not seen

- **picks' fast-gate lines are in no record.** Its entry put them in its card, and runsdoc's card replaced it. The
  `done` mark at 07:28:45Z stands as the evidence: `run_queue.py` refuses `done` without a fast pass on the tree.
- runsdoc's claim "the loop starts units in queue order" is borne out by the start times above, not read in
  `run_loop.py`.
- The branch was cut from the brief's head `29ca0bb8`; `main` holds the brief's merge commit `2f725b8d`, which this
  branch does not. Under strict protection the PR needs `gh pr update-branch` before the merge (the brief's morning
  step), and CI runs again after it.
- No UX-tier run by any unit before this one (each ran `--fast`); the close-out's full gate is the first.
