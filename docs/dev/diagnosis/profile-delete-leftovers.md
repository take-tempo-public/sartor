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

_Filled in after the changes are made and the tests have run._
