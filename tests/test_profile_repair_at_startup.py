"""Item 201: profile rows that went stale before item 130's fix are repaired once, at start-up.

Every test drives the real entry point, `app.main()`, with the server, the browser and the port
probe stubbed, on a data folder and a migrated database of its own.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from pathlib import Path
from typing import Any

import pytest

import app as app_module
import instance
from web_infra import provisioning

OLD = {
    "name": "Alice Old",
    "email": "old@example.com",
    "phone": "555-0100",
    "linkedin_url": "https://linkedin.com/in/alice-old",
    "website_url": "https://old.example.com",
    "notes": "Old directive: emphasize support work.",
}
NEW = {
    "name": "Alice New",
    "email": "new@example.com",
    "phone": "555-0199",
    "linkedin_url": "https://linkedin.com/in/alice-new",
    "website_url": "",
    "notes": "New directive: emphasize platform work.",
}
#: What the row holds after a copy of NEW: a field the config leaves empty is cleared.
NEW_ROW = {**NEW, "website_url": None}


class Home:
    """One data folder: its configs, its database, and a way to start Sartor on it."""

    def __init__(self, base: Path, db_file: Path) -> None:
        self.base = base
        self.db_file = db_file
        self.configs = base / "configs"
        self.configs.mkdir()
        self.served = 0

    def config(self, username: str, content: dict[str, Any] | str) -> None:
        text = content if isinstance(content, str) else json.dumps(content)
        (self.configs / f"{username}.config").write_text(text, encoding="utf-8")

    def add_row(self, username: str, fields: dict[str, Any]) -> None:
        from db.models import Candidate
        from db.session import get_session

        session = get_session()
        try:
            session.add(Candidate(username=username, **fields))
            session.commit()
        finally:
            session.close()

    def row(self, username: str) -> dict[str, Any] | None:
        conn = sqlite3.connect(self.db_file)
        try:
            found = conn.execute(
                "SELECT name, email, phone, linkedin_url, website_url, notes"
                " FROM candidate WHERE username = ?",
                (username,),
            ).fetchone()
        finally:
            conn.close()
        return None if found is None else dict(zip(OLD, found, strict=True))

    def start(self) -> None:
        before = self.served
        app_module.main([])
        assert self.served == before + 1, "Sartor did not start"


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _migrated_template_db: Path) -> Home:
    from tests.conftest import _fresh_migrated_db

    db_file = _fresh_migrated_db(tmp_path, monkeypatch, _migrated_template_db)
    made = Home(tmp_path, db_file)

    def _run(**_kw: object) -> None:
        made.served += 1

    monkeypatch.setitem(app_module.app.config, "BASE_DIR", tmp_path)
    monkeypatch.setitem(app_module.app.config, "CONFIGS_DIR", made.configs)
    for key in ("INSTANCE_ID", "SHUTDOWN_FN"):  # main() sets these; undone at teardown
        monkeypatch.setitem(app_module.app.config, key, None)
    monkeypatch.setenv(instance.ENV_INSTANCE_ID, "pre-existing")
    monkeypatch.delenv("WERKZEUG_RUN_MAIN", raising=False)
    monkeypatch.setattr(instance, "probe", lambda port, timeout=1.0: instance.Probe("free"))
    monkeypatch.setattr(app_module, "_should_open_browser", lambda *a: False)
    monkeypatch.setattr(app_module.app, "run", _run)
    # Another test's migration run may have disabled this logger (alembic's `fileConfig`).
    monkeypatch.setattr(logging.getLogger("web_infra.provisioning"), "disabled", False)
    return made


def test_a_stale_row_is_repaired_at_startup(home: Home) -> None:
    home.config("alice", NEW)
    home.add_row("alice", OLD)
    home.start()
    assert home.row("alice") == NEW_ROW


def test_a_second_start_does_not_write_again(home: Home) -> None:
    home.config("alice", NEW)
    home.add_row("alice", OLD)
    home.start()
    home.config("alice", OLD)  # a hand edit after the repair: only a Settings save copies it
    home.start()
    assert home.row("alice") == NEW_ROW


def test_the_reload_child_does_not_repair(home: Home, monkeypatch: pytest.MonkeyPatch) -> None:
    """main() runs again in the reloader's child on every reload; that is not a start."""
    home.config("alice", NEW)
    home.add_row("alice", OLD)
    monkeypatch.setenv("WERKZEUG_RUN_MAIN", "true")
    home.start()
    assert home.row("alice") == OLD


