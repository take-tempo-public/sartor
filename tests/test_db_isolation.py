"""Item 219: no test reaches the checkout's own database.

Covers the two halves in `tests/conftest.py`: the autouse redirect (`_default_db_path`) and the
guard that refuses the real file (`_refuse_real_db`). The guard's tests use a decoy file in
place of the real path, so the developer's database is never opened here, with or without the
guard (which is what lets these assertions be mutation-checked safely).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from pathlib import Path

import pytest

import db.session as db_session_mod
from db.models import PersonaTemplate
from db.session import get_session, init_db
from tests import conftest as root_conftest


def test_default_path_is_a_temp_file_and_not_the_real_one(tmp_path: Path) -> None:
    default = db_session_mod.DEFAULT_DB_PATH
    assert default == (tmp_path / "default.sqlite").resolve()
    assert root_conftest._norm_db_path(default) != root_conftest._REAL_DB["path"]


def test_a_test_that_never_opens_the_database_makes_no_file() -> None:
    assert init_db() is False  # pre-registered: no migration chain runs
    assert not db_session_mod.DEFAULT_DB_PATH.exists()
    assert db_session_mod._engine is None


def test_an_unprepared_test_gets_a_migrated_copy_on_first_use() -> None:
    """No fixture asked for: the first session is served by a copy of the template."""
    session = get_session()
    try:
        assert session.query(PersonaTemplate).filter_by(source="bundled").count() == 4
        engine = db_session_mod.get_engine()
        assert engine.url.database == db_session_mod.DEFAULT_DB_PATH.as_posix()
    finally:
        session.close()
    assert db_session_mod.DEFAULT_DB_PATH.exists()


def _run_under_the_fixture(
    tmp: Path, tmp_path_factory: pytest.TempPathFactory, body: Callable[[], None]
) -> None:
    """Run `body` inside one entry and exit of the redirect fixture's own generator.

    Driving the generator by hand lets one test observe what the fixture does at its exit, and
    what the next test would find, without depending on file order or on which xdist worker
    runs which test.
    """
    tmp.mkdir()
    patch = pytest.MonkeyPatch()
    fixture = root_conftest._default_db_path.__wrapped__(  # type: ignore[attr-defined]
        tmp, tmp_path_factory, patch, None
    )
    try:
        next(fixture)
        assert (tmp / "default.sqlite").resolve() == db_session_mod.DEFAULT_DB_PATH
        body()
        with pytest.raises(StopIteration):
            next(fixture)
    finally:
        patch.undo()


def test_a_row_changed_in_one_test_is_not_seen_by_the_next(
    tmp_path: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    def first() -> None:
        session = get_session()
        try:
            assert session.query(PersonaTemplate).filter_by(source="bundled").delete() == 4
            session.commit()
        finally:
            session.close()

    def second() -> None:
        session = get_session()
        try:
            assert session.query(PersonaTemplate).filter_by(source="bundled").count() == 4
        finally:
            session.close()

    _run_under_the_fixture(tmp_path / "first", tmp_path_factory, first)
    _run_under_the_fixture(tmp_path / "second", tmp_path_factory, second)


def test_the_engine_is_disposed_and_cleared_when_the_fixture_exits(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    outer_path = db_session_mod.DEFAULT_DB_PATH
    seen: dict[str, object] = {}
    disposed: list[bool] = []

    def body() -> None:
        engine = db_session_mod.get_engine()
        assert db_session_mod._engine is engine
        original_dispose = engine.dispose

        def dispose() -> None:
            disposed.append(True)
            original_dispose()

        monkeypatch.setattr(engine, "dispose", dispose)
        seen["path"] = db_session_mod.DEFAULT_DB_PATH

    _run_under_the_fixture(tmp_path / "inner", tmp_path_factory, body)

    assert disposed == [True]
    assert db_session_mod._engine is None
    assert db_session_mod._SessionLocal is None
    assert seen["path"] not in db_session_mod._initialized_paths
    assert outer_path == db_session_mod.DEFAULT_DB_PATH


def test_a_dispose_that_raises_does_not_hide_a_refused_open(
    tmp_path: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom() -> None:
        raise OSError("dispose failed")

    def body() -> None:
        monkeypatch.setattr(db_session_mod.get_engine(), "dispose", boom)
        root_conftest._REAL_DB_OPENS.append("some/real.sqlite")

    try:
        with pytest.raises(
            pytest.fail.Exception, match="tried to open the checkout's own database"
        ):
            _run_under_the_fixture(tmp_path / "inner", tmp_path_factory, body)
    finally:
        root_conftest._REAL_DB_OPENS.clear()


def test_a_connect_to_the_real_path_is_refused_before_the_file_is_opened(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    decoy = tmp_path / "decoy-real.sqlite"
    monkeypatch.setitem(root_conftest._REAL_DB, "path", root_conftest._norm_db_path(decoy))
    try:
        with pytest.raises(root_conftest.RealDatabaseOpenedError):
            sqlite3.connect(str(decoy))
        assert not decoy.exists(), "the refusal must come before sqlite creates or opens the file"
        assert [str(decoy)] == root_conftest._REAL_DB_OPENS
    finally:
        root_conftest._REAL_DB_OPENS.clear()  # or this test's own teardown fails, as designed


def test_an_engine_on_the_real_path_is_refused_too(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SQLAlchemy reaches sqlite through the patched module attribute, not a saved reference."""
    decoy = tmp_path / "decoy-real.sqlite"
    monkeypatch.setitem(root_conftest._REAL_DB, "path", root_conftest._norm_db_path(decoy))
    engine = db_session_mod.make_engine(decoy)
    try:
        with pytest.raises(root_conftest.RealDatabaseOpenedError), engine.connect():
            pass
        assert not decoy.exists()
    finally:
        engine.dispose()
        root_conftest._REAL_DB_OPENS.clear()


def test_a_swallowed_refusal_still_fails_the_test_at_teardown() -> None:
    opens = ["some/real.sqlite"]
    with pytest.raises(pytest.fail.Exception, match="tried to open the checkout's own database"):
        root_conftest._fail_if_real_db_opened(opens)
    assert opens == []
    root_conftest._fail_if_real_db_opened(opens)  # nothing recorded: no failure
