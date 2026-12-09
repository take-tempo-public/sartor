"""Item 130: a profile saved in Settings must reach the context the AI calls are built from.

Settings saves through `PUT /api/users/<user>/config`. The prompt's candidate block is built
from the `Candidate` database row (`db/build_context.py`). These tests save a profile for a
user whose row already exists and read back what the context builder would hand the model.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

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
    "website_url": "https://new.example.com",
    "notes": "New directive: emphasize platform work.",
}
FIELDS = tuple(OLD)


@pytest.fixture
def client(tmp_path, monkeypatch, _migrated_template_db):
    """Factory app on a fresh migrated DB, with `alice` onboarded from her OLD config."""
    from tests.conftest import _fresh_migrated_db

    _fresh_migrated_db(tmp_path, monkeypatch, _migrated_template_db, filename="p130.sqlite")

    from app import create_app
    from config import Config

    cfg = Config(base_dir=tmp_path)
    app = create_app(cfg)
    (cfg.configs_dir / "alice.config").write_text(json.dumps(OLD), encoding="utf-8")

    from db.session import get_session
    from web_infra.provisioning import _get_or_provision_candidate

    session = get_session()
    try:
        assert _get_or_provision_candidate(session, "alice", configs_dir=cfg.configs_dir)
        session.commit()
    finally:
        session.close()
    return app.test_client()


def _context_candidate() -> dict[str, Any]:
    from db.build_context import build_context_set_from_db
    from db.session import get_session

    session = get_session()
    try:
        context_set, _app_row, _run_row = build_context_set_from_db(
            session,
            candidate_username="alice",
            jd_text="Platform engineer. Kubernetes, Python.",
            run_id="item130",
        )
        return dict(context_set["candidate"])
    finally:
        session.rollback()
        session.close()


def test_the_row_starts_from_the_config(client) -> None:
    """Control: before any edit, the context carries the onboarded values."""
    candidate = _context_candidate()
    assert {f: candidate[f] for f in FIELDS} == OLD


@pytest.mark.parametrize("field", FIELDS)
def test_a_saved_profile_field_reaches_the_context(client, field: str) -> None:
    resp = client.put("/api/users/alice/config", json=NEW)
    assert resp.status_code == 200, resp.get_json()
    assert _context_candidate()[field] == NEW[field]


def test_clearing_notes_clears_them_for_the_ai(client) -> None:
    """An emptied Notes box must not leave the old directive in the prompt."""
    resp = client.put("/api/users/alice/config", json={**NEW, "notes": ""})
    assert resp.status_code == 200, resp.get_json()
    assert _context_candidate()["notes"] == ""


def test_saving_before_onboarding_creates_no_row(client) -> None:
    """A config-only user stays config-only: the save must not provision a candidate."""
    resp = client.post("/api/users", json={"username": "bob", "name": "Bob"})
    if resp.status_code not in (200, 201):
        pytest.skip(f"user creation route answered {resp.status_code}")
    assert client.put("/api/users/bob/config", json={"name": "Bob B"}).status_code == 200

    from db.models import Candidate
    from db.session import get_session

    session = get_session()
    try:
        assert session.query(Candidate).filter_by(username="bob").first() is None
    finally:
        session.close()
