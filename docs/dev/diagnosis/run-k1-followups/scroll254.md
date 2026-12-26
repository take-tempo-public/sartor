# Run k1-followups, unit scroll254

Branch `chore/run-k1-followups`. The run's brief is `docs/dev/diagnosis/run-k1-followups.md`.

## What was done

Test code only, in `tests/ux/regression/test_20260708_busy_states_and_chip.py`:

- **`test_restore_loop_alone_holds_position_with_scroll_anchoring_on`**, new. It turns the browser's scroll anchoring back
  on in the page (undoing `static/style.css:122`), then runs the same growth as the older tests, so only the restore loop
  can hold the position. A control follows: once the loop has stopped, the same growth must move the page. If it does not,
  the test fails and says it cannot judge the loop.
- **The docstring of `test_restore_scroll_y_loses_to_post_restore_growth`** now says that the loop and the CSS rule each hold
  the position, and that the test goes red only when both are gone. Its stale `app.js` line numbers are removed.
- The shared failure message no longer blames the loop alone.

**Item 254 closed**, `verified_by` the new test; `BOARD.md` regenerated, still Open 9.

## The proof

The three growth tests against altered copies of `app.js` and `style.css`, served to the browser by a pytest plugin kept
outside the tree. The plugin printed which change it applied.

| What was altered | The two older tests | The new test |
|---|---|---|
| Nothing | pass | passes |
| The restore loop fires once only | **pass** | **fails** |
| `overflow-anchor: none` removed | pass | passes |
| Both | fail | fails |

The new test's failure with the loop fired once only:

```text
[chip2-experiment] before=300 after=20300 filler_present=True
E   AssertionError: the restored position did not survive post-restore growth: it moved from 300 to 20300.
```

The control, with the line that turns anchoring on disabled:

```text
E   Failed: growth with no loop running didn't move the page -- scroll anchoring is not on, so this test can't judge the loop
```

## The loop

The whole file, 22 tests, three times in each of two processes side by side, reruns off: 6 of 6 passes, 121 to 125 s each.

## Refusals

None.

## Not seen

- The new test in CI: this unit does not push. The fast gate leaves the UX tier out, so the close-out's full gate is the
  first gate that runs it.
- Why one of the runs above (the CSS rule removed) took 119 s where the others took about 26 s. All its tests passed, and
  a repeat of the same case took 19 s.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
