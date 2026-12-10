# S2 implementer report: `fix/capture-cleanup-demo-state` (item 139)

Branch `fix/capture-cleanup-demo-state`. No push, merge or PR. No model call, no `.api_key`, no browser,
no server, no run of `scripts/capture_screenshots.py`, and no code run against the real database,
`configs/`, `resumes/` or `output/`. Dossier: `docs/dev/diagnosis/capture-cleanup-demo-state.md` (read it
for every citation).

## Commits

- `d6ea674` dossier, `## Observed` by reading the code (no production edit before it).
- `4534aa4` red tests `tests/test_capture_cleanup.py` plus the red-run observation in the dossier.
- `f80c4b97` the fix in `scripts/capture_screenshots.py`, dossier `## The fix` filled.
- The docs commit carrying this report, the item 139 update and the `CHANGELOG.md` entry (hash in the final
  message).

The first attempt to commit `4534aa4` was blocked by the `ruff-changed` hook (RUF100 on an unused `noqa`,
and a format difference in the new test file). That is the hook doing its job, not a bypass: I fixed both
and re-committed. No other hook blocked anything.

## How the demo user is identified

One module constant: `DEMO_USER = "demo"` (`scripts/capture_screenshots.py:65`). Every deletion is keyed on
it by equality. The database side is
`delete(Candidate).where(Candidate.username == DEMO_USER)`: no pattern, no other predicate, no "all rows".
The file side is the five fixed paths `cleanup()` already removed (`configs/demo.config`, `resumes/demo`,
`output/demo`, `personas/owned/demo`, `scripts/_tmp_capture`), each built from `DEMO_USER` or the `TMP`
constant, never a directory above them.

## What cleanup deletes

- Files: the five paths above (unchanged set).
- Database: the single `candidate` row with `username = 'demo'`. Every other table reaches `candidate`
  through a foreign key declared `ON DELETE CASCADE` (the one plain FK, `application_bullet.bullet_id`
  `db/models.py:888`, is itself removed by the cascade through `application_run`), and `db/session.py:62`
  turns foreign keys on per connection, so the one statement removes the demo user's whole corpus,
  applications, runs and memory. `_delete_demo_candidate()` raises before deleting if `PRAGMA foreign_keys`
  is not 1 (it would orphan children), and returns 0 without creating a file when the database file is absent.
- The cascade was observed, not assumed: the seeded `demo` candidate had rows in every table of
  `db.models.Base.metadata` (30 tables, asserted per table), and after cleanup the table-by-table row counts
  equalled a control database that never held `demo`. The `application_bullet` no-action FK did not block it.

## Reuse of an existing deletion function

None exists. `grep -rn "delete_user\|remove_user\|def .*delete.*user" --include=*.py .` prints nothing;
`session.delete(...)` exists only for a corpus source, a tag link, a template and a review-CLI experience.
Item 133 (no way to delete a candidate profile) is open and owner-decided; this fix is a script-private
removal of one fixed username and does not build or pre-empt it. No new delete SQL beyond the one statement.

## Gated surface

None touched. `scripts/capture_screenshots.py` is not in `scripts/enforcement/blast_radius.py`; `db/` was
not edited. No blast-radius dossier was required; the consumer enumeration is dossier Observed 7:
`.github/workflows/capture-smoke.yml:93` runs it with `--headless --smoke`, and
`scripts/capture_stall_probe.py:232` calls `capture_screenshots.main()` (expects an `int`, catches
`Exception`). Both are preserved: `main()` still returns an `int` and the body's exception still
propagates.

## Exit paths now covered

`main()` = parse args, then `try: _run_capture(args) finally: cleanup(...)`. Covered: success, any exception
from the capture (including `write_priya_docx`, the corpus-import `RuntimeError`, any Playwright timeout), and
`KeyboardInterrupt`. Returns 0, or 1 when cleanup could not finish (database error, printed with the manual
remedy; files are removed regardless; the database error never replaces the capture's own error).
Unchanged: `--keep-user` keeps everything. NOT covered: a killed process (SIGKILL, closing the console
window), where no `finally` runs.

## How the scoping is proven

`tests/test_capture_cleanup.py`, 10 tests, sandboxed: the script's `REPO`, `SHOTS`, `TMP` and
`db.session.DEFAULT_DB_PATH` point at `tmp_path` (a migrated copy of the session template database), and
`db.session.get_engine`/`get_session` raise if used. The capture body is stubbed by replacing
`sync_playwright` with a context manager whose `__enter__` raises, so nothing launches.

- Database control: the survivors (`other`, and `demo2`, a name sharing the demo prefix, so a `LIKE`/prefix
  deletion would take it) are fully seeded in a control database; the working database holds `demo` plus the
  same survivors. After cleanup every table's row count (read from `sqlite_master`, so a table outside the
  ORM metadata would show) equals the control's, and the usernames are exactly the survivors.
