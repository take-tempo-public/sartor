"""Item 139: the screenshot capture script deletes only the demo state THIS RUN created.

`scripts/capture_screenshots.py` uses a fixed demo user (`DEMO_USER`): `configs/demo.config`,
`resumes/demo/`, `output/demo/`, `personas/owned/demo/`, a scratch directory, and a `candidate`
row with everything that hangs off it. The rule these tests pin: before any setup the script
takes a snapshot of what already exists; afterwards it removes only what was absent at the
snapshot (so a real `demo` profile, or leftovers of an earlier run, survive), on success, on an
exception and on Ctrl-C, every step independent and honest
(`docs/dev/diagnosis/capture-cleanup-demo-state.md`).

Safety: every test runs in a sandbox (`_sandbox`) that points the script's `REPO`, `SHOTS` and
`TMP` at `tmp_path` and `db.session.DEFAULT_DB_PATH` at a migrated COPY under `tmp_path`, and
makes the process-wide engine unreachable. Nothing here opens a browser, launches Playwright,
starts a server, calls a model or reads the real `configs/`, `resumes/`, `output/` or database.
The capture body is stubbed (a mock `sync_playwright` and stubbed wizard steps); the tests drive
the real `main()`.
"""

from __future__ import annotations

import shutil
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

import db.session as db_session_mod
from db import models as m
from db.session import make_engine, make_session_factory
from scripts import capture_screenshots as cap

if TYPE_CHECKING:
    from collections.abc import Callable

# Names that must survive a demo cleanup: a distinct user, and one that shares the demo's prefix
# (a `LIKE 'demo%'` or `startswith` deletion would take it).
OTHER_USER = "other"
LOOKALIKE_USER = "demo2"
SURVIVORS = (OTHER_USER, LOOKALIKE_USER)

REAL = "REAL CONTENT OF A PRE-EXISTING DEMO USER"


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

    monkeypatch.setattr(db_session_mod, "get_engine", _refuse)
    monkeypatch.setattr(db_session_mod, "get_session", _refuse)

    repo = tmp_path / "repo"
    # The parents a real checkout already has: the script removes only the demo entries below them.
    for parent in ("configs", "resumes", "output", "personas/owned", "docs/screenshots", "scripts"):
        (repo / parent).mkdir(parents=True)
    monkeypatch.setattr(cap, "REPO", repo)
    monkeypatch.setattr(cap, "SHOTS", repo / "docs" / "screenshots")
    monkeypatch.setattr(cap, "TMP", repo / "scripts" / "_tmp_capture")
    # Survivors: files of two other users that no cleanup may touch.
    for user in SURVIVORS:
        _make_user_files(repo, user, content=f"survivor {user}")
    return Sandbox(repo=repo, db_file=db_file)


# --- seeding and dumping -----------------------------------------------------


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


def _dump_db(db_file: Path) -> dict[str, list[tuple[object, ...]]]:
    """Every row of every table, in rowid order: compares CONTENT, not just counts."""
    con = sqlite3.connect(str(db_file))
    try:
        names = sorted(
            r[0]
            for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        )
        return {
            n: [tuple(r) for r in con.execute(f'SELECT * FROM "{n}" ORDER BY rowid')]  # noqa: S608
            for n in names
        }
    finally:
        con.close()


def _counts(db_file: Path) -> dict[str, int]:
    return {t: len(rows) for t, rows in _dump_db(db_file).items()}


def _usernames(db_file: Path) -> set[str]:
    con = sqlite3.connect(str(db_file))
    try:
        return {r[0] for r in con.execute("SELECT username FROM candidate")}
    finally:
        con.close()


def _dump_files(repo: Path) -> dict[str, bytes | None]:
    """Every file (bytes) and directory (None) under the sandbox repo."""
    return {
        p.relative_to(repo).as_posix(): (p.read_bytes() if p.is_file() else None)
        for p in sorted(repo.rglob("*"))
    }


def _demo_paths(repo: Path) -> list[Path]:
    return [
        repo / "configs" / f"{cap.DEMO_USER}.config",
        repo / "resumes" / cap.DEMO_USER,
        repo / "output" / cap.DEMO_USER,
        repo / "personas" / "owned" / cap.DEMO_USER,
    ]


