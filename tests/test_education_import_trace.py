"""Item 105: where a résumé's education goes during an import, stage by stage
(`docs/dev/diagnosis/education-import.md`).

First written as a TRACE of the gap, 2026-12-13: the résumé's education was parsed and was in
the text the extraction call received, the call was told to ignore it and had nowhere to
return it, and no `education` row was written. The import was built the same day
(`feat/education-import-review`), and the two tests that pinned the gap (stages 2 and 3)
were turned around: the call hands education on, and an upload stores it as a row waiting
for review. The config's `education_summary` is the other import path that writes education.

Material: the committed synthetic résumé `evals/fixtures/synthetic/pm-senior/resume.md` only.
No model is called: the call under `extract_experiences_and_skills` is replaced by a fake
that answers with an `education` key next to what the call asks for, which is the most
generous answer a model could give.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

_FIXTURE = (
    Path(__file__).resolve().parent.parent
    / "evals"
    / "fixtures"
    / "synthetic"
    / "pm-senior"
    / "resume.md"
)
_EDUCATION_LINE = "B.A. Economics"

_MODEL_ANSWER: dict[str, Any] = {
    "experiences": [
        {
            "company": "Northwind",
            "start_date": "2020-03",
            "end_date": None,
            "candidate_inferred_title": "Senior Product Manager",
            "bullets": [
                {
                    "text": "Owned a small admin-console refresh end-to-end",
                    "suggested_tags": [],
                }
            ],
        }
    ],
    "skills": ["SQL", "Figma"],
    "education": [{"institution": "State University", "degree": "B.A. Economics", "year": "2017"}],
}


@pytest.fixture
def trace_app(tmp_path, monkeypatch, _migrated_template_db):
    """Factory app on a fresh migrated database, with one profile `alice` and her row."""
    from tests.conftest import _fresh_migrated_db

    db_file = _fresh_migrated_db(
        tmp_path, monkeypatch, _migrated_template_db, filename="education.sqlite"
    )

    from app import create_app
    from config import Config
    from db.models import Candidate
    from db.session import get_session, init_db

    app = create_app(Config(base_dir=tmp_path))
    assert init_db(db_file) is False, "expected the pre-registered copy to skip alembic"
    (tmp_path / "configs" / "alice.config").write_text("{}", encoding="utf-8")
    session = get_session()
    try:
        session.add(Candidate(username="alice", name="Alice"))
        session.commit()
    finally:
        session.close()
    return app


def _row_counts() -> dict[str, int]:
    from sqlalchemy import func, select

    from db.models import Education, Experience, Skill
    from db.session import get_session

    session = get_session()
    try:
        return {
            model.__tablename__: int(
                session.execute(select(func.count()).select_from(model)).scalar() or 0
            )
            for model in (Experience, Skill, Education)
        }
    finally:
        session.close()


def test_stage_1_the_parser_keeps_the_education_section() -> None:
    from parser import parse_resume

    parsed = parse_resume(str(_FIXTURE))

    headings = [section.get("heading") or section.get("title") for section in parsed["sections"]]
    assert "Education" in headings
    assert _EDUCATION_LINE in parsed["text"]


def test_stage_2_the_extraction_is_sent_the_education_and_hands_it_on() -> None:
    """Was the gap's first half (the call was told to ignore education and had no field
    for it). Turned around when the import was built, 2026-12-13."""
    from onboarding import extract_experiences as extraction
    from parser import parse_resume

    # No line tells the model to ignore education, and the response model has a field for it.
    ignore_lines = [
        line
        for line in extraction.EXTRACT_EXPERIENCES_SYSTEM_PROMPT.splitlines()
        if "IGNORE IT" in line
    ]
    assert len(ignore_lines) == 1
    assert "Education" not in ignore_lines[0]
    assert "not education" in ignore_lines[0]
    assert sorted(extraction.ExtractResponse.model_fields) == [
        "education",
        "experiences",
        "skills",
    ]

    sent: dict[str, str] = {}

    def _answer_with_education(_client: object, user_prompt: str, **_kwargs: object) -> Any:
        sent["user_prompt"] = user_prompt
        return _MODEL_ANSWER

    text = parse_resume(str(_FIXTURE))["text"]
    no_client: Any = object()  # never used: the call under it is the fake above
    with patch.object(extraction, "_parse_or_retry", _answer_with_education):
        handed_on = extraction.extract_resume(no_client, text, username="alice")
        two_part = extraction.extract_experiences_and_skills(no_client, text, username="alice")

    assert _EDUCATION_LINE in sent["user_prompt"]
    # The system prompt asks for education, in its own section after the rules; the user
    # prompt's task line is left as it was (measured: see `extract_resume`).
    system_prompt = extraction.EXTRACT_EXPERIENCES_SYSTEM_PROMPT
    assert '- "education"' in system_prompt
    assert system_prompt.index("EDUCATION (the third key):") > system_prompt.index("RULES:")
    assert "'education'" not in sent["user_prompt"]
    assert len(handed_on.experiences) == 1
    assert handed_on.skills == ["SQL", "Figma"]
    # The fake's "year" key is not one the call asks for, so it is not carried.
    assert handed_on.education == [
        {
            "institution": "State University",
            "degree": "B.A. Economics",
            "field": None,
            "start_date": None,
            "end_date": None,
        }
    ]
    # The older entry point keeps its two-part shape.
    assert two_part == (handed_on.experiences, handed_on.skills)


def test_stage_3_an_upload_writes_roles_skills_and_a_pending_education_row(trace_app) -> None:
    """Was the gap's second half (no education row was written). Through the real upload
    route, with a model answer that carries education: the row is stored waiting for
    review, a second upload of the same résumé stores nothing more, and a rejected row
    is not offered again."""
    from db.models import Education
    from db.session import get_session
    from onboarding import extract_experiences as extraction

    def _answer_with_education(*_args: object, **_kwargs: object) -> Any:
        return _MODEL_ANSWER

    client = trace_app.test_client()

    def _upload() -> Any:
        with (
            patch.object(extraction, "_parse_or_retry", _answer_with_education),
            patch("blueprints.corpus.curation._get_client", return_value=object()),
        ):
            return client.post(
                "/api/users/alice/corpus/ingest-resume",
                data={"file": (io.BytesIO(_FIXTURE.read_bytes()), "resume.md")},
                content_type="multipart/form-data",
            )

    def _education_rows() -> list[tuple[str, str | None, int, int, str]]:
        session = get_session()
        try:
            return [
                (row.institution, row.degree, row.is_active, row.is_pending_review, row.source)
                for row in session.query(Education).order_by(Education.id)
            ]
        finally:
            session.close()

    before = _row_counts()
    response = _upload()

    assert response.status_code == 201, response.get_json()
    body = response.get_json()
    assert body["experiences_created"] == 1
    assert body["skills_created"] == 2
    assert body["education_pending"] == 1
    assert body["education_created"] == 0
    assert before == {"experience": 0, "skill": 0, "education": 0}
    assert _row_counts() == {"experience": 1, "skill": 2, "education": 1}
    assert _education_rows() == [("State University", "B.A. Economics", 1, 1, "imported")]

    # The same résumé again: nothing new to review.
    again = _upload()
    assert again.status_code == 201, again.get_json()
    assert again.get_json()["education_pending"] == 0
    assert _row_counts()["education"] == 1

    # Rejected, then uploaded a third time: the row stays rejected and is not offered again.
    session = get_session()
    try:
        row_id = session.query(Education).one().id
    finally:
        session.close()
    assert client.delete(f"/api/education/{row_id}").status_code == 200
    third = _upload()
    assert third.get_json()["education_pending"] == 0
    assert _education_rows() == [("State University", "B.A. Economics", 0, 0, "imported")]


def test_the_config_summary_is_the_import_path_that_does_write_education(
    trace_app, tmp_path
) -> None:
    from db.session import get_session
    from web_infra.provisioning import _get_or_provision_candidate

    configs = tmp_path / "configs"
    (configs / "carol.config").write_text(
        json.dumps(
            {"name": "Carol", "education_summary": "B.A. Economics, State University, 2017"}
        ),
        encoding="utf-8",
    )
    session = get_session()
    try:
        _get_or_provision_candidate(session, "carol", configs_dir=configs)
        session.commit()
    finally:
        session.close()

    assert _row_counts()["education"] == 1
