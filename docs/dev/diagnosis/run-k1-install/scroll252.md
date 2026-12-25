# Run k1-install, unit scroll252

Branch `chore/run-k1-install`. The run's brief is `docs/dev/diagnosis/run-k1-install.md`.

## What was done

- **`tests/ux/regression/test_20260708_busy_states_and_chip.py`**, test code only:
  - `test_restore_scroll_y_loses_to_post_restore_growth` waits up to 15 s for the page change and ten animation frames
    after it, in place of a fixed 150 ms. The restore loop counts frames too, so a slow machine no longer cuts it
    short.
  - `test_post_restore_growth_is_judged_when_frames_run_late`, new, runs the same experiment with every frame held back
    600 ms. It is a separate test, not a parameter, so the first test keeps its name in the flake records.
- **Item 252 closed**, `verified_by` the new test; `BOARD.md` regenerated. It went from `watching` straight to
  `closed`, never `open`: both changes land in one commit.

## The proof

With frames held back 600 ms and the old fixed wait (1 failed, 1 passed; the on-time test passed):

```text
[chip2-experiment] before=300 after=300 filler_present=False
E   AssertionError: growth trigger didn't fire -- experiment invalid, not a defect finding
```

After the change, both pass.

Sabotaged copies, run and then deleted:

| Copy | Result |
|---|---|
| The page change never comes (frames held 60 s) | fails on the setup check, after the 15 s limit |
| The restore loop fires once only | **passes**, on the old test and the new one |
| The restore loop fires once only, and the page's `overflow-anchor: none` is off | fails on both, `after=20300` |
| Only `overflow-anchor: none` is off | passes on both |

## Read this: what the test does not catch

The second row predates this unit. `static/style.css:122` turns off the browser's own scroll shift, and that rule alone
holds the position. So the test fails only when the rule **and** the loop are both broken, although its docstring says
that a broken loop alone turns it red. Not changed here: the unit covers the wait only. Not filed either; the card
tells `closeout`.

## The loop

The whole file, 21 tests, three times in each of two processes side by side: 6 of 6 passes, about 115 s each.

## Refusals

The one-time pause on the first Edit (item 87) fired once; the identical call was not re-run as it stood. The edit was
first a parameter on the old test, and went in as a separate test instead.

## Not seen

- When the frames ran in the two failing gates. The held frames show that late frames cause this failure, not what
  made them late.
- The new test in CI: this unit does not push.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
