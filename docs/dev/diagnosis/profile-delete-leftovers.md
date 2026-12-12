# Diagnosis — three things deleting a profile leaves behind (item 133's unfixed points)

> **Status:** each of the three is PROVEN by a test that fails on the code as it stands
> (O-1 to O-3). The fixes are described under "The fix" once made.
> **Branch:** `fix/profile-delete-leftovers` (item 133). Fourth branch of a stack.

---

## Symptom

Item 133's entry of 2026-12-11 lists three things its review reported and the branch did not
fix (`docs/dev/work/items/0133-no-way-to-delete-a-candidate-profile.md:112-115`):

1. A request for the same profile that lands between the delete of its database row and the
   removal of its config can re-create an empty row.
2. `configs/example.config` and `configs/testuser.config` are tracked files that a source
   checkout lists as profiles, so the Settings control can delete them there.
3. The page's `_composeApplicationId` and `lastContextPath` are not reset by a delete or by
   any switch of user.

---

## Observed

All on 2026-12-12, local Windows, Python 3.13.14, at `6c1333b1` plus the new tests only.

- **O-1. The race leaves a row.** `tests/test_profile_delete.py::TestDeleteProfile::
  test_a_row_provisioned_in_the_gap_before_the_config_goes_is_not_left_behind` runs the product's
  own `_get_or_provision_candidate` (`web_infra/provisioning.py:30`) from inside the unlink of
  the config, after the route has deleted the row. On the unchanged route:

  ```
  E   AssertionError: a row with no profile behind it was left
  E   assert 1 == 0
  ```

  The delete answered 200 and the config was gone; one `candidate` row remained.
- **O-2. The route deletes the sample profiles.**
  `test_the_sample_profiles_are_refused[example]` and `[testuser]`, unchanged route:

  ```
  E   AssertionError: {'kept': [], 'ok': True, 'removed': ['resumes', 'output', 'personas', 'database', 'config'], 'username': 'example'}
  E   assert 200 == 403
  ```

  `git ls-files configs/` prints `configs/example.config` and `configs/testuser.config`, and
  `.gitignore:26-27` keeps `resumes/testuser/` tracked as well, so in a source checkout this
  delete removes tracked files.
- **O-3. The page keeps the other profile's application handles.**
  `tests/ux/regression/test_20261212_profile_delete_leftovers.py`, unchanged page, both
  `test_switching_profile_drops_the_other_profiles_application_handles` and
  `test_deleting_the_profile_drops_its_application_handles`:

  ```
  E   AssertionError: assert ['stale/context.json', 987654] == ['', None]
  ```

  The handles were set by hand in the page; the tests show that neither selecting another
  profile nor deleting the selected one clears them. `static/app.js:514` (`onUserSelect`) is
  the one function every selection path and the delete go through (`:272`, `:381`, `:511`,
  `:662`, `:2468`), and it assigns neither variable.
- **O-4. What those two handles gate and address.** `static/app.js:7504`: wizard steps 2 and
  later are reachable whenever `lastContextPath` is set. Every Compose and preview request is
  built as `/api/applications/${_composeApplicationId}/...` with `context_path:
  lastContextPath` (for example `:7963`, `:8147`, `:8540`).
- **O-5. A refused delete is already shown by the page.** `static/app.js:2457-2461`: a
  response that is not ok opens the error dialog with the route's `error` text and the status.
  `test_a_refused_delete_is_shown_and_changes_nothing` fails today only because the route does
  not refuse (`Locator expected to be visible`, `#errorModal` hidden).
- **O-6. A test pins the number of DELETE statements at exactly one.**
  `tests/test_profile_delete.py`, `test_delete_uses_a_bounded_number_of_statements`:
  `assert len(deletes) == 1` and `assert len(statements) <= 6`.
- **O-7. A Pipeline row re-selects its candidate whoever is selected.** `static/app.js:377-381`
  sets the picker to the row's candidate and calls `onUserSelect()` with no check that it is a
  different one.

---

## Falsified

- **"The Settings control needs new code to show a refusal."** It does not (O-5).

---

## Inferred

Not tested.

- **I-1. How wide the race is in real use.** The interleaving in O-1 is forced. In use it needs
  a request for the same profile to arrive in the time of one `unlink`. Nobody has seen it
  happen.
