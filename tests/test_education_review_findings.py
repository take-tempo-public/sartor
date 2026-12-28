"""Item 236: PR #264's review findings (`docs/dev/blast-radius/education-import-review.md`,
Deferred 6), on the education routes and the import.

All four are fixed and pinned here: `update_education` refuses flag changes the page does not
offer and reads `"false"` as false; the import report counts pending education apart from
accepted; an institution name is capped at 200 characters; and a school already inside a
seeded Settings summary is not offered again.
Consumers: `docs/dev/blast-radius/run-loop-2026-12-18.md`.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from tests._controls import control

_TYPED = "Typed University"
_PENDING = "Pending Institute"
_REJECTED = "Rejected College"


@pytest.fixture
def findings_app(tmp_path, monkeypatch, _migrated_template_db):
    """Factory app on a fresh migrated database: profile `dana` with a typed, a pending and a rejected row."""
    from tests.conftest import _fresh_migrated_db

    db_file = _fresh_migrated_db(
        tmp_path, monkeypatch, _migrated_template_db, filename="edu_findings.sqlite"
    )

    from app import create_app
    from config import Config
    from db.models import Candidate, Education
    from db.session import get_session, init_db

    app = create_app(Config(base_dir=tmp_path))
    assert init_db(db_file) is False, "expected the pre-registered copy to skip alembic"
    (tmp_path / "configs" / "dana.config").write_text("{}", encoding="utf-8")
    session = get_session()
    try:
        candidate = Candidate(username="dana", name="Dana")
        session.add(candidate)
        session.flush()
        session.add_all(
            [
                Education(candidate_id=candidate.id, institution=_TYPED, display_order=0),
                Education(
                    candidate_id=candidate.id,
                    institution=_PENDING,
                    display_order=1,
                    is_pending_review=1,
                    source="imported",
                ),
                Education(
                    candidate_id=candidate.id,
                    institution=_REJECTED,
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


def _rows() -> dict[str, tuple[int, int]]:
    from db.models import Education
    from db.session import get_session

    session = get_session()
    try:
        return {
            row.institution: (row.is_active, row.is_pending_review)
            for row in session.query(Education)
        }
    finally:
        session.close()


def _id(institution: str) -> int:
    from db.models import Education
    from db.session import get_session

    session = get_session()
    try:
        return session.query(Education).filter_by(institution=institution).one().id
    finally:
        session.close()


def _candidate_id(name: str = "dana") -> int:
    from db.models import Candidate
    from db.session import get_session

    session = get_session()
    try:
        return session.query(Candidate).filter_by(username=name).one().id
    finally:
        session.close()


# --- finding 2: update_education's flags ---------------------------------------------------


def test_update_refuses_to_reactivate_a_rejected_row(findings_app) -> None:
    client = findings_app.test_client()
    response = client.put(f"/api/education/{_id(_REJECTED)}", json={"is_active": True})
    assert response.status_code == 400, response.get_json()
    assert _rows()[_REJECTED] == (0, 0)


def test_update_refuses_to_set_a_typed_row_pending(findings_app) -> None:
    client = findings_app.test_client()
    response = client.put(f"/api/education/{_id(_TYPED)}", json={"is_pending_review": True})
    assert response.status_code == 400, response.get_json()
    assert _rows()[_TYPED] == (1, 0)


def test_update_refuses_to_retire_through_put(findings_app) -> None:
    """Retire is DELETE, which also clears the review flag; PUT is not a second way in."""
    client = findings_app.test_client()
    response = client.put(f"/api/education/{_id(_PENDING)}", json={"is_active": False})
    assert response.status_code == 400, response.get_json()
    assert _rows()[_PENDING] == (1, 1)


def test_update_reads_the_string_false_as_false(findings_app) -> None:
    client = findings_app.test_client()
    response = client.put(f"/api/education/{_id(_PENDING)}", json={"is_pending_review": "false"})
    assert response.status_code == 200, response.get_json()
    assert _rows()[_PENDING] == (1, 0)


def test_update_refuses_a_flag_that_is_not_a_boolean(findings_app) -> None:
    client = findings_app.test_client()
    response = client.put(f"/api/education/{_id(_PENDING)}", json={"is_pending_review": "nope"})
    assert response.status_code == 400, response.get_json()
    assert _rows()[_PENDING] == (1, 1)


def test_update_allows_an_unchanged_flag(findings_app) -> None:
    client = findings_app.test_client()
    response = client.put(
        f"/api/education/{_id(_TYPED)}", json={"is_active": "true", "is_pending_review": 0}
    )
    assert response.status_code == 200, response.get_json()
    assert _rows()[_TYPED] == (1, 0)


# --- finding 4: institution name cap ------------------------------------------------------


def test_create_refuses_an_institution_over_200_characters(findings_app) -> None:
    client = findings_app.test_client()
    response = client.post("/api/users/dana/education", json={"institution": "U" * 201})
    assert response.status_code == 400, response.get_json()
    assert "200" in response.get_json()["error"]
    ok = client.post("/api/users/dana/education", json={"institution": "U" * 200})
    assert ok.status_code == 201, ok.get_json()


def test_update_refuses_a_new_institution_over_200_characters(findings_app) -> None:
    client = findings_app.test_client()
    response = client.put(f"/api/education/{_id(_TYPED)}", json={"institution": "U" * 201})
    assert response.status_code == 400, response.get_json()
    assert "200" in response.get_json()["error"]
    assert _TYPED in _rows()


def test_update_keeps_an_existing_long_name_when_other_fields_change(findings_app) -> None:
    """The Edit form always sends `institution`; a seeded summary row longer than the cap
    must still take a degree edit when its name is sent back unchanged."""
    from db.models import Education
    from db.session import get_session

    long_name = ("BSc Computer Science, " * 12).strip()
    session = get_session()
    try:
        session.add(Education(candidate_id=_candidate_id(), institution=long_name, display_order=3))
        session.commit()
    finally:
        session.close()
    client = findings_app.test_client()
    response = client.put(
        f"/api/education/{_id(long_name)}", json={"institution": long_name, "degree": "BSc"}
    )
    assert response.status_code == 200, response.get_json()


def test_resume_import_does_not_store_an_institution_over_200_characters(findings_app) -> None:
    from db.session import get_session
    from onboarding.corpus_import import ImportReport, _insert_pending_education

    report = ImportReport()
    session = get_session()
    try:
        _insert_pending_education(
            [
                {
                    "institution": "X" * 201,
                    "degree": None,
                    "field": None,
                    "start_date": None,
                    "end_date": None,
                },
                {
                    "institution": "Short College",
                    "degree": None,
                    "field": None,
                    "start_date": None,
                    "end_date": None,
                },
            ],
            _candidate_id(),
            session=session,
            dry_run=False,
            report=report,
        )
        session.commit()
    finally:
        session.close()
    assert "X" * 201 not in _rows()
    assert "Short College" in _rows()
    assert report.education_pending == 1
    assert any("200" in error for error in report.errors)


# --- finding 3: accepted and pending counted apart ----------------------------------------


def test_report_counts_pending_education_apart_from_accepted(findings_app) -> None:
    from db.session import get_session
    from onboarding.corpus_import import ImportReport, _format_report, _insert_pending_education

    report = ImportReport()
    session = get_session()
    try:
        _insert_pending_education(
            [
                {
                    "institution": "New School",
                    "degree": "MA",
                    "field": None,
                    "start_date": None,
                    "end_date": None,
                }
            ],
            _candidate_id(),
            session=session,
            dry_run=False,
            report=report,
        )
        session.rollback()
    finally:
        session.close()
    assert report.education_pending == 1
    assert report.education_created == 0

    merged = ImportReport(education_created=2)
    merged.merge(report)
    assert (merged.education_created, merged.education_pending) == (2, 1)
    assert "pending=  1" in _format_report(merged, dry_run=False)


def test_ingest_answer_carries_education_pending(findings_app) -> None:
    """The upload route's answer names the pending count the page's message reads."""
    import io
    from unittest.mock import patch

    from onboarding import extract_experiences as extraction

    answer: dict[str, Any] = {
        "experiences": [
            {
                "company": "Northwind",
                "start_date": "2020-03",
                "end_date": None,
                "candidate_inferred_title": "Analyst",
                "bullets": [{"text": "Built a report", "suggested_tags": []}],
            }
        ],
        "skills": [],
        "education": [{"institution": "Lake College", "degree": "B.A."}],
    }
    client = findings_app.test_client()
    with (
        patch.object(extraction, "_parse_or_retry", lambda *_a, **_k: answer),
        patch("blueprints.corpus.curation._get_client", return_value=object()),
    ):
        response = client.post(
            "/api/users/dana/corpus/ingest-resume",
            data={"file": (io.BytesIO(b"Analyst at Northwind 2020-03\nLake College B.A."), "r.md")},
            content_type="multipart/form-data",
        )
    body = response.get_json()
    assert response.status_code == 201, json.dumps(body)
    assert body["education_pending"] == 1
    assert body["education_created"] == 0


# --- finding 1: a school already inside the seeded Settings summary -----------------------


def _entry(institution: str, degree: str | None = None) -> dict[str, Any]:
    return {
        "institution": institution,
        "degree": degree,
        "field": None,
        "start_date": None,
        "end_date": None,
    }


def _import_after_seeding(tmp_path, summary: str, entries: list[Any], *, retire: bool = False):
    """Seed dana's Settings summary the way the app does, import `entries`, return the report."""
    from db.models import Education
    from db.session import get_session
    from onboarding.corpus_import import (
        ImportReport,
        _insert_pending_education,
        import_candidate_from_config,
    )

    configs = tmp_path / "seed_configs"
    configs.mkdir()
    (configs / "dana.config").write_text(
        json.dumps({"name": "Dana", "education_summary": summary}), encoding="utf-8"
    )
    session = get_session()
    try:
        seeded = import_candidate_from_config("dana", session, configs_dir=configs)
        control(seeded.education_created == 1, f"the summary row was not seeded: {seeded}")
        if retire:
            session.query(Education).filter_by(institution=summary).one().is_active = 0
        session.commit()
        report = ImportReport()
        _insert_pending_education(
            entries, _candidate_id(), session=session, dry_run=False, report=report
        )
        session.commit()
    finally:
        session.close()
    control(not report.errors, f"the import call reported errors: {report.errors}")
    return report


