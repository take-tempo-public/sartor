# Run b-evalprep, unit closeout: the run record

Branch `chore/run-b-evalprep`, cut from `main` `3afc3436`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`; the
approved plan governs on conflict. An unattended loop, one headless session a unit, from 2026-12-26T23:12Z to
2026-12-27T05:59Z. **The loop stopped at its cap of 12 units with this unit still to run**
(`logs/runs/b-evalprep/loop.log`: "stop: the cap of 12 unit(s) was reached; closeout is next"). The owner then asked an
attended session (`19df8721`) to review the run and close it out, and that session ran this unit.

## Units

| # | Unit | Subject | Outcome | Commit |
|---|---|---|---|---|
| 1 | records | The owner's answers onto items 145, 171, 255 | Done. 255 closed. | `0ae17c88` |
| 2 | i209 | Résumé-only banned-phrase search; the `ux-design` degree field | Done. | `cfae0019` |
| 3 | faults-a | Item 194, builder fault classes 1 to 3 | Done. | `d056438a` |
| 4 | faults-b | Item 194, builder fault classes 4 to 6 | Done. | `29337bbf` |
| 5 | freeze | The freeze command and the git-history check | Done. `golden-v1` stays `draft`. | `cd58377c` |
| 6 | consumers | The synthetic set's consumer list | Done. No consumer changed. | `d4eccdf7` |
| 7 | tiers | The 12 and 36 case tiers, proposed | Done. **Not confirmed: the owner's.** | `1ee097ca` |
| 8 | flags | `--eval`, `--group`, `--affected-by`, `--full` | Done. | `32dd92dc` |
| 9 | edu105 | Item 105, the second education call (paid) | **Parked.** The role shift remains. | `b35d0e82` |
| 10 | vocab41 | Item 41, the field-vocabulary rule and score | Done. **The prompt change is not measured.** | `5b3b636e`, `6a8b40dd` |
| 11 | repro5 | Item 5, reproduced | Done. Two faults, no fix. | `a25a029b` |
| 12 | substudy | The subscription-judge study | Done. Report only. | `f65451a4` |
| 13 | closeout | | This entry. | |

One entry per unit is beside this file.

## Gates of the units, from their cards

| Unit | Gate | Tests | Free memory at start |
|---|---|---|---|
| records | fast | 5978 passed, 17 skipped, 1 xfailed | 3.2 GB |
| i209 | fast | 5981 passed, 17 skipped, 1 xfailed | 3.3 GB |
| faults-a | fast | 6060 passed, 17 skipped, 1 xfailed | 3.66 GB |
| faults-b | fast | 6201 passed, 17 skipped, 1 xfailed | 3.97 GB |
| freeze | fast | 6226 passed, 17 skipped, 1 xfailed | 3.53 GB |
| consumers | fast | 6226 passed, 17 skipped, 1 xfailed | 2.33 GB |
| tiers | fast | 6226 passed, 17 skipped, 1 xfailed | 2.97 GB |
| flags | fast | 6281 passed, 17 skipped, 1 xfailed | 2.75 GB, just before |
| edu105 | none | parked; only its entry is committed | 2.24 GB before its tests |
| vocab41 | fast, twice | first: 1 failed, 6323 passed (its own new test); second: 6324 passed, 17 skipped, 1 xfailed | 2.89 GB |
| repro5 | fast | 6324 passed, 17 skipped, 2 xfailed | 3.09 GB, just before |
| substudy | fast | 6324 passed, 17 skipped, 2 xfailed | 2.61 GB, just before |

No unit reported a memory stop. `flags` stopped one hung `pytest -n 4` of its own (its entry).

## Every stale golden cell (for run C)

`python -m evals.golden_set check`, run by this unit at `f65451a4`: exit 1, **120 problem lines, then "FAILED (96
cells)"**. That is 96 lines "the stored profile differs from a fresh build", one for every cell, and 24 lines
"facts/<profession>.json changed since the manifest was written", one for every facts file. No other kind of line. It
agrees with `faults-b`'s entry and with `tests/test_golden_set.py:KNOWN_STALE`.

**All 96 cells are stale:** each of the 24 professions at `entry`, `mid`, `senior` and `lead`. The professions:
`accounting`, `admin-assistant`, `carpenter-foreman`, `construction-pm`, `customer-support`, `data-ml`, `electrician`,
`hardware-embedded`, `hr`, `hvac-technician`, `logistics-driving`, `medical-assistant`, `mobile`, `product-mgmt`,
`project-mgmt`, `registered-nurse`, `sales`, `security`, `social-services`, `sre-ops`, `teacher`, `ux-design`,
`visual-design`, `web-backend`.

Which unit made which stale: `i209`, the 4 `ux-design` cells; `faults-a`, 82 in all (every mid, senior and lead cell,
and 10 entry cells); `faults-b`, the last 14 entry cells. The 36 pair fixtures are not reported yet, because they are
derived from the stored cells; they move when the cells do.

Regenerating 96 cells is about $7.20 at the roughly $0.075 a cell item 194 records, an estimate from old prices, against
the cap of $12 (`a1-cap-regen`).

**What run C must do first, from the units' entries:**

1. Remove the stale cell folders before the paid author runs: `--skip-existing` skips a cell whose folder exists.
2. Read the first regenerated cell before the sweep, and make it an enterprise one: the new check
   `check_jd_requirement_status` can cost a second request, and nobody has seen the model follow the new briefs.
3. Empty `KNOWN_STALE` when the cells are current.
4. Make an empty fixture selection an error before deleting the synthetic set: today `--suite synthetic` with the
   directory gone exits 0 having graded nothing. `corpus/role-summary-drafting/` has no other copy.

## What would make run C's paid results stale

The paid-run rule (`docs/dev/unattended-runs.md`, "Paid runs: freeze the inputs first"). Each of these, if it changes
after regeneration or calibration, makes those results stale, so each must be settled first:

- **The builder and the facts** (`evals/golden_set.py`, `facts/*.json`). After the freeze a builder change that alters a
  cell turns the gate red and `golden-v1` cannot be changed to match. Still open in the builder: the 9 of 36 pairs that
  trap a skill the résumé shows (`faults-a`), and a skill forced onto work it does not fit (`faults-b`, cause not fixed).
- **The prompts.** Item 105's choice: a prompt change, if picked, lands before calibration. The stash's code and
  `vocab41` both change `PROMPT_VERSION` and the prompt lock. The field-vocabulary rule itself is not reached by
  `run_suite` (`REACHABILITY` lists the three calls as `static`), so calibration does not see it.
- **The rubrics.** `grounding.md` changed in this run (the résumé-only search). `tone.md`'s hedging rule is still an
  open question on item 209.
- **The judge and its model** (`a2-judge`; item 189), and the judge request's shape (item 220's caching reorders it).
- **The tier membership** (`tiers`, not confirmed) decides which cells a tier's baseline holds, not what a cell says.
- **The mode.** Both modes run once in run C (`a2-calib`); `--full` runs one mode, so that is two runs.

## Spend

$1.1627, all in `edu105` (227 Haiku calls), of the $3 that unit shares with run C. $1.84 is left. No other paid call.

## What this unit did

- **Review of the run** before closing it: every unit's entry and card read; the queue, the loop's log, the branch's
  diff and the golden check compared with what the entries say. Nothing was found that the entries do not state.
- **CHANGELOG:** one entry for the run.
- **Wiki, scoped pass:** four pages edited. Details, and the audit's result, in `docs/wiki/log.md`. The checkpoint is
  not advanced.
- **Item 105:** its summary and a dated section, with the measured rate. `evals/TUNING_LOG.md`: a section that corrects
  the earlier "1 of 8".
- **Handoff:** `docs/dev/handoffs/run-b-evalprep.md`.

## Limits, and what was not seen

- **The field-vocabulary rule reaches users unmeasured once this is released.** The plan gave the unit the change with
  no paid call; a release, not this merge, is what ships it (`docker.yml` and `release.yml` run on a `v*` tag only).
- The two item 5 tests are strict expected failures. The browser one first runs in a full gate in this unit.
- The memory note `project-k1-followups-owner-answers` is deleted after the merge; its content is on the items.
- The full gate and `ci_wait` run after this entry and the handoff are committed. Their results are added below, in
  the queue's events and in the session's last message.

## Refusals

- The one-time pause on the first Edit (item 87). The identical call was re-run.

## The full gate

On `f1a88288`, started with 3.74 GB free; `python -m scripts.gate --result` confirms it against the tree. It passed
on the first run:

- `6324 passed, 17 skipped, 2 xfailed in 1721.45s (0:28:41)` (the first tier)
- `224 passed, 6343 deselected, 1 xfailed in 1025.48s (0:17:05)` (the browser tier; the one expected failure is item
  5's new browser test, in its first full-tier run)
- `gate: all steps passed.`

**Wiki audit, as it came back:** 41 supported, 0 drifted, 2 unsupported. Both were wording slips in this unit's own
sentences in `eval-harness.md` and were corrected to the source before the gate (`3beb61a4`, `docs/wiki/log.md`).

