# Run loop-2026-12-17, unit runsdoc

Branch `chore/run-loop-2026-12-17`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-17.md`.

**Outcome:** the second run's lessons are in `docs/dev/unattended-runs.md`, commit `02212533`. Prose only, Edit only.

## What was done

- Under "A second method", after the first-run paragraph: a "What the second run showed" paragraph for
  `loop-2026-12-16` with four bullets (one branch and one PR per run, and the strict-protection reason; the
  overnight close-out unit; the CHANGELOG written once; a parked unit's record on the shared branch), and an
  unenforced line.
- `loop-2026-12-16` got **no row** in "What the records show": that table lists what stopped a run, and this run
  was not stopped (its record: "stopped with \"no pending unit: the run is finished\""). Its line sits after the
  first-run paragraph, as the brief allows.
- Under "One approval covers one line of branches": the close-out of `loop-2026-12-16` losing its approval when
  #284 merged, and the plan-gate order for a run branch (first edit on the run branch before the brief merges).

Sources read: the run record of `docs/dev/diagnosis/run-loop-2026-12-16.md` (lines 154-186), its `i209.md` entry,
and this run's plan and brief. Figures (six CI waits, `1683cf93`, `bc6142af`, #287) are copied from the brief and
that record, not re-measured.

## Checks

- `python scripts/check_doc_links.py`: "OK, 1041 tracked markdown files, no broken links or cites."
- `pytest tests/test_doc_links.py tests/test_doc_lints.py tests/test_doc_frontmatter_gate.py
  tests/test_doc_registry.py tests/test_doc_single_home_gate.py`: 44 passed.
- Fast gate: run after this entry is committed, so its result lines are in this unit's card, not here.

## Stops and refusals

- The item-87 witness paused the first Edit once (and its batch sibling); re-run as designed. No other refusal.

## Not seen

- Nothing checks the new prose against `run_queue.py` or `run_loop.py`; the claim "the loop starts units in queue
  order" is taken from the plan, not read in the loop's code.
- No wiki page was checked for text citing the edited sections; that is the close-out's wiki pass.

## For closeout

No CHANGELOG line (the brief says so). `docs/dev/unattended-runs.md` is wiki-relevant.
