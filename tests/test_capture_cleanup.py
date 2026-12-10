"""Item 139: the screenshot capture script's cleanup removes the demo user's state, and only that.

`scripts/capture_screenshots.py` creates a fixed demo user (`DEMO_USER`): `configs/demo.config`,
`resumes/demo/`, `output/demo/`, `personas/owned/demo/`, a scratch directory, and a `candidate`
row with everything that hangs off it. Before this item, `cleanup()` ran only when the whole
capture succeeded and never touched the database
(`docs/dev/diagnosis/capture-cleanup-demo-state.md`).

Safety: every test runs in a sandbox (`_sandbox`) that points the script's `REPO`, `SHOTS` and
`TMP` at `tmp_path` and `db.session.DEFAULT_DB_PATH` at a migrated COPY under `tmp_path`, and
makes the process-wide engine unreachable. Nothing here opens a browser, launches Playwright,
starts a server, calls a model or reads the real `configs/`, `resumes/`, `output/` or database.
The capture body is stubbed: `sync_playwright` is replaced by a context manager that raises.
"""

from __future__ import annotations

import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from db import models as m
from db.session import make_engine, make_session_factory

if TYPE_CHECKING:
    from collections.abc import Callable

from scripts import capture_screenshots as cap

# Names that must survive a demo cleanup: a distinct user, and one that shares the demo's prefix
# (a `LIKE 'demo%'` or `startswith` deletion would take it).
OTHER_USER = "other"
LOOKALIKE_USER = "demo2"
SURVIVORS = (OTHER_USER, LOOKALIKE_USER)


@dataclass
class Sandbox:
    repo: Path
    db_file: Path


@pytest.fixture()
def _sandbox(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _migrated_template_db: Path
) -> Sandbox:
    from tests.conftest import _fresh_migrated_db

    db_file = _fresh_migrated_db(
        tmp_path, monkeypatch, _migrated_template_db, filename="cap.sqlite"
    )

    def _refuse(*_a: object, **_k: object) -> None:
        raise AssertionError("the process-wide engine must not be used by a capture-cleanup test")

    import db.session as db_session_mod

    monkeypatch.setattr(db_session_mod, "get_engine", _refuse)
    monkeypatch.setattr(db_session_mod, "get_session", _refuse)

    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.setattr(cap, "REPO", repo)
    monkeypatch.setattr(cap, "SHOTS", repo / "docs" / "screenshots")
    monkeypatch.setattr(cap, "TMP", repo / "scripts" / "_tmp_capture")
    return Sandbox(repo=repo, db_file=db_file)


# --- seeding -----------------------------------------------------------------


def _seed_candidate(session: Session, username: str) -> int:
    """One candidate with at least one row in EVERY table that reaches `candidate`."""
    c = m.Candidate(username=username, name=f"{username} name")
    session.add(c)
    session.flush()
    tag = m.Tag(candidate_id=c.id, kind="skill", value=f"{username}-tag", display_value="Tag")
    exp_a = m.Experience(candidate_id=c.id, company="Acme", start_date="2020-01")
    exp_b = m.Experience(candidate_id=c.id, company="Beta", start_date="2018-01")
    session.add_all([tag, exp_a, exp_b])
    session.flush()
    title = m.ExperienceTitle(experience_id=exp_a.id, title="Engineer", source="official")
    bullet = m.Bullet(experience_id=exp_a.id, text="Shipped a thing", source="imported")
    exp_summary = m.ExperienceSummaryItem(experience_id=exp_a.id, text="Role summary")
    summary = m.SummaryItem(candidate_id=c.id, text="Positioning summary")
    skill = m.Skill(candidate_id=c.id, name="Python")
    template = m.PersonaTemplate(
        candidate_id=c.id, name=f"{username} tpl", path=f"{username}.docx", source="user_upload"
    )
    application = m.Application(
        candidate_id=c.id, title="Backend", jd_text="jd", jd_fingerprint=f"fp-{username}"
    )
    session.add_all([title, bullet, exp_summary, summary, skill, template, application])
    session.flush()
    run = m.ApplicationRun(
        application_id=application.id,
        iteration=0,
        run_id=f"run-{username}",
        prompt_version="v-test",
        corpus_snapshot_json="{}",
        persona_template_id=template.id,
    )
    clarification = m.Clarification(
        candidate_id=c.id,
        origin_application_id=application.id,
        question="q",
        answer="a",
        kind="manual",
    )
    session.add_all(
        [
            run,
            clarification,
            m.Education(candidate_id=c.id, institution="State U"),
            m.Certification(candidate_id=c.id, name="Cert"),
            m.Project(candidate_id=c.id, name="Proj"),
            m.Publication(candidate_id=c.id, title="Pub"),
            m.MergeDismissal(candidate_id=c.id, exp_a_id=exp_a.id, exp_b_id=exp_b.id),
            m.Engagement(candidate_id=c.id, application_id=application.id, event="opened"),
            m.BulletMetric(bullet_id=bullet.id, metric_kind="count", value="3"),
        ]
    )
    session.flush()
    session.add_all(
        [
            m.BulletTag(bullet_id=bullet.id, tag_id=tag.id),
            m.ExperienceTitleTag(experience_title_id=title.id, tag_id=tag.id),
            m.SummaryItemTag(summary_item_id=summary.id, tag_id=tag.id),
            m.ExperienceSummaryItemTag(experience_summary_item_id=exp_summary.id, tag_id=tag.id),
            m.SkillTag(skill_id=skill.id, tag_id=tag.id),
            m.PersonaTemplateTag(persona_template_id=template.id, tag_id=tag.id),
            m.ClarificationTag(clarification_id=clarification.id, tag_id=tag.id),
            m.ApplicationRunTitle(
                application_run_id=run.id, experience_id=exp_a.id, experience_title_id=title.id
            ),
            m.ApplicationBullet(application_run_id=run.id, bullet_id=bullet.id, position=0),
            m.ProposalReview(application_run_id=run.id, bullet_id=bullet.id, original_text="o"),
            m.IterationLog(application_run_id=run.id, action="a", summary="s"),
        ]
    )
    session.flush()
    return c.id


