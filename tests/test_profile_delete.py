"""Tests for `DELETE /api/users/<username>` (item 133, `blueprints/users.py`).

Deleting a profile is the product's one hard delete. These pin what it removes (the config,
the user's résumé, output and template directories, and the candidate row with everything
that hangs off it), what it must leave alone (every other user, the shipped templates), and
what it refuses (a missing or wrong typed name, an unknown user, a name that is not already
in its stored form, a directory that resolves outside its root).

Factory-built (`create_app(Config(base_dir=tmp_path))`) on a fresh migrated database, like
`tests/test_users_routes.py::roster_app`.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import types
from pathlib import Path

import pytest


@pytest.fixture
def del_app(tmp_path, monkeypatch, _migrated_template_db):
    """Factory app on a temp base directory and a fresh migrated sqlite database."""
    from app import create_app
    from config import Config
    from db.session import init_db
    from tests.conftest import _fresh_migrated_db

    db_file = _fresh_migrated_db(
        tmp_path, monkeypatch, _migrated_template_db, filename="delete.sqlite"
    )
    cfg = Config(base_dir=tmp_path)
    app = create_app(cfg)
    assert init_db(db_file) is False, "expected the pre-registered copy to skip alembic"
    return types.SimpleNamespace(
        app=app,
        client=app.test_client(),
        configs=cfg.configs_dir,
        resumes=cfg.resumes_dir,
        output=cfg.output_dir,
        personas=cfg.personas_dir,
        bundled=cfg.bundled_personas_dir,
    )


def _seed_files(env, username: str) -> dict[str, Path]:
    """Write one file in each of the user's four on-disk locations; return them by name."""
    paths = {
        "config": env.configs / f"{username}.config",
        "resumes": env.resumes / username,
        "output": env.output / username,
        "personas": env.personas / username,
    }
    paths["config"].write_text(json.dumps({"name": username.title()}), encoding="utf-8")
    for key in ("resumes", "output", "personas"):
        (paths[key] / "nested").mkdir(parents=True, exist_ok=True)
        (paths[key] / "nested" / "file.txt").write_text(f"{username} {key}", encoding="utf-8")
    return paths


def _seed_rows(username: str) -> None:
    """Give the user a candidate row with a role, a bullet, a skill, a template, an application,
    a run, and an `application_bullet` row (the one foreign key with no ON DELETE action)."""
    from db.models import (
        Application,
        ApplicationBullet,
        ApplicationRun,
        Bullet,
        Candidate,
        Experience,
        PersonaTemplate,
        ProposalReview,
        Skill,
    )
    from db.session import get_session

    s = get_session()
    try:
        cand = Candidate(username=username, name=username.title())
        s.add(cand)
        s.flush()
        exp = Experience(candidate_id=cand.id, company="Co", start_date="2020-01")
        s.add(exp)
        s.flush()
        bullet = Bullet(experience_id=exp.id, text="Did a thing", source="manual")
        s.add(bullet)
        s.add(Skill(candidate_id=cand.id, name=f"skill-{username}"))
        s.add(
            PersonaTemplate(
                candidate_id=cand.id,
                name="mine",
                path=f"personas/{username}/mine.docx",
                source="user_upload",
            )
        )
        application = Application(
            candidate_id=cand.id,
            title="Role",
            company="Co",
            jd_text="jd",
            status="draft",
            jd_fingerprint=hashlib.sha256(username.encode()).hexdigest()[:16],
        )
        s.add(application)
        s.flush()
        run = ApplicationRun(
            application_id=application.id,
            iteration=0,
            run_id=f"run-{username}",
            prompt_version="test",
            corpus_snapshot_json="{}",
        )
        s.add(run)
        s.flush()
        s.add(ApplicationBullet(application_run_id=run.id, bullet_id=bullet.id, position=0))
        # `proposal_review.bullet_id` is ON DELETE SET NULL under a CHECK that exactly one of
        # its two subject columns is set, so a cascade that nulled it before removing the row
        # would fail the whole delete. Seeded so the happy path proves it does not.
        s.add(ProposalReview(application_run_id=run.id, bullet_id=bullet.id, original_text="x"))
        s.commit()
    finally:
        s.close()


