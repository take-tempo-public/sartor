# Run d1-correctness, unit closeout: the run record

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`; the approved plan governs
on conflict. An unattended loop, one headless session a unit, started 2026-12-28T07:02Z (23:02 on 2026-12-27, local).

## Units

| # | Unit | Outcome | Commit | Fast gate, from its card | Free memory at start | Time |
|---|---|---|---|---|---|---|
| 1 | skills240 | Done. Item 240 closed. | `5c5507aa` | 6343 passed, 17 skipped, 1 xfailed | 2696 MB | 28.8 min |
| 2 | intro69 | Done. Item 69 closed. | `2484ee45` | 6344 passed, 17 skipped, 1 xfailed | 2795 MB | 26.7 min |
| 3 | summary59 | Done. Item 59 closed. | `f580da13` | 6356 passed, 17 skipped, 1 xfailed | 3053 MB | 36.8 min |
| 4 | lock68 | Done, on a second gate. Item 68 closed. | `66c775ee`, `f712462c` | 6372 passed, 17 skipped, 1 xfailed | 3267 MB | 66.1 min |
| 5 | gpa91 | Done. Item 91 closed; no user sees it yet. | `ef56848c` | 6389 passed, 17 skipped, 1 xfailed | 3330 MB | 27.9 min |
| 6 | repair201 | Done. Item 201 closed. | `13d769df`, `7f9b0a70` | 6400 passed, 17 skipped, 1 xfailed | 3815 MB | 30.8 min |
| 7 | edu236 | Done. Item 236 closed; the strict xfail is off. | `5c3afb61` | 6404 passed, 17 skipped | 4188 MB | 27.4 min |
| 8 | page228 | Done. Item 228 closed; 64 answered. | `fe1b16af` | 6406 passed, 17 skipped | 3642 MB | 73.0 min |
| 9 | copy | Done. Items 63 and 241 closed; 177 stays open. | `c6ca3d66` | 6414 passed, 17 skipped | 3696 MB | 36.7 min |
| 10 | profiles | Done. The program's handoff lines 37 and 38. | `f7e64a92` | 6421 passed, 17 skipped | 3912 MB | 32.4 min |
| 11 | tests | Done, on a later gate. Items 74 and 16 closed; 90 stays for the grammar. | `f01149e4`, `2b08c5b1` | 6436 passed, 17 skipped | 3562 MB | 106.0 min |
| 12 | annot257 | Done. Item 257 closed. | `8c023c72` | 6436 passed, 17 skipped | 3041 MB | 48.7 min |
| 13 | closeout | This entry. | | the full gate, below | below | |

No unit parked. No paid call. No memory stop in units 1 to 12.

## What this unit did

- **CHANGELOG:** one entry for the run, and four unreleased statements that this branch made wrong or found wrong: two on
  leftovers, one on old reserved names, and the false single-threaded reason (item 177, point 13).
- **Wiki, scoped pass:** eleven pages. Details and the audit's result are in `docs/wiki/log.md`. The checkpoint is not
  advanced.
- **`docs/dev/diagnostics.md`:** its line cites into `dashboard.html` were stale. All of them now name a function or a
  handler, each looked up in the file. Its cites into Python files were not checked.
- **Handoff:** `docs/dev/handoffs/run-d1-correctness.md`. Its owner list carries what the units found and could not file.

`main` is an ancestor of the branch (0 commits behind at the start of this unit), so nothing was merged.

## Read, not repeated

The twelve entries, their cards, the loop's log, and the branch's diff of the product code. The units' measurements (red
runs, loops) were not repeated.

## Refusals

- The one-time pause on the first Write (item 87). The identical call was re-run.

## The full gate

On `b230bcea`, started with 2841 MB free. It passed on the first run:

- `6436 passed, 17 skipped in 1246.10s (0:20:46)` (the first tier)
- `249 passed, 6453 deselected in 823.98s (0:13:43)` (the browser tier, no rerun; the two stalls are the ones made on purpose)
- `gate: all steps passed.`

The queue is not exported here: `docs/dev/run-unit-orientation.md` leaves `export` to the owner.

## After the run: the morning close-out (2026-12-28, session `616b4e21`)

An attended session, on the owner's request to close out, merge and prune. No product code changed.

- **Why the pull request was still open.** `python -m scripts.ci_wait 310` was run again after every job had ended
  and exited 2 again. All 7 required contexts passed. The advisory job `Starter: macOS` (job `161882478644`, CI run
  `52340550858`) was cancelled after 15 minutes with no runner and no steps, so it has no log, and the rerun scan
  cannot read that run. Waiting could not change it. Filed as item 261 with the output.
- **The owner's picks** (question dialog): "Bundle into 4 items (Recommended)" for the findings with no item, and
  "Re-run that job once, then stop (Recommended)" if the macOS job stalls again on the next CI run.
- **Filed:** items 258 (run state on the page), 259 (review-state gaps), 260 (the Edit drawer's gaps and the loggers,
  blocked on runs F1 and E) and 261 (`ci_wait`). They carry the handoff's part 1 lines 2, 3, 5, 8, 9 and 10 as that
  handoff stood at `8bb894b1`. The board reads 11 open of a ceiling of 10.
- **The queue was exported here,** to `docs/dev/diagnosis/run-d1-correctness.queue.json`, because the export is a
  tracked file and has to land before the merge. Unit `closeout` reads `parked` in it: its mark needs `ci_wait` exit
  0, which came after this commit if it came at all.
- **The handoff was amended** by this session and stamped again.
- **Not recorded here:** this session's full gate and the result of the next CI run. Both come after the last commit;
  they are in the comments of PR #310.
