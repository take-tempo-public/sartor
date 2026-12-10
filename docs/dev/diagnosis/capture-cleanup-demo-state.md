# Diagnosis — the capture script leaves its demo user behind: cleanup skips on failure, DB rows never removed

> **Status:** both gaps PROVEN (`## Observed`: by reading the code, and by a test that ran
> red on HEAD against a temporary database); fixed on this branch (round 1 changed the rule
> to "delete only what this run created", see `## The fix`). The capture script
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
9. **Round 1 red run** (rewritten `tests/test_capture_cleanup.py`, driving the real `main()`
   with a mock `sync_playwright` and stubbed wizard steps, on `f80c4b97`): the same pytest
   command, redirected to a log, printed `EXIT=1` and `12 failed, 8 passed in 24.30s`.
   Quoted failure lines: `AssertionError: assert {'configs': N...s': None, ...} ==
   {'configs': N...r other', ...}` for the pre-existing-demo tests (the file tree changed:
   `f80c4b97` deleted the pre-existing `demo` files); `assert 'demo' in set()` for
   `test_default_run_never_purges` (the pre-existing candidate row was deleted);
   `assert PermissionError('locked by another process') is RuntimeError('boom')` and the
   `KeyboardInterrupt` twin (a failing file step replaced the body's exception);
   `assert 0 == 1` (a leftover directory reported nothing and exited 0);
   `assert (None, SystemExit(2)) == (0, None)` (`--purge-demo` did not exist). The sandbox
   held again: only repo files changed.
10. **Round 2 red run** (tests rewritten for the refuse-to-start contract, on `2505e916`):
    the same command printed `EXIT=1` and `17 failed, 42 passed in 64.53s`. The failures:
    all eight `test_refuses_and_touches_nothing[...]` shapes (the default run proceeded and
    changed the tree or the database instead of exiting 2), `test_refusal_names_what_it_found`,
    `test_an_unreadable_database_refuses`, `test_a_failed_stat_counts_as_present_not_absent`,
    `test_a_purge_that_cannot_finish_stops_before_the_capture`,
    `test_purge_demo_with_an_unreadable_database_stops`, and the four abbreviation cases
    (`--purge`, `--p`, `--keep`, `--purge-dem` were accepted). Source reading for the findings,
    by command: `sed -n` of `write_priya_docx` shows `shutil.copyfile(str(path),
    str(seed_path))` with no existence check (`scripts/capture_screenshots.py:200`).
    `os.path.lexists` returning False when the stat fails is the re-review's claim: on this
    machine it is a C builtin (`inspect.getsource` raises `TypeError`), so I did not read its
    source and did not verify it; the code no longer uses it, and the test that patches
    `Path.lstat` to raise `PermissionError` shows the default run now refuses instead.
    The sandbox held; the script's `main` was never run against real data.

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

**Fix round 1 (the review's top finding, superseding the "what cleanup deletes" of the
first commit).** The first fix keyed deletion on the name alone, so a real `demo` profile,
or leftovers of an earlier failed run, were destroyed on any exit, even a run that failed
before setup. The rule is now: THIS RUN DELETES ONLY WHAT THIS RUN CREATED.

- `snapshot_demo_state()` runs in `main()` before `_run_capture`, so before any setup
  writes anything. It records which of the five cleanup paths (plus the seed copy
  `resumes/demo/priya_master.docx`) exist, and whether the `demo` candidate row exists, by a
  read-only `SELECT` on the default database path (absent file or no `candidate` table
  means no row; any other database error means "unknown", which is treated as not ours).
- `cleanup(snapshot, keep_user=, purge=)` removes a path, or the candidate row, only if it
  was absent at the snapshot. Anything that pre-existed is left untouched and named in one
  line with the reason. One exception, still only what this run made: if `resumes/demo`
  pre-existed but the seed copy did not, only that file is removed, never the directory. If
  setup never ran, nothing new exists and nothing is deleted.
- Each step is its own `try`: a failure is recorded and never skips another, and nothing is
  raised, so the capture's exception or Ctrl-C is what escapes `main()`. A path is reported
  "removed" only after `os.path.lexists` shows it gone (the `rmtree(ignore_errors=True)`
  that printed "removed" over a leftover is gone). `_delete_demo_candidate` re-counts the
  row inside its transaction and raises if it is still there. Problems are printed as a
  list; a run whose body succeeded exits 1 if any exist. An unreadable database at the
  snapshot is reported and the row left alone.
- `--purge-demo` (mutually exclusive with `--keep-user`, default off) deletes all demo
  state regardless of the snapshot and says so; it was a small change, so it was built.
  The default run can never delete pre-existing state.

**Fix round 2 (the re-review's ruling; final).** Round 1 still let a default run MODIFY
pre-existing demo state, which the re-review confirmed by reading the code: `write_priya_docx`
copies the seed onto `resumes/demo/priya_master.docx` unconditionally (the `shutil.copyfile`
in `scripts/capture_screenshots.py`, so a pre-existing file there was overwritten and then
"left"); a pre-existing `output/demo` or other demo directory received this run's new files
and kept them, so the "left in place" line misdescribed it; a pre-existing candidate received
new rows; `os.path.lexists` returns False when the stat itself fails (the re-review's
finding; not independently verified, see Observed 10), so an unstattable path counted as
absent; and argparse accepted prefixes, so `--purge` enabled
the purge. A snapshot rule cannot fix "the run writes into what exists", so the contract is
now simpler: **a default run refuses to start when any demo state exists.**

- `snapshot_demo_state()` writes nothing. A path is "absent" only when `lstat` raises
  `FileNotFoundError`/`NotADirectoryError`; any other `OSError` is "unknown" and counts as
  present. The candidate row is True, False or None (the database could not be read), and
  None counts as present too.
- `main()`, default run: if the snapshot has any finding (candidate, any of the five paths,
  the seed copy, anything unknown), it prints each finding and the ways to proceed and returns
  2, before `_run_capture`: nothing written, nothing deleted. With the slate clean, everything
  present at cleanup was created by this run; `cleanup()` keeps the snapshot check anyway as
  a second guard (tested alone).
- `--keep-user`: reuses existing state exactly as the script did before this branch; it may
  overwrite the seed copy and add files and rows; it deletes nothing. The help text says so.
- `--purge-demo`: purges at the START (`cleanup(purge=True)`: the exact-keyed candidate row
  and the five fixed paths, each verified gone), re-snapshots, and stops with exit 1 before
  any capture if anything is still present or any step failed; then it runs a normal capture
  whose cleanup removes what that run created (so one command recovers from leftovers, and a
  failing capture after a purge leaves no state). It was a small change, so it was built.
- `ArgumentParser(allow_abbrev=False)`.

What a default run can write or delete when demo state pre-exists: nothing. When it does
proceed (clean slate): it deletes only the five paths and the `candidate` row with
`username = 'demo'` (plus its cascade), each of which it created.

Known limits, stated rather than papered over (C-0):
- A killed process (SIGKILL, closing the console window) runs no `finally`; nothing here
  covers it. The next default run refuses on what it left and names it.
- Under `--keep-user`, a run against a pre-existing `demo` user adds rows to it (an
  application per run) and may overwrite `resumes/demo/priya_master.docx`; nothing is
  deleted. That is the point of the flag.
- File names match case-insensitively on Windows (`Demo` and `demo` are one file), while the
  database match is exact.
- The script's file paths come from `REPO`, while the database path follows
  `sartor_home.data_path` (`db/session.py:32`). They are the same in a development
  checkout; with `SARTOR_HOME` set the files are looked for under the checkout and the
  database at `SARTOR_HOME`, so the refusal checks two different places (pre-existing, not
  changed; declared here, in the script docstring and in `docs/dev/screenshot-capture.md`).
- Not verified: a real capture run (needs the app, a browser, `.api_key` and paid calls).
- **Mutation check, the reviewer's result, not mine** (I could not run it: the harness
  declined the temporary edit). Against the first fix the reviewer changed the predicate to
  `LIKE 'demo%'`: 1 test failed; removed the `WHERE`: 4 failed; turned foreign keys off: 1
  failed. That is how the scoping was seen to bite. This round added the foreign-key guard
  test (it had none) and made the survivor control compare row content, not counts.

---

## Acceptance bar

- Round 2: the fifty-nine tests pass (exit 0, `59 passed`); seventeen failed on `2505e916`
  first (Observed 10). The refusal tests compare a full file listing (bytes) and every row of
  every table before and after, for candidate-only, each path alone, seed-only, TMP-only,
  everything, an unreadable database and a failed stat; `--keep-user` with pre-existing state
  compares the whole database; `--purge-demo` is tested on success, exception and Ctrl-C for
  each pre-existing shape, and on a purge that cannot finish.
- The twenty tests in `tests/test_capture_cleanup.py` pass (exit 0, `20 passed`). Round 0:
  four failed on HEAD first (Observed 8). Round 1: twelve failed on `f80c4b97` first, for
  the reviewer's findings (pre-existing demo destroyed on every exit path, a locked file
  masking the body's exception, a leftover reported "removed", an unreadable database not
  reported, no `--purge-demo`).
- The scoping control compares the full CONTENT of every table and every file under the
  sandbox repo before and after (a pre-existing demo user, and two survivors `other` and
  `demo2`), not counts.
- `ruff check`, `ruff format --check`, `mypy .` clean, each by its own exit code.
- **Not verified, and cannot be here:** that a real capture run now ends clean. That needs
  the app, a browser and paid calls, which this run does not use.
