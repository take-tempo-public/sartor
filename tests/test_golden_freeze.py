"""Freezing the golden set, and the check against git history that keeps it frozen (item 194, scope 6).

Every repository here is a throwaway one in ``tmp_path``. The one test that reads the committed suite's
history is `test_the_committed_suite_matches_its_frozen_version`: it passes while the set is ``draft`` and
has never been frozen, and holds it to the frozen version from the commit that freezes it.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from evals import golden_author as ga
from evals import golden_set as gs
from tests.test_golden_set import _manifest, _suite


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(  # noqa: S603 - fixed argv, a throwaway repository
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()


def _commit(root: Path, message: str) -> str:
    _git(root.parent, "add", "-A")
    _git(root.parent, "commit", "-q", "--no-gpg-sign", "-m", message)
    return _git(root.parent, "rev-parse", "HEAD")


@pytest.fixture
def draft(tmp_path: Path) -> Path:
    """A sound draft suite, committed in its own repository."""
    root = _suite(tmp_path / "repo", "mid")
    _git(root.parent, "init", "-q", "-b", "main")
    _git(root.parent, "config", "core.autocrlf", "false")
    _commit(root, "draft")
    return root


@pytest.fixture
def frozen(draft: Path) -> Path:
    gs.freeze(draft)
    _commit(draft, "freeze")
    return draft


def _set_manifest(root: Path, **changes: Any) -> None:
    """Rewrite the manifest behind the writers' back, as a hand edit would."""
    gs._write(root / "manifest.json", gs.canonical_json(gs.load_manifest(root) | changes))


def _rewrite_resume(root: Path) -> str:
    """Rewrite one fixture file AND its manifest hash together: the case only history can see."""
    path = next((root / "fixtures").glob("*/resume.md"))
    gs._write(path, path.read_text(encoding="utf-8") + "\nan edit\n")
    _set_manifest(root, files=gs.tracked_files(root))
    return path.relative_to(root).as_posix()


