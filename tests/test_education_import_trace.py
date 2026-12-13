"""Item 105: where a résumé's education goes during an import, stage by stage
(`docs/dev/diagnosis/education-import.md`).

A TRACE, not a specification. It pins what each stage was seen to do on 2026-12-13, so the
finding can be re-checked: the résumé's education is parsed and is in the text the extraction
call receives, the call is told to ignore it and has nowhere to return it, and no `education`
row is written. The one import path that does write education is the config's
`education_summary`.

When education import is built, the two tests marked "the gap" below are the ones to turn
around.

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


def test_stage_2_the_extraction_is_sent_the_education_and_hands_none_of_it_on() -> None:
    """The gap, first half: the call's own instructions and its return shape."""
    from onboarding import extract_experiences as extraction
    from parser import parse_resume

    # The call is told to leave education alone, and its response model has no field for it.
    told_to_ignore = [
        line
        for line in extraction.EXTRACT_EXPERIENCES_SYSTEM_PROMPT.splitlines()
        if "Education" in line
    ]
    assert len(told_to_ignore) == 1
    assert "IGNORE IT" in told_to_ignore[0]
    assert sorted(extraction.ExtractResponse.model_fields) == ["experiences", "skills"]

    sent: dict[str, str] = {}

    def _answer_with_education(_client: object, user_prompt: str, **_kwargs: object) -> Any:
        sent["user_prompt"] = user_prompt
        return _MODEL_ANSWER

    text = parse_resume(str(_FIXTURE))["text"]
    no_client: Any = object()  # never used: the call under it is the fake above
    with patch.object(extraction, "_parse_or_retry", _answer_with_education):
        handed_on = extraction.extract_experiences_and_skills(no_client, text, username="alice")

    assert _EDUCATION_LINE in sent["user_prompt"]
    experiences, skills = handed_on
    assert len(experiences) == 1
    assert skills == ["SQL", "Figma"]


def test_stage_3_an_upload_writes_roles_and_skills_and_no_education_row(trace_app) -> None:
    """The gap, second half: through the real upload route, with a model answer that
    carries education."""
    from onboarding import extract_experiences as extraction

    def _answer_with_education(*_args: object, **_kwargs: object) -> Any:
        return _MODEL_ANSWER

    before = _row_counts()
    with (
        patch.object(extraction, "_parse_or_retry", _answer_with_education),
        patch("blueprints.corpus.curation._get_client", return_value=object()),
    ):
        response = trace_app.test_client().post(
            "/api/users/alice/corpus/ingest-resume",
            data={"file": (io.BytesIO(_FIXTURE.read_bytes()), "resume.md")},
            content_type="multipart/form-data",
        )

    assert response.status_code == 201, response.get_json()
    body = response.get_json()
    assert body["experiences_created"] == 1
    assert body["skills_created"] == 2
    # The route's answer has no word about education, in either direction.
    assert not [key for key in body if "education" in key.lower()]
    assert before == {"experience": 0, "skill": 0, "education": 0}
    assert _row_counts() == {"experience": 1, "skill": 2, "education": 0}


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
