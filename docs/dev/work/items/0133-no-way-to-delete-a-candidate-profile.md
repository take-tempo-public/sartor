```toml
schema = 1
id = 133
kind = "item"
title = "There is no way to delete a candidate profile"
status = "closed"
resolution = "A profile can be deleted from Settings (PRs #241, #250, #251 and #255): hard delete with the name typed, sample and reserved names refused, one lock so a delete leaves no row, a reused name refused while leftovers remain, and a profile switch clears the previous run on the page. Application id reuse is item 215. Closed on the owner's decision of 2026-12-13."
verified_by = [
  "tests/test_profile_delete.py::TestWhatADeleteLeavesReachable::test_a_delete_that_meets_a_busy_database_loses_nothing_and_can_be_repeated",
  "tests/ux/regression/test_20261213_profile_switch_page_state.py",
]
decision_owner = "user"
branches = ["feat/user-docs", "fix/profile-delete-leftovers", "fix/profile-delete-uncovered"]
refs = ["blueprints/users.py", "templates/index.html:102-168"]
summary = "Closed 2026-12-13: profile delete built in PRs #241, #250, #251, #255; application id reuse moved to item 215."
```

**Observed in code (2026-09-29).** `blueprints/users.py` defines list, create, config, fetch and
roster routes only. The User selection panel offers **New user** and nothing else
(`templates/index.html:102-168`). The only removal in the product is retiring an
*application*.

**Why the owner decides.** Deleting a profile removes corpus rows, `configs/`, `resumes/` and
`output/` data. That's a destructive, user-visible behavior (failure pattern 5c), not a doc
fix. `docs/user/coaching.md` states the gap plainly and links here.

## Updates

### 2026-09-29 — filed on `feat/user-docs` (Epic D D3)

### 2026-12-10 — the owner's pick: a route and UI before 1.1.0 (`chore/board-picks-2026-12`)

The owner chose "Route and UI before 1.1.0" from the three options in `docs/dev/diagnosis/owner-options-2026-12.md`
(the page recommended deferring; the owner did not take that). So the product decision in the summary is answered:
wanted, and before the 1.1.0 cut.

- Nothing was built or designed on this branch. The item stays `open`.
- What the build has to cover, from that page: a destructive action reachable from the UI, touching four data locations.
  The four locations were named by a read-only agent and were not re-checked here.
- Item 10's `depends_on` does not list this item. Whether it should is the owner's call; it was not changed.

### 2026-12-11 — design decided, data locations read from the code (`feat/profile-delete`)

**The owner's decisions (question dialog, 2026-12-11):** "Hard delete, type name (Recommended)"; for the last or
the active profile, "Allow, return to start (Recommended)"; call-log rows are left as they are; "Add 133 to item
10's depends_on".

**Where one user's data lives, read from the code on `main` `b452c226` before the first edit:**

1. `CONFIGS_DIR/<user>.config`. This file is what makes a user exist: `list_users` globs it
   (`blueprints/users.py:123`) and `_safe_username` requires it (`web_infra/security.py:34`).
2. `RESUMES_DIR/<user>/` (`blueprints/users.py:151`, `blueprints/corpus/curation.py:75`).
3. `OUTPUT_DIR/<user>/` (`blueprints/applications.py:495`, `onboarding/corpus_import.py:280`).
4. `PERSONAS_DIR/<user>/` (`blueprints/templates.py:659` and `:885`). **Not `personas/owned/<user>`:** that path,
   which `scripts/capture_screenshots.py:502` cleans, has no writer in the app
   (`docs/dev/diagnosis/capture-cleanup-demo-state.md:54` says the same). The survey for this session's plan
   repeated it as a fifth location; it is the fourth, under a different name.
5. The database: one `candidate` row keyed by `username` (`db/models.py:48`). Every foreign key that leads to it is
   `ON DELETE CASCADE` or `SET NULL`, with one exception, `application_bullet.bullet_id` (`db/models.py:888`, no
   action). Both ends of that one are removed by the same cascade, so the delete has to be proven on a candidate
   that owns an `application_bullet` row; a test does that.

**Not per-user, so not removed:** `ANNOTATION_ROOT` is keyed by fixture slug, not by username
(`blueprints/diagnostics.py:120-130`); a fixture bootstrapped from a user's run stays. `logs/llm_calls.jsonl` rows
stay by the owner's decision.

