"""The role card's Summary box saves a role-intro variant (item 59).

The box used to write only `Experience.summary`, a column no prompt and no rendered
résumé reads. A save now also leaves the text as a reviewed, active
`ExperienceSummaryItem`, and no save loses text the column already held.
"""

from __future__ import annotations

import pytest


@pytest.fixture
def box_app(tmp_path, monkeypatch, _migrated_template_db):
    """Factory-built app on a fresh migrated sqlite DB with one configured user."""
    from tests.conftest import _fresh_migrated_db

    db_file = _fresh_migrated_db(
        tmp_path, monkeypatch, _migrated_template_db, filename="summarybox.sqlite"
    )

    from app import create_app
    from config import Config
    from db.session import init_db

    app = create_app(Config(base_dir=tmp_path))
    (tmp_path / "configs" / "casey.config").write_text("{}", encoding="utf-8")
    assert init_db(db_file) is False
    return app


def _seed_role(summary=None, variants=()):
    """One candidate, one role, and `variants` as (text, is_active, is_pending_review)."""
    from db.models import Candidate, Experience, ExperienceSummaryItem
    from db.session import get_session

    session = get_session()
    try:
        candidate = Candidate(username="casey", name="Casey")
        session.add(candidate)
        session.flush()
        role = Experience(
            candidate_id=candidate.id, company="Acme", start_date="2021-01", summary=summary
        )
        session.add(role)
        session.flush()
        for order, (text, active, pending) in enumerate(variants):
            session.add(
                ExperienceSummaryItem(
                    experience_id=role.id,
                    text=text,
                    display_order=order,
                    is_active=active,
                    is_pending_review=pending,
                    source="imported",
                )
            )
        session.commit()
        return role.id
    finally:
        session.close()


def _variants(client, role_id):
    """Every variant of the role, retired ones included, as (text, active, pending)."""
    body = client.get(f"/api/experiences/{role_id}/summaries?include_inactive=1").get_json()
    return [(v["text"], v["is_active"], v["is_pending_review"]) for v in body["summaries"]]


def _save_box(client, role_id, text):
    response = client.put(f"/api/experiences/{role_id}", json={"summary": text})
    assert response.status_code == 200, response.get_data(as_text=True)
    return response.get_json()


def test_saving_the_box_adds_a_reviewed_variant(box_app):
    client = box_app.test_client()
    role_id = _seed_role()

    body = _save_box(client, role_id, "  Ran the platform group.  ")

    assert _variants(client, role_id) == [("Ran the platform group.", True, False)]
    assert body["summary"] == "Ran the platform group."


def test_the_saved_text_reaches_the_context_the_pipeline_reads(box_app):
    from db.build_context import _experience_summary_groups
    from db.models import Experience
    from db.session import get_session

    client = box_app.test_client()
    role_id = _seed_role()
    _save_box(client, role_id, "Ran the platform group.")

    session = get_session()
    try:
        groups = _experience_summary_groups(session, session.query(Experience).all())
    finally:
        session.close()
    assert "Ran the platform group." in str(groups)


def test_a_second_save_keeps_the_first_text(box_app):
    client = box_app.test_client()
    role_id = _seed_role()

    _save_box(client, role_id, "First wording.")
    _save_box(client, role_id, "Second wording.")

    assert _variants(client, role_id) == [
        ("First wording.", True, False),
        ("Second wording.", True, False),
    ]


@pytest.mark.parametrize("new_text", ["Typed today.", ""])
def test_text_held_only_by_the_legacy_column_is_kept(box_app, new_text):
    """Replacing or clearing the box keeps text an earlier box edit left in the column.

    Whether a person ever reviewed it is not recorded, so it is kept as a variant
    waiting for review: listed on the card, out of the prompt and the résumé.
    """
    client = box_app.test_client()
    role_id = _seed_role(summary="Typed last year.")

    _save_box(client, role_id, new_text)

    expected = [("Typed last year.", True, True)]
    if new_text:
        expected.append((new_text, True, False))
    assert _variants(client, role_id) == expected


def test_saving_text_a_variant_already_holds_adds_no_copy(box_app):
    client = box_app.test_client()
    role_id = _seed_role(variants=[("Same words.", 1, 0)])

    _save_box(client, role_id, "Same words.")

    assert _variants(client, role_id) == [("Same words.", True, False)]


@pytest.mark.parametrize(("active", "pending"), [(1, 1), (0, 0)])
def test_typing_a_pending_or_retired_variant_makes_it_usable(box_app, active, pending):
    client = box_app.test_client()
    role_id = _seed_role(variants=[("Same words.", active, pending)])

    _save_box(client, role_id, "Same words.")

    assert _variants(client, role_id) == [("Same words.", True, False)]


def test_a_save_that_does_not_change_the_text_accepts_nothing(box_app):
    """An import leaves its text in the column and in a pending variant; sending the
    role back unchanged is not a review of it."""
    client = box_app.test_client()
    role_id = _seed_role(summary="Imported.", variants=[("Imported.", 1, 1)])

    _save_box(client, role_id, "Imported.")

    assert _variants(client, role_id) == [("Imported.", True, True)]


def test_clearing_the_box_leaves_the_variants_alone(box_app):
    client = box_app.test_client()
    role_id = _seed_role(summary="Kept.", variants=[("Kept.", 1, 0)])

    assert _save_box(client, role_id, "")["summary"] is None
    assert _variants(client, role_id) == [("Kept.", True, False)]


def test_a_save_of_another_field_touches_no_variant(box_app):
    client = box_app.test_client()
    role_id = _seed_role(summary="Typed last year.")

    assert client.put(f"/api/experiences/{role_id}", json={"company": "Beta"}).status_code == 200
    assert _variants(client, role_id) == []


def test_the_add_experience_dialog_summary_is_a_variant_too(box_app):
    client = box_app.test_client()
    _seed_role()

    created = client.post(
        "/api/users/casey/experiences",
        json={"company": "Beta", "start_date": "2023-01", "summary": "Built the data team."},
    )
    assert created.status_code == 201, created.get_data(as_text=True)
    assert _variants(client, created.get_json()["id"]) == [("Built the data team.", True, False)]
