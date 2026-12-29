# Run f1-followups, unit closeout: the run record

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`; the approved plan governs
on conflict. An unattended loop, one headless session a unit, started 2026-12-29T06:07Z (22:07 on 2026-12-28, local).

## Units

| # | Unit | Outcome | Commit | Fast gate, from its card | Free memory at start | Time |
|---|---|---|---|---|---|---|
| 1 | ciwait261 | Done. Item 261 closed. | `109385b1` | 6443 passed, 17 skipped | 3465 MB | 30.4 min |
| 2 | newrun258 | Done. Item 258 point 1. | `6c41b661` | 6443 passed, 17 skipped | 3093 MB | 43.4 min |
| 3 | late258 | Done as filed. Item 258 stays open for two more paths. | `561aefb3`, `8fcf7c5c` | 6443 passed, 17 skipped | 3171 MB | 52.2 min |
| 4 | intro259 | Done, wider than filed. Item 259 point 1. | `7922bad1` | 6443 passed, 17 skipped | 2744 MB | 39.0 min |
| 5 | review259 | Done. Item 259 points 3 and 4; point 2 proposed, not built. | `fe925c7f` | 6445 passed, 17 skipped, 3 xfailed | 2813 MB | 30.2 min |
| 6 | drawer260 | Done. Item 260 points 1 and 2. | `3a3442ef` | 6445 passed, 17 skipped, 3 xfailed | 2733 MB | 66.7 min |
| 7 | tuning113 | Done. UX-23 and UX-28. | `b944e79b` | 6445 passed, 17 skipped, 3 xfailed | 2758 MB | 39.1 min |
| 8 | ground113 | Done. UX-29, and item 197's browser check. | `0f7dc092` | 6446 passed, 17 skipped, 3 xfailed | 3158 MB | 40.0 min |
| 9 | pipeline72 | Done. Item 72 closed. | `019a161f` | 6447 passed, 17 skipped, 3 xfailed | 2593 MB | 37.4 min |
| 10 | tests88 | Done, on a second gate. Items 88 and 61 closed. | `2e5ec8ef`, `07644d78` | 6458 passed, 17 skipped, 4 xfailed | 1934 MB | 58.3 min |
| 11 | audit177 | Done. Item 177 point 12 listed, not fixed. | `74f03f91` | 6458 passed, 17 skipped, 4 xfailed | 2118 MB | 30.0 min |
| 12 | guards | Done. Items 251 and 249 closed. | `90290fdb` | 6491 passed, 17 skipped, 4 xfailed | 2.29 GB | 43.0 min |
| 13 | closeout | This entry. | | the full gate, below | below | |

No unit parked. No paid call. No memory stop in units 1 to 12. Items closed: 61, 72, 88, 249, 251, 261.

## What this unit did

- **CHANGELOG:** one entry for the run.
- **Wiki, scoped pass:** eight pages. Details and the audit's result are in `docs/wiki/log.md`. The checkpoint is not
  advanced.
- **Items:** the units' findings that ask the owner nothing are dated updates on items 113, 177, 258, 259 and 260. The two
  product faults that no item covered are points 14 and 15 of item 177. The one-line summaries of 258, 259 and 260 said
  things this run fixed; they now say what is left. No item was filed.
- **Handoff:** `docs/dev/handoffs/run-f1-followups.md`. Its owner list carries what asks for an answer.

`origin/main` is an ancestor of the branch (0 commits behind at the start of this unit), so nothing was merged.

## Read, not repeated

The twelve entries, their cards, the live queue's times and the branch's diff of the product code. The units'
measurements (red runs, loops) were not repeated.

## Two instructions that disagree, and the reading taken

`docs/dev/run-unit-orientation.md` §6 says that a unit never runs `export`. This run's brief, `docs/dev/unattended-runs.md`
and `run_log_paths` in `scripts/run_queue.py` say that the close-out does, so that the file lands with the pull request.
The brief names this unit, so it was followed: `docs/dev/diagnosis/run-f1-followups.queue.json` is exported. `closeout`
reads `active` in it, because its own mark comes after the last commit.

## Refusals

- The one-time pause on the first Write (item 87). The identical call was re-run.

## The full gate

**The first run failed,** on `af09c722`, started with 2489 MB free: `1 failed, 6490 passed, 17 skipped, 4 xfailed in 1293.00s
(0:21:32)`. The browser tier did not run. `test_relevant_overrides_equal_wiki_cited_mixed_files` refused this unit's own wiki
edit, which cited `scripts/export_corpus_seed.py`, a file that `RELEVANT_OVERRIDES` does not list. The sentence was taken out;
adding the file to the list would have changed a shared contract for one line of a page. The gate was run again on the
commit that holds this entry.

**The second run passed,** on `e81a8323`, started with 1.24 GB free (the gate's own reading; another project's container was running):

- `6491 passed, 17 skipped, 4 xfailed in 1417.54s (0:23:37)` (the first tier)
- `284 passed, 6512 deselected in 1018.55s (0:16:58)` (the browser tier, no rerun; 2 pre-drain stalls in 140)
- `gate: all steps passed.`

The pull request's number and `ci_wait`'s verdict come after this file's last commit; they are in the queue.
