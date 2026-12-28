"""Item 68: when Step 5 is locked, the server says which of two causes locked it.

`hardening.frozen_composition_doc` answers None both for a composition nobody approved
(the way out is Compose) and for an analysis run on a profile with no active role (the
way out is the Career corpus tab and a new analysis; no save in Compose can unlock it).
`composition_lock_reason` tells the two apart in every answer the page reads.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

import blueprints.analysis as ban
from tests.test_application_routes import (
    _CORPUS_ROLE,
    _analyze_ctx,
    _seed_application,
    _seed_candidate,
    _seed_run,
    _write_context_file,
)
from tests.test_application_routes import app_app as _app_fixture
from tests.test_frozen_composition_staleness import _parse_sse
from tests.ux.seeding import seed_exp_with_bullets

app_app = _app_fixture

_DOC = {"basics": {"summary": "Platform engineer."}, "work": [], "skills": []}
_BLANK_DOC = {"basics": {"name": "Alice"}, "work": [], "skills": []}

# cause -> (what the context holds, the reason the server must give)
_CASES: dict[str, tuple[dict[str, Any], str | None]] = {
    "never_approved": ({"career_corpus": [_CORPUS_ROLE]}, "not_approved"),
    "approved_but_blank": (
        {"career_corpus": [_CORPUS_ROLE], "approved_composition": _BLANK_DOC},
        "not_approved",
    ),
    "no_roles": ({"career_corpus": []}, "empty_corpus"),
    "no_roles_though_approved": (
        {"career_corpus": [], "approved_composition": _DOC},
        "empty_corpus",
    ),
    "approved": ({"career_corpus": [_CORPUS_ROLE], "approved_composition": _DOC}, None),
}


def _seed(app_app: Any, extra: dict[str, Any]) -> tuple[int, str]:
    aid = _seed_application(_seed_candidate())
    rid = _seed_run(aid, iteration=0)
    path = _write_context_file(app_app, "alice", "context_a_iter0.json", _analyze_ctx(rid, **extra))
    return aid, str(path)


@pytest.mark.parametrize("case", sorted(_CASES))
def test_detail_and_compose_answers_give_the_reason(app_app, case):
    extra, reason = _CASES[case]
    aid, path = _seed(app_app, extra)
    client = app_app.app.test_client()

    resume = client.get(f"/api/applications/{aid}").get_json()["resume_state"]
    compose = client.get(
        f"/api/applications/{aid}/composition", query_string={"context_path": path}
    ).get_json()

    for answer in (resume, compose):
        assert answer["composition_lock_reason"] == reason
        # The reason is given exactly when the existing boolean says "not frozen".
        assert answer["has_frozen_composition"] is (reason is None)


@pytest.mark.parametrize("freeze", [False, True])
@pytest.mark.parametrize(
    ("corpus", "reason"), [([_CORPUS_ROLE], "not_approved"), ([], "empty_corpus")]
)
def test_a_compose_save_gives_the_reason(app_app, corpus, reason, freeze):
    """The profile holds nothing to render, so a freeze here writes a blank document."""
    aid, path = _seed(app_app, {"career_corpus": corpus})
    r = app_app.app.test_client().post(
        f"/api/applications/{aid}/composition",
        json={"context_path": path, "pinned": [], "excluded": [], "added": [], "freeze": freeze},
    )
    assert r.status_code == 200
    assert r.get_json()["frozen"] is False
    assert r.get_json()["composition_lock_reason"] == reason


def test_a_save_that_approves_the_composition_gives_no_reason(app_app):
    aid, path = _seed(app_app, {"career_corpus": [_CORPUS_ROLE]})
    r = app_app.app.test_client().post(
        f"/api/applications/{aid}/composition",
        json={
            "context_path": path,
            "pinned": [],
            "excluded": [],
            "added": [],
            "summary_text": "Platform engineer.",
            "freeze": True,
        },
    )
    assert r.get_json()["frozen"] is True
    assert r.get_json()["composition_lock_reason"] is None


@pytest.mark.parametrize("document", ["null", "{not json"])
def test_an_unreadable_context_claims_no_cause(app_app, document):
    """Nothing is known about the corpus then, so the answer must not say it was empty."""
    aid, path = _seed(app_app, {})
    Path(path).write_text(document, encoding="utf-8")
    r = app_app.app.test_client().get(
        f"/api/applications/{aid}/composition", query_string={"context_path": path}
    )
    assert r.status_code == 200
    assert r.get_json()["composition_lock_reason"] is None


@pytest.mark.parametrize("with_role", [False, True])
@pytest.mark.parametrize("route", ["/api/analyze", "/api/analyze/stream"])
def test_both_analyze_routes_give_the_reason(app_app, route, with_role):
    """Before the first visit to Compose, this is the only answer the page holds."""
    cid = _seed_candidate()
    if with_role:
        seed_exp_with_bullets(cid)
    analysis = {"essential_skills": ["Python"], "comparison": {}}
    with (
        patch.object(ban, "analyze", return_value=analysis),
        patch.object(ban, "analyze_streaming", return_value=iter([("done", analysis)])),
        patch.object(ban, "_get_client", return_value=object()),
    ):
        r = app_app.app.test_client().post(
            route, json={"username": "alice", "job_description": "Senior Engineer at Foo"}
        )
        text = r.get_data(as_text=True)
    assert r.status_code == 200, text
    body = dict(_parse_sse(text))["done"] if route.endswith("stream") else json.loads(text)
    assert body["composition_lock_reason"] == ("not_approved" if with_role else "empty_corpus")
