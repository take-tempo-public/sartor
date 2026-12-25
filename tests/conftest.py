"""Shared pytest fixtures."""

import os
import shutil
import sys
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

# Make project root importable so tests can `import hardening`, `import app`, etc.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Tests that both starters run live outside a `test_*.py` file; without this a failed assert there
# shows no values.
pytest.register_assert_rewrite("tests.starters.scenarios")


@pytest.fixture(autouse=True)
def _default_llm_log_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Redirect `analyzer.LOG_PATH` to a per-test tmp file by default, for every
    test in the suite.

    Item 33: 9 fake-client tests in `test_extract_experiences.py` drove the real
    `_call_llm_streaming` -> `_emit_call_log` funnel without redirecting anything,
    appending synthetic rows to the developer's real `logs/llm_calls.jsonl` on
    every run (measured at 71.1% of the entire real log). `_emit_call_log` reads
    `LOG_PATH` from the module's globals at call time, so redirecting it here is
    enough to close the gap for this file and any future one, without touching
    `_emit_call_log` itself — tests that need its real write behavior
    (`test_analyzer_model_selection.py`, `test_demo_mode.py`) apply their own
    `monkeypatch.setattr(analyzer, "LOG_PATH", ...)` afterward, which simply wins.
    """
    import analyzer

    monkeypatch.setattr(analyzer, "LOG_PATH", tmp_path / "llm_calls.jsonl")
    # The eval runner keeps its own copy of the log path (it reads the log back for spend). Item 181:
    # redirect it too, or a stubbed `run_suite` scans the developer's real log. Only when the module
    # is already loaded: importing `evals.runner` (blueprints, hardening, the DB layer) just to patch
    # it would add that import to every test in the suite, and a test that loads it later patches
    # `LLM_LOG_PATH` itself (see tests/test_judge_call_provenance.py).
    runner = sys.modules.get("evals.runner")
    if runner is not None:
        monkeypatch.setattr(runner, "LLM_LOG_PATH", tmp_path / "llm_calls.jsonl")


@pytest.fixture(autouse=True)
def _default_gate_result_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Redirect `scripts.gate`'s result file to a per-test tmp file, for every test (item
    151; same shape as `_default_llm_log_path` above).

    `gate.main()` records every run in the checkout's real git dir, and `python -m scripts.gate
    --result` trusts that record. A test that calls `main()` would otherwise overwrite the
    developer's real record with a stubbed run (observed on `fix/hook-guard-false-blocks`:
    `test_gate_memory_preflight.py` wrote a `hooksPath preflight` failure into `.git/`).
    """
    from scripts import gate

    monkeypatch.setattr(gate, "_result_path", lambda: tmp_path / "gate-result.json")


@pytest.fixture(autouse=True)
def _default_eval_results_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Redirect `evals.runner.RESULTS_DIR` to a per-test tmp dir, for every test (item 179;
    same shape as `_default_llm_log_path` above).

    `run_suite` writes `<RESULTS_DIR>/<timestamp>.jsonl`. The diagnostics routes pass no
    `out_dir`, so a test that drove one wrote a stub run into the developer's real
    `evals/results/`: 337 of its 425 files, read by the regression check and the dashboard as
    real runs. Tests that need their own dir patch it afterward and simply win.

    Eager import, deliberately: a "patch only if already imported" version misses the test that
    imports the runner after this fixture ran, the failure this closes. Measured cost
    (2026-10-19, `python -c "import analyzer, hardening"` vs. the same plus `evals.runner`,
    best of 3): about 0.6 s once per pytest process (1.16 s vs 1.78 s); `import app` does not
    load the runner, so the other tests pay it too. `pytest_sessionfinish` below is the backstop
    for a writer this redirect misses.
    """
    import evals.runner as runner

    monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path / "eval_results")
    monkeypatch.setattr(runner, "BASELINE_JSON", tmp_path / "eval_results" / "baseline_v1.json")


_REAL_EVAL_RESULTS = PROJECT_ROOT / "evals" / "results"


def _real_eval_results_names() -> set[str]:
    try:
        return {p.name for p in _REAL_EVAL_RESULTS.iterdir()}
    except OSError:
        return set()


def pytest_sessionstart(session: pytest.Session) -> None:
    """Snapshot the real eval results dir once, on the controller (not on xdist workers)."""
    if not hasattr(session.config, "workerinput"):
        session.config._real_eval_results_before = _real_eval_results_names()  # type: ignore[attr-defined]


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Fail the session if it left a new file in the real `evals/results/` (item 179).

    The autouse redirect above covers the writers known today; this is the check that fails
    closed for the next one. Two directory listings per session. Known limit (C-0): it cannot
    tell a test from a real eval run started in another terminal while pytest runs, so such a run
    trips it; and it sees names only, not an edit to an existing file.
    """
    before = getattr(session.config, "_real_eval_results_before", None)
    if before is None:
        return
    added = sorted(_real_eval_results_names() - before)
    if not added:
        return
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    message = (
        f"FAILED (item 179): this pytest session added {len(added)} file(s) to the real "
        f"evals/results/: {', '.join(added[:5])}{' ...' if len(added) > 5 else ''}. A test wrote "
        "where the developer's eval runs live; redirect it (see _default_eval_results_dir in "
        "tests/conftest.py). A real eval run in another terminal during this session also trips this."
    )
    if reporter is not None:
        reporter.write_line(message, red=True)
    else:
        print(message)
    if session.exitstatus == 0:
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


