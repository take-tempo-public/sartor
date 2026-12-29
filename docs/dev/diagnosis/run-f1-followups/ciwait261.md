# Run f1-followups, unit ciwait261

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.

## Observed

Item 261's evidence was read again on 2026-12-28 at `d9287e91` and still holds, on the real CI run `52340550858`
(PR #310, attempt 1):

- `gh run view 52340550858 --json jobs`: `161882478644 completed cancelled Starter: macOS`; the five required CI jobs
  all `completed success`.
- `gh run view 52340550858 --log` ends in `log not found: 161882478644`. So does `gh run view --job 161882478644 --log`
  (exit 1).
- `gh run view --job <id> --log` exits 0 for the three required jobs tried on that same run, in 1.5 to 2.1 s each:
  `161882478540` (py3.12), `161882477956` (container), `161882477755` (UX). The UX job's log holds the pre-drain line:
  `[ux] networkidle pre-drain: 2 stall(s) in 117 reach(es), 37.4 s waiting`.
- **The question the brief left open is settled, against the hopeful answer.** The source of the installed `gh`
  (2.96.0, `pkg/cmd/run/view/view.go`, `runView`, lines 310 to 317 at tag `v2.96.0`) refuses `--job <id> --log` while
  the run is unfinished, even when that job has finished: `run %d is still in progress; logs will be available when it
  is complete`. So reading job by job does not remove the wait for a queued advisory job. The scan has to wait for it.

## Consumers (C-10), listed before the edit

`scripts/ci_wait.py` is not on the gated-surface list. Counted with `grep` over `scripts`, `tests`, `evals`, `.github`
and `docs`:

- **`distinct_run_ids`, `parse_run_id`**: `_run` and `tests/test_ci_wait.py` only. Replaced, with their tests.
- **`_scan_run`, `RunScan`**: this module and `tests/test_ci_wait.py` only.
- **`scan_reruns`, `scan_predrain`, `PredrainScan`, `DELIBERATE_STALL_TESTS`**: also `scripts/flake_rates.py` and its
  tests. Not changed.
- **The last line `ci-wait: <VERDICT> (exit N)`**: `scripts/run_queue.py` parses it. Not changed. It also runs `ci_wait`
  with a 2 minute deadline inside a 180 s limit; the wait added here stops at the deadline.
- **The exit codes**: `docs/dev/maintainer-lane.md` step 4, `docs/dev/run-unit-orientation.md`,
  `docs/dev/AGENT_HANDOFF_TEMPLATE.md`, `docs/dev/n1-baseline-pipeline.md`. No code is added and each keeps its meaning
  (8 is still "the deadline expired"), so none changes.
- **`docs/wiki/pages/code-module-map.md`**, the `ci_wait.py` row: left for the close-out's wiki pass.

## Red first

Six of the seven new tests failed on the unchanged script (`6 failed, 54 passed`). The seventh, a required job with no
log, passed: that refusal has to survive the change. The deadline test's failure line:

```text
tests\test_ci_wait.py:917: AssertionError: assert 2 == 8
```

## What changed

- **Item 261, closed.** `scripts/ci_wait.py` scans one log per required job. A check with no job id, or a required job with no
  log, ends in exit 2 and is named.
- "Run N is still in progress" no longer spends the three read tries. The scan says it is waiting, tries again every 30 s, and
  exits 8 if the deadline comes first.
- `docs/dev/maintainer-lane.md` is unchanged: every exit code it lists still means what it says.

## Checked

- `tests/test_ci_wait.py`, `tests/test_flake_rates.py` and `tests/test_run_queue.py`: 228 passed. The whole-tree mypy and ruff
  are clean.
- Live, `python -m scripts.ci_wait 310 --timeout-minutes 2`: `scanning 9 required job log(s)`, the pre-drain line read (2
  stalls, both deliberate), `GREEN (exit 0)`, 65 s with the tests and mypy running beside it. `run_queue.py` allows it 180 s.

## Refusals

- `block-doubled-backslash` and `block-long-bash-command` refused one Bash command holding the new tests. The way through they
  name was taken: the text went through the Write tool.
- The item-87 witness paused the first Write once; the same call was run again.

## Limits, stated

- **Not seen:** the wait on a real unfinished run. No run was in progress. The test uses the message from `gh`'s source.
- **Not seen:** `GREEN` on the exact head that failed. PR #310 has moved on to a later run, where the macOS job passed. On
  the failing run, three of its five required CI jobs were read one by one and all three gave their logs.
- If a later `gh` rewords "is still in progress", the scan goes back to exit 2 after three tries. It never turns green.
- The scan costs one call per required job, 9 where it was 3. They run one at a time because `gh` shares one cache file per run.
- The wiki row for `ci_wait.py` and the CHANGELOG are the close-out's.

Free memory just before the fast gate: 3465 MB. Its result lines are in the queue card.
