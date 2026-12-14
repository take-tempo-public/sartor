```toml
schema = 1
id = 219
kind = "item"
title = "A test can reach the checkout's own database: no default redirect, and the path is outside Config"
status = "open"
decision_owner = "user"
branches = ["chore/file-db-isolation-item"]
refs = [
  "tests/conftest.py:273-306",
  "tests/conftest.py:309-323",
  "tests/ux/conftest.py:139-147",
  "tests/test_app_security.py:36-52",
  "db/session.py:32",
  "db/session.py:88-98",
  "docs/dev/handoffs/scroll-creep-xfail-counts.md",
  "docs/dev/handoffs/first-run-account-name.md",
  "docs/dev/work/items/0179-tests-write-stub-eval-runs-into-the-real-results-dir.md",
]
summary = "No autouse fixture keeps tests off db/resume.sqlite; it failed a gate on 2026-12-13. Build the redirect?"
```

Filed on the owner's word of 2026-12-13: "file the database redirect item". Nothing is built. The build needs the
owner's approval and its own plan.

## Observed

**Read on `main` at `d93e747c`, 2026-12-13:**

- `tests/conftest.py` has seven autouse fixtures (the call log, the gate result, the eval results, the witness state,
  the session id, the plan-gate state, the run-slot drain). None covers the database.
- `db/session.py:32`: `DEFAULT_DB_PATH = sartor_home.data_path("db", "resume.sqlite")`. It is fixed when the module is
  imported, and in a checkout the data root is the repo root. It is a module global and not a field of `Config`.
- So a test app built as `create_app(Config(base_dir=tmp_path))` has every folder under `tmp_path` and its database
  still at the checkout's file. The canonical `app` fixture (`tests/conftest.py:309-323`) and `config_route_app`
  (`tests/test_app_security.py:36-52`) are both built that way.
- `_fresh_migrated_db` (`tests/conftest.py:273-306`) and `ux_app` (`tests/ux/conftest.py:139-147`) set
  `db.session._engine = None` and `_SessionLocal = None` on entry and do not clear them on exit. `monkeypatch` puts
  `DEFAULT_DB_PATH` back; the engine made during the test stays in the module and points at that test's temp file.
- A text search for `init_db()`, `get_session()` and `get_engine()` under `blueprints/`, `web_infra/`, `db/` and
  `onboarding/` finds 210 call sites in 16 files. Each uses the default path.

**Cited, not seen by the session that filed this:**

- `docs/dev/handoffs/scroll-creep-xfail-counts.md`, "What just landed", the "Gates" bullet: a local gate on
  2026-12-13 read `1 failed, 4917 passed, 11 skipped`. The failure was
  `tests/test_app_security.py::TestConfigRouteContainment::test_reaching_value_writes_inside_configs_dir`, a 500 whose
  error was `alembic.util.exc.CommandError: Can't locate revision identified by '0017'`. The checkout's
  `db/resume.sqlite` was at revision `0017` and the branch's tree stopped at `0016`. The test passed once code and
  database agreed again.
- `docs/dev/handoffs/first-run-account-name.md` (carried in the handoff above): a new `Candidate` lookup in
  `create_user` made a test in `tests/test_users_routes.py` answer 409, because its fixture redirected folders only
  and the lookup ran on the engine an earlier test file had left behind. That fixture was fixed; the general gap was
  reported and not built.

**Not measured:**

- How many tests reach the real file today. The two cases above were found because they failed.
- Whether any test has written to the real file. Both handoffs say the file's modification time did not change in
  their case.

## Why it matters

- The checkout's database holds the owner's real data.
- A local gate's result depends on the state of that file. A branch behind the file's migration revision fails; the
  same tree passes on CI, where the file does not exist.
- The leftover engine makes a result depend on test order, so under `pytest-xdist` it is a flake.

## Proposed, not approved

1. **Measure first (charter C-7).** One run with an instrument that records every test whose `init_db` or engine
   resolves to the real path. The count and the list decide the rest.
2. **An autouse fixture in `tests/conftest.py`** that points `DEFAULT_DB_PATH` at a per-test temp path and clears
   `_engine` and `_SessionLocal` on entry and on exit. The 2026-12-13 gate failure is its red case: a checkout whose
   database is ahead of the tree.
3. **A check that fails closed**, in the shape item 179 used for the eval results (`pytest_sessionfinish` in
   `tests/conftest.py`): the session fails if the real file was opened.
4. **For the owner to choose:** with the redirect in place, a test that did not ask for `_fresh_migrated_db` would
   run the whole migration chain on an empty temp file. Let it (isolated, slower), or refuse it (the test must ask
   for a database, as pytest-django does)?
5. **The larger option, a product change:** move the database path into `Config`, so a test app is isolated by
   construction and no fixture can forget. `db/session.py` is imported by 101 Python files (22 outside `tests/`, by `git grep` for its import forms), so this needs a consumer list
   (charter C-10) before any edit.

**Costs to measure before choosing:** the fixture imports `db.session` (and SQLAlchemy) in every pytest process,
including ones that never touch the database; the migration chain per unprepared test under option 4's first
answer. The UX tier reloads `app` per test and replaces the engine itself, so the new fixture has to be checked
against `ux_app` before it is trusted there.

## Updates

### 2026-12-13 -- filed on `chore/file-db-isolation-item`

Filed. Nothing built. The board was already over its ceiling (25 open against 10); this makes 26.