**Found while reading, not fixed here:** `create_user` accepts the name `bundled` (`blueprints/users.py:134`), and
that user's uploaded templates would land in `PERSONAS_DIR/bundled`, the directory of the shipped templates in a
checkout. The delete route therefore never removes a personas directory that is the bundled one.

**Declared limit:** nothing stops a delete while a request for the same user is still running; no per-user lock
exists in the app (`_take_run_slot` in `blueprints/diagnostics.py:64` covers eval runs only).

### 2026-12-11 — built on `feat/profile-delete`; the item stays `open` for the owner to close

- **Route:** `DELETE /api/users/<username>` in `blueprints/users.py` (`delete_user`). Tests:
  `tests/test_profile_delete.py`, 19 passed on Windows. They were written first and seen failing (16 of the first
  18 failed with 404 or 405; the unknown-user case passed only because no route answered).
- **A defect the tests caught in the first version:** the check that a folder resolves to exactly `<root>/<user>`
  resolved both sides, so a link to another profile's folder compared equal to itself. The database row was deleted
  before `shutil.rmtree` refused the link. `test_a_directory_that_is_a_link_to_another_profile_is_refused` failed
  with 500; the fixed check refuses with 403 before anything is removed.
- **UI:** Settings, "Delete this profile" (`templates/index.html`, `deleteProfile()` in `static/app.js`), confirmed
  through `cbConfirm` with a new `requireText` option. Browser tests:
  `tests/ux/regression/test_20261211_profile_delete.py` (3), and the typed dialog is in the axe scan
  (`tests/ux/a11y/test_axe_smoke.py::test_axe_main_tabs_and_settings`).
- **Zero profiles works:** `GET /api/users` and `GET /api/candidates/roster` answer with empty lists, and the page
  shows the picker with New user (route test and browser test).
- **Docs:** `docs/user/coaching.md` "Removing a person" now describes the control; `CHANGELOG.md`.
- **Item 10's `depends_on` now lists 133**, by the owner's decision above.
- **A `verified_by` for closing, if the owner closes it:**
  `tests/test_profile_delete.py::TestDeleteProfile::test_removes_every_location_and_every_row` and
  `tests/ux/regression/test_20261211_profile_delete.py::test_typed_name_gates_the_delete_and_the_page_returns_to_the_picker`.
- **Not verified:** the route on Linux or macOS beyond what CI runs (the two link tests use a junction on Windows
  and a symlink elsewhere); a delete while the same profile has a request in flight; a delete when a file in the
  profile's folders is really open in another program (the test fakes the failure).
- **An independent review (a fresh read-only subagent told to refute the branch) reported five groups of
  findings. It ran nothing; each was then checked here by a test.**
  1. *No tab is selected after a delete.* Confirmed: the browser test, given an assertion on the tab strip, failed
     with `#topTabTailor` at `aria-selected="false"`. Fixed (`_activateTab('tailor')`).
  2. *A name that differs only in case.* Confirmed on Windows: with only `Alice.config` on disk,
     `DELETE /api/users/alice` answered 200, removed the folders and the config, and left every database row.
     Fixed: the stored name must match exactly (`_config_stored_as`), 404 otherwise. The same review said a
     profile named `Bundled` could remove the shipped templates on macOS; on Windows the new test for it passed
     before any change, and the comparison now uses `os.path.samefile`. **Not verified on macOS.**
  3. *A page left open on a deleted profile brings it back.* Confirmed: `PUT /api/users/alice/config` after the
     delete answered 200 and re-created the config. Fixed: `update_config` answers 404 for a user that does not
     exist. That is a behaviour change to an existing route; `tests/test_app_security.py` relied on the old
     behaviour and now pins the new one.
  4. *A shared file with the profile's name.* Confirmed: a profile named `cover_letter.html` answered 500 on
     every attempt, after its database row was already gone. Fixed: a plain file is left alone and reported as
     kept.
  5. *`proposal_review.bullet_id` (SET NULL under a CHECK) might fail the cascade.* Falsified: the seeded profile
     now owns a `proposal_review` row with a `bullet_id` and the delete passes.
- **The order changed because of findings 3 and 4:** folders first, then the database row and the config back to
  back. A folder that cannot be removed now leaves the rows and the config untouched.
