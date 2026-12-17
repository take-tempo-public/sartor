"""Item 105: an education row waiting for review, or one the person rejected, reaches no
prompt, no résumé and no export; accepting it lets it through.

One candidate with three rows is the whole fixture: an accepted row, a row an import left
pending, and a rejected one (retired, flag cleared). Each reader of the `education` table
named in `docs/dev/blast-radius/education-import-review.md` is asked what it sees.
"""

from __future__ import annotations

from typing import Any

import pytest

_ACCEPTED = "Accepted University"
_PENDING = "Pending Institute"
_REJECTED = "Rejected College"
_ALL = (_ACCEPTED, _PENDING, _REJECTED)


@pytest.fixture
def review_app(tmp_path, monkeypatch, _migrated_template_db):
    """Factory app on a fresh migrated database: profile `casey` with the three rows."""
    from tests.conftest import _fresh_migrated_db

    db_file = _fresh_migrated_db(
        tmp_path, monkeypatch, _migrated_template_db, filename="edu_review.sqlite"
    )

    from app import create_app
    from config import Config
    from db.models import Candidate, Education
    from db.session import get_session, init_db

    app = create_app(Config(base_dir=tmp_path))
    assert init_db(db_file) is False, "expected the pre-registered copy to skip alembic"
    (tmp_path / "configs" / "casey.config").write_text("{}", encoding="utf-8")
    session = get_session()
    try:
        candidate = Candidate(username="casey", name="Casey")
        session.add(candidate)
        session.flush()
        session.add_all(
            [
                Education(
                    candidate_id=candidate.id, institution=_ACCEPTED, degree="B.S.", display_order=0
                ),
                Education(
                    candidate_id=candidate.id,
                    institution=_PENDING,
                    degree="M.S.",
                    display_order=1,
                    is_pending_review=1,
                    source="imported",
                ),
                Education(
                    candidate_id=candidate.id,
                    institution=_REJECTED,
                    degree="Ph.D.",
                    display_order=2,
                    is_active=0,
                    is_pending_review=0,
                    source="imported",
                ),
            ]
        )
        session.commit()
    finally:
        session.close()
    return app


def _ids() -> dict[str, int]:
    from db.models import Education
    from db.session import get_session

    session = get_session()
    try:
        return {row.institution: row.id for row in session.query(Education)}
    finally:
        session.close()


def _present(haystack: Any) -> list[str]:
    text = haystack if isinstance(haystack, str) else repr(haystack)
    return [name for name in _ALL if name in text]


# --- readers -----------------------------------------------------------------------------


def test_the_prompt_context_holds_the_accepted_row_only(review_app) -> None:
    from db.build_context import build_context_set_from_db
    from db.session import get_session

    session = get_session()
    try:
        context, _application, _run = build_context_set_from_db(
            session, candidate_username="casey", jd_text="A job.", run_id="edu-review-1"
        )
        session.rollback()
    finally:
        session.close()

    assert _present(context["resume"]["text"]) == [_ACCEPTED]
    assert _present(context["candidate"]) == [_ACCEPTED]
    assert _present(context) == [_ACCEPTED]


def test_the_rendered_resume_holds_the_accepted_row_only(review_app) -> None:
    from corpus_to_json_resume import _collect_education
    from db.models import Candidate
    from db.session import get_session

    session = get_session()
    try:
        candidate_id = session.query(Candidate).filter_by(username="casey").one().id
        education = _collect_education(session, candidate_id)
    finally:
        session.close()

    assert [entry["institution"] for entry in education] == [_ACCEPTED]


def test_the_seed_export_leaves_the_pending_row_out(review_app) -> None:
    from db.session import get_session
    from scripts.export_corpus_seed import export_seed

    session = get_session()
    try:
        seed = export_seed(session, candidate_username="casey")
    finally:
        session.close()

    # The rejected row exports as any retired row does; the unreviewed one is not corpus content.
    assert [(e["institution"], e["is_active"]) for e in seed["educations"]] == [
        (_ACCEPTED, True),
        (_REJECTED, False),
    ]


# --- routes ------------------------------------------------------------------------------


def test_the_list_leaves_pending_rows_out_unless_asked(review_app) -> None:
    client = review_app.test_client()

    default = client.get("/api/users/casey/education").get_json()["education"]
    assert [e["institution"] for e in default] == [_ACCEPTED]

    asked = client.get("/api/users/casey/education?include_pending=1").get_json()["education"]
    assert [(e["institution"], e["is_pending_review"], e["source"]) for e in asked] == [
        (_ACCEPTED, False, "manual"),
        (_PENDING, True, "imported"),
    ]


