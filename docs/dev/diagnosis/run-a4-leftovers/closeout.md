# Run a4-leftovers, unit closeout: the run record

Branch `chore/run-a4-leftovers`, cut from `main` `14e687c4`. The run's brief is
`docs/dev/diagnosis/run-a4-leftovers.md`; the approved plan governs on conflict. An unattended loop, one headless
session a unit, on 2026-12-24 (local date).

## Units

| # | Unit | Subject | Outcome | Commit |
|---|---|---|---|---|
| 1 | k1draft | Run K1, drafted for the owner | Done. `docs/dev/diagnosis/run-k1-draft.md`; items 145 and 216 rescoped. | `59433186` |
| 2 | orient246 | Item 246 | Done, closed. | `02bb3dce` |
| 3 | ci250 | Item 250 | Done, closed. | `fb0364d7` |
| 4 | prcheck | Item 50, pull-request half | Done, closed. | `3029f8c6` |
| 5 | gaps3 | Three gaps in the commit-time checks | Done. | `fac24512` |
| 6 | gate52 | Item 52's narrow fix | Done. The item stays `watching`. | `b8009403` |
| 7 | closeout | | This entry. | |

None parked. One entry per unit is beside this file. No check this run added was reverted.

## Gates of the units, from their cards

Each is a fast gate that passed. The full gate is this unit's.

| Unit | Tests | Test time | Free memory at start |
|---|---|---|---|
| k1draft | 5695 passed, 12 skipped, 1 xfailed | 15m28s | 2.75 GB |
| orient246 | 5696 passed, 12 skipped, 1 xfailed | 12m46s | 2.24 GB |
| ci250 | 5699 passed, 12 skipped, 1 xfailed | 13m31s | 2.22 GB |
| prcheck | 5715 passed, 12 skipped, 1 xfailed | 13m19s | 1.46 GB |
| gaps3 | 5721 passed, 12 skipped, 1 xfailed | 14m48s | 2.77 GB |
| gate52 | 5732 passed, 12 skipped, 1 xfailed | 12m33s | 3.02 GB |

`k1draft`'s card does not say whether a test was rerun; the other five say none was.

## What this unit did

- **CHANGELOG:** one entry for the run.
- **Wiki, scoped pass:** eight wiki-relevant paths, three pages corrected. The auditor found nothing wrong and the cite
  check passed. Details in `docs/wiki/log.md`. The checkpoint is not advanced.
- **Items:** 252 filed (the test that failed the first full gate, below). 251 filed (guards that still read a failed read as an empty one; found by `ci250` and `gaps3`, read, not
  seen). Notes added to 247 (the owner's answer on refusals) and 249 (one more false match). Item 52's two pointers to
  its class study now name the archive.
- **Handoff:** `docs/dev/handoffs/run-a4-leftovers.md`.

## Full gates

- **First, at `973b6665`: FAILED** in the browser tests, 1 failed and 221 passed (13m56s); the rest passed, 5732 tests in
  12m42s. Free memory at its start: 2.99 GB. The test is `test_restore_scroll_y_loses_to_post_restore_growth`, and it failed
  its own setup check: `growth trigger didn't fire -- experiment invalid, not a defect finding`. The same line was seen
  once before, in a full gate on 2026-08-12. This branch changes no app code and no browser test. Alone, on the same
  tree, it passed 6 of 6; CI has 0 failures in 350 recorded attempts. The test was not changed: the plan does not cover
  it, and how to fix it is a choice already left open once (item 46). It is item 252 now.
- The second runs after this commit and the handoff's.

## Refusals

- `verify-binary-on-path`, on a command that ended in `free`, which this machine does not have. The word was dropped.
- The interrogative witness's one pause. The identical call was re-run.

## Limits, and what was not seen

- Linux and GitHub's CI had not run any of this branch before its pull request.
- The full gate and `ci_wait` run after this entry and the handoff are committed. Their results, and what CI printed for
  the pull-request check and the two new gate steps, are in the unit's card and the session's last message.
