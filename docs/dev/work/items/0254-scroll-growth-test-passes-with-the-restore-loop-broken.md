```toml
schema = 1
id = 254
kind = "item"
title = "The scroll growth test passes with the restore loop broken, though its docstring says it would fail"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-k1-install", "chore/run-k1-followups"]
refs = [
  "tests/ux/regression/test_20260708_busy_states_and_chip.py",
  "static/style.css",
  "docs/dev/diagnosis/run-k1-install/scroll252.md",
  "docs/dev/work/items/0252-scroll-growth-test-control-arm-is-a-timing-race.md",
]
summary = "A CSS rule alone holds the scroll position, so the test cannot see a broken restore loop. Older than K1."
resolution = "A new test turns the browser's scroll anchoring back on, so only the loop can hold the position. The old docstring now says what it checks."
verified_by = [
  "tests/ux/regression/test_20260708_busy_states_and_chip.py::test_restore_loop_alone_holds_position_with_scroll_anchoring_on",
]
```

## Observed

Unit `scroll252` of run `k1-install` ran sabotaged copies of the page (2026-12-25; the table is in its entry):

| Copy | `test_restore_scroll_y_loses_to_post_restore_growth` |
|---|---|
| The restore loop fires once only | **passes**, with the old wait and the new one |
| `overflow-anchor: none` off | passes |
| Both | fails, `after=20300` |

The rule `overflow-anchor: none` in `static/style.css` holds the position by itself. The test's docstring says that a
broken loop alone turns it red, which is not so. The behaviour users see is right today: two things protect it, and the
test only notices when both are gone.

**What would close it:** a test that turns the CSS rule off and then judges the loop, and a docstring that says what is
checked. Or, if the loop turns out not to be needed beside the rule, removing the loop.

## Updates

### 2026-12-25 -- closed by run `k1-followups`, unit `scroll254`

The owner's pick, 2026-12-25: "Add a test, keep the loop (Recommended)". With the loop fired once only, the new test
fails (`it moved from 300 to 20300`) and the two older growth tests still pass. The new test also checks its own setup:
once the loop has stopped, the same growth must move the page. Product code is unchanged. Evidence:
`docs/dev/diagnosis/run-k1-followups/scroll254.md`.