def _link_dir(target: Path, link: Path) -> None:
    """Make `link` a directory link to `target`: a symlink, or on Windows a junction, which
    needs no privilege. Skips the test where neither can be made."""
    try:
        os.symlink(target, link, target_is_directory=True)
    except OSError:
        if sys.platform != "win32":
            pytest.skip("this machine does not allow creating a symlink")
        import _winapi

        _winapi.CreateJunction(str(target), str(link))


def _table_counts() -> dict[str, int]:
    """Row count of every table in the schema (one COUNT per table; the schema is small)."""
    from sqlalchemy import func, select

    from db.models import Base
    from db.session import get_session

    s = get_session()
    try:
        return {
            t.name: int(s.execute(select(func.count()).select_from(t)).scalar() or 0)
            for t in Base.metadata.sorted_tables
        }
    finally:
        s.close()


class _SpyLock:
    """A real lock that also says who holds it and when someone arrives at it."""

    def __init__(self) -> None:
        import threading

        self._lock = threading.Lock()
        self.arrived = threading.Event()
        self.owner: int | None = None

    def __enter__(self) -> _SpyLock:
        import threading

        self.arrived.set()
        self._lock.acquire()
        self.owner = threading.get_ident()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.owner = None
        self._lock.release()


def _install_spy_lock(monkeypatch) -> _SpyLock:
    """Put a `_SpyLock` where `PROFILE_LOCK` is. Every user of the lock reads it from
    `web_infra.provisioning` at the moment of use, so one replacement reaches them all."""
    from web_infra import provisioning

    spy = _SpyLock()
    monkeypatch.setattr(provisioning, "PROFILE_LOCK", spy)
    return spy


def _delete(env, username: str, confirm: object = "__same__"):
    body = {"confirm": username if confirm == "__same__" else confirm}
    return env.client.delete(f"/api/users/{username}", json=body)


