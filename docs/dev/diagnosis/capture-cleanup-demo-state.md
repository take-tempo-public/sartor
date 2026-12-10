# Diagnosis — the capture script leaves its demo user behind: cleanup skips on failure, DB rows never removed

> **Status:** both gaps PROVEN (`## Observed`: by reading the code, and by a test that ran
> red on HEAD against a temporary database); fixed on this branch. The capture script
> itself was **not run**, before or after the fix: it needs the app
> server, a browser, `.api_key` and paid model calls, and this run forbids all four. Nothing
> here was run against the real database, `configs/`, `resumes/` or `output/`.
> **Branch:** `fix/capture-cleanup-demo-state` (item 139)

---

## Symptom

Item 139 (filed 2026-10-01, D4 step 4): two capture runs failed at Generate and each left
`configs/demo.config`, `resumes/demo/` and `output/demo/` behind; the demo candidate's
database rows persisted by design, and stale rows from an earlier import kept tripping the
month-precision gate on every later run.

---

## Observed

All citations are at HEAD `a592f26` of this branch. The item's own line numbers (`:408`,
`:536`) have drifted; the current ones are used here.

1. **Cleanup runs on exactly one path.** `cleanup(keep_user=args.keep_user)` is called once,
   at `scripts/capture_screenshots.py:542`, as a plain statement after the `with
   sync_playwright()` block closes at `:536` and after the `✓ capture complete` print at
   `:539`. There is no `try`, `finally` or `except` anywhere in `main()`
   (`scripts/capture_screenshots.py:434-550`; quoted command:
   `grep -n "finally\|try:\|except" scripts/capture_screenshots.py` prints nothing, exit 1.
   The only guard in `main()` is `contextlib.suppress` at `:441`, around the stdout
   reconfigure, which is not a cleanup guard).
2. **So every exit that leaves `main()` before `:542` skips cleanup.** Concretely, from the
   code, each of these propagates out of `main()` with no handler:
   - `raise RuntimeError(f"corpus_import reported errors: ...")` at `:240-241`, inside
     `ensure_corpus_imported`, called from `main()` at `:505`;
   - any Playwright timeout or assertion inside `run_step1` ... `run_cover_letter`
     (`:509-533`), which is how item 139's two Generate failures happened;
   - `KeyboardInterrupt` at any point after the first state is written (`:475`
     `write_priya_docx`, which writes `resumes/demo/priya_master.docx` at `:179-182`);
   - an exception from `write_priya_docx` itself, after `TMP.mkdir` (`:462`) and possibly
     after `resumes/demo/` exists.
   `--keep-user` also skips the removal, by design (`:412-414`); that path is not changed.
3. **What the script creates, and what `cleanup()` removes** (`:411-431`). `cleanup()`
   removes four paths and the temp dir: `configs/demo.config`, `resumes/demo`,
   `output/demo`, `personas/owned/demo` (`:416-421`), plus `TMP`
   (`scripts/_tmp_capture`, `:63`). Each is keyed on the constant `DEMO_USER = "demo"`
   (`:65`) or on `TMP`. Creators of those: `configs/demo.config` and `resumes/demo/` by
   `create_user` in `blueprints/users.py:150-151` (the picker's Create, called from
   `ensure_demo_user` `:198-206`); `resumes/demo/priya_master.docx` by `:179-182`;
   `output/demo/` by the generation routes (not read for this diagnosis beyond the name).
   `personas/owned/demo` has no creator in the tree
   (`grep -rn "personas.*owned" --include=*.py .` finds only `:420` of the script and an
   unrelated `"owned"` response key in `blueprints/templates.py:599-608`).
4. **The database rows are never removed, and the code says so.** The last lines of
   `cleanup()` are a comment, `:429-431`: "Note: the demo user's rows remain in
   db/resume.sqlite. That's fine for re-runs; the user can drop the row manually if they
   want a truly clean DB." There is no database call in `cleanup()` or anywhere else in the
   script (quoted command `grep -n "get_session\|init_db\|sqlite"
   scripts/capture_screenshots.py` prints one line, `429:    # Note: the demo user's rows
   remain in db/resume.sqlite...`; the only database-touching call is `run_import` at
   `:239`, which writes).
5. **The rows hang off one row, keyed by the username.** `db/models.py:42-48`: `Candidate`
   has `username` `unique=True, nullable=False`. The script creates it through
   `onboarding.corpus_import.run_import(DEMO_USER, with_llm=True)` (`:237-239`), which
   matches `Candidate` on `username` (`onboarding/corpus_import.py:176`). Every other
   table reaches it by a foreign key declared `ondelete="CASCADE"`
   (`grep -n "ForeignKey" db/models.py`: every `candidate_id` FK, and the
   `experience`, `bullet`, `application`, `application_run`, `skill`, `summary_item`
   chains below it; the one exception is `application_bullet.bullet_id`,
   `db/models.py:888`, a plain FK with no `ondelete`, which is itself reached by cascade
   through `application_run`; quoted command `grep -n "ForeignKey" db/models.py | grep -v
   CASCADE` lists the non-cascading ones, all `SET NULL` except `:888`). `db/session.py:62` turns `PRAGMA foreign_keys = ON` on
   every connection, so a `DELETE FROM candidate WHERE username = 'demo'` is expected to
   cascade at the database level. (This last sentence is the expectation; the test below
   is what observes it.)