@pytest.fixture(autouse=True)
def _isolated_witness_state(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Point the interrogative-witness state dir at a per-test tmp dir, for every
    test in the suite (work item 87; same shape as `_default_llm_log_path` above).

    Without this, the tests that run the `edit-write-dispatcher` hook as a real
    subprocess (`test_enforcement_core.py`) would read whatever witness state a
    live Claude session last left under the developer's OS temp dir — a
    `witnessed: false` leftover there would make the dispatcher's pause fire
    inside an unrelated test, exactly the cross-run temp-state leak item 33
    closed for `llm_calls.jsonl`. Subprocess hooks inherit the env var; in-process
    callers that want their own dir just pass an explicit `env=` (which wins).
    """
    from scripts.enforcement.guards import interrogative_witness

    monkeypatch.setenv(interrogative_witness.STATE_DIR_ENV, str(tmp_path / "witness-state"))
    # The sibling-refusal window (item 164) would refuse a test's immediate "re-run the same
    # call" as a sibling of the pause. Off by default under test; the tests of the window
    # itself pass an explicit value (an explicit `env=` wins, as above).
    monkeypatch.setenv(interrogative_witness.BATCH_WINDOW_ENV, "0")


@pytest.fixture(autouse=True)
def _no_live_session_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """Never let a test inherit the live Claude session's `CLAUDE_CODE_SESSION_ID`.

    The ledger writers (`claude_context_hook.record_compaction`, the plan gate's
    `plan-archived` receipt) name their shard after it. Run inside a Claude session, a test
    that reaches one with this repo as its project appended a **fake** `compacted` event to
    the live session's tracked shard: twice on `fix/python-direct-hooks-plan-gate`, from
    `test_context_hooks_never_gate` (`docs/dev/diagnosis/python-direct-hooks-plan-gate.md`
    O7). A test that needs a session sets one explicitly.
    """
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)


@pytest.fixture(autouse=True)
def _isolated_plan_gate_state(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Point the plan gate's state dir at a per-test tmp dir, pre-approved for THIS repo
    only (`fix/python-direct-hooks-plan-gate`; same shape as `_isolated_witness_state`).

    The `edit-write-dispatcher` hook runs the plan gate first. Without this, a test that runs
    the dispatcher with `CLAUDE_PROJECT_DIR` naming this repo would read, and could
    reconcile, the developer's live approval under `~/.claude/plans` (and on CI, where there
    is none, every allow case would hit NO EDIT APPROVAL). The empty marker approves edits
    for this repo's key, so guard tests see only the guard under test. Tests of the plan gate
    itself build their own state and drop this variable (`tests/test_plan_approval_scoping.py`).
    """
    from scripts.enforcement import plan_gate

    # Its own directory, never inside the test's `tmp_path`: tests assert on `tmp_path`'s
    # exact contents (test_hardening.py::TestContextTransaction failed in CI on PR #160).
    plans = tmp_path_factory.mktemp("plan-gate-state")
    (plans / f".approved-{plan_gate.project_key(str(PROJECT_ROOT))}").write_text(
        "", encoding="utf-8"
    )
    monkeypatch.setenv(plan_gate.PLANS_DIR_ENV, str(plans))


_RUN_SLOT_DRAIN_TIMEOUT_S = 15.0


@pytest.fixture(autouse=True)
def _drain_diagnostics_run_slot() -> Iterator[None]:
    """After every test, wait for the diagnostics console's run slot to be free (item 117).

    `blueprints/diagnostics.py` holds one process-wide single-flight slot that a run's
    worker frees in its own `finally`. A test that returns while its worker is still
    unwinding (`TestRunCancelDisconnect` does, by design) would otherwise hand the next
    test a held slot, and its POST a 409: a flake made by construction. This WAITS for the
    real worker; it never resets the slot. A slot still held after the bound fails here,
    naming the test that leaked it, rather than in whichever test runs next.
    """
    yield
    diagnostics = sys.modules.get("blueprints.diagnostics")
    if diagnostics is None:
        return
    slot = diagnostics._RUN_SLOT
    if not slot.acquire(timeout=_RUN_SLOT_DRAIN_TIMEOUT_S):
        pytest.fail(
            f"diagnostics run slot still held {_RUN_SLOT_DRAIN_TIMEOUT_S:.0f}s after this test: "
            "a run worker never reached its finally (item 117)"
        )
    slot.release()


def _build_template_db(template: Path) -> Path:
    """A file-backed SQLite migrated to alembic head, built exactly ONCE per session.

    Reached through `_template_db` below, which memoizes it for the process: the
    `_migrated_template_db` fixture and the default-database redirect (item 219) share one
    template.

    `test/fixture-scoping` (PX-44) pilot: ~46 non-UX test files each ran the full
    15-revision alembic chain via `db.session.init_db()` at FUNCTION scope — the
    single largest mechanical cost in the fast lane (`docs/dev/perf/
    TEST_SUITE_PERFORMANCE.md`). This fixture pays that cost once; per-test fixtures
    (e.g. `dup_app`, `memory_app`) copy the resulting file instead of re-migrating.

    Two traps this fixture must close, both found by reading `db/session.py`
    directly rather than assumed from `init_db`'s docstring:

    1. `init_db` memoizes on a path SET (`_initialized_paths`), not on DB state —
       it never inspects `alembic_version`. A copy of this template is therefore
       NOT auto-recognized as "already migrated"; callers must pre-register the
       copy's resolved path before the first request, or the first route that
       calls bare `init_db()` re-runs the whole chain against the copy.
    2. Every connection runs `PRAGMA journal_mode = WAL` (`db/session.py:56`), so
       the bundled-template seed rows migration 0002 inserts (and 0005 curates
       down to 4) can still be sitting in `template.sqlite-wal` when migration
       finishes. A `shutil.copy2` of only the main file would silently produce a
       schema-complete but seed-EMPTY copy. Checkpointing before the first copy
       (below) closes this.
    """
    from db.models import PersonaTemplate
    from db.session import init_db, make_engine, make_session_factory

    was_fresh = init_db(template)
    assert was_fresh, "template DB must be freshly migrated, not reused across sessions"

    engine = make_engine(template)
    try:
        with engine.connect() as conn:
            # Flush WAL contents into the main file so a later `shutil.copy2` of
            # just `template.sqlite` (no `-wal`/`-shm` sidecars) carries every row.
            conn.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)")
        session = make_session_factory(engine)()
        try:
            bundled_count = session.query(PersonaTemplate).filter_by(source="bundled").count()
            # 5 seeded by migration 0002, 1 dropped by migration 0005's curation
            # pass — 4 is the head-state invariant, asserted here so a schema-only
            # (seed-empty) template fails loudly at session start, not silently in
            # whichever pilot test happens to touch persona templates first.
            assert bundled_count == 4, (
                f"expected 4 bundled persona_template rows at alembic head, "
                f"got {bundled_count} — template DB may be seed-empty (WAL not "
                f"checkpointed) or migrations 0002/0005 have drifted"
            )
        finally:
            session.close()
    finally:
        engine.dispose()

    return template


