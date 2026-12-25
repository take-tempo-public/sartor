```toml
schema = 1
id = 252
kind = "item"
title = "A scroll test fails its own setup check when the page's change has not run 150 ms after it was scheduled"
status = "watching"
decision_owner = "user"
branches = ["chore/run-a4-leftovers"]
refs = [
  "tests/ux/regression/test_20260708_busy_states_and_chip.py",
  "docs/dev/work/items/0046-torn-read-control-arm-ci-flake.md",
  "docs/dev/diagnosis/run-a4-leftovers/closeout.md",
]
summary = "Seen in two local full gates (2026-08-12, 2026-12-24), never in 350 CI attempts. The fix is the owner's pick."
```

`tests/ux/regression/test_20260708_busy_states_and_chip.py::test_restore_scroll_y_loses_to_post_restore_growth`

## Observed

The full gate of run `a4-leftovers` at `973b6665` (2026-12-24) failed on this test alone, 1 failed and 221 passed:

```text
[chip2-experiment] before=300 after=300 filler_present=False
E   AssertionError: growth trigger didn't fire -- experiment invalid, not a defect finding
```

- The test schedules a page change in an animation frame, waits a fixed 150 ms, then checks that the change happened.
  It had not. The scroll behaviour the test exists for was not judged.
- **It is the second sighting.** The first, with the same line, was a full gate on 2026-08-12, on a branch that also
  changed no app code. It is noted on item 46, which has since closed for another test.
- Run alone afterwards on the same tree: 6 of 6 passed. In CI: 0 failures in 350 recorded attempts
  (`python -m scripts.flake_rates report --tier ux`).
- The branch changes no app code and no file under `tests/ux/`.

## Inferred, not proven

The animation frame ran later than 150 ms because the machine was busy. Nothing recorded when it did run.

## The choice

- **(a) Wait for the change to happen, up to a limit, then go on (recommended).** A slow frame no longer fails the test;
  a change that never happens still does. Prove it by holding animation frames back for longer than 150 ms: the test
  should fail before the change and pass after it.
- (b) Skip when the setup did not fire. A test that always skips goes unnoticed.
- (c) Leave it. It costs a second full gate, about 28 minutes, each time.

**No mechanism yet (charter C-11, declared).** This is a recurrence, and the fix is known to be small. It was not made in
run `a4-leftovers` because the run's approved plan does not cover the test.