- Files: `demo2` and `other` entries and the parent directories survive; only the demo entries go.
- On failure: with the body raising `RuntimeError` and with `KeyboardInterrupt`, the demo files and rows are
  gone and the survivors' files and rows remain; with `--keep-user` and a raising body, everything stays.
- Also: no demo row is not an error; a missing database file is not created; a corrupt database file does
  not stop file removal and is reported (`False`) and does not mask the body's error.

Red on HEAD: 4 failed, 6 passed (the four listed in the dossier's Observed 8: the demo candidate row survives
cleanup, cleanup reports nothing, and a raising body skips cleanup for both exception types). Green after:
`10 passed`.

## Checks (each by its own exit code, written to a log, not through a pipe)

- `python -m ruff check .` exit 0.
- `python -m ruff format --check .` exit 0 (458 files already formatted).
- `python -m mypy .` exit 0 (`Success: no issues found in 474 source files`).
- `PYTHONUTF8=1 python -m pytest tests/test_capture_cleanup.py -q -p no:cacheprovider` exit 0, 10 passed.
- No other test file covers the script (`grep -rln "capture_screenshots\|capture_stall_probe" tests` finds only
  the new file and a docstring mention in `tests/ux/conftest.py`).
- `python -m scripts.work_items check` exit 0 (`OK (203 files)`), after the item 139 edit.
- Not run, as instructed: the full gate, `pytest -m ux`.

## Not verified

- A real capture run: that a run which fails mid-way now ends clean against the real app and database. It needs
  the app server, a browser, `.api_key` and paid calls, none of which this run uses.
- A mutation check of the scoping (temporarily loosening the predicate to a pattern, expecting the `demo2`
  assertion to fail). I tried to apply the temporary edit and the harness denied it; I did not work around the
  denial. The scoping is therefore shown by the test's construction and a green run, not by seeing the test
  catch a wider delete.
- Behaviour on a case-insensitive filesystem for a user named `Demo`, and with `SARTOR_HOME` set (the script's
  file paths follow the repo root, the database path follows `sartor_home`; same in a checkout).
- The wiki: `scripts/wiki_relevance.py` lists `scripts/capture_screenshots.py` as wiki-relevant
  (`is_wiki_relevant` returned True); the only wiki page naming it, `docs/wiki/pages/code-module-map.md:136`,
  mentions it as a consumer of `ui_pages/` and says nothing about cleanup, so I judge no page edit is needed.
  I did not run `/wiki-self-update`; that close-out check is the orchestrator's step.

## For the owner

- Default runs now delete a candidate named `demo` in the database. The identity is the name alone, so a real
  profile called `demo` would lose its rows (its files were already removed before this change).
- The "refuse at start if the demo candidate already holds roles" idea from item 139's fix direction was not
  built; with cleanup running on failure a default run leaves no rows, and `--keep-user` iteration relies on
  them persisting. Say if you want it.
- Item 139's status is left `open`, as asked. Its toml `branches`/`refs` were not edited (its `refs` line
  numbers `:408` and `:536` have drifted to about `:411` and `:542` before this change, and shifted again).
- `docs/dev/ledger/*.jsonl` was not modified and nothing of it is staged.

---

# Fix round 1

Commits: `639471c0` (red tests: 12 failed, 8 passed on `f80c4b97`), `a5f494e7` (the fix), and the docs commit
carrying this section, the screenshot-capture doc, the CHANGELOG, the dossier and item 139 (hash in the final
message). No amend, no push. Same safety: the script, a server and a browser were never run, nothing touched
the real database or `configs/`, `resumes/`, `output/`; the tests run in `tmp_path` with a migrated copy of
the template database.

## Reviewer findings, and how each was verified first and answered

1. **Pre-existing demo destroyed.** Verified before changing anything: the rewritten tests drive the real
   `main()` with a pre-existing `demo` (files plus a fully seeded candidate row) and failed on `f80c4b97` on
   all four exit paths (success, exception, Ctrl-C, fail before setup): the file tree and the database differed
   after. Fixed by the snapshot rule below.
2. **File error skipped the DB step and replaced the body's exception.** Verified red:
   `PermissionError('locked by another process') is RuntimeError('boom')` (and the `KeyboardInterrupt` twin).
   Fixed: each step in its own `try`, nothing raised from `cleanup`.
