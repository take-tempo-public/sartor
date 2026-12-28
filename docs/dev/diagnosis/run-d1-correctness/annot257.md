# Run d1-correctness, unit annot257

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.

## Observed

Item 257's evidence was read again at `2b08c5b1` and still holds:

- `dashboard/templates/dashboard.html:2716` says "or Reload to discard it".
- `dashboard/templates/dashboard.html:3082` wires Reload to `loadFixtures()`, which rebuilds the picker's list only.
- `dashboard/templates/dashboard.html:2845` is the one caller of `_clearDraft()`: a successful Save.

The same fault is row UX-25 of `docs/dev/reviews/epic-c-console-ux-audit.md:78`. That record is left as it is.

## Consumers (C-10), listed before the edit

`dashboard/templates/dashboard.html` is not on the gated-surface list. Counted with `git grep`:

- **`loadFixture`**: three callers, all in that file: the picker's change event, the end of a bootstrap, the end of
  "Score grounding". None passes the new third argument, so none discards.
- **`_clearDraft`**: one caller, `save()`. The new one is inside `loadFixture`.
- **The restore message**: `tests/ux/regression/test_20261226_grounding_score_persistence.py` waits for "Restored an unsaved
  draft", which stays.
- **Help entries `dashAnnotate` and `dashFixturePicker`**: `tests/test_dashboard_copy.py` checks that the keys exist.
- **`ui_pages/selectors.py`** (gated) is not changed: the new tests find the button by its role and name.
- **`docs/dev/diagnostics.md`**, the Annotate control table: gets a row.

## What changed

- **Item 257, closed.** "Discard draft" sits next to the status line, shown only while a restored draft is open. It asks
  first, loads what was last saved (or the blank set, if nothing was), and only then drops the draft.
- A failed load keeps the draft and the labels on screen. An edit made just before the click is not stored again by its timer.
- A successful Save hides the button. Keyboard focus moves to Save when the button goes.
- The Reload button is unchanged. The two help entries that speak of drafts now name the new button.
- `docs/dev/diagnostics.md` has a row for it.

## Red first

All six new tests failed on the unchanged page:

```text
E   AssertionError: Locator expected to contain text 'Discard draft'
E   playwright._impl._errors.TimeoutError: Locator.click: Timeout 30000ms exceeded.
E     - waiting for get_by_role("button", name="Discard draft", exact=True)
```

Then each part of the fix was broken on its own, in a scratch worktree since removed. Each time the test meant for it failed:

| Broken | Failed |
|---|---|
| the timer is not cancelled | `test_an_edit_just_before_discard_does_not_store_the_draft_again` |
| the draft is dropped before the load | `test_a_failed_load_keeps_the_draft` |
| no question is asked | `test_saying_no_keeps_the_draft` |
| Save leaves the button | `test_a_saved_draft_can_no_longer_be_discarded` |
| focus is not moved | `test_discard_brings_back_the_saved_labels` |
| the draft is not dropped | three of the six |

The new file was looped whole, reruns off: 20 of 20. The five other Annotate tab browser tests pass, `fix5`'s among them.

## Limits, stated

- The button is for a restored draft. Edits made since the page was opened have no discard control, and nothing says they do.
- A draft of another bootstrap is still neither restored nor removed, as before.

## Found, not changed

- `docs/dev/diagnostics.md` cites `dashboard.html:2846`, `:2902` and `:2979`. All three were already stale at `2b08c5b1`
  (they hold other code), and this unit moves the lines again. No item filed.

## Stops and refusals

Each was followed as its own message says; none was bypassed.

- `block-long-bash-command` refused the command that wrote the test; the Write tool was used.
- `interrogative-witness` paused the first write once; the same write was run again.

## Not seen

- The full browser tier was not run; it is the close-out's.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
