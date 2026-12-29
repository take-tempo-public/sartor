"""Tests for the users/config seam routes (Sprint 8.3g, blueprints/users.py).

list_users + create_user had no dedicated unit coverage before the seam move
(create_user was only ever exercised indirectly via the wizard). These pin the two
routes on the factory app — in particular create_user's `RESUMES_DIR` write, which
the move swapped from a module global to `current_app.config["RESUMES_DIR"]` and is
the one moved line that was otherwise untested.

Factory-built (`create_app(Config(base_dir=tmp_path))`): no module-global
monkeypatching, every path under tmp_path.
"""

from __future__ import annotations

import hashlib
import json
import types

import pytest


@pytest.fixture
def users_app(tmp_path, monkeypatch, _migrated_template_db):
    """Factory app whose Config points every path under tmp_path, on a fresh temp database.

    The database is redirected too since item 133's leftovers check: `POST /api/users` now
    looks for a `candidate` row of the wanted name. Without the redirect that lookup ran
    against whichever database the process last used, and `init_db()` ran against the
    checkout's own database file (`docs/dev/diagnosis/profile-delete-uncovered.md`, O-7).
    """
    from app import create_app
    from config import Config
    from tests.conftest import _fresh_migrated_db

    _fresh_migrated_db(tmp_path, monkeypatch, _migrated_template_db, filename="users.sqlite")
    cfg = Config(base_dir=tmp_path)  # ensure_dirs() makes configs/resumes/output
    return types.SimpleNamespace(
        app=create_app(cfg),
        configs_dir=cfg.configs_dir,
        resumes_dir=cfg.resumes_dir,
    )


class TestListUsers:
    def test_empty_returns_empty_list(self, users_app):
        client = users_app.app.test_client()
        r = client.get("/api/users")
        assert r.status_code == 200
        assert r.get_json() == []

    def test_lists_config_stems(self, users_app):
        (users_app.configs_dir / "alice.config").write_text("{}", encoding="utf-8")
        (users_app.configs_dir / "bob.config").write_text("{}", encoding="utf-8")
        client = users_app.app.test_client()
        r = client.get("/api/users")
        assert r.status_code == 200
        assert sorted(r.get_json()) == ["alice", "bob"]


class TestCreateUser:
    def test_happy_path_writes_config_and_resumes_dir(self, users_app):
        client = users_app.app.test_client()
        r = client.post("/api/users", json={"username": "bob", "name": "Bob"})
        assert r.status_code == 200
        body = r.get_json()
        assert body["username"] == "bob"
        assert body["config"]["name"] == "Bob"
        # The config file lands inside the injected CONFIGS_DIR …
        assert (users_app.configs_dir / "bob.config").exists()
        # … and the per-user resumes dir is created under the injected RESUMES_DIR
        # (this is the line the seam move swapped to current_app.config).
        assert (users_app.resumes_dir / "bob").is_dir()

    def test_missing_username_returns_400(self, users_app):
        client = users_app.app.test_client()
        r = client.post("/api/users", json={"name": "Nobody"})
        assert r.status_code == 400
        assert "error" in r.get_json()

    def test_traversal_username_sanitized_and_contained(self, users_app):
        # secure_filename flattens "../../evil" → "evil"; the config + resumes
        # dir land inside the injected dirs, never in a parent directory.
        client = users_app.app.test_client()
        r = client.post("/api/users", json={"username": "../../evil"})
        assert r.status_code == 200
        assert r.get_json()["username"] == "evil"
        assert (users_app.configs_dir / "evil.config").exists()
        assert not (users_app.configs_dir.parent / "evil.config").exists()

    @pytest.mark.parametrize(
        "name", ["example", "testuser", "bundled", "Example", "TESTUSER", "Bundled"]
    )
    def test_a_reserved_name_is_refused_in_any_letter_case(self, users_app, name):
        """The sample profiles' names and the shipped templates' folder name belong to the
        app (item 133). Nothing is written for them."""
        client = users_app.app.test_client()
        r = client.post("/api/users", json={"username": name, "name": "Someone"})
        assert r.status_code == 400, r.get_json()
        assert "reserved" in r.get_json()["error"]
        assert list(users_app.configs_dir.iterdir()) == []
        assert list(users_app.resumes_dir.iterdir()) == []

    def test_a_reserved_name_does_not_overwrite_the_sample_config(self, users_app):
        sample = users_app.configs_dir / "example.config"
        sample.write_text('{"name": "Sample Person", "skills": ["kept"]}', encoding="utf-8")
        r = users_app.app.test_client().post("/api/users", json={"username": "example"})
        assert r.status_code == 400
        assert json.loads(sample.read_text(encoding="utf-8"))["skills"] == ["kept"]

    def test_a_name_that_only_contains_a_reserved_name_is_allowed(self, users_app):
        r = users_app.app.test_client().post("/api/users", json={"username": "example2"})
        assert r.status_code == 200, r.get_json()

    @pytest.mark.parametrize("name", ["alice", "Alice", "ALICE"])
    def test_an_existing_name_is_refused_and_its_config_kept(self, users_app, name):
        """Creating a name that is taken used to rewrite that profile's config with blanks.
        Letter case does not make a new name: on a case-insensitive filesystem `Alice.config`
        is `alice.config`."""
        existing = users_app.configs_dir / "alice.config"
        existing.write_text('{"name": "Alice A.", "skills": ["kept"]}', encoding="utf-8")
        r = users_app.app.test_client().post("/api/users", json={"username": name, "name": "X"})
        assert r.status_code == 409, r.get_json()
        assert "already" in r.get_json()["error"]
        assert [p.name for p in users_app.configs_dir.iterdir()] == ["alice.config"]
        assert json.loads(existing.read_text(encoding="utf-8")) == {
            "name": "Alice A.",
            "skills": ["kept"],
        }