3. **`rmtree(ignore_errors=True)` printed "removed" over a leftover.** Verified red (`assert 0 == 1`: exit 0
   with the directory still there). Fixed: no `ignore_errors`; `_remove_path` prints "removed" only after
   `os.path.lexists` says it is gone, else reports "is still present".
4. **Docs.** `docs/dev/screenshot-capture.md` (the paragraph at old line 28), the CHANGELOG entry, the dossier
   and item 139 now describe the final behaviour. No other doc in `docs/` (outside handoffs, diagnosis,
   archive) states the old behaviour (`grep -rln "item 139\|merges into them\|keep-user" docs`).
5. **Untested guard and count-only survivors.** Added the foreign-key guard test (the pragma listener is
   removed for the test and restored in `finally`); the survivor control now compares full row content of every
   table and every file's bytes before and after.

## The snapshot, and what a default run can and cannot delete

`snapshot_demo_state()` runs in `main()` before `_run_capture`. It records which of the five cleanup paths
(`configs/demo.config`, `resumes/demo`, `output/demo`, `personas/owned/demo`, `scripts/_tmp_capture`) and the
seed copy `resumes/demo/priya_master.docx` exist, and whether the `demo` candidate row exists (read-only
`SELECT`; an absent file or table means absent, any other error means unknown, treated as not ours).

- Can delete: a path, or the `candidate` row with `username = 'demo'` (plus its cascade), only if absent at the
  snapshot. One narrow addition: when `resumes/demo` pre-existed but the seed copy did not, only that file is
  removed.
