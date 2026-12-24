# Run a4-leftovers, unit orient246

Branch `chore/run-a4-leftovers`. The run's brief is `docs/dev/diagnosis/run-a4-leftovers.md`.

## What was done

- **`docs/dev/run-unit-orientation.md` section 4, step 1** now gives the launch line (`nohup python -m scripts.gate
  --fast > <log> 2>&1 &`, from a foreground call), says never the harness's `run_in_background`, and cites Gate #1 in
  `docs/dev/n1-baseline-pipeline.md`.
- **A test pins it:** `tests/test_n1_pipeline.py::TestRunbookDoc::test_the_unit_orientation_cites_this_launch_method`.
  Red before the page changed: `AssertionError: assert '`nohup python -m scripts.gate --fast > <log> 2>&1 &`' in ...`.
- **Item 246 closed**, `verified_by` that test; `BOARD.md` regenerated.

## Do the two pages conflict?

No, so the unit did not park. "In the background" named no method, and the n1 page's method satisfies it. What did
conflict was the practice, read from the session logs of the run machine (not committed):

- The seven units of run A3 that ran a gate (`cites178`, `commit50`, `commit58`, `govtext`, `items6`, `stamp44`,
  `closeout`) all used `run_in_background`, with the timeout raised to 60 or 90 minutes. None of those gates was
  killed. Two were started twice: `commit58` for a memory refusal, `closeout` for a failing test.
- `nohup` from a foreground call was used by run `loop-2026-12-19`'s `closeout` and this run's `k1draft`. It works in a
  headless session.

The n1 page forbids the background mode because a gate started that way was killed partway once (F13 in
`docs/dev/epic-a-chain-design-corrections.md`). Seven clean units do not disprove that, and the owner accepted the
prose method on 2026-12-18 (item 83), so the rule stands.

## Refusals

The one-time pause on the first Edit (item 87) fired once; the identical call was re-run, as its message says.

## Not seen

- Nothing checks which method a unit uses; the test reads the page only.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
