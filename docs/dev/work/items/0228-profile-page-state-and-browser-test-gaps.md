```toml
schema = 1
id = 228
kind = "item"
title = "Profile and run-state on the page: a handle a new run leaves set, and three gaps in the profile browser tests"
status = "closed"
decision_owner = "agent"
branches = ["chore/a3-frozen-lines-migration", "chore/run-d1-correctness"]
refs = [
  "static/app.js:501-502",
  "static/app.js:655-686",
  "static/app.js:543-546",
  "tests/ux/regression/test_20261212_profile_delete_leftovers.py:38",
  "tests/ux/regression/test_20261212_profile_delete_leftovers.py:182",
]
summary = "A new run now drops the application id, and the three profile browser-test gaps are closed. Run d1-correctness."
resolution = "Start new tailoring clears _composeApplicationId with the context path; before, the old application was still asked for its preview and recommendations. Two clicks on Create, a real run then a switch, and the early wait are tested."
verified_by = [
  "tests/ux/regression/test_20261228_new_run_drops_application_handle.py",
  "tests/ux/regression/test_20261212_profile_delete_leftovers.py",
  "tests/ux/regression/test_20261213_profile_switch_page_state.py",
]
```

Filed 2026-12-15 by unit a3-2 of run `loop-2026-12-15`, from four frozen declared-not-filed lines. Item 133 (closed)
was their home; none is fixed by its close.

## Seen (read from code at `627be01f`, not run)

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:442 (session `9aa81270`): "`startNewTailoring` clears `lastContextPath` and not `_composeApplicationId`." Still so:
  `startNewTailoring` calls `_resetRunState` (`static/app.js:655-686`), which clears `lastContextPath`; only a
  profile switch clears `_composeApplicationId` (`static/app.js:545`). The refuter found handlers that check
  `_composeApplicationId == null` alone. Whether a new run then acts on the previous application is not examined.
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:413 (session `105db186`): "`createUser`'s second-click guard is read, not tested. No browser test drives two clicks."
  The guard is `_createUserInFlight` (`static/app.js:501-502`).
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:440 (session `9aa81270`): the browser tests set the two handles by hand (`_SET_HANDLES`,
  `tests/ux/regression/test_20261212_profile_delete_leftovers.py:38`) to values that name no real application, so a
  real analysis followed by a switch is not shown clean end to end.
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:444 (session `9aa81270`): one browser test's wait (`UserPicker.SELECT_READY`, `:182`) can be met early because an earlier
  selection leaves the attribute set; the value check after it is what waits.

## What it means

Watching. The first item to act on is the `_composeApplicationId` handle: trace whether a new run can send the old
id, then decide. The test gaps are worth closing when this area is next touched.

## Updates

### 2026-12-28 -- closed on `chore/run-d1-correctness` (run `d1-correctness`, unit `page228`)

The trace: yes, a new run could ask about the previous application, on two paths outside the locked rail. Selecting the
same profile again loaded the old application's preview (answered 200). A hand-off to Compose already in flight posted
to its `/recommend` (refused, 400: the context path was already empty). No write that succeeded was found. The id is now
cleared in `_resetRunState`, and the three test gaps are closed. Evidence, limits and two neighbouring findings that are
not fixed: `docs/dev/diagnosis/run-d1-correctness/page228.md`.