class TestFreeze:
    def test_a_sound_draft_is_frozen_and_stays_sound(self, draft: Path) -> None:
        before = gs.load_manifest(draft)
        gs.freeze(draft)
        assert gs.load_manifest(draft) == before | {"status": "frozen"}
        assert gs.check_suite(draft) == []
        assert gs.check_history(draft) == []  # not committed yet: nothing to hold it to

    def test_an_unsound_draft_is_refused_and_not_written(self, draft: Path) -> None:
        path = next((draft / "fixtures").glob("*/resume.md"))
        gs._write(path, "changed\n")
        before = (draft / "manifest.json").read_bytes()
        with pytest.raises(ValueError, match="differs from a fresh render"):
            gs.freeze(draft)
        assert (draft / "manifest.json").read_bytes() == before

    def test_a_waiver_is_refused(self, draft: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _set_manifest(draft, pilot_waivers=["a:b"])
        monkeypatch.setattr(gs, "check_suite", lambda root: [])
        with pytest.raises(ValueError, match="waiver"):
            gs.freeze(draft)

    def test_a_suite_with_no_cells_is_refused(self, tmp_path: Path) -> None:
        root = tmp_path / "golden-v1"
        gs.write_manifest(root, _manifest())
        with pytest.raises(ValueError, match="no cells"):
            gs.freeze(root)

    def test_a_frozen_suite_is_not_frozen_again(self, frozen: Path) -> None:
        with pytest.raises(gs.FrozenSuiteError):
            gs.freeze(frozen)

    def test_a_suite_set_back_to_draft_cannot_be_frozen_over_the_first_version(
        self, frozen: Path
    ) -> None:
        _set_manifest(frozen, status="draft")
        with pytest.raises(ValueError, match="frozen at"):
            gs.freeze(frozen)

    def test_the_command(self, draft: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert gs.main(["freeze", "--root", str(draft)]) == 0
        assert gs.load_manifest(draft)["status"] == "frozen"
        assert gs.main(["freeze", "--root", str(draft)]) == 1
        assert "frozen" in capsys.readouterr().err


class TestWritersRefuseAFrozenSuite:
    def test_every_writer(self, frozen: Path) -> None:
        cell = gs.cell_names(frozen)[0]
        before = gs.tracked_files(frozen)
        with pytest.raises(gs.FrozenSuiteError):
            gs.write_cell(frozen, *gs.load_cell(frozen, cell))
        with pytest.raises(gs.FrozenSuiteError):
            gs.write_pairs(frozen, gs.load_manifest(frozen))
        with pytest.raises(gs.FrozenSuiteError):
            gs.write_manifest(frozen, gs.load_manifest(frozen) | {"status": "draft"})
        assert gs.tracked_files(frozen) == before
        for command in ("pairs", "manifest"):
            assert gs.main([command, "--root", str(frozen)]) == 1

    def test_the_paid_author_refuses_before_it_builds_a_client(
        self, frozen: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        from evals import runner

        monkeypatch.setattr(runner, "_get_client", lambda: pytest.fail("a client was built"))
        argv = ["--root", str(frozen), "--cell", "demo-ops:entry", "--max-spend", "1"]
        assert ga.main([*argv, "--max-total-spend", "1", "--confirm-paid"]) == 1
        assert "frozen" in capsys.readouterr().err


class TestHistory:
    def test_an_untouched_frozen_suite_passes(self, frozen: Path) -> None:
        assert gs.check_history(frozen) == []

    def test_a_draft_that_was_never_frozen_may_change(self, draft: Path) -> None:
        _rewrite_resume(draft)
        _commit(draft, "edit a draft")
        assert gs.check_history(draft) == []

    @pytest.mark.parametrize("committed", [False, True])
    def test_a_file_rewritten_with_its_hash_is_found(self, frozen: Path, committed: bool) -> None:
        name = _rewrite_resume(frozen)
        if committed:
            _commit(frozen, "rewrite")
        # The manifest agrees with the disk, so the hash check alone sees nothing.
        assert not [p for p in gs.check_suite(frozen) if "since the manifest was written" in p]
        assert any(name in p and "changed" in p for p in gs.check_history(frozen))

    def test_a_file_added_or_removed_is_found(self, frozen: Path) -> None:
        removed = next((frozen / "fixtures").glob("*/jd.txt"))
        removed.unlink()
        gs._write(frozen / "facts" / "new.json", "{}\n")
        _set_manifest(frozen, files=gs.tracked_files(frozen))
        problems = "\n".join(gs.check_history(frozen))
        assert f"{removed.relative_to(frozen).as_posix()} was removed" in problems
        assert "facts/new.json was added" in problems

    def test_a_file_changed_without_its_hash_is_found_too(self, frozen: Path) -> None:
        gs._write(frozen / "facts" / "demo-ops.json", "{}\n")
        assert any("facts/demo-ops.json changed" in p for p in gs.check_history(frozen))

    def test_back_to_draft_is_found(self, frozen: Path) -> None:
        _set_manifest(frozen, status="draft")
        _commit(frozen, "unfreeze")
        assert any("manifest key 'status'" in p for p in gs.check_history(frozen))

    def test_a_second_freeze_does_not_replace_the_first(self, frozen: Path) -> None:
        first = _git(frozen.parent, "rev-parse", "HEAD")
        _set_manifest(frozen, status="draft")
        _commit(frozen, "unfreeze")
        _rewrite_resume(frozen)
        _set_manifest(frozen, status="frozen")
        _commit(frozen, "freeze again")
        problems = gs.check_history(frozen)
        assert problems and all(first[:12] in p for p in problems)

    def _side_branch_freeze(self, draft: Path, *merge: str) -> None:
        repo = draft.parent
        _git(repo, "checkout", "-q", "-b", "side")
        gs.freeze(draft)
        _commit(draft, "freeze")
        _git(repo, "checkout", "-q", "main")
        (repo / "other.txt").write_text("x", encoding="utf-8")
        _commit(draft, "main moves")
        _git(repo, "merge", "-q", *merge, "--no-edit", "--no-gpg-sign", "side")

    def test_a_freeze_on_a_merged_branch_binds(self, draft: Path) -> None:
        self._side_branch_freeze(draft)
        assert gs.check_history(draft) == []
        name = _rewrite_resume(draft)
        assert any(name in p for p in gs.check_history(draft))

    def test_a_merge_that_drops_the_freeze_is_found(self, draft: Path) -> None:
        # `-s ours` leaves the manifest equal to main's, so git's default history hides the freeze.
        self._side_branch_freeze(draft, "-s", "ours")
        assert any("manifest key 'status'" in p for p in gs.check_history(draft))

    def test_a_deleted_manifest_is_found(self, frozen: Path) -> None:
        (frozen / "manifest.json").unlink()
        _commit(frozen, "delete")
        assert any("manifest.json" in p for p in gs.check_history(frozen))

    def test_a_shallow_clone_is_a_problem_not_a_pass(self, frozen: Path, tmp_path: Path) -> None:
        _set_manifest(frozen, status="draft")
        _commit(frozen, "unfreeze")
        clone = tmp_path / "clone"
        _git(tmp_path, "clone", "-q", "--depth", "1", frozen.parent.as_uri(), str(clone))
        assert any("shallow" in p for p in gs.check_history(clone / frozen.name))

    def test_outside_git_a_draft_passes_and_a_frozen_suite_cannot_be_checked(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(gs, "_checkout_of", lambda root: None)
        root = tmp_path / "golden-v1"
        gs._write(root / "manifest.json", gs.canonical_json(_manifest("draft")))
        assert gs.check_history(root) == []
        gs._write(root / "manifest.json", gs.canonical_json(_manifest("frozen")))
        assert any("not in a git checkout" in p for p in gs.check_history(root))

    def test_a_git_that_cannot_run_is_a_problem(
        self, draft: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def no_git(*args: Any, **kwargs: Any) -> Any:
            raise FileNotFoundError("git")

        monkeypatch.setattr(subprocess, "run", no_git)
        assert any("cannot be read" in p for p in gs.check_history(draft))

    def test_the_check_command_reports_it(
        self, frozen: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert gs.main(["check", "--root", str(frozen)]) == 0
        _set_manifest(frozen, status="draft")
        assert gs.main(["check", "--root", str(frozen)]) == 1
        assert "frozen at" in capsys.readouterr().err


def test_the_committed_suite_matches_its_frozen_version() -> None:
    """No skip: a deleted manifest of a frozen set must fail here. Needs full history (CI fetches it)."""
    assert gs.check_history(gs.SUITE_DIR) == []