- **Reported by the review and not fixed, declared:** a request for the same profile that lands between the row's
  delete and the config's can re-create an empty row (the gap is one `unlink`); `configs/example.config` and
  `configs/testuser.config` are tracked files that a source checkout lists as profiles, so the control can delete
  them there; the page's `_composeApplicationId` and `lastContextPath` are not reset by a delete or by any user
  switch, and application ids can be reused by the database (whether a stale save can reach another profile's
  application was not examined).
- **Not done:** the mutation check of the browser test's "plain confirm afterwards" arm. The dialog resets the
  confirm button both on open and on close, so removing either one alone would not fail the test.

### 2026-12-11 -- the owner keeps this open (`chore/session-wrap-2026-12-11`)

Owner, in chat, 2026-12-11: "keep 133 open for its unfixed points". The route and UI merged as PR #241 (`380905ee`). What is not fixed is listed in the entries above.

### 2026-12-12 -- the three unfixed points (`fix/profile-delete-leftovers`)

Owner's scope, 2026-12-12: "Item 133 unfixed points". Evidence, red tests and the review: `docs/dev/diagnosis/profile-delete-leftovers.md`.

- **Fixed: the gap row.** The route deletes the row once more after the config has gone. A forced interleaving left one row before the change and none after.
- **Fixed: the sample profiles.** The route answers 403 for `example` and `testuser`; Settings shows the message. **By name**, as the approved plan decided: a profile a person created with one of those names cannot be deleted from Settings either. That is for the owner to confirm or change.
- **Fixed: the page's handles.** Selecting a different profile, or deleting the selected one, clears `lastContextPath` and `_composeApplicationId`. Selecting the same profile again keeps them.
- **From the independent review, fixed with a red test:** a failure of the second row delete answered a bare 500 after the profile was already gone; it is now logged and the delete is answered as done.
- **Still not covered:** a request already past its user check when the config went can leave a row (no per-profile lock); other page state of the previous profile's run survives a switch; whether a stale handle could reach another profile's application was not examined. **Not touched:** the macOS case-variant check, call-log rows of a deleted profile, a profile named `bundled`.
- **Stays open.** The owner closes it.

### 2026-12-12 -- reserved names, taken names, and one lock for the delete (`fix/reserved-profile-names`)

Owner, question dialog, 2026-12-12: "Samples + bundled + existing (Recommended)"; on the leftover row, "why can we not cleanly delete? why is a row remaining?", then "Build the lock (Recommended)". Evidence and red tests: `docs/dev/diagnosis/reserved-profile-names.md`.

- **Fixed: creation.** `POST /api/users` refuses `example`, `testuser` and `bundled` in any letter case (400) and a name that is taken (409). A taken name used to be accepted and its config rewritten with blanks.
- **Fixed: the delete.** Row creation and profile delete share `PROFILE_LOCK`; the second row delete is gone. A failed row delete answers 500 with `remaining` and keeps the config, where it answered a bare error page.
- **Fixed: Settings** no longer shows the delete control for a sample profile.
- **Corrected:** the earlier entry's "a request already past its user check when the config went can leave a row" was read from the code and is false. The import raises before adding a row (dossier O-4).
- **Still not covered:** more than one server process; other page state of the previous profile's run after a switch; whether a stale handle could reach another profile's application; the macOS case-variant check; call-log rows of a deleted profile.
- **Stays open.** The owner closes it.

### 2026-12-12 -- the owner: cover what is not covered before closing (`docs/next-run-handoff`)

Owner, in chat, 2026-12-12, asked whether the item can close: "let's hit what is not covered in the next session
befpre closing". Nothing was built on this branch. The next unattended run takes these on `fix/profile-delete-uncovered`,
each starting from a reproduction or an instrument:

1. **Whether a stale page handle can reach another profile's application.** Never examined. Application ids can be
   reused by the database, and the page keeps handles from the previous profile's run.
2. **A delete that meets a busy database.** It holds `PROFILE_LOCK` while it waits and answers 500 after the folders
   are already gone (`docs/dev/diagnosis/reserved-profile-names.md`, "Limits").
3. **A reused name adopts leftovers.** The taken-name check reads config files only; a folder or a row left under
   that name by an earlier failure would belong to the new profile.
4. **Page state of the previous profile's run after a switch**, beyond the two handles already cleared.