def _seed_db(db_file: Path, usernames: tuple[str, ...]) -> None:
    engine = make_engine(db_file)
    try:
        session = make_session_factory(engine)()
        try:
            for name in usernames:
                _seed_candidate(session, name)
            session.commit()
        finally:
            session.close()
    finally:
        engine.dispose()


def _table_counts(db_file: Path) -> dict[str, int]:
    """Row count of EVERY table in the file, read from sqlite_master, not from the ORM metadata."""
    con = sqlite3.connect(str(db_file))
    try:
        names = [
            r[0]
            for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        ]
        return {n: con.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0] for n in names}  # noqa: S608
    finally:
        con.close()


def _usernames(db_file: Path) -> set[str]:
    engine = make_engine(db_file)
    try:
        with engine.connect() as conn:
            return {r[0] for r in conn.execute(select(m.Candidate.username))}
    finally:
        engine.dispose()


# --- files -------------------------------------------------------------------


def _demo_paths(repo: Path, user: str) -> list[Path]:
    return [
        repo / "configs" / f"{user}.config",
        repo / "resumes" / user,
        repo / "output" / user,
        repo / "personas" / "owned" / user,
    ]


def _make_user_files(repo: Path, user: str) -> None:
    for p in _demo_paths(repo, user):
        if p.suffix == ".config":
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("{}", encoding="utf-8")
        else:
            p.mkdir(parents=True, exist_ok=True)
            (p / "keep.txt").write_text(user, encoding="utf-8")


# --- tests -------------------------------------------------------------------


