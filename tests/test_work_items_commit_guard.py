"""The commit-time backlog check (`block-failing-work-items`, run A3 unit `items6`).

Commit `d6f52542` went in while `work_items check` was failing. These tests drive the real
pre-commit entry (`git_hook.main`) over a throwaway repository, so each one says whether a
commit goes through.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import work_items
from scripts.enforcement.adapters import git_hook
from tests.test_work_items import _item_text, _write_deferral, _write_item, _write_open_epic

_GUARD = "block-failing-work-items"
_WORK = "docs/dev/work"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout


def _write_board(work: Path) -> None:
    items, errors = work_items.structural_errors(work / "items")
    assert errors == []
    (work / "BOARD.md").write_text(work_items.render_board(items), encoding="utf-8", newline="\n")


@pytest.fixture(scope="module")
def seeded(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The starting repository, built once: `feat/x`, a valid backlog. Only copied."""
    root = tmp_path_factory.mktemp("seed") / "repo"
    work = root / _WORK
    work.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "core.autocrlf", "false")
    _write_open_epic(work)
    _write_item(work, "0002-child.md", _item_text(id=2, extra="epic = 36\n"))
    _write_board(work)
    (root / "a.txt").write_text("a\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "seed", "--no-verify")
    _git(root, "checkout", "-q", "-b", "feat/x")
    return root


@pytest.fixture
def repo(seeded: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """This test's own copy, with the hook run from its root, as git runs it."""
    root = tmp_path / "repo"
    shutil.copytree(seeded, root)
    monkeypatch.chdir(root)
    return root


def _pre_commit() -> int:
    return git_hook.main(["git_hook.py", "pre-commit"])


class TestHonestCommitsPass:
    def test_a_new_item_with_its_board(self, repo: Path) -> None:
        _write_item(repo / _WORK, "0003-new.md", _item_text(id=3))
        _write_board(repo / _WORK)
        _git(repo, "add", ".")
        assert _pre_commit() == 0

    def test_a_stale_board_under_a_valid_deferral(self, repo: Path) -> None:
        """The same exemption the gate's check honors: the marker is read here too."""
        _write_item(repo / _WORK, "0003-new.md", _item_text(id=3))
        _write_deferral(repo / _WORK)
        _git(repo, "add", ".")
        assert _pre_commit() == 0

    def test_a_failing_backlog_with_no_work_file_staged(self, repo: Path) -> None:
        """Another file's commit is not held up by backlog work in progress."""
        _write_item(repo / _WORK, "0003-new.md", _item_text(id=3))
        (repo / "a.txt").write_text("b\n", encoding="utf-8")
        _git(repo, "add", "a.txt")
        assert _pre_commit() == 0


class TestAFailingBacklogIsRefused:
    def test_an_item_staged_without_its_board(
        self, repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _write_item(repo / _WORK, "0003-new.md", _item_text(id=3))
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        err = capsys.readouterr().err
        assert _GUARD in err and "BOARD.md is stale" in err

    def test_an_item_that_breaks_a_rule(
        self, repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _write_item(repo / _WORK, "0003-new.md", _item_text(id=3, extra="epic = 99\n"))
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        assert "epic 99 not found" in capsys.readouterr().err

    def test_a_deleted_item_that_others_name(
        self, repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _git(repo, "rm", "-q", f"{_WORK}/items/0036-epic.md")
        assert _pre_commit() == 1
        assert "epic 36 not found" in capsys.readouterr().err

    def test_a_board_edited_by_hand(self, repo: Path) -> None:
        (repo / _WORK / "BOARD.md").write_text("by hand\n", encoding="utf-8")
        _git(repo, "add", ".")
        assert _pre_commit() == 1

    def test_an_item_that_cannot_be_read(
        self, repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        (repo / _WORK / "items" / "0003-new.md").write_bytes(b"\xff\xfe\xfa")
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        assert _GUARD in capsys.readouterr().err

    def test_an_index_git_cannot_read(self, repo: Path) -> None:
        from scripts.enforcement.guards import block_failing_work_items as guard

        (repo / ".git" / "index").write_bytes(b"not an index")
        assert guard.git_precommit_check().blocked


class TestACleanMergeIsChecked:
    """git runs `pre-merge-commit` for a merge without conflicts, and not `pre-commit`."""

    @pytest.fixture(autouse=True)
    def two_sides(self, repo: Path) -> None:
        """`feat/y` adds an item without its board; `feat/x` changes another file."""
        _git(repo, "checkout", "-q", "-b", "feat/y")
        _write_item(repo / _WORK, "0003-new.md", _item_text(id=3))
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "theirs", "--no-verify")
        _git(repo, "checkout", "-q", "feat/x")
        (repo / "a.txt").write_text("b\n", encoding="utf-8")
        _git(repo, "commit", "-q", "-a", "-m", "ours", "--no-verify")

    def _merge(self, repo: Path) -> subprocess.CompletedProcess[str]:
        """A real merge, with this checkout's adapter as the repository's only hook."""
        hook = repo / ".git" / "hooks" / "pre-merge-commit"
        hook.parent.mkdir(exist_ok=True)
        python, adapter = Path(sys.executable).as_posix(), Path(git_hook.__file__).as_posix()
        hook.write_bytes(f'#!/bin/sh\nexec "{python}" "{adapter}" pre-merge-commit\n'.encode())
        hook.chmod(0o755)
        return subprocess.run(
            ["git", "merge", "--no-ff", "-m", "merge", "feat/y"],
            cwd=repo,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_one_that_leaves_a_failing_backlog_is_refused(self, repo: Path) -> None:
        head = _git(repo, "rev-parse", "HEAD")
        done = self._merge(repo)
        assert done.returncode != 0
        assert _GUARD in done.stderr and "BOARD.md is stale" in done.stderr
        assert _git(repo, "rev-parse", "HEAD") == head

    def test_one_that_leaves_a_valid_backlog_goes_through(self, repo: Path) -> None:
        _git(repo, "checkout", "-q", "feat/y")
        _write_board(repo / _WORK)
        _git(repo, "commit", "-q", "-a", "-m", "their board", "--no-verify")
        _git(repo, "checkout", "-q", "feat/x")
        done = self._merge(repo)
        assert done.returncode == 0, done.stderr
        assert len(_git(repo, "rev-list", "--parents", "-1", "HEAD").split()) == 3


class TestStatedLimit:
    def test_the_working_tree_is_judged_not_the_index(self, repo: Path) -> None:
        """A regenerated board left unstaged passes. Pinned so the documented limit stays true."""
        _write_item(repo / _WORK, "0003-new.md", _item_text(id=3))
        _write_board(repo / _WORK)
        _git(repo, "add", f"{_WORK}/items")
        assert _pre_commit() == 0


class TestCost:
    def test_the_backlog_is_not_read_when_no_work_file_is_staged(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from scripts.enforcement.guards import block_failing_work_items as guard

        (repo / "a.txt").write_text("b\n", encoding="utf-8")
        _git(repo, "add", ".")
        monkeypatch.setattr(work_items, "check", lambda *_a: pytest.fail("backlog read"))
        assert not guard.git_precommit_check().blocked