def _make_user_files(repo: Path, user: str, *, content: str) -> None:
    cfg = repo / "configs" / f"{user}.config"
    cfg.write_text(content, encoding="utf-8")
    for sub in ("resumes", "output", "personas/owned"):
        d = repo / sub / user
        d.mkdir(parents=True, exist_ok=True)
        (d / "keep.txt").write_text(content, encoding="utf-8")


# --- driving the real main() with a stubbed capture body ----------------------


@dataclass
class Run:
    repo: Path
    db_file: Path
    seen_counts: list[dict[str, int]]


class _RaisingPlaywright:
    """Stands in for `sync_playwright()`: entering it raises, so no browser is ever launched."""

    def __init__(self, exc: BaseException) -> None:
        self.exc = exc

    def __enter__(self) -> None:
        raise self.exc

    def __exit__(self, *_a: object) -> None:
        return None


def _drive(
    sb: Sandbox,
    monkeypatch: pytest.MonkeyPatch,
    *argv: str,
    fail: BaseException | None = None,
    fail_before_setup: bool = False,
    fail_before_any_write: bool = False,
    create_files: bool = True,
    create_rows: bool = True,
) -> tuple[int | None, BaseException | None, Run]:
    """Run the real `main()` with `--smoke` plus `argv`; return (exit code, raised, run record).

    The stubbed `ensure_demo_user` does what the app does for a new user: it creates the demo
    files and the candidate row only when they are absent (an existing demo user is reused).
    """
    run = Run(repo=sb.repo, db_file=sb.db_file, seen_counts=[])

    def ensure_demo_user(_page: object) -> None:
        cfg = sb.repo / "configs" / f"{cap.DEMO_USER}.config"
        if create_files and not cfg.exists():
            _make_user_files(sb.repo, cap.DEMO_USER, content="created by this run")
        if create_rows and cap.DEMO_USER not in _usernames(sb.db_file):
            _seed_db(sb.db_file, (cap.DEMO_USER,))
        run.seen_counts.append(_counts(sb.db_file))

    def run_step1(_page: object) -> None:
        if fail is not None:
            raise fail

    monkeypatch.setattr(sys, "argv", ["capture_screenshots", "--smoke", *argv])
    if fail_before_any_write:
        assert fail is not None

        def _boom(_args: object) -> None:
            raise fail

        # The capture body fails on its very first line: nothing was created by this run.
        monkeypatch.setattr(cap, "_run_capture", _boom)
    if fail_before_setup:
        assert fail is not None
        monkeypatch.setattr(cap, "sync_playwright", lambda: _RaisingPlaywright(fail))
    else:
        monkeypatch.setattr(cap, "sync_playwright", lambda: MagicMock())
    monkeypatch.setattr(cap, "capture_user_picker", lambda _p: None)
    monkeypatch.setattr(cap, "ensure_demo_user", ensure_demo_user)
    monkeypatch.setattr(cap, "ensure_corpus_imported", lambda _p: None)
    monkeypatch.setattr(cap, "run_step1", run_step1)

    try:
        code: int | None = cap.main()
    except BaseException as exc:  # the test inspects exactly what escaped main()
        return None, exc, run
    return code, None, run


FAILURES: list[Callable[[], BaseException]] = [
    lambda: RuntimeError("boom"),
    lambda: KeyboardInterrupt(),
]
FAILURE_IDS = ["exception", "keyboard-interrupt"]


# --- a pre-existing demo user is never touched -------------------------------


def _preexisting_demo(sb: Sandbox) -> None:
    """A real `demo` profile (or leftovers of an earlier failed run): files and database rows."""
    _make_user_files(sb.repo, cap.DEMO_USER, content=REAL)
    _seed_db(sb.db_file, (cap.DEMO_USER,))


def _only_candidate(sb: Sandbox) -> None:
    _seed_db(sb.db_file, (cap.DEMO_USER,))


def _only_config(sb: Sandbox) -> None:
    (sb.repo / "configs" / f"{cap.DEMO_USER}.config").write_text(REAL, encoding="utf-8")