def test_seeded_summary_school_is_not_offered_again(tmp_path, findings_app) -> None:
    report = _import_after_seeding(
        tmp_path,
        "B.A. Economics, Lake College, 2015",
        [_entry("Lake College", "B.A. Economics")],
    )
    # The invariant: the school is already in the seeded row, so it is skipped, not offered.
    assert report.education_skipped == 1
    assert report.education_pending == 0
    assert "Lake College" not in _rows()


def test_every_school_in_the_seeded_summary_is_skipped_whatever_its_case(
    tmp_path, findings_app
) -> None:
    report = _import_after_seeding(
        tmp_path,
        "B.A. Economics, Lake College; M.Sc. Statistics, Ridge University",
        [_entry("LAKE COLLEGE"), _entry("ridge university", "MSc"), _entry("Harbour School")],
    )
    assert (report.education_skipped, report.education_pending) == (2, 1)
    assert _rows()["Harbour School"] == (1, 1)


def test_a_name_inside_a_row_that_is_not_the_seeded_summary_is_still_offered(
    tmp_path, findings_app
) -> None:
    """`Typed` is inside the typed row `Typed University`; only the seeded row matches by part."""
    report = _import_after_seeding(
        tmp_path, "B.A. Economics, Lake College, 2015", [_entry("Typed")]
    )
    assert (report.education_skipped, report.education_pending) == (0, 1)
    assert _rows()["Typed"] == (1, 1)


def test_a_retired_seeded_summary_no_longer_hides_its_schools(tmp_path, findings_app) -> None:
    """Retiring the one-line summary and importing a résumé must not leave the school in neither."""
    report = _import_after_seeding(
        tmp_path,
        "B.A. Economics, Lake College, 2015",
        [_entry("Lake College", "B.A. Economics")],
        retire=True,
    )
    assert (report.education_skipped, report.education_pending) == (0, 1)
    assert _rows()["Lake College"] == (1, 1)