**Declared, and not taken by that run:** more than one server process (the lock is per process; the app ships as one
process) and the macOS letter-case check. Neither can be tested on the machine the run uses. Call-log rows of a deleted
profile stay, by the owner's decision of 2026-12-11.

### 2026-12-13 -- the four uncovered points, each reproduced first (`fix/profile-delete-uncovered`)

Owner's scope, 2026-12-12: "Item 133 uncovered points". Picks read from the decisions page: "Refuse the name and say
what is left" (saved 2026-12-13 04:12 UTC) and "Reproduce first, fix if data is lost" (saved 2026-12-13 04:12 UTC).
Evidence, red tests and the mutation check: `docs/dev/diagnosis/profile-delete-uncovered.md`.

1. **A stale handle and another profile's application: real, and not fixed at the database.** The database gives a
   deleted application's id to the next application, and the id-keyed routes answer for whoever holds it. In one tab
   nothing keyed to the old id survives a switch any more (point 4). A second tab left open on the old id is still
   served the new application. Stopping the reuse is a schema migration over tables that hold the owner's data: **for
   the owner to decide**, not started.
2. **A delete that meets a busy database: reproduced, nothing changed.** No data is lost; the profile stays listed and
   the same delete finishes once the database is free. Seen and left: the message blames an open file, and the lock is
   held for about six seconds.
3. **Fixed: a reused name no longer adopts leftovers.** `POST /api/users` answers 409 with `leftovers` for a name that
   still has a row, or a folder that holds something. **Decided by the session, not by the pick:** an empty folder, or
   a file of that name, does not refuse the name. Nothing in the product removes leftovers; that is done by hand.
4. **Fixed: the page.** Selecting a different profile, or none, resets the previous profile's run: all seventeen
   pieces of state that were seen to survive. Selecting the same profile again keeps them.

- **Also fixed:** `tests/test_users_routes.py`'s `users_app` fixture did not redirect the database, so with the new
  check a test reached the checkout's own database file (dossier O-7; the file was not modified).
- **Still not covered:** the second tab (point 1); a request in flight during a switch; more than one server process;
  the macOS letter-case check; call-log rows of a deleted profile (owner's decision of 2026-12-11).
- **Stays open.** The owner closes it.

### 2026-12-13 -- closed on the owner's decision; id reuse moved to item 215 (`chore/board-picks-sweep`)

Asked in a question dialog what to do about application id reuse, the owner: "Own item, decide before 1.1.0
(Recommended)", an option that read "File the id reuse as its own item ... and close item 133 on what it has fixed".
Item 215 is filed with the dossier's O-1, O-5 and O-6. The PR range in `resolution` is from the handoffs' record of
this item's branches and was not re-derived from `git log`.

**Closed with these still true, none of them fixed, each recorded above:**

- An empty leftover folder, or a file that carries the name, does not refuse a reused name. Not asked today; unchanged.
- Nothing in the product removes leftovers; the refusal tells the person to do it by hand.
- A delete that meets a busy database answers with a message that blames an open file and holds the lock for about
  six seconds. No data is lost (the owner's pick: "Reproduce first, fix if data is lost").
- A request in flight during a profile switch can still write its answer onto the page. Not examined.
- More than one server process, and the macOS letter-case check, were never tested.
- Call-log rows of a deleted profile stay, by the owner's decision of 2026-12-11.

The `verified_by` entries are a test and a test file named in this item's own entries and in the dossier; they were
not run alone today (they run in the gate).

### 2026-12-15 -- from the frozen "declared, not filed" lines (run loop-2026-12-15, unit a3-1)

**Correction to `resolution` and `summary`.** `docs/dev/handoffs/run-queue-loop.md@0b449e16`:295 said the PR range "#244 to #255" was taken from the handoffs
and not re-derived from `git log` (this item's own entry above says the same). Re-derived with `gh pr view` on
2026-12-15: the profile-delete PRs are #241 (`feat/profile-delete`), #250 (`fix/profile-delete-leftovers`), #251
(`fix/reserved-profile-names`) and #255 (`fix/profile-delete-uncovered`). #244, #245 and #252 to #254 belong to other
items (the handoff template, C-9, items 213, 206 and 214). The two frontmatter lines now name the four PRs. Status
unchanged. Found by the A3 refuter; verdict row in `docs/dev/diagnosis/a3-migration/verdicts.tsv`.