- **I-2. Whether a stale handle can reach another profile's application.** Item 133 records
  that application ids can be reused by the database. With the handles kept across a switch,
  a Compose save would address the old id. Whether the server would accept it for a different
  profile's application was not examined, here or there.
- **I-3. Other page state is also kept across a switch** (`lastResumePath`,
  `lastCoverLetterPath`, `_compositionFrozen`, the analysis shown in step 1). Read in the code,
  not tested, and not in this branch's scope. With `lastContextPath` cleared, steps 2 and later
  are locked again by `:7504`, which is what gates the rest.

---

## The fix

Commits `c70e7706` and the one after it. All tests named here were run on 2026-12-12, local
Windows, Python 3.13.14.

- **The race (O-1).** `delete_user` (`blueprints/users.py`) deletes the row once more after
  the config has gone. With the config gone no new request can provision, so that delete
  removes a row created in the gap. The order is unchanged, so "the config goes last" and the
  repeatable partial failure both still hold. The statement-count test moves on purpose from
  one DELETE to two (O-6).
- **The sample profiles (O-2).** The route answers 403 for `example` and `testuser`
  (`_SAMPLE_PROFILES`), after the unknown-user check and before anything is removed. The page
  needed no change to show it (O-5). **By name:** a profile a person created with one of those
  names cannot be deleted from Settings either, and the message calls it a sample. The owner
  approved "by name" in the plan; the consequence is put to the owner in the handoff.
- **The page state (O-3).** `onUserSelect` (`static/app.js`) clears `lastContextPath` and
  `_composeApplicationId` when the name selected differs from the current one, before its
  first await. The same profile again keeps them (O-7).
- **After the changes:** `tests/test_profile_delete.py`, `tests/test_users_routes.py`,
  `tests/test_app_security.py` and `tests/test_route_containment_gate.py`: `66 passed`. The six
  browser tests in `tests/ux/regression/test_20261211_profile_delete.py` and
  `test_20261212_profile_delete_leftovers.py`: `6 passed`.

### The independent review

One reviewer (a subagent with no shell; it read the code and ran nothing) was given the diff
and asked to refute it. I checked each finding against the code before acting on it.

1. **Confirmed and fixed:** an exception from the second row delete escaped as a bare HTML 500
   after the config was already gone, and a retry would then answer 404. Red test first,
   `test_a_failure_of_the_second_row_delete_does_not_turn_a_finished_delete_into_an_error`:

   ```
   E   AssertionError: <!doctype html>
   E     <title>500 Internal Server Error</title>
   E   assert 500 == 200
   ```

   Fixed: the failure is logged and the route answers the finished delete. The reviewer wrote
   that the profile's corpus and applications would be stranded; they are not, because the
   first delete has already removed them by then. What can remain is the empty row from the
   gap, which is the state before this branch.
2. **Confirmed and fixed:** the race test's roster assertion could not fail (the roster is
   built from config files). Removed; the row count is the assertion that carries the test.
3. **Recorded, not changed:** the refusal is by name (above), and Settings still offers the
   button for the two sample names and refuses after the name is typed.
4. **Recorded, not changed:** a profile with no row whose row was created in the gap reports
   `database` under `removed`. It was removed, so the report is accurate.
5. **Recorded, not changed:** in the delete browser test the wait on the picker's ready
   attribute can be met by the earlier selection; the value check after it is what waits.

The reviewer found sound: the second delete cannot touch another profile; the order of the
403; no test, script or page flow deletes `example` or `testuser`; no caller of
`onUserSelect` sets state before the call that is needed after it; no path changes
`currentUser` outside it; no temporal-dead-zone risk.

### Limits, stated

- A request already past its own user check when the config went, which writes its row after
  the second delete, can still leave a row. There is no per-profile lock.
- If the second delete fails, an empty row from the gap can remain, and only the log says so.
- Other state of the previous profile's run stays on the page after a switch (I-3).
- Whether a stale handle could have reached another profile's application was not examined
  (I-2); the handles are now cleared, which removes the route to it from a switch or a delete.
- The macOS case-variant check, call-log rows of a deleted profile and a profile named
  `bundled` are untouched, as the plan says.
