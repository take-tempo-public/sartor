```toml
schema = 1
id = 219
kind = "item"
title = "A test can reach the checkout's own database: no default redirect, and the path is outside Config"
status = "closed"
resolution = "Points 1 to 3 built and merged as PR #267 (a6dc8bc9): every test runs on a temp database, and a connect to the checkout's real file is refused and fails the test. Point 5, the database path in Config, is not built; filed as item 223 on the owner's pick 2026-12-14. The limits in the 2026-12-13 update stand."
verified_by = [
  "tests/test_db_isolation.py::test_default_path_is_a_temp_file_and_not_the_real_one",
  "tests/test_db_isolation.py::test_a_connect_to_the_real_path_is_refused_before_the_file_is_opened",
  "tests/test_db_isolation.py::test_a_swallowed_refusal_still_fails_the_test_at_teardown",
]
decision_owner = "user"
branches = ["chore/file-db-isolation-item", "test/db-isolation", "chore/run-picks-2026-12-14"]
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

### 2026-12-13 -- the measurement (point 1), on `test/db-isolation`

Owner, question dialog, 2026-12-13, on the overnight run's scope: "Item 219 test isolation"; on what an unprepared
test gets: "Lazy template copy (Recommended)". Points 1 to 3 are approved. Point 5 (the path into `Config`) is not.

**Instrument** (a scratch pytest plugin, not committed): it wraps `sqlite3.dbapi2.connect`, `db.session.init_db` and
`db.session.make_engine`, and writes one row per event whose path is the checkout's `db/resume.sqlite`, with the test
id. One run of each tier on `83a880ab`, local Windows:

```
pytest -p dbprobe -m "not ux" -n auto   ->  4934 passed, 11 skipped in 381.43s
pytest -p dbprobe -m ux                 ->  221 passed, 4945 deselected in 526.60s
```

- **Two tests reached the real file, one in each tier.** Each made one `init_db()` call that missed the memo (so the
  migration check ran against the real file) and one connect:
  - `tests/test_app_security.py::TestConfigRouteContainment::test_reaching_value_writes_inside_configs_dir` (in the
    test body). This is the test the 2026-12-13 gate failure named.
  - `tests/ux/regression/test_20260708_review_surface_and_flows.py::test_diagnostic_p2_settled_tail_before_refinement_control`
    (during setup).
- **The file did not change:** size 2134016 and the same modification time at the start and end of both runs; no
  `-wal` or `-shm` file beside it at either point.
- **Not measured:** how many tests run on an engine an earlier test left behind. The instrument records the real path
  only. A test that opens a session with no database of its own, and no real-path event, was served by a leftover
  engine; the redirect's exit clear is what will show those, as failures or as lazy copies.
- One run of each tier, one order. Whether another order reaches the file from other tests was not tested.

### 2026-12-13 -- the redirect and the guard (points 2 and 3), on `test/db-isolation`

Built in `tests/conftest.py`, tests in `tests/test_db_isolation.py`. No product file changed.

- **The redirect, `_default_db_path` (autouse):** points `db.session.DEFAULT_DB_PATH` at `<tmp_path>/default.sqlite`,
  clears the engine on entry, and disposes and clears it on exit. The path is pre-registered as migrated, so a bare
  `init_db()` is a memo hit and makes no file. The first `get_engine()` on that path copies the session's migrated
  template there (the owner's pick). `get_engine` is the hook because `init_db` is imported by name at about a
  hundred sites, where a patch of the module attribute would be bypassed; `get_session` reaches `get_engine` through
  the module at call time. A fixture that sets its own path (`_fresh_migrated_db`, `ux_app`) runs later and wins.
- **The guard, `_refuse_real_db` (session autouse):** a connect to the real path through the `sqlite3` module raises
  `RealDatabaseOpenedError` before the file is opened, and the test also fails at teardown in case the code under test
  swallowed the exception. This replaces the proposed `pytest_sessionfinish` check: it names the test, and it works
  per worker under `pytest-xdist`.
- **The template** is now one memo for the process (`_template_db`), shared by the `_migrated_template_db` fixture
  and the redirect, because the redirect can be reached from a request thread.

**Seen with both in place** (same instrument, same commands, the working tree on top of `83a880ab`):

```
pytest -p dbprobe -m "not ux" -n auto   ->  4943 passed, 11 skipped in 427.75s
pytest -p dbprobe -m ux                 ->  221 passed, 4954 deselected in 501.77s
```

- **No test reached the real path in either tier:** zero `init_db`, `make_engine` and connect rows, and no guard
  failure. The real file's size and modification time are unchanged.
- **Lazy copies made in the default tier: 5** (`default.sqlite` files under that run's temp root), four of them this
  branch's own tests. So almost no test was relying on a database it had not prepared.
- **Mutation check, seven mutants of the fixture, each killed by a test in `tests/test_db_isolation.py`:** the guard
  never matching; no engine clear on exit; no dispose on exit; a raising dispose hiding a refused open; no redirect;
  no lazy copy; the teardown not failing. The guard's tests use a decoy file in place of the real path, so the real
  file is not opened with the guard removed either. (An eighth mutant I wrote was a syntax error and is not counted.)
- **Review:** one read-only Sonnet subagent, told to refute, ran nothing. It reported no in-process way to the real
  file. Four of its findings were fixed and are among the mutants above or the tests: the dispose was not asserted;
  a two-part row test depended on file order within one worker (now one test that drives the fixture twice); a
  raising dispose skipped the teardown failure; `copy2` where `copyfile` does. Its other findings are under "Known
  limits". Its "found sound" list was not re-checked by me.
- **First full gate, before the review fixes** (the tree as staged then, on `83a880ab`): `4943 passed, 11 skipped in
  407.76s`; `221 passed, 4954 deselected in 502.50s`; `2 stall(s) in 115 reach(es), 33.3 s waiting`; no ` RERUN`
  line; `gate --result: PASSED on this tree`. The gate after the fixes is cited in the commit message.
- **Cost of the redirect per test:** about 0.67 ms (5,000 iterations of the fixture's own steps in a loop took
  3.35 s), so about 3.3 s of CPU across the default tier. The template is 303,104 bytes a copy.
- **Not explained:** the default tier took 427.75 s against 381.43 s before. Two reader subagents were downloading CI
  logs and searching the tree during the second run and not during the first. The fixture's measured cost does not
  account for 46 s. The first gate's default tier took 407.76 s, with the reviewer subagent reading the tree during
  part of it. The handoff's gate on `115b9b7c`, before this branch, read 389.64 s. Three samples, each with
  different company on the machine: a slowdown of some seconds is neither shown nor ruled out.
- **Not staged:** the 2026-12-13 failure itself (a checkout database ahead of the tree). The test it named no longer
  makes any call on the real file, which is what the instrument shows; the failure was not reproduced first.

**Known limits:** the guard sees connects made through the `sqlite3` module in the test process only (not a child
process; not a path spelled so that `abspath` and `normcase` do not match). A test that reads `DEFAULT_DB_PATH` and
opens the file by some means other than `get_engine` gets an empty file, not a migrated copy, and if it does that
before the first `get_engine` the copy is skipped ("no such table", not a real-file hit). The list of refused opens
is one per process, so a refused connect from an app worker thread that outlives its test is blamed on the next test.
A `file:///` URI, a junction or a short 8.3 name for the real path is not matched. Point 5 (the path into
`Config`) is not built and is still the stronger fix.

### 2026-12-14 -- closed on the owner's pick; point 5 filed as item 223 (`chore/run-picks-2026-12-14`)

Owner, question dialog, 2026-12-14: "Close 219, file point 5 on its own". Point 4 was answered on 2026-12-13 ("Lazy template copy
(Recommended)") and built with points 1 to 3.