class TestDeleteProfile:
    def test_removes_every_location_and_every_row(self, del_app):
        bob = _seed_files(del_app, "bob")
        _seed_rows("bob")
        counts_with_bob_only = _table_counts()
        alice = _seed_files(del_app, "alice")
        _seed_rows("alice")
        assert _table_counts() != counts_with_bob_only

        r = _delete(del_app, "alice")

        assert r.status_code == 200, r.get_json()
        body = r.get_json()
        assert body["ok"] is True
        assert body["username"] == "alice"
        assert sorted(body["removed"]) == ["config", "database", "output", "personas", "resumes"]
        for path in alice.values():
            assert not path.exists(), path
        # Nothing of bob's moved, on disk or in any table.
        for path in bob.values():
            assert path.exists(), path
        assert (bob["resumes"] / "nested" / "file.txt").read_text(encoding="utf-8") == "bob resumes"
        assert _table_counts() == counts_with_bob_only
        assert del_app.client.get("/api/users").get_json() == ["bob"]

    def test_the_roots_themselves_survive(self, del_app):
        _seed_files(del_app, "alice")
        assert _delete(del_app, "alice").status_code == 200
        for root in (del_app.configs, del_app.resumes, del_app.output, del_app.personas):
            assert root.is_dir(), root

    def test_last_profile_can_be_deleted(self, del_app):
        _seed_files(del_app, "alice")
        _seed_rows("alice")
        assert _delete(del_app, "alice").status_code == 200
        assert del_app.client.get("/api/users").get_json() == []
        assert del_app.client.get("/api/candidates/roster").get_json() == {
            "candidates": [],
            "applications": [],
        }

    def test_user_with_only_a_config(self, del_app):
        (del_app.configs / "solo.config").write_text("{}", encoding="utf-8")
        r = _delete(del_app, "solo")
        assert r.status_code == 200, r.get_json()
        assert r.get_json()["removed"] == ["config"]
        assert not (del_app.configs / "solo.config").exists()

    @pytest.mark.parametrize("confirm", ["", "alic", "Alice", "alice ", None, 7, ["alice"]])
    def test_wrong_or_missing_typed_name_is_refused(self, del_app, confirm):
        alice = _seed_files(del_app, "alice")
        _seed_rows("alice")
        before = _table_counts()
        r = _delete(del_app, "alice", confirm=confirm)
        assert r.status_code == 400
        assert "error" in r.get_json()
        for path in alice.values():
            assert path.exists(), path
        assert _table_counts() == before

    def test_no_json_body_is_refused(self, del_app):
        alice = _seed_files(del_app, "alice")
        r = del_app.client.delete("/api/users/alice")
        assert r.status_code == 400
        assert alice["config"].exists()

    def test_unknown_user_is_404(self, del_app):
        r = _delete(del_app, "nobody")
        assert r.status_code == 404

    def test_a_name_not_in_stored_form_is_refused(self, del_app):
        # secure_filename("al ice") is "al_ice": the URL would name one profile and the typed
        # confirmation another. Only the stored form is accepted.
        al_ice = _seed_files(del_app, "al_ice")
        r = del_app.client.delete("/api/users/al%20ice", json={"confirm": "al ice"})
        assert r.status_code == 400
        assert al_ice["config"].exists()
        assert al_ice["resumes"].exists()

    def test_shipped_templates_are_never_removed(self, del_app):
        # A user can be named `bundled` (create_user allows it); in a checkout that user's
        # template directory IS the shipped templates' directory.
        assert del_app.bundled == del_app.personas / "bundled"
        paths = _seed_files(del_app, "bundled")
        shipped = del_app.bundled / "classic.docx"
        shipped.write_bytes(b"shipped")
        r = _delete(del_app, "bundled")
        assert r.status_code == 200, r.get_json()
        body = r.get_json()
        assert "personas" not in body["removed"]
        assert body["kept"] == ["personas"]
        assert shipped.read_bytes() == b"shipped"
        assert not paths["config"].exists()
        assert not paths["resumes"].exists()

    def test_a_directory_that_resolves_outside_its_root_is_refused(self, del_app, tmp_path):
        paths = _seed_files(del_app, "alice")
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "keep.txt").write_text("keep", encoding="utf-8")
        shutil.rmtree(paths["output"])
        _link_dir(outside, paths["output"])
        _seed_rows("alice")
        before = _table_counts()
        r = _delete(del_app, "alice")
        assert r.status_code == 403
        assert (outside / "keep.txt").read_text(encoding="utf-8") == "keep"
        # Refused before anything was removed.
        assert paths["config"].exists()
        assert paths["resumes"].exists()
        assert _table_counts() == before

    def test_a_directory_that_is_a_link_to_another_profile_is_refused(self, del_app):
        # The link stays inside the root, so a containment check alone would pass it.
        bob = _seed_files(del_app, "bob")
        alice = _seed_files(del_app, "alice")
        shutil.rmtree(alice["resumes"])
        _link_dir(bob["resumes"], alice["resumes"])
        r = _delete(del_app, "alice")
        assert r.status_code == 403
        assert (bob["resumes"] / "nested" / "file.txt").read_text(encoding="utf-8") == "bob resumes"
        assert alice["config"].exists()
        assert alice["output"].exists()

    def test_a_failed_removal_leaves_the_profile_listed_and_the_delete_repeatable(
        self, del_app, monkeypatch
    ):
        paths = _seed_files(del_app, "alice")
        _seed_rows("alice")
        real_rmtree = shutil.rmtree

        def _fail_on_output(path, *args, **kwargs):
            if Path(path).name == "alice" and Path(path).parent == del_app.output:
                raise PermissionError("locked")
            return real_rmtree(path, *args, **kwargs)

        monkeypatch.setattr(shutil, "rmtree", _fail_on_output)
        before = _table_counts()
        r = _delete(del_app, "alice")
        assert r.status_code == 500
        body = r.get_json()
        assert "output" in body["remaining"]
        assert "config" in body["remaining"]
        assert "database" in body["remaining"]
        assert "its output folder" in body["error"]
        assert "open in another program" in body["error"]
        # The rows go only once the folders are gone: a profile that is still listed still
        # has its corpus, so selecting it does not re-seed an empty one from the config.
        assert _table_counts() == before
        assert paths["config"].exists(), "the config goes last, so the profile is still listed"
        assert del_app.client.get("/api/users").get_json() == ["alice"]

        monkeypatch.setattr(shutil, "rmtree", real_rmtree)
        r2 = _delete(del_app, "alice")
        assert r2.status_code == 200, r2.get_json()
        for path in paths.values():
            assert not path.exists(), path

    def test_a_name_that_differs_only_in_case_is_not_the_profile(self, del_app):
        # On a case-insensitive filesystem `alice.config` "exists" when only `Alice.config`
        # does. The folders would go, and the database, which compares names exactly, would
        # keep every row. The stored name must match exactly.
        paths = _seed_files(del_app, "Alice")
        _seed_rows("Alice")
        before = _table_counts()
        r = _delete(del_app, "alice")
        assert r.status_code == 404
        for path in paths.values():
            assert path.exists(), path
        assert _table_counts() == before

    def test_shipped_templates_survive_a_profile_named_in_another_case(self, del_app):
        del_app.bundled.mkdir(parents=True)
        shipped = del_app.bundled / "classic.docx"
        shipped.write_bytes(b"shipped")
        if not (del_app.personas / "Bundled").exists():
            pytest.skip("case-sensitive filesystem: `Bundled` is not the shipped folder")
        (del_app.configs / "Bundled.config").write_text("{}", encoding="utf-8")
        r = _delete(del_app, "Bundled")
        assert r.status_code == 200, r.get_json()
        assert r.get_json()["kept"] == ["personas"]
        assert shipped.read_bytes() == b"shipped"

    def test_a_shared_file_with_the_profiles_name_is_left_alone(self, del_app):
        # `personas/cover_letter.html` is a shipped file, and a profile can carry that name.
        del_app.personas.mkdir(parents=True, exist_ok=True)
        shell = del_app.personas / "cover_letter.html"
        shell.write_text("<html></html>", encoding="utf-8")
        (del_app.configs / "cover_letter.html.config").write_text("{}", encoding="utf-8")
        r = _delete(del_app, "cover_letter.html")
        assert r.status_code == 200, r.get_json()
        assert r.get_json()["kept"] == ["personas"]
        assert shell.read_text(encoding="utf-8") == "<html></html>"
        assert not (del_app.configs / "cover_letter.html.config").exists()

    def test_a_stale_page_cannot_bring_a_deleted_profile_back(self, del_app):
        paths = _seed_files(del_app, "alice")
        assert _delete(del_app, "alice").status_code == 200
        r = del_app.client.put(
            "/api/users/alice/config", json={"name": "Alice", "email": "a@example.com"}
        )
        assert r.status_code == 404
        assert not paths["config"].exists()
        assert del_app.client.get("/api/users").get_json() == []

    def test_a_row_provisioned_in_the_gap_before_the_config_goes_is_not_left_behind(
        self, del_app, monkeypatch
    ):
        """Item 133's race, made to happen on purpose.

        Any request for the profile that arrives while its config still exists can create the
        row from that config (`_get_or_provision_candidate`). Here one arrives at the last
        possible moment: inside the unlink of the config, after the route has deleted the row.
        It must wait for the delete to finish and then create nothing, so the route never has
        a row to mop up. What it gets is what any request for a profile with no config gets:
        the import's `FileNotFoundError`.
        """
        import threading

        from onboarding import corpus_import

        paths = _seed_files(del_app, "alice")
        _seed_rows("alice")
        spy = _install_spy_lock(monkeypatch)
        real_unlink = Path.unlink
        real_import = corpus_import.import_candidate_from_config
        seen: dict[str, object] = {}
        config_there_when_the_import_ran: list[bool] = []

        def _recording_import(*args, **kwargs):
            config_there_when_the_import_ran.append(paths["config"].exists())
            return real_import(*args, **kwargs)

        monkeypatch.setattr(corpus_import, "import_candidate_from_config", _recording_import)

        def _provision() -> None:
            from db.session import get_session
            from web_infra.provisioning import _get_or_provision_candidate

            s = get_session()
            try:
                row = _get_or_provision_candidate(s, "alice", configs_dir=del_app.configs)
                s.commit()
                seen["row"] = row
            except Exception as exc:  # the thread's failure is the test's to report
                seen["error"] = exc
            finally:
                s.close()

        worker = threading.Thread(target=_provision)

        def _unlink_with_a_request_waiting(self, *args, **kwargs):
            if self == paths["config"]:
                # No timed wait decides this test. The delete must be the lock's holder
                # here, and the other request must be seen arriving at the lock, which it
                # then cannot pass until the delete lets go.
                seen["the_delete_holds_the_lock"] = spy.owner == threading.get_ident()
                spy.arrived.clear()
                worker.start()
                seen["the_request_reached_the_lock"] = spy.arrived.wait(timeout=30.0)
            return real_unlink(self, *args, **kwargs)

        monkeypatch.setattr(Path, "unlink", _unlink_with_a_request_waiting)
        r = _delete(del_app, "alice")
        monkeypatch.setattr(Path, "unlink", real_unlink)
        worker.join(timeout=30.0)

        assert "the_delete_holds_the_lock" in seen, "the interleaving did not happen"
        assert not worker.is_alive(), "the waiting request never returned"
        assert seen["the_delete_holds_the_lock"] is True
        assert seen["the_request_reached_the_lock"] is True, (
            "row creation did not take the lock the delete holds"
        )
        assert config_there_when_the_import_ran == [False], (
            "the import ran while the config was still there, or did not run once"
        )
        assert "row" not in seen, "a row was created for a profile that was being deleted"
        assert isinstance(seen.get("error"), FileNotFoundError), seen
        assert r.status_code == 200, r.get_json()
        assert not paths["config"].exists()
        assert _table_counts()["candidate"] == 0, "a row with no profile behind it was left"

    def test_a_save_that_straddles_a_delete_does_not_bring_the_config_back(
        self, del_app, monkeypatch
    ):
        """`PUT /config` checks the user, validates, then writes. Here the profile is deleted
        between the check and the write. The write must not re-create the config."""
        import threading

        import blueprints.users as users_module

        paths = _seed_files(del_app, "alice")
        spy = _install_spy_lock(monkeypatch)
        real_validate = users_module.validate_config
        real_save = users_module._save_config
        held_at_save: list[bool] = []

        def _deleted_meanwhile(config):
            paths["config"].unlink()
            return real_validate(config)

        def _recording_save(*args, **kwargs):
            held_at_save.append(spy.owner == threading.get_ident())
            return real_save(*args, **kwargs)

        monkeypatch.setattr(users_module, "validate_config", _deleted_meanwhile)
        monkeypatch.setattr(users_module, "_save_config", _recording_save)
        r = del_app.client.put(
            "/api/users/alice/config", json={"name": "Alice", "email": "a@example.com"}
        )

        assert r.status_code == 404, r.get_json()
        assert not paths["config"].exists(), "the save brought a deleted profile back"
        assert held_at_save == []

    def test_a_save_writes_the_config_under_the_lock(self, del_app, monkeypatch):
        import threading

        import blueprints.users as users_module

        paths = _seed_files(del_app, "alice")
        spy = _install_spy_lock(monkeypatch)
        real_save = users_module._save_config
        held_at_save: list[bool] = []

        def _recording_save(*args, **kwargs):
            held_at_save.append(spy.owner == threading.get_ident())
            return real_save(*args, **kwargs)

        monkeypatch.setattr(users_module, "_save_config", _recording_save)
        r = del_app.client.put(
            "/api/users/alice/config", json={"name": "Alice", "email": "a@example.com"}
        )

        assert r.status_code == 200, r.get_json()
        assert held_at_save == [True]
        assert json.loads(paths["config"].read_text(encoding="utf-8"))["email"] == "a@example.com"

    def test_creating_a_profile_checks_and_writes_under_the_lock(self, del_app, monkeypatch):
        import threading

        import blueprints.users as users_module

        spy = _install_spy_lock(monkeypatch)
        real_save = users_module._save_config
        held_at_save: list[bool] = []

        def _recording_save(*args, **kwargs):
            held_at_save.append(spy.owner == threading.get_ident())
            return real_save(*args, **kwargs)

        monkeypatch.setattr(users_module, "_save_config", _recording_save)
        r = del_app.client.post("/api/users", json={"username": "carol", "name": "Carol"})

        assert r.status_code == 200, r.get_json()
        assert held_at_save == [True]

    def test_an_upload_that_straddles_a_delete_leaves_nothing_behind(self, del_app, monkeypatch):
        """`POST /api/upload` checks the user, then makes the résumé folder, saves the file
        and updates the config. Here the profile is deleted right after the check."""
        import io

        import blueprints.corpus.curation as curation_module

        paths = _seed_files(del_app, "alice")
        real_secure = curation_module.secure_filename

        def _deleted_meanwhile(name):
            paths["config"].unlink(missing_ok=True)
            shutil.rmtree(paths["resumes"], ignore_errors=True)
            return real_secure(name)

        monkeypatch.setattr(curation_module, "secure_filename", _deleted_meanwhile)
        r = del_app.client.post(
            "/api/upload",
            data={"username": "alice", "file": (io.BytesIO(b"# Alice"), "resume.md")},
            content_type="multipart/form-data",
        )

        assert r.status_code == 400, r.get_data(as_text=True)[:200]
        assert not paths["resumes"].exists(), "the upload re-made a deleted profile's folder"
        assert not paths["config"].exists()

    def test_a_request_past_its_user_check_creates_no_row_once_the_config_is_gone(self, del_app):
        """A request that passed its user check while the config was there and reaches
        provisioning after the delete has finished. The import raises for the missing config
        before it adds anything, so no row is left. Pinned, not changed: this held before the
        lock too (`docs/dev/diagnosis/reserved-profile-names.md`, O-4)."""
        from db.session import get_session
        from web_infra.provisioning import _get_or_provision_candidate

        _seed_files(del_app, "alice")
        _seed_rows("alice")
        assert _delete(del_app, "alice").status_code == 200

        s = get_session()
        try:
            with pytest.raises(FileNotFoundError):
                _get_or_provision_candidate(s, "alice", configs_dir=del_app.configs)
            s.commit()
        finally:
            s.close()
        assert _table_counts()["candidate"] == 0

    def test_a_failed_row_delete_leaves_the_profile_listed_and_the_delete_repeatable(
        self, del_app, monkeypatch
    ):
        """The row is deleted once, while the config still exists. If that statement fails the config stays, so the profile is still listed and the person
        can delete it again."""
        import blueprints.users as users_module

        paths = _seed_files(del_app, "alice")
        _seed_rows("alice")
        real = users_module._delete_candidate_row
        calls: list[str] = []

        def _fail_first_time(username: str) -> int:
            calls.append(username)
            if len(calls) == 1:
                raise RuntimeError("the row delete failed")
            return real(username)

        monkeypatch.setattr(users_module, "_delete_candidate_row", _fail_first_time)
        r = _delete(del_app, "alice")

        assert r.status_code == 500, r.get_data(as_text=True)[:200]
        body = r.get_json()
        assert body is not None, "the failure was answered as a bare error page"
        assert "database" in body["remaining"]
        # Not SQLite's busy answer, so the message does not claim it is, nor an open file.
        assert "database error" in body["error"]
        assert "busy" not in body["error"]
        assert "open" not in body["error"]
        assert paths["config"].exists()
        assert del_app.client.get("/api/users").get_json() == ["alice"]
        assert _table_counts()["candidate"] == 1

        again = _delete(del_app, "alice")
        assert again.status_code == 200, again.get_json()
        assert calls == ["alice", "alice"]
        assert _table_counts()["candidate"] == 0

    def test_a_config_that_cannot_be_removed_is_named(self, del_app, monkeypatch):
        paths = _seed_files(del_app, "alice")
        _seed_rows("alice")
        real_unlink = Path.unlink

        def _fail_on_config(self, *args, **kwargs):
            if self.name == "alice.config":
                raise PermissionError("locked")
            return real_unlink(self, *args, **kwargs)

        monkeypatch.setattr(Path, "unlink", _fail_on_config)
        r = _delete(del_app, "alice")
        assert r.status_code == 500
        body = r.get_json()
        assert body["remaining"] == ["config"]
        assert "settings file" in body["error"]
        assert "open in another program" in body["error"]
        assert "are still there" not in body["error"]

        monkeypatch.setattr(Path, "unlink", real_unlink)
        assert _delete(del_app, "alice").status_code == 200
        assert not paths["config"].exists()

    @pytest.mark.parametrize("name", ["example", "testuser"])
    def test_the_sample_profiles_are_refused(self, del_app, name):
        """`configs/example.config` and `configs/testuser.config` are tracked files, and a
        source checkout lists them as profiles. Deleting one would dirty the checkout, so the
        route refuses them by name, with the typed name correct and before anything is removed."""
        paths = _seed_files(del_app, name)
        _seed_rows(name)
        before = _table_counts()
        r = _delete(del_app, name)
        assert r.status_code == 403, r.get_json()
        assert "sample profile" in r.get_json()["error"]
        for path in paths.values():
            assert path.exists(), path
        assert _table_counts() == before
        assert del_app.client.get("/api/users").get_json() == [name]

    def test_a_name_that_only_contains_a_sample_name_is_not_refused(self, del_app):
        _seed_files(del_app, "example2")
        assert _delete(del_app, "example2").status_code == 200

    def test_delete_uses_a_bounded_number_of_statements(self, del_app):
        """The cascade is the database's work: the route does not walk child rows."""
        from sqlalchemy import event

        from db.session import get_engine

        _seed_files(del_app, "alice")
        _seed_rows("alice")
        statements: list[str] = []

        def _record(_conn, _cursor, statement, *_rest):
            statements.append(statement)

        engine = get_engine()
        event.listen(engine, "before_cursor_execute", _record)
        try:
            assert _delete(del_app, "alice").status_code == 200
        finally:
            event.remove(engine, "before_cursor_execute", _record)
        deletes = [s for s in statements if s.lstrip().upper().startswith("DELETE")]
        # One: the row and the config go under the provisioning lock, so there is no row
        # re-created in between to delete a second time. No walk over child rows.
        assert len(deletes) == 1, deletes
        assert len(statements) <= 8, statements