6. **No existing deletion function to reuse.** `grep -rn
   "delete_user\|remove_user\|def .*delete.*user" --include=*.py .` prints nothing. Item 133
   states it: "No route, UI or
   script removes a user"
   (`docs/dev/work/items/0133-no-way-to-delete-a-candidate-profile.md`, status open,
   decision owner the user). `session.delete(...)` calls that exist are for a corpus
   source (`blueprints/corpus/experiences.py:414`), a tag link
   (`blueprints/corpus/tags.py:262`), a template (`blueprints/templates.py:797`) and a
   review-CLI experience (`onboarding/review_cli.py:222`); none deletes a candidate.
   Item 133 is about a product-level delete of a real profile; the fix here is a
   script-private removal of the one fixed demo username and does not build or pre-empt it.
7. **Consumers of `main()` and `cleanup()`.** `grep -rln capture_screenshots --include=*.py .`
   lists nine files; only two call into the module: the CI workflow runs
   `python -m scripts.capture_screenshots --headless --smoke`
   (`.github/workflows/capture-smoke.yml:93`), and `scripts/capture_stall_probe.py:232`
   calls `capture_screenshots.main()`, expects an `int`, and catches `Exception` around it
   (`:231-238`). The other hits are mentions (`evals/runner.py:2861` a comment,
   `scripts/bench_corpus_scale.py:348` a comment, `scripts/wiki_relevance.py:130` a path
   list, `tests/ux/conftest.py:283` a docstring, `ui_pages/selectors.py` and
   `ui_pages/__init__.py` docstrings, `scripts/enforcement/blast_radius.py:145` a
   rationale string). Nothing imports `cleanup`. The script is not a gated surface
   (`scripts/enforcement/blast_radius.py` has no entry for it), so no
   `docs/dev/blast-radius/` dossier is required; this list is the enumeration. Consequence
   for the fix: `main()` must keep returning an `int` and must keep letting a body
   exception propagate (the probe records it as `capture_raised`).

8. **The red run, on HEAD `d6ea674` plus `tests/test_capture_cleanup.py` only**, in a sandbox
   that points the script's `REPO`/`SHOTS`/`TMP` and `db.session.DEFAULT_DB_PATH` at
   `tmp_path` (a migrated copy of the session template database) and makes
   `db.session.get_engine`/`get_session` raise. Quoted command, exit code by itself:
   `PYTHONUTF8=1 python -m pytest tests/test_capture_cleanup.py -q -p no:cacheprovider
   --tb=line > red.log 2>&1; echo EXIT=$?` printed `EXIT=1`, and `red.log` ends
   `4 failed, 6 passed in 12.24s` with:
   ```
   FAILED ...::TestCleanupScope::test_db_rows_for_demo_removed_and_every_other_row_untouched
   FAILED ...::TestCleanupScope::test_unusable_database_does_not_stop_file_removal_and_is_reported
   FAILED ...::TestCleanupRunsOnFailure::test_cleanup_runs_when_body_raises[exception]
   FAILED ...::TestCleanupRunsOnFailure::test_cleanup_runs_when_body_raises[keyboard-interrupt]
   ```
   Failure lines quoted from the log:
   - `AssertionError: assert {'demo', 'demo2', 'other'} == {'demo2', 'other'}`: after
     `cleanup(keep_user=False)` the `demo` candidate row is still there. The seed had put
     at least one row for it in every table (the test's own precondition passed before this
     line), so this is the leftover-database-state observation, in a temporary database.
   - `assert None is False`: `cleanup()` returns nothing and reports no database problem
     (its files were removed: the log shows `removed configs\demo.config`, `resumes\demo`,
     `output\demo`, `personas\owned\demo`).
   - `assert not True ... any(<generator ...>)` for both `RuntimeError` and
     `KeyboardInterrupt`: with the capture body raising out of `sync_playwright`, the log
     shows the run reached `1) Generating synthetic Priya master .docx` and
     `wrote resumes\demo\priya_master.docx`, no cleanup output follows, and the demo paths
     still exist. This is the skipped-cleanup observation.
   The six that passed on HEAD are the scoping and guard tests (`--keep-user` keeps
   everything; a sibling user's files and a `demo2` user survive; no demo row and no
   database file are not errors; `--keep-user` keeps state when the body raises; the fixed
   name is `"demo"`) plus the "database failure does not mask the body error" test, which
   passes on HEAD only because HEAD never touches the database. After the red run
   `git status --short` showed only the new test file and `scripts/_tmp_capture` did not
   exist: the sandbox held. The capture script itself was not run.