_TEMPLATE_DB: dict[str, Path] = {}
_TEMPLATE_DB_LOCK = threading.Lock()


def _template_db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The process's one migrated template, built on first request (see `_build_template_db`).

    A plain memo and not a fixture lookup, because the default-database redirect may ask for it
    from a request thread, where `request.getfixturevalue` is not safe to call.
    """
    with _TEMPLATE_DB_LOCK:
        if "path" not in _TEMPLATE_DB:
            _TEMPLATE_DB["path"] = _build_template_db(
                tmp_path_factory.mktemp("dbtemplate") / "template.sqlite"
            )
        return _TEMPLATE_DB["path"]


@pytest.fixture(scope="session")
def _migrated_template_db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The session's migrated template database. Copy it; never point a test at it."""
    return _template_db(tmp_path_factory)


# --- Item 219: no test reaches the checkout's own database -------------------------------
#
# `db.session.DEFAULT_DB_PATH` is a module global outside `Config`, so an app built as
# `create_app(Config(base_dir=tmp_path))` has every folder under `tmp_path` and its database
# still at the checkout's `db/resume.sqlite`, which holds the developer's real data. Two halves:
# a redirect for every test, and a guard that refuses the real file whoever asks for it.

# The real path, captured before any test patches `DEFAULT_DB_PATH`. A dict so the guard's own
# test can point it at a decoy file and never involve the real one.
_REAL_DB: dict[str, str] = {}
# Opens of the real path refused since the current test began; read at that test's teardown.
_REAL_DB_OPENS: list[str] = []


