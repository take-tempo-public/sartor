# Diagnosis — what a profile delete and a profile switch still leave reachable (item 133)

> **Status:** each of the four points was reproduced or instrumented before anything was
> changed. Two are fixed on this branch (points 3 and 4). One was reproduced and, by the
> owner's pick, is not changed because no data is lost (point 2). One is real and is not fixed
> here, because the fix is a schema change the owner has not decided (point 1).
> **Branch:** `fix/profile-delete-uncovered`

---

## Symptom

Item 133's entry of 2026-12-12 lists four points that no earlier branch examined:

1. whether a stale page handle can reach another profile's application;
2. a profile delete that meets a busy database;
3. a new profile whose name was used before taking over what the old one left;
4. what the page keeps from the previous profile's run after a switch, beyond the two handles
   the earlier branch clears.

Declared and not examined here, as on the item: more than one server process, and the macOS
letter-case check.

---

## Observed

Everything below was run on this branch's base, `160d7a26`, where `blueprints/users.py`,
`web_infra/provisioning.py`, `db/models.py` and `static/app.js` are the same as on `main` at
`0e3c2db1`.

- **O-1. The database hands a deleted application's id to the next application, and the
  id-keyed route then answers for the new owner.**
  `python -m pytest tests/test_profile_delete.py -k TestWhatADeleteLeavesReachable -p no:cacheprovider -o addopts= -q`
  printed `3 passed, 33 deselected in 7.94s`. The first of the three,
  `test_an_application_id_is_handed_to_the_next_profile`, seeds a profile with one application
  (id `n`), deletes the profile, sees `GET /api/applications/n` answer 404, seeds a second
  profile, and then sees its application hold id `n` and `GET /api/applications/n` answer 200
  with `candidate_username` naming the second profile.

- **O-2. A delete that meets a busy database loses nothing it was not asked to remove, and
  the same delete finishes once the database is free.** With a second connection holding the
  write lock (`BEGIN IMMEDIATE`) for the whole request, an instrumented run printed:

  ```
  busy delete: status=500 waited=5.95s body={'error': 'Some of this profile could not be removed. Close any program that has its files open, then delete it again.', 'remaining': ['database', 'config'], 'removed': ['resumes', 'output', 'personas']}
  ```

  and the server log held `sqlite3.OperationalError: database is locked`. After that answer
  the three folders were gone, the config was there, `GET /api/users` still listed the
  profile, and the `candidate`, `application` and `bullet` tables each still held its one row.
  With the lock released, a second delete answered 200 and left no row and no config. Pinned
  by `test_a_delete_that_meets_a_busy_database_loses_nothing_and_can_be_repeated`, the second
  of the three tests in the command under O-1.

- **O-3. A new profile takes over the rows and folders left under its name.** With a
  `candidate` row and its rows, and folders under `resumes/`, `output/` and `personas/`, but
  no config (so `GET /api/users` answers `[]`), an instrumented run printed:

  ```
  create over leftovers: status=200 body={'config': {'certifications': [], 'education_summary': '', 'email': '', 'linkedin_url': '', 'name': 'New Person', 'notes': '', 'phone': '', 'portfolio_urls': [], 'skills': [], 'website_url': ''}, 'username': 'ghost'}
  skills after create: status=200 body={'skills': [{'candidate_id': 1, 'category': None, 'created_at': '2026-12-13T08:00:56Z', 'display_order': 0, 'id': 1, 'is_active': True, 'is_pending_review': False, 'name': 'skill-ghost', 'proficiency': None, 'source': 'manual', 'tags': [], 'updated_at': '2026-12-13T08:00:56Z', 'years': None}]}
  ```

  The new profile's skills list shows the old row's skill. Pinned as it was seen, in the
  first commit only, by `test_a_new_profile_adopts_what_an_old_one_left`.

- **O-4. All seventeen pieces of run state that were set for one profile are still on the
  page after another profile is selected.**
  `python -m pytest tests/ux/regression/test_20261213_profile_switch_page_state.py -m ux -s -p no:cacheprovider -o addopts=`
  printed `1 passed in 29.92s` and this line:

  ```
  left after a switch to another profile: ['_composeAnswersLoopback', '_composeLoopbackNote', '_composeRefinementProposal', '_compositionFrozen', '_compositionStale', '_draftSummaryFiredForApp', '_gapFillFiredForApp', '_retiredGapFillKeys', '_roleIntroDraftFiredForApp', 'analysisContent', 'clarifyQuestions', 'jdText', 'lastClarifyQuestions', 'lastCoverLetterPath', 'lastResumePath', 'lastTemplatePath', 'resumePreview']
  ```

  That list includes what is shown (the pasted posting, the analysis, the clarify questions
  and the document in the Step 6 editor) and the three document paths.

- **O-5. `application.id` is a plain integer key.** `db/models.py:751` reads
  `id: Mapped[int] = mapped_column(Integer, primary_key=True)`, and
  `grep -c "sqlite_autoincrement" db/models.py` printed `0`.

- **O-6. Twenty-one routes are keyed by the application id alone.**
  `git grep -c 'route("/api/applications/<int:application_id>' -- blueprints` printed
  `blueprints/applications.py:18` and `blueprints/templates.py:3`.

---

## Falsified

- **"A delete that fails on a busy database strands the profile."** It does not (O-2). The
  folders are removed first and the row and config stay together, so the profile stays listed
  and the delete can be repeated to the end.
- **"The page's own handles can reach another profile's application after a switch in the
  same tab."** Not through `lastContextPath` or `_composeApplicationId`: the earlier branch
  clears both on a switch, and `tests/ux/regression/test_20261212_profile_delete_leftovers.py`
  pins that. What remained in one tab is the state under O-4.

---

## Inferred

These are readings of the code and of the observations above. None of them was run as its own
experiment unless the line says so.

- **Point 1, in one tab.** The three latches `_draftSummaryFiredForApp`,
  `_gapFillFiredForApp` and `_roleIntroDraftFiredForApp` hold an application id and survive a
  switch (O-4, observed). With the id handed on (O-1, observed), the next profile's first
  application could arrive with those latches already naming its id, and its first drafts
  would then not start on their own. That combined path was not driven end to end.
- **Point 1, in a second tab.** A second browser tab that still holds the old id would be
  served the new profile's application (O-1 shows the route answers by id). Not driven with
  two tabs.
- **Point 2.** The 5.95 s wait is SQLite's default lock wait, and `PROFILE_LOCK` is held for
  that long, so a profile creation arriving then waits too. The message names an open file,
  which is not the cause in this case.
- **Point 3.** Leftovers without a config can come from a config removed by hand or from a
  version before the delete route existed. No path in today's delete was seen to leave them:
  when the row delete fails, the config is kept (O-2).

---

## Falsification

The experiments that had to fail before each fix was written. Their red runs are quoted under
"The fix".

- **Point 3.** `POST /api/users` for a name with a leftover row, or a leftover folder that
  holds something, must answer 409, name what is left, create no config and change no row.
  An empty leftover folder must not refuse the name. On the first commit the route answers
  200 (O-3), so the test fails there.
- **Point 4.** After selecting a different profile, every entry under O-4 must be back to its
  empty value; after selecting the same profile again, every entry must be kept. On the first
  commit all seventeen survive (O-4), so the first half fails there.

---

## The fix

_Filled in by the fix commits._

---

## Acceptance bar

- The two experiments above fail on the first commit and pass after the fix, with no retry.
- Reverting each fix alone makes its test fail again.
- `python -m scripts.gate --result` reports PASSED on the branch tip, and the gate log holds
  no ` RERUN` line.
- Item 133 stays open: the owner closes it.
