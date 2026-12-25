# Run k1-install, unit closeout: the run record

Branch `chore/run-k1-install`, cut from `main` `1d5a538a`. The run's brief is
`docs/dev/diagnosis/run-k1-install.md`; the approved plan governs on conflict. An unattended loop, one headless
session a unit, on 2026-12-25 (the run-start commit is from the evening before).

## Units

| # | Unit | Subject | Outcome | Commit |
|---|---|---|---|---|
| 1 | scroll252 | Item 252 | Done, closed. | `d816f49a` |
| 2 | recall | The assistant's index and text search in the image | Done. | `bbdd4dc8` |
| 3 | imagecheck | The image check in CI, push 1 | Green, after one fix round: the image could not be built. | `bc30604c` |
| 4 | contract | The starters' contract, the stand-in engine, `save_key.py` | Done. | `70552776` |
| 5 | startwin | The Windows starter | Done. | `c6489f73` |
| 6 | startunix | The macOS and Linux starter | Done. | `cd33b101` |
| 7 | backup | Back up, restore, update | Done. | `a46f0c07` |
| 8 | startci | Item 216, push 2 | Green, after one fix round: a backup could replace another. | `b5102936` |
| 9 | docs | The install guide, the release runbook, `SECURITY.md` | Done. | `2b4ec2d6` |
| 10 | closeout | | This entry. | |

None parked. One entry per unit is beside this file. No check this run added was reverted.

**The two early pushes each found a real defect** that this machine had not shown: the image did not build, and on macOS
and Linux two backups made in one second had one name, so the second took the place of the first.

## Gates of the units, from their cards and entries

| Unit | Gate | Tests | Free memory at start |
|---|---|---|---|
| scroll252 | fast | 5732 passed, 12 skipped, 1 xfailed | 3.46 GB |
| recall | fast, second try | 5756 passed, 12 skipped, 1 xfailed | 3.11 GB |
| imagecheck | full, twice | 5784 and 223 browser tests passed (the second) | 1.37 GB |
| contract | fast, second try | 5818 passed, 13 skipped, 1 xfailed | not on its card |
| startwin | fast | 5852 passed, 13 skipped, 1 xfailed | 2.65 GB, shortly before |
| startunix | fast, second try | 5902 passed, 16 skipped, 1 xfailed | 1.89 GB |
| backup | fast | 5934 passed, 16 skipped, 1 xfailed | 1.07 GB |
| startci | full, twice | 5942 and 223 browser tests passed (the second) | 2.35 GB |
| docs | fast | 5951 passed, 17 skipped, 1 xfailed | 2.23 GB |

Two of the three failed first tries were the same cause: a new recursive folder walk that was not on the reviewed list in
`tests/test_tree_walk_gate.py` (`recall`, then `contract`, although `recall`'s card had said so).

## The new jobs, read again here

CI run 51819504084 on `b5102936`, by `gh pr checks 303` and the image job's log: `Container image: build, start, PDF, data`,
`Starter: Windows`, `Starter: macOS` and `Starter: Linux` all pass. The image job reported healthy after 6 s, a PDF of 22,510
bytes, a stop with exit 0, the data kept across a new container, and an image of 2.69 GB on disk.

## What this unit did

- **CHANGELOG:** one entry for the run.
- **Wiki, scoped pass:** four pages corrected. Details in `docs/wiki/log.md`. The checkpoint is not advanced.
- **Items:** 216 closed on the CI run above. The two filings of the plan's answer 15: 253 (`pip-audit`, red on
  CVE-2026-137940 in pillow 13.0.0; this time its log was read) and a note on 251. Filed from the units' cards: 254 (the scroll
  test cannot see a broken restore loop), 255 (the image takes the newest package versions) and 256 (the starters' tests make
  the gate longer). 145 has a note on what is left.
- **Handoff:** `docs/dev/handoffs/run-k1-install.md`.
- **Not changed:** `README.md`, whose Install section still promises a PyPI package. The plan does not name it, so it is on
  the owner's list.

## Refusals

- The one-time pause on the first Write (item 87). The identical call was re-run.

## Limits, and what was not seen

- No starter has run with a real engine, no installer has run, and no one has clicked an icon. Podman, rootless engines and
  arm64 are unseen. What each unit did not see is in its entry.
- The full gate and `ci_wait` run after this entry and the handoff are committed. Their results are in the queue's events, the
  unit's card and the session's last message.