class RealDatabaseOpenedError(RuntimeError):
    """A test tried to open the checkout's own database."""


def _norm_db_path(database: object) -> str | None:
    """`database` as `sqlite3.connect` was given it, normalized for comparison; None if not a path."""
    try:
        raw = os.fspath(database)  # type: ignore[call-overload]
    except TypeError:
        return None
    text = os.fsdecode(raw)
    if text.startswith("file:"):
        text = text[5:].split("?", 1)[0]
    return os.path.normcase(os.path.abspath(text))


@pytest.fixture(scope="session", autouse=True)
def _refuse_real_db() -> Iterator[None]:
    """Refuse every sqlite connect to the checkout's own database, for the whole session.

    The check that fails closed behind `_default_db_path`: the redirect covers the default
    path, and this covers whatever reaches the real file another way. The connect raises
    before the file is opened, and the test's teardown fails too, in case the code under test
    swallowed the exception. Cost: one path normalization per sqlite connect.

    Known limits (C-0): it sees connects made through the `sqlite3` module in this process
    only -- not a child process, and not a path spelled so that `abspath` + `normcase` do not
    match (a symlink, a `file:` URI with an authority part).
    """
    import sqlite3
    import sqlite3.dbapi2 as dbapi2

    import db.session as db_session_mod

    real = _norm_db_path(db_session_mod.DEFAULT_DB_PATH)
    assert real is not None
    _REAL_DB["path"] = real
    original = dbapi2.connect

    def connect(database: Any, *args: Any, **kwargs: Any) -> Any:
        if _norm_db_path(database) == _REAL_DB["path"]:
            _REAL_DB_OPENS.append(str(database))
            raise RealDatabaseOpenedError(
                f"a test tried to open the checkout's own database ({database}). Tests run on a "
                "temp database: see _default_db_path in tests/conftest.py (item 219)."
            )
        return original(database, *args, **kwargs)

    # SQLAlchemy's pysqlite dialect looks `connect` up on the module at call time, so patching
    # the two module attributes covers engines as well as direct callers.
    dbapi2.connect = connect
    sqlite3.connect = connect
    try:
        yield
    finally:
        dbapi2.connect = original
        sqlite3.connect = original


def _fail_if_real_db_opened(opens: list[str]) -> None:
    """Fail the current test if it tried the real database; clears `opens` either way."""
    if not opens:
        return
    tried = list(opens)
    opens.clear()
    pytest.fail(
        f"this test tried to open the checkout's own database {len(tried)} time(s) "
        f"({tried[0]}); the connect was refused (item 219)"
    )


