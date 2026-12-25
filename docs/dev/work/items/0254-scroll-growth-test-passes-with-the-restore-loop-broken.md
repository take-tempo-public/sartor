```toml
schema = 1
id = 254
kind = "item"
title = "The scroll growth test passes with the restore loop broken, though its docstring says it would fail"
status = "watching"
decision_owner = "agent"
branches = ["chore/run-k1-install"]
refs = [
  "tests/ux/regression/test_20260708_busy_states_and_chip.py",
  "static/style.css",
  "docs/dev/diagnosis/run-k1-install/scroll252.md",
  "docs/dev/work/items/0252-scroll-growth-test-control-arm-is-a-timing-race.md",
]
summary = "A CSS rule alone holds the scroll position, so the test cannot see a broken restore loop. Older than K1."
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