# ---------------------------------------------------------------------------
# GET /api/candidates/roster (Wave 2 recruiter tier — UX review F-08 / F-17)
# ---------------------------------------------------------------------------


@pytest.fixture
def roster_app(tmp_path, monkeypatch, _migrated_template_db):
    """Factory app wired to a fresh sqlite DB — candidate_roster reads Candidate
    + Application rows, so (unlike ``users_app`` above) this fixture also points
    ``db.session`` at a temp DB, mirroring ``test_application_routes.py``'s
    ``app_app`` fixture.

    PX-44 rollout (`test/fixture-scoping-rollout`): DB seeded via
    `_fresh_migrated_db` instead of a per-test alembic run.
    """
    from app import create_app
    from config import Config
    from db.session import init_db
    from tests.conftest import _fresh_migrated_db

    db_file = _fresh_migrated_db(
        tmp_path, monkeypatch, _migrated_template_db, filename="roster.sqlite"
    )

    cfg = Config(base_dir=tmp_path)
    app = create_app(cfg)
    assert init_db(db_file) is False, "expected the pre-registered copy to skip alembic"

    return types.SimpleNamespace(app=app, configs_dir=cfg.configs_dir)


def _write_roster_config(configs_dir, username, name=None):
    payload = {"name": name} if name else {}
    (configs_dir / f"{username}.config").write_text(json.dumps(payload), encoding="utf-8")


def _seed_roster_candidate(username, name=None):
    from db.models import Candidate
    from db.session import get_session

    s = get_session()
    try:
        c = Candidate(username=username, name=name or username.title())
        s.add(c)
        s.commit()
        return c.id
    finally:
        s.close()


def _seed_roster_application(
    candidate_id, title="Role", company="Co", status="draft", jd_text="jd"
):
    from db.models import Application
    from db.session import get_session

    s = get_session()
    try:
        a = Application(
            candidate_id=candidate_id,
            title=title,
            company=company,
            jd_text=jd_text,
            status=status,
            jd_fingerprint=hashlib.sha256(jd_text.encode()).hexdigest()[:16],
        )
        s.add(a)
        s.commit()
        return a.id
    finally:
        s.close()


def _set_application_column(application_id, **cols):
    """Bypass the ORM (and its onupdate default) via a raw UPDATE — used to pin
    updated_at / is_active deterministically for ordering + filter assertions."""
    from sqlalchemy import text

    from db.session import get_session

    s = get_session()
    try:
        set_clause = ", ".join(f"{k} = :{k}" for k in cols)
        # set_clause is built from **cols keyword names (test-internal callers
        # only, never request input) — not a user-controlled SQL-injection path.
        s.execute(
            text(f"UPDATE application SET {set_clause} WHERE id = :id"),  # noqa: S608
            {**cols, "id": application_id},
        )
        s.commit()
    finally:
        s.close()


def _seed_roster_proposals(application_id, run_decisions):
    """Give an application one run per entry, each with a proposal per listed decision."""
    from db.models import Application, ApplicationRun, Bullet, Experience, ProposalReview
    from db.session import get_session

    s = get_session()
    try:
        app_row = s.query(Application).filter_by(id=application_id).one()
        exp = Experience(
            candidate_id=app_row.candidate_id, company="X", start_date="2020-01", display_order=0
        )
        s.add(exp)
        s.flush()
        bullet = Bullet(
            experience_id=exp.id, text="bullet", display_order=0, source="manual", has_outcome=0
        )
        s.add(bullet)
        s.flush()
        for iteration, decisions in enumerate(run_decisions):
            run = ApplicationRun(
                application_id=application_id,
                iteration=iteration,
                run_id=f"run-{application_id}-{iteration}",
                prompt_version="2026-05-12.1",
                corpus_snapshot_json="{}",
            )
            s.add(run)
            s.flush()
            for decision in decisions:
                s.add(
                    ProposalReview(
                        application_run_id=run.id,
                        bullet_id=bullet.id,
                        original_text="proposed text",
                        decision=decision,
                    )
                )
        s.commit()
    finally:
        s.close()