class TestCleanupScope:
    """After cleanup the demo user is gone everywhere, and nothing else changed."""

    def test_db_rows_for_demo_removed_and_every_other_row_untouched(
        self, _sandbox: Sandbox, tmp_path: Path, _migrated_template_db: Path
    ) -> None:
        import shutil

        # Control: the same survivors, no demo user at all.
        control = tmp_path / "control.sqlite"
        shutil.copy2(_migrated_template_db, control)
        _seed_db(control, SURVIVORS)
        expected = _table_counts(control)

        _seed_db(_sandbox.db_file, (cap.DEMO_USER, *SURVIVORS))
        before = _table_counts(_sandbox.db_file)
        # The demo seed must reach every table, or "no demo rows left" is untested for a table
        # nobody seeded. (`persona_template` also holds the bundled rows, in both databases.)
        for table in m.Base.metadata.sorted_tables:
            assert before[table.name] > expected[table.name], f"{table.name} not seeded for demo"

        cap.cleanup(keep_user=False)

        assert _usernames(_sandbox.db_file) == set(SURVIVORS)
        assert _table_counts(_sandbox.db_file) == expected

    def test_keep_user_leaves_files_and_rows(self, _sandbox: Sandbox) -> None:
        _make_user_files(_sandbox.repo, cap.DEMO_USER)
        _seed_db(_sandbox.db_file, (cap.DEMO_USER, OTHER_USER))
        before = _table_counts(_sandbox.db_file)

        cap.cleanup(keep_user=True)

        assert all(p.exists() for p in _demo_paths(_sandbox.repo, cap.DEMO_USER))
        assert _table_counts(_sandbox.db_file) == before

    def test_files_removed_for_demo_and_sibling_users_untouched(self, _sandbox: Sandbox) -> None:
        for user in (cap.DEMO_USER, *SURVIVORS):
            _make_user_files(_sandbox.repo, user)
        cap.TMP.mkdir(parents=True)
        (cap.TMP / "priya_master.docx").write_bytes(b"x")

        cap.cleanup(keep_user=False)

        assert not any(p.exists() for p in _demo_paths(_sandbox.repo, cap.DEMO_USER))
        assert not cap.TMP.exists()
        for user in SURVIVORS:
            assert all(p.exists() for p in _demo_paths(_sandbox.repo, user)), user
            assert (_sandbox.repo / "resumes" / user / "keep.txt").read_text() == user
        # The parent directories are the user's too: only the demo entries go.
        for parent in ("configs", "resumes", "output", "personas/owned"):
            assert (_sandbox.repo / parent).is_dir()

    def test_no_demo_row_is_not_an_error_and_creates_no_database(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # A database the demo user never reached: nothing to delete, nothing changes.
        _seed_db(_sandbox.db_file, (OTHER_USER,))
        before = _table_counts(_sandbox.db_file)
        cap.cleanup(keep_user=False)
        assert _table_counts(_sandbox.db_file) == before

        # No database file at all: cleanup must not create an empty one.
        import db.session as db_session_mod

        missing = _sandbox.repo.parent / "absent" / "resume.sqlite"
        monkeypatch.setattr(db_session_mod, "DEFAULT_DB_PATH", missing)
        cap.cleanup(keep_user=False)
        assert not missing.exists()
        assert not missing.parent.exists()

    def test_unusable_database_does_not_stop_file_removal_and_is_reported(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import db.session as db_session_mod

        broken = _sandbox.repo.parent / "broken.sqlite"
        broken.write_bytes(b"this is not a sqlite database" * 50)
        monkeypatch.setattr(db_session_mod, "DEFAULT_DB_PATH", broken)
        _make_user_files(_sandbox.repo, cap.DEMO_USER)

        result = cap.cleanup(keep_user=False)

        assert not any(p.exists() for p in _demo_paths(_sandbox.repo, cap.DEMO_USER))
        assert result is False


class _RaisingPlaywright:
    """Stands in for `sync_playwright()`: entering it raises, so no browser is ever launched."""

    def __init__(self, exc: BaseException) -> None:
        self.exc = exc

    def __enter__(self) -> Any:
        raise self.exc

    def __exit__(self, *_a: object) -> None:
        return None


def _run_main_with_body_raising(
    monkeypatch: pytest.MonkeyPatch, exc: BaseException, *argv: str
) -> None:
    monkeypatch.setattr(sys, "argv", ["capture_screenshots", *argv])
    monkeypatch.setattr(cap, "sync_playwright", lambda: _RaisingPlaywright(exc))
    cap.main()


class TestCleanupRunsOnFailure:
    """The capture body failing must not skip cleanup (main's exits other than success)."""

    @pytest.mark.parametrize(
        "exc_factory",
        [lambda: RuntimeError("boom"), lambda: KeyboardInterrupt()],
        ids=["exception", "keyboard-interrupt"],
    )
    def test_cleanup_runs_when_body_raises(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        exc_factory: Callable[[], BaseException],
    ) -> None:
        # State the app and the real write_priya_docx would have created before the body failed.
        _make_user_files(_sandbox.repo, cap.DEMO_USER)
        _make_user_files(_sandbox.repo, OTHER_USER)
        _seed_db(_sandbox.db_file, (cap.DEMO_USER, OTHER_USER))
        exc = exc_factory()

        with pytest.raises(type(exc)):
            _run_main_with_body_raising(monkeypatch, exc)

        assert not any(p.exists() for p in _demo_paths(_sandbox.repo, cap.DEMO_USER))
        assert not cap.TMP.exists()
        assert _usernames(_sandbox.db_file) == {OTHER_USER}
        assert all(p.exists() for p in _demo_paths(_sandbox.repo, OTHER_USER))

    def test_keep_user_still_keeps_state_when_body_raises(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _make_user_files(_sandbox.repo, cap.DEMO_USER)
        _seed_db(_sandbox.db_file, (cap.DEMO_USER,))

        with pytest.raises(RuntimeError):
            _run_main_with_body_raising(monkeypatch, RuntimeError("boom"), "--keep-user")

        assert all(p.exists() for p in _demo_paths(_sandbox.repo, cap.DEMO_USER))
        assert _usernames(_sandbox.db_file) == {cap.DEMO_USER}

    def test_database_failure_during_cleanup_does_not_mask_the_body_error(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import db.session as db_session_mod

        broken = _sandbox.repo.parent / "broken.sqlite"
        broken.write_bytes(b"this is not a sqlite database" * 50)
        monkeypatch.setattr(db_session_mod, "DEFAULT_DB_PATH", broken)

        with pytest.raises(RuntimeError, match="boom"):
            _run_main_with_body_raising(monkeypatch, RuntimeError("boom"))


def test_demo_user_is_one_fixed_exact_name() -> None:
    """The identity every deletion is keyed on: a plain constant, not a pattern."""
    assert cap.DEMO_USER == "demo"
