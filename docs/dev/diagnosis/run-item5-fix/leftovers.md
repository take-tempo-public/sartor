# Run item5-fix, unit leftovers

Branch `chore/run-item5-fix`. The run's brief is `docs/dev/diagnosis/run-item5-fix.md`.
The work is two loose ends of run `b-evalprep`. No paid call; no prompt, golden cell, rubric or guard changed.

## Item 223: the CI sighting

The job's log could still be read (`gh run view 52175206361 --job 161339450194 --log`, 1,209 lines), so the item's new
section, "2026-12-27", quotes the log, not the queue note. The status is unchanged.

**A correction.** The queue note, the memory note and this run's brief (`docs/dev/diagnosis/run-item5-fix.md:79`) say the
attempt failed "at setup". The log shows a teardown failure: the first attempt is printed `PASSED`, and the failure is
raised at `tests/conftest.py:445`, after the fixture's `yield`. The item says so. No row was added to
`docs/dev/record-errata.md`: by that page's own text, the first row fails a test until item 206's second check is
built, which is not in this run.

**The owner's memory note `project-item223-ci-sighting-to-record`, and its line in the memory index, can be deleted once
this run's pull request is merged.** It also holds CodeQL alert 504, which has no home in the repo yet; `closeout`
should carry that in the handoff.

## The loop's cap

`scripts/run_loop.py` counts the pending units (`over_cap`) at the start. If they outnumber `--max-units`, it prints
`preflight: REFUSED: 13 units are waiting and --max-units is 12, …` and exits 6. This happens in `main`, before
anything is launched, for a real start and for `--dry-run` alike. `docs/dev/unattended-runs.md` says so.

**Consumers, by grep** for `run_loop`, `max_units`, `max-units` over the tracked files: `scripts/run_loop.py`,
`tests/test_run_loop.py`, `docs/dev/unattended-runs.md`, and records that are not edited. Nothing else calls it, and no
program reads its exit code.

**Red first,** with `run_loop.py` unchanged: `2 failed, 36 passed`, both
`test_main_refuses_more_waiting_units_than_the_cap` cases (a real start and a dry run) at `assert 0 == 6`. After the
change: `38 passed`. The three cases that must still start passed before and after: 12 waiting; 13 with one finished; 13
with `--max-units 13`.

**What follows from the rule:**

- `--max-units` can no longer be used on the command line to run only the first few units of a longer run. The three
  older tests that do that call `run_loop()` directly and still pass; its stop at the cap stays as a backstop.
- A pending unit held back by a park is counted, though it may never start. That can only refuse too early, and the
  message names the number to pass.

## Checks

- `tests/test_run_loop.py`: 38 passed. `mypy .` clean over 550 files. `ruff` clean. `work_items check` OK.
- On this run's own queue the dry run is not refused, and with `--max-units 0` it is, exit 6.
- The fast gate's lines and free memory at its start are in the unit's card.

## Stops and refusals

None.

## Not seen

- **Who made the refused connect.** The log does not say; item 223 already asks for the thread and stack first.
- A real loop started with too many units: the refusal was driven through `main` in tests, with the launch replaced.