def _application_rows() -> list[tuple[int, str]]:
    """`(application id, owner's username)` for every application, by id."""
    from db.models import Application, Candidate
    from db.session import get_session

    s = get_session()
    try:
        rows = (
            s.query(Application.id, Candidate.username)
            .join(Candidate, Candidate.id == Application.candidate_id)
            .order_by(Application.id)
            .all()
        )
        return [(int(app_id), str(username)) for app_id, username in rows]
    finally:
        s.close()


class TestWhatADeleteLeavesReachable:
    """Item 133, the points its 2026-12-12 entry lists as not covered. Each test records what
    the code was seen to do (`docs/dev/diagnosis/profile-delete-uncovered.md`)."""

    def test_an_application_id_is_handed_to_the_next_profile(self, del_app):
        """Point 1. `application.id` is a plain integer key, so the database gives the id a
        delete freed to the next application made, and the id-keyed routes answer for
        whoever holds it now."""
        _seed_files(del_app, "alice")
        _seed_rows("alice")
        before = _application_rows()
        assert [owner for _, owner in before] == ["alice"]
        stale_id = before[0][0]

        assert _delete(del_app, "alice").status_code == 200
        assert del_app.client.get(f"/api/applications/{stale_id}").status_code == 404

        _seed_files(del_app, "bob")
        _seed_rows("bob")
        assert _application_rows() == [(stale_id, "bob")]
        answer = del_app.client.get(f"/api/applications/{stale_id}")
        assert answer.status_code == 200
        assert answer.get_json()["candidate_username"] == "bob"

    def test_a_delete_that_meets_a_busy_database_loses_nothing_and_can_be_repeated(self, del_app):
        """Point 2. Another connection holds the database's write lock for the whole delete."""
        import sqlite3

        from db.session import get_engine

        paths = _seed_files(del_app, "alice")
        _seed_rows("alice")
        blocker = sqlite3.connect(str(get_engine().url.database), timeout=0.1, isolation_level=None)
        try:
            blocker.execute("BEGIN IMMEDIATE")
            r = _delete(del_app, "alice")
        finally:
            blocker.execute("ROLLBACK")
            blocker.close()

        assert r.status_code == 500
        body = r.get_json()
        assert body["remaining"] == ["database", "config"]
        assert sorted(body["removed"]) == ["output", "personas", "resumes"]
        # The message names the real cause and what to do, not an open file (run D1).
        assert "busy" in body["error"]
        assert "Wait" in body["error"]
        assert "open" not in body["error"]
        assert "career corpus and applications are still there" in body["error"]
        # The folders are gone; the rows and the config are whole; the profile is listed.
        assert not paths["resumes"].exists()
        assert not paths["output"].exists()
        assert not paths["personas"].exists()
        assert paths["config"].exists()
        assert del_app.client.get("/api/users").get_json() == ["alice"]
        counts = _table_counts()
        assert (counts["candidate"], counts["application"], counts["bullet"]) == (1, 1, 1)

        # With the database free again, the same delete finishes the job.
        again = _delete(del_app, "alice")
        assert again.status_code == 200, again.get_json()
        assert _table_counts()["candidate"] == 0
        assert not paths["config"].exists()

    @pytest.mark.parametrize("left", ["database", "resumes", "output", "personas"])
    def test_a_name_with_something_left_under_it_is_refused(self, del_app, left):
        """Point 3. A row, or a folder that holds something, under a name with no config is
        what a config removed by hand leaves behind. The name is refused, the answer says
        what is left, and nothing is created or changed."""
        if left == "database":
            _seed_rows("ghost")
        else:
            folder = getattr(del_app, left) / "ghost"
            folder.mkdir(parents=True)
            (folder / "kept.txt").write_text("from before", encoding="utf-8")
        counts = _table_counts()

        r = del_app.client.post("/api/users", json={"username": "ghost", "name": "New Person"})

        assert r.status_code == 409, r.get_json()
        body = r.get_json()
        assert body["leftovers"] == [left]
        assert "ghost" in body["error"]
        assert not (del_app.configs / "ghost.config").exists()
        assert del_app.client.get("/api/users").get_json() == []
        assert _table_counts() == counts
        if left != "database":
            assert (getattr(del_app, left) / "ghost" / "kept.txt").read_text(
                encoding="utf-8"
            ) == "from before"

    def test_the_refusal_lists_everything_left_in_one_answer(self, del_app):
        paths = _seed_files(del_app, "ghost")
        _seed_rows("ghost")
        paths["config"].unlink()

        r = del_app.client.post("/api/users", json={"username": "ghost", "name": "New Person"})

        assert r.status_code == 409, r.get_json()
        assert r.get_json()["leftovers"] == ["resumes", "output", "personas", "database"]

    @pytest.mark.parametrize("root", ["resumes", "output", "personas"])
    @pytest.mark.parametrize("kind", ["empty folder", "file"])
    def test_an_empty_folder_or_a_file_of_that_name_refuses_the_name(self, del_app, root, kind):
        """The stricter reading (run D1; "Fix before the alpha"). The answer says which of the
        two is in the way and where, and what was there is untouched."""
        there = getattr(del_app, root) / "ghost"
        there.parent.mkdir(parents=True, exist_ok=True)
        if kind == "file":
            there.write_text("a file, not a folder", encoding="utf-8")
        else:
            there.mkdir()

        r = del_app.client.post("/api/users", json={"username": "ghost", "name": "New Person"})

        assert r.status_code == 409, r.get_json()
        body = r.get_json()
        assert body["leftovers"] == [root]
        assert f"the {kind} {there.parent.name}/ghost" in body["error"]
        assert del_app.client.get("/api/users").get_json() == []
        assert there.is_dir() == (kind == "empty folder")
        if kind == "file":
            assert there.read_text(encoding="utf-8") == "a file, not a folder"

    def test_a_deleted_name_can_be_used_again(self, del_app):
        """The stricter reading must not refuse the name a finished delete freed."""
        _seed_files(del_app, "alice")
        _seed_rows("alice")
        assert _delete(del_app, "alice").status_code == 200
        r = del_app.client.post("/api/users", json={"username": "alice", "name": "Alice"})
        assert r.status_code == 200, r.get_json()

    def test_the_leftovers_check_adds_one_statement_and_no_per_row_work(self, del_app):
        """One lookup by the indexed username, whatever the database holds."""
        from sqlalchemy import event

        from db.session import get_engine

        for name in ("alice", "bob", "carol"):
            _seed_rows(name)
        statements: list[str] = []

        def _record(_conn, _cursor, statement, *_rest):
            statements.append(statement)

        engine = get_engine()
        event.listen(engine, "before_cursor_execute", _record)
        try:
            r = del_app.client.post("/api/users", json={"username": "dave", "name": "Dave"})
        finally:
            event.remove(engine, "before_cursor_execute", _record)

        assert r.status_code == 200, r.get_json()
        selects = [s for s in statements if s.lstrip().upper().startswith("SELECT")]
        assert len(selects) == 1, statements