@pytest.mark.parametrize("content", [None, "{}"], ids=["no-config", "empty-config"])
def test_a_row_with_nothing_to_copy_from_is_untouched(home: Home, content: str | None) -> None:
    home.config("alice", NEW)
    home.add_row("alice", OLD)
    if content is not None:
        home.config("orphan", content)
    home.add_row("orphan", OLD)
    home.start()
    assert home.row("orphan") == OLD
    assert home.row("alice") == NEW_ROW


def test_a_profile_with_no_row_gets_none(home: Home) -> None:
    home.config("alice", NEW)
    home.config("bob", NEW)
    home.add_row("alice", OLD)
    home.start()
    assert home.row("bob") is None
    assert home.row("alice") == NEW_ROW


def test_an_unreadable_config_is_logged_and_retried_and_holds_nobody_back(
    home: Home, caplog: pytest.LogCaptureFixture
) -> None:
    home.config("aaron", '{"name": "cut off')  # sorts before alice
    home.config("alice", NEW)
    home.add_row("aaron", OLD)
    home.add_row("alice", OLD)
    with caplog.at_level(logging.INFO, logger="web_infra.provisioning"):
        home.start()
    assert home.row("alice") == NEW_ROW
    assert home.row("aaron") == OLD
    assert any(r.levelno >= logging.ERROR and "aaron" in r.getMessage() for r in caplog.records)

    home.config("aaron", NEW)
    home.start()
    assert home.row("aaron") == NEW_ROW


def test_a_failed_write_keeps_the_profile_out_of_the_log(
    home: Home, caplog: pytest.LogCaptureFixture
) -> None:
    """SQLAlchemy puts the values it was writing in its error text; the log must not have them."""
    home.config("alice", {**NEW, "notes": ["not text, so the write fails"]})
    home.add_row("alice", OLD)
    with caplog.at_level(logging.INFO, logger="web_infra.provisioning"):
        home.start()
    assert home.row("alice") == OLD
    assert "alice" in caplog.text  # the profile's name, so the person knows which one
    assert NEW["phone"] not in caplog.text


def test_a_failing_copy_does_not_stop_startup(
    home: Home, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    home.config("alice", NEW)
    home.add_row("alice", OLD)
    called: list[str] = []

    def _boom(_session: object, user: str, _config: object) -> bool:
        called.append(user)
        raise RuntimeError("the copy failed")

    with monkeypatch.context() as patched:
        patched.setattr(provisioning, "sync_candidate_profile", _boom)
        with caplog.at_level(logging.INFO, logger="web_infra.provisioning"):
            home.start()
    assert called == ["alice"]
    assert any(r.levelno >= logging.ERROR for r in caplog.records)
    assert home.row("alice") == OLD

    home.start()  # not marked as done, so the next start repairs it
    assert home.row("alice") == NEW_ROW


def test_an_unusable_database_does_not_stop_startup(
    home: Home, caplog: pytest.LogCaptureFixture
) -> None:
    home.config("alice", NEW)
    home.db_file.write_bytes(b"this is not a database" * 100)
    with caplog.at_level(logging.INFO, logger="web_infra.provisioning"):
        home.start()
    assert any(r.levelno >= logging.ERROR for r in caplog.records)


def test_a_first_run_makes_no_database(home: Home) -> None:
    home.config("alice", NEW)
    home.db_file.unlink()
    home.start()
    assert not home.db_file.exists()