---

## Falsified

- *The item's fix direction, "move `cleanup()` into a `finally`", is not enough on its own.*
  It would clean the files on failure but would still leave every database row
  (Observed 4). The item names the DB half as blocked on item 133's delete path; it is not
  blocked, because the script needs only the removal of one fixed username, not a product
  delete.

---

## Inferred

- A `DELETE FROM candidate WHERE username = 'demo'` run against a migrated database with
  foreign keys on removes the demo rows in every table (Observed 5 reads the schema; it
  does not run it). The test below runs it against a temporary migrated database seeded in
  every table that reaches `candidate`.
- That the file half and the database half are independently survivable (a locked database
  must not stop the files being removed) is a design decision, not an observation.

---

## Falsification

The experiment, run against a temporary migrated SQLite file and `tmp_path` directories, no
browser, no model call, no server, the capture body stubbed:

1. `cleanup` does not run when the capture body raises. Stub the body to raise
   `RuntimeError` (and a second case, `KeyboardInterrupt`) and assert that the demo files
   are gone afterwards. **Fails on HEAD** if the hypothesis (Observed 1-2) is right.
2. After `cleanup`, a temp database seeded with a fully populated `demo` candidate and a
   second, fully populated, non-demo candidate holds no row of the demo candidate in any
   table, and still holds every row of the second one (compared table by table to a
   control database seeded with the second candidate alone). **Fails on HEAD** (the demo
   rows are still there) if Observed 4 is right.
3. The demo user's `configs/`, `resumes/`, `output/` entries are removed and a sibling
   user's are untouched. Passes on HEAD today for the success path (it is the existing
   behaviour); it is a regression guard for the scoping, not a red test.

If 1 and 2 pass on HEAD, the hypothesis is dead; stop and widen the instrument.

---

## The fix

`scripts/capture_screenshots.py`, three changes, no change to `db/`:

1. `main()` parses its arguments, then runs the capture (`_run_capture`, the old body,
   unchanged) inside `try: ... finally: cleanup(...)`. The capture's exception, and
   `KeyboardInterrupt`, still propagate after cleanup; `main()` returns `0`, or `1` when
   cleanup could not finish (so `scripts/capture_stall_probe.py`, which calls `main()` and
   catches `Exception`, sees the same behaviour plus a truthful exit status).
2. New `_delete_demo_candidate()`: one `DELETE FROM candidate WHERE username = 'demo'`
   (SQLAlchemy `delete(Candidate).where(Candidate.username == DEMO_USER)`) on the default
   database path, inside one transaction. The cascade (Observed 5) removes every dependent
   row. It refuses to run if `PRAGMA foreign_keys` is not 1, and does nothing, and creates
   no file, when the database file does not exist. No existing user-delete function was
   reusable (Observed 6), and this is deliberately not item 133's product delete.
3. `cleanup()` calls it after the file removals, catches a database error, prints it
   and the manual remedy, and returns `False` instead of raising; files are removed
   either way. `--keep-user` is unchanged.

What cleanup deletes, exactly: the four paths and temp dir it already removed, keyed on
`DEMO_USER = "demo"` (`configs/demo.config`, `resumes/demo`, `output/demo`,
`personas/owned/demo`, `scripts/_tmp_capture`), and the `candidate` row with `username =
'demo'` plus its cascade.

Known limits, stated rather than papered over (C-0):
- A killed process (SIGKILL, closing the console window) runs no `finally`; nothing here
  covers it.
- The identity is the name alone. If the owner has a real user called `demo`, a default
  run now deletes that user's database rows as well as the files it already deleted; the
  script has always treated `demo` as its own (`ensure_demo_user` selects an existing one).
  On a case-insensitive filesystem the file paths also match `Demo`.
- The script's file paths come from `REPO`, while the database path follows
  `sartor_home.data_path` (`db/session.py:32`). They are the same in a development
  checkout; with `SARTOR_HOME` set they differ (pre-existing, not changed).
- The tests prove the scoping at the SQL level in a temporary database. A mutation check
  (loosening the predicate to a pattern and watching `demo2` get deleted) was proposed
  and not run: the harness declined the temporary edit, so that is not verified.

---

## Acceptance bar

- The ten tests in `tests/test_capture_cleanup.py` pass (exit 0, `10 passed`), and tests 1
  and 2 were seen failing on HEAD first (Observed 8).
- The scoping control (second user untouched, row for row) is part of test 2, not a
  separate claim.
- `ruff check`, `ruff format --check`, `mypy .` clean, each by its own exit code.
- **Not verified, and cannot be here:** that a real capture run now ends clean. That needs
  the app, a browser and paid calls, which this run does not use.