_ALL_STATUS_COUNTS_ZERO = {
    "draft": 0,
    "interview": 0,
    "rejected": 0,
    "submitted": 0,
    "withdrawn": 0,
}


class TestCandidateRoster:
    def test_empty_when_no_users(self, roster_app):
        client = roster_app.app.test_client()
        r = client.get("/api/candidates/roster")
        assert r.status_code == 200
        assert r.get_json() == {"candidates": [], "applications": []}

    def test_candidate_with_no_corpus_row(self, roster_app):
        # A config-only candidate (never onboarded) still shows in the roster.
        _write_roster_config(roster_app.configs_dir, "alice", name="Alice A.")
        client = roster_app.app.test_client()
        body = client.get("/api/candidates/roster").get_json()
        assert len(body["candidates"]) == 1
        c = body["candidates"][0]
        assert c["username"] == "alice"
        assert c["name"] == "Alice A."
        assert c["has_corpus"] is False
        assert c["total_applications"] == 0
        assert c["latest_application"] is None
        assert c["status_counts"] == _ALL_STATUS_COUNTS_ZERO
        assert body["applications"] == []

    def test_status_counts_and_latest_application(self, roster_app):
        _write_roster_config(roster_app.configs_dir, "alice", name="Alice A.")
        cid = _seed_roster_candidate("alice", name="Alice A.")
        _seed_roster_application(
            cid, title="Old Role", company="OldCo", status="draft", jd_text="jd1"
        )
        newer_id = _seed_roster_application(
            cid, title="New Role", company="NewCo", status="submitted", jd_text="jd2"
        )
        # Pin the newer row's updated_at unambiguously ahead so "latest" is
        # deterministic regardless of same-second insert timing.
        _set_application_column(newer_id, updated_at="2030-01-01T00:00:00Z")

        client = roster_app.app.test_client()
        body = client.get("/api/candidates/roster").get_json()
        assert len(body["candidates"]) == 1
        c = body["candidates"][0]
        assert c["has_corpus"] is True
        assert c["total_applications"] == 2
        assert c["status_counts"]["draft"] == 1
        assert c["status_counts"]["submitted"] == 1
        assert c["latest_application"]["title"] == "New Role"
        assert c["latest_application"]["company"] == "NewCo"
        assert c["latest_application"]["status"] == "submitted"

        assert {a["title"] for a in body["applications"]} == {"Old Role", "New Role"}
        for a in body["applications"]:
            assert a["candidate_username"] == "alice"
            assert a["candidate_name"] == "Alice A."

    def test_retired_applications_excluded(self, roster_app):
        _write_roster_config(roster_app.configs_dir, "alice")
        cid = _seed_roster_candidate("alice")
        aid = _seed_roster_application(cid, status="rejected")
        _set_application_column(aid, is_active=0)

        client = roster_app.app.test_client()
        body = client.get("/api/candidates/roster").get_json()
        c = body["candidates"][0]
        assert c["total_applications"] == 0
        assert c["latest_application"] is None
        assert body["applications"] == []

    def test_include_retired_returns_them_marked(self, roster_app):
        """Item 131: Pipeline's "Show retired" asks for retired applications too, and
        each row says which it is. Without the parameter the answer is unchanged."""
        _write_roster_config(roster_app.configs_dir, "alice")
        cid = _seed_roster_candidate("alice")
        live = _seed_roster_application(cid, title="Live", jd_text="jd-live")
        gone = _seed_roster_application(cid, title="Gone", status="rejected", jd_text="jd-gone")
        _set_application_column(gone, is_active=0)

        client = roster_app.app.test_client()
        default = client.get("/api/candidates/roster").get_json()
        assert [(a["id"], a["is_active"]) for a in default["applications"]] == [(live, True)]

        body = client.get("/api/candidates/roster?include_retired=1").get_json()
        assert {a["id"]: a["is_active"] for a in body["applications"]} == {live: True, gone: False}

    def test_include_retired_leaves_the_candidate_summary_live_only(self, roster_app):
        """The roster picker's counts and "latest" describe live applications whatever
        the Pipeline checkbox says: a retired application is not the candidate's latest."""
        _write_roster_config(roster_app.configs_dir, "alice")
        cid = _seed_roster_candidate("alice")
        live = _seed_roster_application(cid, title="Live", jd_text="jd-live")
        gone = _seed_roster_application(cid, title="Gone", status="rejected", jd_text="jd-gone")
        _set_application_column(live, updated_at="2026-01-01T00:00:00+00:00")
        _set_application_column(gone, is_active=0, updated_at="2026-06-01T00:00:00+00:00")

        body = roster_app.app.test_client().get("/api/candidates/roster?include_retired=1")
        c = body.get_json()["candidates"][0]
        assert c["total_applications"] == 1
        assert c["status_counts"] == {**_ALL_STATUS_COUNTS_ZERO, "draft": 1}
        assert c["latest_application"]["id"] == live

    def test_applications_carry_their_pending_proposal_count(self, roster_app):
        """Item 72: a Pipeline row says how many proposals wait for review. Every run of
        the application counts, a decided proposal does not, and no row borrows another's."""
        _write_roster_config(roster_app.configs_dir, "alice")
        _write_roster_config(roster_app.configs_dir, "bob")
        alice = _seed_roster_candidate("alice")
        two = _seed_roster_application(alice, title="Two", jd_text="jd-two")
        none = _seed_roster_application(alice, title="None", jd_text="jd-none")
        decided = _seed_roster_application(alice, title="Decided", jd_text="jd-decided")
        gone = _seed_roster_application(alice, title="Gone", jd_text="jd-gone")
        bobs = _seed_roster_application(_seed_roster_candidate("bob"), title="Bob's")
        _seed_roster_proposals(two, [["pending", "reject"], ["pending"]])
        _seed_roster_proposals(decided, [["accept_original", "accept_edit", "reject"]])
        _seed_roster_proposals(gone, [["pending"]])
        _seed_roster_proposals(bobs, [["pending", "pending", "pending"]])
        _set_application_column(gone, is_active=0)

        client = roster_app.app.test_client()
        live = client.get("/api/candidates/roster").get_json()["applications"]
        expected = {two: 2, none: 0, decided: 0, bobs: 3}
        assert {a["id"]: a.get("pending_proposals") for a in live} == expected

        every = client.get("/api/candidates/roster?include_retired=1").get_json()["applications"]
        assert {a["id"]: a.get("pending_proposals") for a in every} == {**expected, gone: 1}

    def test_include_retired_costs_no_extra_query(self, roster_app):
        from sqlalchemy import event

        from db.session import get_engine

        _write_roster_config(roster_app.configs_dir, "alice")
        cid = _seed_roster_candidate("alice")
        gone = _seed_roster_application(cid)
        _set_application_column(gone, is_active=0)

        engine = get_engine()
        counts = []

        def _count(*_args, **_kwargs):
            counts[-1] += 1

        event.listen(engine, "after_cursor_execute", _count)
        try:
            for url in ("/api/candidates/roster", "/api/candidates/roster?include_retired=1"):
                counts.append(0)
                assert roster_app.app.test_client().get(url).status_code == 200
        finally:
            event.remove(engine, "after_cursor_execute", _count)
        assert counts[0] == counts[1], counts

    def test_avoids_n_plus_1_query_growth(self, roster_app):
        """N+1 regression guard: the SQL query count must be CONSTANT in the
        number of candidates/applications (one Candidate IN-query, one
        Application IN-query, one grouped pending count), not linear — mirrors
        test_application_routes.py::TestListApplications::test_avoids_n_plus_1_query_growth.
        """
        from sqlalchemy import event

        from db.session import get_engine

        engine = get_engine()
        counter = {"n": 0}

        def _count(*_args, **_kwargs):
            counter["n"] += 1

        def _count_request():
            counter["n"] = 0
            event.listen(engine, "after_cursor_execute", _count)
            try:
                body = roster_app.app.test_client().get("/api/candidates/roster").get_json()
            finally:
                event.remove(engine, "after_cursor_execute", _count)
            return body, counter["n"]

        def _seed_candidates(n, offset):
            for i in range(offset, offset + n):
                username = f"cand{i}"
                _write_roster_config(roster_app.configs_dir, username)
                cid = _seed_roster_candidate(username)
                aid = _seed_roster_application(cid, title=f"Role {i}", jd_text=f"jd-{i}")
                _seed_roster_proposals(aid, [["pending"], ["pending"]])

        _seed_candidates(2, 0)
        body_small, q_small = _count_request()
        _seed_candidates(4, 2)  # 6 candidates total
        body_big, q_big = _count_request()

        assert len(body_small["candidates"]) == 2
        assert len(body_big["candidates"]) == 6
        assert len(body_big["applications"]) == 6
        # The fix: query count does NOT grow with the candidate/application count.
        assert q_small == q_big, (q_small, q_big)
        assert q_big <= 6  # absolute ceiling (three queries + engine overhead)
        assert {a["pending_proposals"] for a in body_big["applications"]} == {2}