def test_accepting_a_pending_row_lets_it_through(review_app) -> None:
    from corpus_to_json_resume import _collect_education
    from db.models import Candidate
    from db.session import get_session

    client = review_app.test_client()
    response = client.put(f"/api/education/{_ids()[_PENDING]}", json={"is_pending_review": False})
    assert response.status_code == 200
    assert response.get_json()["is_pending_review"] is False

    session = get_session()
    try:
        candidate_id = session.query(Candidate).filter_by(username="casey").one().id
        rendered = [e["institution"] for e in _collect_education(session, candidate_id)]
    finally:
        session.close()
    assert rendered == [_ACCEPTED, _PENDING]
    listed = client.get("/api/users/casey/education").get_json()["education"]
    assert [e["institution"] for e in listed] == [_ACCEPTED, _PENDING]


def test_rejecting_a_pending_row_retires_it_and_keeps_the_row(review_app) -> None:
    from db.models import Education
    from db.session import get_session

    client = review_app.test_client()
    pending_id = _ids()[_PENDING]
    assert client.delete(f"/api/education/{pending_id}").status_code == 200

    session = get_session()
    try:
        row = session.query(Education).filter_by(id=pending_id).one()
        assert (row.is_active, row.is_pending_review, row.source) == (0, 0, "imported")
    finally:
        session.close()
    asked = client.get("/api/users/casey/education?include_pending=1").get_json()["education"]
    assert [e["institution"] for e in asked] == [_ACCEPTED]


def test_a_client_cannot_set_the_source(review_app) -> None:
    client = review_app.test_client()
    response = client.put(f"/api/education/{_ids()[_ACCEPTED]}", json={"source": "imported"})
    assert response.status_code == 200
    assert response.get_json()["source"] == "manual"


def test_a_row_added_in_the_editor_is_accepted_and_manual(review_app) -> None:
    client = review_app.test_client()
    response = client.post("/api/users/casey/education", json={"institution": "Typed School"})
    assert response.status_code == 201
    body = response.get_json()
    assert (body["is_pending_review"], body["source"]) == (False, "manual")


# --- the extraction's cleaning step ------------------------------------------------------


def test_extracted_education_is_cleaned_and_deduplicated() -> None:
    from onboarding.extract_experiences import _normalize_education_list

    raw = [
        {
            "institution": "  Lakeview College ",
            "degree": "B.S.",
            "field": "Biology",
            "start_date": "2008-09",
            "end_date": "2012",
        },
        {"institution": "lakeview college", "degree": "b.s.", "field": "biology"},  # a repeat
        {"institution": "", "degree": "M.A."},  # no school: dropped
        {"degree": "Ph.D."},  # no school: dropped
        "State University",  # not an object: dropped
        {"institution": "Night School", "degree": "", "end_date": "Spring 2019", "year": "2019"},
    ]

    assert _normalize_education_list(raw) == [
        {
            "institution": "Lakeview College",
            "degree": "B.S.",
            "field": "Biology",
            "start_date": "2008-09",
            "end_date": "2012",
        },
        # A date that is not YYYY or YYYY-MM is dropped; the entry is kept.
        {
            "institution": "Night School",
            "degree": None,
            "field": None,
            "start_date": None,
            "end_date": None,
        },
    ]
    assert _normalize_education_list(None) == []
    assert _normalize_education_list({"institution": "X"}) == []


def test_a_year_sent_as_a_number_is_kept() -> None:
    """Found by review: a model can answer `"end_date": 2012` (a number, not a string),
    and the cleaning step dropped it without a word."""
    from onboarding.extract_experiences import _normalize_education_list

    cleaned = _normalize_education_list(
        [{"institution": "Lakeview College", "start_date": 2008, "end_date": 2012}]
    )
    assert [(e["start_date"], e["end_date"]) for e in cleaned] == [("2008", "2012")]
    # A boolean is an int in Python; it is not a year.
    assert (
        _normalize_education_list([{"institution": "X", "end_date": True}])[0]["end_date"] is None
    )


def test_an_answer_without_education_still_parses() -> None:
    """An older reply (two keys) yields roles and skills and an empty education list."""
    from unittest.mock import patch

    from onboarding import extract_experiences as extraction

    no_client: Any = object()
    with patch.object(
        extraction, "_parse_or_retry", lambda *_a, **_k: {"experiences": [], "skills": ["SQL"]}
    ):
        result = extraction.extract_resume(no_client, "some text")

    assert result == ([], ["SQL"], [])


def test_the_import_dry_run_counts_and_writes_nothing(review_app) -> None:
    from db.models import Candidate, Education
    from db.session import get_session
    from onboarding.corpus_import import ImportReport, _insert_pending_education

    session = get_session()
    try:
        candidate_id = session.query(Candidate).filter_by(username="casey").one().id
        before = session.query(Education).count()
        report = ImportReport()
        _insert_pending_education(
            [
                {
                    "institution": "New School",
                    "degree": None,
                    "field": None,
                    "start_date": None,
                    "end_date": None,
                }
            ],
            candidate_id,
            session=session,
            dry_run=True,
            report=report,
        )
        session.flush()
        assert report.education_pending == 1
        assert session.query(Education).count() == before
    finally:
        session.rollback()
        session.close()