- Cannot delete: anything present at the snapshot. It is left untouched and named in one line ("left in place
  (it existed before this run, so this run did not create it): ..."). If setup never ran, nothing new exists, so
  nothing is deleted (tested: a failure before setup leaves a pre-existing demo identical, files and rows).

`--purge-demo` was added (small: one argparse flag in a mutually exclusive group with `--keep-user`, and
`purge=True` makes cleanup ignore the snapshot and print that it is purging). Default off.

## How cleanup failures surface

Printed, never raised: a "cleanup problems" list naming each leftover. If the capture raised, its exception or
Ctrl-C is what escapes `main()`. If the capture succeeded and cleanup had problems, `main()` returns 1. An
unreadable database at the snapshot is reported and the row left alone.

## Checks (each by its own exit code, to a log, no pipe)

- `python -m ruff check .` exit 0; `python -m ruff format --check .` exit 0.
- `python -m mypy .` exit 0, `Success: no issues found in 474 source files` (a first run found 3 errors, two
  untypable lambdas and a `cap.shutil` re-export; fixed with `functools.partial` and `import shutil`).
- `PYTHONUTF8=1 python -m pytest tests/test_capture_cleanup.py -q -p no:cacheprovider`: exit 0, `20 passed`.
- No other test file covers the script (only a docstring mention in `tests/ux/conftest.py`).
- `python -m scripts.work_items check` exit 0; `python scripts/check_doc_links.py` exit 0.

## Not verified

- A real capture run; that the app's own user creation matches the stub's behaviour (the tests stub
  `ensure_demo_user` to create the demo files and row when absent, which is my reading of
  `blueprints/users.py:128-153` and `onboarding/corpus_import.py:176-190`, not a run).
- My own mutation check (the harness declined the temporary edit in round 0 and I did not retry). The reviewer's
  result is recorded in the dossier as theirs: `LIKE 'demo%'` failed 1 test, no `WHERE` failed 4, foreign keys
  off failed 1, all against the first fix. I did not re-run those mutations against the new tests.
- Limits: a killed process runs no cleanup; a run against a pre-existing `demo` user adds rows to it and cleanup
  leaves them; `write_priya_docx` overwrites a pre-existing `resumes/demo/priya_master.docx` (pre-existing
  behaviour, fixed synthetic content); Windows matches file names case-insensitively while the database match
  is exact; file paths follow the repo root, the database path follows `SARTOR_HOME`.
- Wiki: unchanged conclusion (`docs/wiki/pages/code-module-map.md:136` does not describe cleanup); no
  `/wiki-self-update` run.
- `docs/dev/ledger/*.jsonl`: not touched, nothing staged.

---

# Fix round 2 (final)

Commits: `4ae32515` (red tests: 17 failed, 42 passed on `2505e916`), `448c301c` (the fix), and the docs commit
carrying this section, the screenshot-capture doc, CHANGELOG, dossier and item 139 (hash in the final
message). No amend, no push. Same safety rules; the script's `main` ran only against the sandbox in tests
(temp database, `tmp_path`, mock `sync_playwright`, stubbed steps). `--help` was run once (argparse exits
before any snapshot or write).

## Ruling implemented: a default run refuses to start when any demo state exists

Findings verified first: 1 (seed overwrite) by reading `shutil.copyfile` at `scripts/capture_screenshots.py:200`
with no existence check; 2 and the candidate-gets-rows part by the same reading (the run writes into whatever
exists, which no snapshot rule can undo); 3 NOT independently verified (`os.path.lexists` is a C builtin here,
I could not read its source), but the snapshot no longer uses it and a test patches `Path.lstat` to fail;
4 by reading the old tests (before-setup raised after the seed was written); 5 by `argparse` default
`allow_abbrev=True` (the new tests, red on `2505e916`, show `--purge`, `--p`, `--keep`, `--purge-dem` accepted);
6 already stated in the dossier, now also in the docstring and `docs/dev/screenshot-capture.md`.

- **Refusal conditions** (any of): the `demo` candidate row exists; `configs/demo.config`, `resumes/demo`,
  `output/demo`, `personas/owned/demo`, `scripts/_tmp_capture` or the seed copy exists; any `lstat` fails with
  anything other than not-found (counts as present, labelled "could not be checked"); the database cannot be
  read (counts as present). It prints each finding and the ways to proceed, returns 2, and has written and
  deleted nothing (tests compare a full file listing with bytes, and every row of every table, before and after).
- **`--keep-user`**: as before this branch; reuses existing state; deletes nothing; help text says it may
  overwrite the seed copy and add files and rows.
- **`--purge-demo`**: small, so built: purges at the START (exact-keyed candidate row and the five fixed paths,
  each verified gone), re-snapshots, stops with exit 1 before any capture if a step failed or anything is
  still present, otherwise runs a normal capture whose cleanup removes what that run created. One command
  recovers from leftovers.
- `ArgumentParser(allow_abbrev=False)`.
- Cleanup keeps the snapshot check as a second guard (tested alone: handed pre-existing state it deletes none).
- A default run with pre-existing demo state can write or delete: nothing.

## Tests (finding 4 addressed)

`tests/test_capture_cleanup.py`, 59 tests: refusal for candidate-only, config-only, each of resumes/output/
personas directory alone, seed-file-only, TMP-only, everything, unreadable database, failed stat, each asserting
no write and no delete; a true before-any-write failure (`_run_capture` stubbed to raise) on a clean slate; a
failure at the browser after the seed was written still cleans up; `--keep-user` with pre-existing state
(success, exception, Ctrl-C) deletes nothing, comparing every row of every table and every existing file's bytes;
`--keep-user` on a clean slate with a failing body compares survivors' rows by content and shows the run's rows
kept; `--purge-demo` over each pre-existing shape on success, exception and Ctrl-C, ending equal to the
survivors-only state by content; a purge that cannot finish (locked file; unreadable database) stops before the
capture; abbreviated flags rejected with exit 2 and nothing touched.

## Checks (each by its own exit code, to a log, no pipe)

- `python -m ruff check .` exit 0; `python -m ruff format --check .` exit 0.
- `python -m mypy .` exit 0 (`Success: no issues found in 474 source files`).
- `PYTHONUTF8=1 python -m pytest tests/test_capture_cleanup.py -q -p no:cacheprovider` exit 0, `59 passed`.
- No other test file covers the script (docstring mention only, `tests/ux/conftest.py`). Not run, as instructed:
  the full gate, `pytest -m ux`.
- `python -m scripts.work_items check` and `python scripts/check_doc_links.py`: both exit 0, run after
  the docs edits.

## Not verified

- A real capture run; no real database, `configs/`, `resumes/` or `output/` was touched.
- `os.path.lexists` behaviour on a failed stat (the re-review's claim); my code does not rely on it.
- My own mutation check of the new tests (not run); the reviewer's earlier mutation results, recorded in the
  dossier, were against the first fix.
- That the stubbed `ensure_demo_user` matches the app's real user creation (my reading of
  `blueprints/users.py:128-153` and `onboarding/corpus_import.py:176-190`).
- Declared gaps: a killed process leaves state, which the next default run refuses on and names; the files are
  looked for under the checkout and the database at `sartor_home` (differs when `SARTOR_HOME` is set); file
  names match case-insensitively on Windows while the database match is exact.
- `docs/dev/ledger/*.jsonl`: untouched, nothing staged.
