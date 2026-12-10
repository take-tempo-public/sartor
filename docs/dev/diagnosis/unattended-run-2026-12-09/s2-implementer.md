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
