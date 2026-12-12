# Diagnosis — a profile can be created over a name the app needs, and a delete can leave a row

> **Status:** the three defects are observed by failing tests (O-1 to O-4). How often the
> delete race happens in use is not known (I-1).
> **Branch:** `fix/reserved-profile-names` (item 133)

---

## Symptom

- Creating a profile named `example`, `testuser` or `bundled` is accepted. The first two are
  the sample profiles the delete route refuses by name; the third is the shipped templates'
  folder name.
- Creating a profile with a name that is already taken is accepted too.
- Deleting a profile can leave a database row with no profile behind it; the route deletes the
  row a second time to mop that up, and a failure of that second delete is only logged.

Owner, 2026-12-12 (question dialog): "Samples + bundled + existing (Recommended)"; then, on the
leftover row, "why can we not cleanly delete? why is a row remaining?" and, after the answer,
"Build the lock (Recommended)".

---

## Observed

All from one run on this branch before any production change, local Windows, Python 3.13,
2026-12-12: `python -m pytest tests/test_users_routes.py::TestCreateUser
tests/test_profile_delete.py -q -n 0`, result `14 failed, 29 passed in 36.34s`.

- **O-1. A reserved name is created, in any letter case.**
  `tests/test_users_routes.py::TestCreateUser::test_a_reserved_name_is_refused_in_any_letter_case`
  failed for all six of `example`, `testuser`, `bundled`, `Example`, `TESTUSER`, `Bundled`:

  ```
  E   AssertionError: {'config': {'certifications': [], 'education_summary': '', 'email': '', 'linkedin_url': '', ...}, 'username': 'example'}
  E   assert 200 == 400
  ```

  `test_a_reserved_name_does_not_overwrite_the_sample_config` failed the same way
  (`assert 200 == 400`): the route answered 200 with an `example.config` already present.

- **O-2. An existing name is created again.**
  `test_an_existing_name_is_refused_and_its_config_kept` failed for `alice`, `Alice` and `ALICE`
  with `alice.config` already present:

  ```
  E   AssertionError: {'config': {'certifications': [], 'education_summary': '', 'email': '', 'linkedin_url': '', ...}, 'username': 'alice'}
  E   assert 200 == 409
  ```

  The code that answers is `blueprints/users.py:160`: `_save_config(safe, config, ...)` runs
  with no check that the name is free.

- **O-3. A request that arrives between the row delete and the config unlink is served.**
  `tests/test_profile_delete.py::TestDeleteProfile::test_a_row_provisioned_in_the_gap_before_the_config_goes_is_not_left_behind`
  starts a thread that calls `_get_or_provision_candidate` from inside the config's unlink:

  ```
  E   AssertionError: a request created or read the row while the delete was between its two steps
  E    +    where ... = {'row': <db.models.Candidate object at 0x...>, 'finished_inside_the_delete': True}.get
  ```

  The thread finished inside the delete and got a new `Candidate` row.
  `test_delete_uses_a_bounded_number_of_statements` shows the mop-up:

  ```
  E   AssertionError: ['DELETE FROM candidate WHERE candidate.username = ?', 'DELETE FROM candidate WHERE candidate.username = ?']
  E   assert 2 == 1
  ```

- **O-4. Provisioning after the config is gone raises.**
  `test_a_request_past_its_user_check_creates_no_row_once_the_config_is_gone`:

  ```
  E   FileNotFoundError: No config found at <tmp>\configs\alice.config
  ```

  (`<tmp>` stands for the pytest temp directory; the path is shortened here on purpose.) It is
  raised at `onboarding/corpus_import.py:152`. So this path creates no row today; it answers
  an unhandled error.

- **O-5. A failed row delete is answered as a bare error page.**
  `test_a_failed_row_delete_leaves_the_profile_listed_and_the_delete_repeatable` makes the
  first `_delete_candidate_row` raise:

  ```
  E   AssertionError: the failure was answered as a bare error page
  E   assert None is not None
  ```

  The response was a 500 with no JSON body. `blueprints/users.py:331` calls
  `_delete_candidate_row` outside any `try`.

- **O-6. The callers of `_get_or_provision_candidate`.** `grep -rn
  "_get_or_provision_candidate(" blueprints web_infra`, definitions excluded, lists 12 call
  sites in `blueprints/analysis.py` (2), `blueprints/corpus/career_assets.py` (2),
  `curation.py`, `experiences.py`, `skills.py`, `summaries.py` (1 each),
  `blueprints/templates.py` (3) and `blueprints/users.py` (1).

---

## Falsified

- **"A request past its user check can leave a row after the delete."** I said this to the
  owner from reading the code. O-4 shows that today it raises `FileNotFoundError` before any
  row is added. The path is an unhandled error, not a leftover row.

---

## Inferred

- **I-1. How often the gap is hit in use.** The interleaving in O-3 is forced. Nobody has
  reported a leftover row.
- **I-2. Why a second row delete would fail in use.** A request that has flushed its new row
  and not yet committed holds SQLite's writer lock, so the second delete would wait and could
  time out as "database is locked". Read from how SQLite serialises writers; not reproduced.
- **I-3. In a wheel install the sample configs may not be present.** Not checked. The names
  are reserved either way.

---

## The fix

_(Written after the change is made and the tests are green.)_