@pytest.fixture(autouse=True)
def _default_db_path(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
    _refuse_real_db: None,
) -> Iterator[None]:
    """Point `db.session` at a per-test temp database, for every test (item 219).

    Lazy on purpose: a test that never opens the database pays for three attribute patches
    and a set entry, and no file is made. The path is pre-registered as migrated, so `init_db()`
    is a memo hit; the first `get_engine()` on it copies the session's migrated template there
    (the owner's pick, 2026-12-13: "Lazy template copy"). `get_engine` is the hook because
    `get_session` reaches it through the module at call time, while `init_db` is imported by
    name at about a hundred sites and a patch of it would be bypassed.

    A fixture that sets its own `DEFAULT_DB_PATH` (`_fresh_migrated_db`, `ux_app`) runs after
    this one and wins; the wrapper then passes straight through.

    The engine is cleared on entry AND disposed on exit: before this, an engine one test made
    stayed in the module and served the next test that had no database of its own.
    """
    import db.session as db_session_mod

    lazy = (tmp_path / "default.sqlite").resolve()
    monkeypatch.setattr(db_session_mod, "DEFAULT_DB_PATH", lazy)
    db_session_mod._engine = None
    db_session_mod._SessionLocal = None
    db_session_mod._initialized_paths.add(lazy)

    original_get_engine = db_session_mod.get_engine
    copy_lock = threading.Lock()

    def get_engine() -> object:
        if db_session_mod._engine is None and lazy == db_session_mod.DEFAULT_DB_PATH:
            with copy_lock:
                if not lazy.exists():
                    shutil.copyfile(_template_db(tmp_path_factory), lazy)
        return original_get_engine()

    monkeypatch.setattr(db_session_mod, "get_engine", get_engine)
    try:
        yield
    finally:
        engine = db_session_mod._engine
        db_session_mod._engine = None
        db_session_mod._SessionLocal = None
        db_session_mod._initialized_paths.discard(lazy)
        try:
            if engine is not None:
                engine.dispose()
        finally:
            # Last, and inside its own `finally`: a dispose that raises must not hide a refused
            # open of the real database.
            _fail_if_real_db_opened(_REAL_DB_OPENS)


def _fresh_migrated_db(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    _migrated_template_db: Path,
    *,
    filename: str = "test.sqlite",
) -> Path:
    """Copy the session-scoped migrated template into `tmp_path` and point
    `db.session` at it — the per-test half of the PX-44 rollout
    (`test/fixture-scoping-rollout`), factored out once the pilot's
    hand-duplicated 4-line dance (`dup_app`, `memory_app`) needed a 3rd+
    caller. See `_migrated_template_db`'s docstring for the two traps this
    closes (path-set memoization, WAL sidecar).

    Callers still do their own `create_app(...)` call and
    `assert init_db(db_file) is False` skip-proof right after — those vary
    per file (extra Config kwargs, extra seeding) so they stay inline
    rather than folded into this helper.
    """
    db_file = tmp_path / filename
    assert db_file != _migrated_template_db, "must never point a test at the shared template"
    shutil.copy2(_migrated_template_db, db_file)

    import db.session as db_session_mod

    monkeypatch.setattr(db_session_mod, "DEFAULT_DB_PATH", db_file)
    db_session_mod._engine = None
    db_session_mod._SessionLocal = None
    # Mandatory pre-register: `init_db` only skips the alembic chain when the
    # resolved path is already in this set — it never inspects DB state, so
    # without this line the first route to call bare `init_db()` re-migrates
    # the copy from scratch, silently erasing the fixture's whole purpose.
    db_session_mod._initialized_paths.add(db_file.resolve())
    return db_file


@pytest.fixture()
def app(tmp_path):
    """The canonical factory-built app (Sprint 8.3a).

    Replaces the `import app as app_module; monkeypatch.setattr(app_module,
    "CONFIGS_DIR", tmp); app_module.app.test_client()` pattern: build a fresh app
    whose injected `Config` points every path at `tmp_path`, no module globals
    touched. Every route is on a blueprint that `create_app(...)` registers
    (`app.py` no longer has any module-level `@app.route` handler), so a
    freshly-built app carries the whole route surface.
    """
    from app import create_app
    from config import Config

    return create_app(Config(base_dir=tmp_path))


@pytest.fixture()
def client(app):
    """A test client for the canonical factory-built `app` fixture."""
    return app.test_client()


@pytest.fixture()
def db_session() -> Iterator:
    """Yield an in-memory SQLite session with the full schema created.

    Engine is disposed at fixture teardown to release the connection so
    Windows doesn't hold the file handle (matters for file-backed test DBs,
    harmless for :memory:).
    """
    from db.models import Base
    from db.session import make_engine, make_session_factory

    engine = make_engine(":memory:")
    Base.metadata.create_all(engine)
    SessionLocal = make_session_factory(engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()
