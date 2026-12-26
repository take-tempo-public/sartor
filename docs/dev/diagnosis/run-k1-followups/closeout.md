# Run k1-followups, unit closeout: the run record

Branch `chore/run-k1-followups`, cut from `main` `0f0bdf99`. The run's brief is
`docs/dev/diagnosis/run-k1-followups.md`; the approved plan governs on conflict. An unattended loop, one headless
session a unit, on 2026-12-25.

## Units

| # | Unit | Subject | Outcome | Commit |
|---|---|---|---|---|
| 1 | lock255 | Item 255: exact package versions in the image | Done. Not built yet: CI's image job on the pull request is the first build. | `a2dae92b` |
| 2 | scroll254 | Item 254: a test that sees a broken restore loop | Done, closed. | `8e6a73fe` |
| 3 | pillow253 | Item 253: the pillow advisory | Done. Sartor does not reach it; no fixed release exists. | `7a245264` |
| 4 | floors | The starters' system floors | Done. | `652b9615` |
| 5 | readme | `README.md`'s Install section | Done. | `85d92aa8` |
| 6 | closeout | | This entry. | |

None parked. One entry per unit is beside this file.

## Gates of the units, from their cards

| Unit | Gate | Tests | Free memory at start |
|---|---|---|---|
| lock255 | fast | passed; its card gives no count | not on its card |
| scroll254 | fast | 5967 passed, 17 skipped, 1 xfailed | 2.2 GB |
| pillow253 | fast | 5967 passed, 17 skipped, 1 xfailed | 2.4 GB, shortly before |
| floors | fast | 5972 passed, 17 skipped, 1 xfailed | 2.69 GB |
| readme | fast | 5978 passed, 17 skipped, 1 xfailed | 2.1 GB, shortly before |

No unit reported a memory stop.

## What this unit did

- **CHANGELOG:** one entry for the run.
- **Wiki, scoped pass:** three pages edited, audited 14 of 14 supported. Details in `docs/wiki/log.md`. The checkpoint is
  not advanced.
- **Items:** a dated section on 145, and one on 223. 255 stays `watching`: its evidence, a green image job, comes after the last commit
  this branch may take. 253 stays `watching`; PyPI's newest pillow was still 13.0.0 when this unit looked.
- **Handoff:** `docs/dev/handoffs/run-k1-followups.md`.

## Found while closing

`preflight.py:MACOS_CONTAINER_FLOOR` is still macOS 13, so `sartor --doctor` and the starter disagree about a Mac with
macOS 13. The plan does not name `preflight.py`, so it is not changed. It is on item 145 and in the handoff.

**The first full gate failed,** on `982e49b5`: 5978 passed in the first tier, then `224 passed, 1 error` in the browser tier. The
guard of item 219 refused a connect to the checkout's own database at the end of `test_populated_corpus_lands_on_tailor`. The
database was not opened. The test's file then passed 8 of 8 runs. The evidence, and the unproven cause, are on item 223. Nothing
was fixed. This entry was committed before the second gate.

## Refusals

- The one-time pause on the first Edit (item 87). The identical call was re-run.

## Limits, and what was not seen

- No starter has run with a real engine, on a real Windows 10, or on a real Intel Mac.
- The full gate and `ci_wait` run after this entry and the handoff are committed. Their results are in the queue's events,
  the unit's card and the session's last message.