def _only_dir(sub: str) -> Callable[[Sandbox], None]:
    def make(sb: Sandbox) -> None:
        d = sb.repo / sub / cap.DEMO_USER
        d.mkdir(parents=True)
        (d / "real.txt").write_text(REAL, encoding="utf-8")

    return make


def _only_seed(sb: Sandbox) -> None:
    d = sb.repo / "resumes" / cap.DEMO_USER
    d.mkdir(parents=True)
    (d / "priya_master.docx").write_bytes(b"a real resume that happens to share the name")


def _only_tmp(sb: Sandbox) -> None:
    cap.TMP.mkdir(parents=True)
    (cap.TMP / "leftover.txt").write_text(REAL, encoding="utf-8")


PREEXISTING = {
    "candidate-only": _only_candidate,
    "config-only": _only_config,
    "resumes-dir-only": _only_dir("resumes"),
    "output-dir-only": _only_dir("output"),
    "personas-dir-only": _only_dir("personas/owned"),
    "seed-file-only": _only_seed,
    "tmp-only": _only_tmp,
    "everything": _preexisting_demo,
}


class TestDefaultRunRefusesWhenDemoStateExists:
    """A default run starts only from a clean slate: it writes and deletes NOTHING otherwise."""

    @pytest.mark.parametrize("name", PREEXISTING)
    def test_refuses_and_touches_nothing(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        name: str,
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        PREEXISTING[name](_sandbox)
        files_before = _dump_files(_sandbox.repo)
        db_before = _dump_db(_sandbox.db_file)

        code, raised, run = _drive(_sandbox, monkeypatch)

        assert raised is None
        assert code == 2
        assert run.seen_counts == []  # the capture body never ran
        assert _dump_files(_sandbox.repo) == files_before  # no seed written, no TMP, nothing gone
        assert _dump_db(_sandbox.db_file) == db_before
        out = capsys.readouterr().out
        assert "Refusing to start" in out
        assert "--keep-user" in out
        assert "--purge-demo" in out
        assert "removed" not in out

    def test_refusal_names_what_it_found(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _preexisting_demo(_sandbox)
        _drive(_sandbox, monkeypatch)
        out = capsys.readouterr().out
        assert "demo.config" in out
        assert "database candidate 'demo' exists" in out

    def test_an_unreadable_database_refuses(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        broken = _sandbox.repo.parent / "broken.sqlite"
        broken.write_bytes(b"this is not a sqlite database" * 50)
        monkeypatch.setattr(db_session_mod, "DEFAULT_DB_PATH", broken)
        files_before = _dump_files(_sandbox.repo)

        code, _, run = _drive(_sandbox, monkeypatch, create_rows=False)

        assert code == 2
        assert run.seen_counts == []
        assert _dump_files(_sandbox.repo) == files_before
        assert broken.read_bytes() == b"this is not a sqlite database" * 50

    def test_a_failed_stat_counts_as_present_not_absent(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        real_lstat = Path.lstat

        def flaky(self: Path, *a: Any, **k: Any) -> Any:
            if self.name == f"{cap.DEMO_USER}.config":
                raise PermissionError("cannot stat")
            return real_lstat(self, *a, **k)

        monkeypatch.setattr(Path, "lstat", flaky)
        files_before = _dump_files(_sandbox.repo)
        db_before = _dump_db(_sandbox.db_file)

        code, _, run = _drive(_sandbox, monkeypatch)

        assert code == 2
        assert run.seen_counts == []
        assert "could not be checked" in capsys.readouterr().out
        assert _dump_files(_sandbox.repo) == files_before
        assert _dump_db(_sandbox.db_file) == db_before

    def test_a_failure_before_any_write_leaves_a_clean_slate_clean(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        files_before = _dump_files(_sandbox.repo)
        db_before = _dump_db(_sandbox.db_file)
        exc = RuntimeError("early")

        _, raised, _ = _drive(_sandbox, monkeypatch, fail=exc, fail_before_any_write=True)

        assert raised is exc
        assert _dump_files(_sandbox.repo) == files_before
        assert _dump_db(_sandbox.db_file) == db_before

    def test_the_cleanup_guard_alone_also_leaves_preexisting_state(
        self,
        _sandbox: Sandbox,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """The second guard: even if cleanup were handed pre-existing state, it deletes none."""
        _seed_db(_sandbox.db_file, SURVIVORS)
        _preexisting_demo(_sandbox)
        files_before = _dump_files(_sandbox.repo)
        db_before = _dump_db(_sandbox.db_file)
        snapshot = cap.snapshot_demo_state()

        problems = cap.cleanup(snapshot, keep_user=False)

        assert problems == []
        assert _dump_files(_sandbox.repo) == files_before
        assert _dump_db(_sandbox.db_file) == db_before
        assert "left in place" in capsys.readouterr().out


class TestKeepUser:
    """`--keep-user` reuses whatever exists, as before this branch, and deletes nothing."""

    @pytest.mark.parametrize("make_exc", [None, *FAILURES], ids=["success", *FAILURE_IDS])
    def test_preexisting_state_is_never_deleted(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        make_exc: Callable[[], BaseException] | None,
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        _preexisting_demo(_sandbox)
        files_before = _dump_files(_sandbox.repo)
        db_before = _dump_db(_sandbox.db_file)
        exc = make_exc() if make_exc else None

        code, raised, _ = _drive(_sandbox, monkeypatch, "--keep-user", fail=exc)

        assert raised is exc
        if exc is None:
            assert code == 0
        # Nothing existing is gone or altered, except the seed copy this mode may overwrite, and
        # the scratch files it may add; the database is identical in every row of every table.
        after = _dump_files(_sandbox.repo)
        seed = "resumes/demo/priya_master.docx"
        for path, content in files_before.items():
            assert path in after, path
            assert after[path] == content, path
        assert after[seed] is not None
        added = set(after) - set(files_before)
        assert added <= {seed, "scripts/_tmp_capture", "scripts/_tmp_capture/priya_master.docx"}
        assert _dump_db(_sandbox.db_file) == db_before


# --- state this run created is removed, and only that ------------------------


class TestCreatedStateIsRemoved:
    def test_success_removes_everything_created_and_nothing_else(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        files_before = _dump_files(_sandbox.repo)
        db_before = _dump_db(_sandbox.db_file)
        counts_before = _counts(_sandbox.db_file)

        code, raised, run = _drive(_sandbox, monkeypatch)

        assert (code, raised) == (0, None)
        # The run really did create the demo user in every table (else "removed" proves nothing).
        mid = run.seen_counts[-1]
        for table in m.Base.metadata.sorted_tables:
            assert mid[table.name] > counts_before[table.name], f"{table.name} not seeded"
        assert _dump_db(_sandbox.db_file) == db_before
        assert _dump_files(_sandbox.repo) == files_before
        assert _usernames(_sandbox.db_file) == set(SURVIVORS)

    @pytest.mark.parametrize("make_exc", FAILURES, ids=FAILURE_IDS)
    def test_failure_removes_everything_created_and_the_body_error_escapes(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        make_exc: Callable[[], BaseException],
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        files_before = _dump_files(_sandbox.repo)
        db_before = _dump_db(_sandbox.db_file)
        exc = make_exc()

        _, raised, _ = _drive(_sandbox, monkeypatch, fail=exc)

        assert raised is exc
        assert _dump_db(_sandbox.db_file) == db_before
        assert _dump_files(_sandbox.repo) == files_before

    def test_keep_user_keeps_what_the_run_created_even_when_the_body_raises(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        survivors_before = _dump_db(_sandbox.db_file)
        counts_before = _counts(_sandbox.db_file)

        _, raised, _ = _drive(_sandbox, monkeypatch, "--keep-user", fail=RuntimeError("boom"))

        assert isinstance(raised, RuntimeError)
        assert all(p.exists() for p in _demo_paths(_sandbox.repo))
        assert cap.DEMO_USER in _usernames(_sandbox.db_file)
        # The survivors are untouched row for row, and the run's rows were kept, not removed.
        after = _dump_db(_sandbox.db_file)
        for table, rows in survivors_before.items():
            assert set(rows) <= set(after[table]), table
        counts_after = _counts(_sandbox.db_file)
        assert all(
            counts_after[t.name] > counts_before[t.name] for t in m.Base.metadata.sorted_tables
        )

    def test_no_database_file_is_not_created_by_cleanup(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        missing = _sandbox.repo.parent / "absent" / "resume.sqlite"
        monkeypatch.setattr(db_session_mod, "DEFAULT_DB_PATH", missing)

        code, raised, _ = _drive(_sandbox, monkeypatch, create_rows=False)

        assert (code, raised) == (0, None)
        assert not missing.exists()
        assert not missing.parent.exists()


# --- cleanup steps are independent and honest --------------------------------


class TestCleanupFailuresAreReportedNotRaised:
    @pytest.mark.parametrize("make_exc", FAILURES, ids=FAILURE_IDS)
    def test_locked_file_still_deletes_the_rows_and_does_not_mask_the_body_error(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        make_exc: Callable[[], BaseException],
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        db_before = _dump_db(_sandbox.db_file)
        real_unlink = Path.unlink

        def locked(self: Path, *a: Any, **k: Any) -> None:
            if self.name == f"{cap.DEMO_USER}.config":
                raise PermissionError("locked by another process")
            real_unlink(self, *a, **k)

        monkeypatch.setattr(Path, "unlink", locked)
        exc = make_exc()

        _, raised, _ = _drive(_sandbox, monkeypatch, fail=exc)

        assert raised is exc  # not the PermissionError
        assert _dump_db(_sandbox.db_file) == db_before  # the DB step still ran
        out = capsys.readouterr().out
        assert "still present" in out
        assert "configs" in out
        assert not (_sandbox.repo / "resumes" / cap.DEMO_USER).exists()  # other steps still ran

    def test_cleanup_problem_after_a_successful_body_exits_nonzero(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        real_unlink = Path.unlink

        def locked(self: Path, *a: Any, **k: Any) -> None:
            if self.name == f"{cap.DEMO_USER}.config":
                raise PermissionError("locked by another process")
            real_unlink(self, *a, **k)

        monkeypatch.setattr(Path, "unlink", locked)

        code, raised, _ = _drive(_sandbox, monkeypatch)

        assert raised is None
        assert code == 1
        assert "cleanup problems" in capsys.readouterr().out
        assert cap.DEMO_USER not in _usernames(_sandbox.db_file)

    def test_a_removal_that_leaves_the_directory_is_reported_as_not_removed(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # `rmtree(..., ignore_errors=True)` used to swallow exactly this and print "removed".
        monkeypatch.setattr(shutil, "rmtree", lambda *_a, **_k: None)

        code, _, _ = _drive(_sandbox, monkeypatch)

        out = capsys.readouterr().out
        assert code == 1
        assert (_sandbox.repo / "resumes" / cap.DEMO_USER).exists()
        assert "removed resumes" not in out
        assert "resumes" in out
        assert "still present" in out

    def test_a_failure_at_the_browser_after_the_seed_was_written_still_cleans_up(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # The seed copy resumes/demo/priya_master.docx is written before the browser starts.
        _seed_db(_sandbox.db_file, SURVIVORS)
        files_before = _dump_files(_sandbox.repo)
        db_before = _dump_db(_sandbox.db_file)
        exc = RuntimeError("no browser")

        _, raised, _ = _drive(_sandbox, monkeypatch, fail=exc, fail_before_setup=True)

        assert raised is exc
        assert _dump_files(_sandbox.repo) == files_before
        assert _dump_db(_sandbox.db_file) == db_before

    def test_foreign_key_guard_refuses_to_delete_and_reports(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        event.remove(Engine, "connect", db_session_mod._set_sqlite_pragmas)
        try:
            code, raised, _ = _drive(_sandbox, monkeypatch)
        finally:
            event.listen(Engine, "connect", db_session_mod._set_sqlite_pragmas)

        assert raised is None
        assert code == 1
        assert "foreign keys are not enforced" in capsys.readouterr().out
        # Nothing was deleted: the demo candidate and ALL its children are still there.
        assert cap.DEMO_USER in _usernames(_sandbox.db_file)
        counts = _counts(_sandbox.db_file)
        assert all(counts[t.name] > 0 for t in m.Base.metadata.sorted_tables)


# --- the explicit opt-in flag -------------------------------------------------


class TestPurgeFlag:
    """`--purge-demo` purges at the START, then runs a normal capture that cleans up its own."""

    @pytest.mark.parametrize("name", PREEXISTING)
    @pytest.mark.parametrize("make_exc", [None, *FAILURES], ids=["success", *FAILURE_IDS])
    def test_purges_then_captures_then_cleans_up_what_it_created(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        name: str,
        make_exc: Callable[[], BaseException] | None,
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        db_survivors = _dump_db(_sandbox.db_file)
        files_survivors = _dump_files(_sandbox.repo)
        PREEXISTING[name](_sandbox)
        exc = make_exc() if make_exc else None

        code, raised, run = _drive(_sandbox, monkeypatch, "--purge-demo", fail=exc)

        assert raised is exc
        if exc is None:
            assert code == 0
        assert len(run.seen_counts) == 1  # the capture really ran, from the purged clean slate
        # Pre-existing state and what the run made are both gone; survivors identical in content.
        assert _dump_db(_sandbox.db_file) == db_survivors
        assert _dump_files(_sandbox.repo) == files_survivors
        out = capsys.readouterr().out
        assert "--purge-demo" in out

    def test_a_purge_that_cannot_finish_stops_before_the_capture(
        self,
        _sandbox: Sandbox,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _preexisting_demo(_sandbox)
        real_unlink = Path.unlink

        def locked(self: Path, *a: Any, **k: Any) -> None:
            if self.name == f"{cap.DEMO_USER}.config":
                raise PermissionError("locked by another process")
            real_unlink(self, *a, **k)

        monkeypatch.setattr(Path, "unlink", locked)

        code, raised, run = _drive(_sandbox, monkeypatch, "--purge-demo")

        assert raised is None
        assert code == 1
        assert run.seen_counts == []  # no capture ran on top of half-purged state
        assert not (_sandbox.repo / "resumes" / cap.DEMO_USER / "priya_master.docx").exists()
        assert "cleanup problems" in capsys.readouterr().out

    def test_purge_demo_with_an_unreadable_database_stops(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        broken = _sandbox.repo.parent / "broken.sqlite"
        broken.write_bytes(b"this is not a sqlite database" * 50)
        monkeypatch.setattr(db_session_mod, "DEFAULT_DB_PATH", broken)

        code, _, run = _drive(_sandbox, monkeypatch, "--purge-demo", create_rows=False)

        assert code == 1
        assert run.seen_counts == []
        assert broken.read_bytes() == b"this is not a sqlite database" * 50

    @pytest.mark.parametrize("flag", ["--purge", "--p", "--keep", "--purge-dem"])
    def test_an_abbreviated_flag_is_rejected_and_nothing_is_touched(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch, flag: str
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        _preexisting_demo(_sandbox)
        files_before = _dump_files(_sandbox.repo)
        db_before = _dump_db(_sandbox.db_file)

        _, raised, run = _drive(_sandbox, monkeypatch, flag)

        assert isinstance(raised, SystemExit)
        assert raised.code == 2
        assert run.seen_counts == []
        assert _dump_files(_sandbox.repo) == files_before
        assert _dump_db(_sandbox.db_file) == db_before

    def test_purge_demo_and_keep_user_are_mutually_exclusive(
        self, _sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _seed_db(_sandbox.db_file, SURVIVORS)
        _preexisting_demo(_sandbox)
        files_before = _dump_files(_sandbox.repo)
        db_before = _dump_db(_sandbox.db_file)

        _, raised, _ = _drive(_sandbox, monkeypatch, "--purge-demo", "--keep-user")

        assert isinstance(raised, SystemExit)
        assert _dump_files(_sandbox.repo) == files_before
        assert _dump_db(_sandbox.db_file) == db_before


def test_demo_user_is_one_fixed_exact_name() -> None:
    """The identity every deletion is keyed on: a plain constant, not a pattern."""
    assert cap.DEMO_USER == "demo"
