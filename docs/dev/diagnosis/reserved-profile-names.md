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

Made on this branch after the run above.

- **Creation (O-1, O-2).** `create_user` (`blueprints/users.py`) answers 400 for a name in
  `_RESERVED_PROFILE_NAMES` (`example`, `testuser`, `bundled`) and 409 for a name that is
  taken, both compared with `casefold()`. The taken-name check is one `os.scandir` of the
  configs directory, and it and the config write are held together under `PROFILE_LOCK`.
- **The gap (O-3).** `PROFILE_LOCK` (`web_infra/provisioning.py`) is taken by the creating
  branch of `_get_or_provision_candidate` and by `delete_user` across the row delete and the
  config unlink. The second row delete and its failure branch are removed; the statement test
  is back to one DELETE.
- **After the config is gone (O-4).** Not changed. The import still raises
  `FileNotFoundError`; the test now pins that and that no row is added. The first design
  returned `None` here; the 12 call sites cast the result and read `.id`, so `None` would
  have been a different unhandled error, and the existing one was kept.
- **A failed row delete (O-5).** Caught, logged, and answered as the route's existing 500
  with `remaining`, config kept, so the delete can be repeated.
- **Settings.** The delete section is hidden for a sample profile. The names reach the page
  from `_SAMPLE_PROFILES` through one data attribute on the section, so the list has one home.

**Seen after the change** (same machine, same day):

- `python -m pytest tests/test_users_routes.py tests/test_profile_delete.py
  tests/test_app_security.py tests/test_web_infra.py tests/test_route_containment_gate.py
  tests/test_profile_edits_reach_context.py tests/test_profile_fetch_route.py -q -n 0`:
  `114 passed in 144.11s`.
- `python -m pytest -m ux` on the two delete files, the first-run file, the new-user file and
  the required-field file, `-n 0`, reruns off: `18 passed in 99.94s`.
- Mutation: with the page's sample check removed,
  `test_a_refused_delete_is_shown_and_changes_nothing` failed with
  `Locator expected to be hidden` / `Actual value: visible`. The line was restored.

### The independent review

One reviewer subagent read commit `82f71f6d`. It had no shell and ran nothing; what follows
is what I checked of its report.

- **Confirmed and fixed: two config writers skipped the lock.** `update_config` and
  `upload_resume` (`blueprints/corpus/curation.py`) checked the user and wrote later. Red
  before the fix (`python -m pytest tests/test_profile_delete.py -q -n 0`, `5 failed, 28
  passed`):

  ```
  test_a_save_that_straddles_a_delete_does_not_bring_the_config_back
  E   AssertionError: {'ok': True}
  E   assert 200 == 404
  test_an_upload_that_straddles_a_delete_leaves_nothing_behind
  E   AssertionError: {"filename":"resume.md","path":"<tmp>\\resumes\\alice\\resume.md"}
  E   assert 200 == 400
  ```

  Both now look the profile up again under `PROFILE_LOCK` and write there.
- **Confirmed and fixed: the gap test could pass with no lock.** A worker slower than the
  0.5 s join found the config already gone and every assertion held. The test now puts a spy
  in place of the lock: the delete must be its holder at the unlink, the other request must be
  seen arriving at it, and the import must have run once with the config gone. No timed wait
  decides it.
- **Confirmed and fixed: nothing tested that creation and saving take the lock.** Two tests
  now record the holder at the moment `_save_config` runs. To let one spy reach every user,
  the routes read `provisioning.PROFILE_LOCK` at the moment of use.
- **Fixed, not reproduced: a second click on Create.** With the 409, a double click would
  show "already exists" for the profile the first click made. `createUser` now ignores a
  click while its request is in flight. Read in the code; no browser test drives two clicks.
- **Declared, not fixed: the lock is held while a delete waits on a busy database.** The
  reviewer read `db/session.py` as setting no busy timeout, so the driver's default applies
  (5 s by its account; I did not check the figure). A résumé ingest that holds the writer
  would make a delete of any profile wait that long holding `PROFILE_LOCK`, then answer 500
  after the folders are already gone. The order (folders, then row) is from the previous
  branch and was not changed.
- **Declared, not fixed: a new profile adopts leftovers.** The taken-name check looks at
  config files only. A folder or row left under that name by some earlier failure would
  belong to the new profile.
- **Its "found sound" list** (lock release on error, no re-entry, no lock-order cycle across
  the 12 call sites, the `tojson` attribute) I did not re-derive.

After these fixes: the seven unit files above, `118 passed in 12.99s`; the browser files
(two delete files, first-run, new-user), `15 passed in 31.47s`.

### Limits, stated

- **One process.** A host with several worker processes is not covered by an in-process lock.
- **The lock is global, not per profile.** It is held on first-row creation, on profile
  creation and on delete. A delete that waits on the database holds it for that wait.
- **Lock order with the database (inferred, not reproduced).** A request that already holds
  SQLite's writer lock and then needs `PROFILE_LOCK` while a delete holds it would stall the
  delete until SQLite's busy timeout; the delete then answers 500 with the config kept. The
  call sites read call provisioning before their other writes; that was read at four of the
  12 sites, not all.
- **An upload holds the lock for one local file copy.** Uploads of different profiles wait
  on each other for that long.
- **Profiles created before this change** under a reserved name in another letter case
  (`Example`, `Bundled`) are not migrated or flagged.
- **Not run on Linux or macOS** beyond what CI runs.
