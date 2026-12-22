"""Item 226: the commit-time guards' two gaps (run a2-guards, unit commit226).

Reproduced on 2026-12-21 through the live hook (`docs/dev/diagnosis/run-a2-guards/commit226.md`):
a file renamed and edited in one commit (`R089`) was dropped by `staged_files`'s `ACM` filter, so
`ruff-changed` let a staged lint error through; and `ruff-changed` did not act on
`git -C <dir> commit` or `git -c k=v commit`, which `block-personal-detail` matches.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts.enforcement import gitutil
from scripts.enforcement.guards import ruff_changed
from scripts.enforcement.guards.result import GuardResult

GC = "git " + "commit"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603 - fixed argv, local git
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    _git(tmp_path, "init", "-q", "-b", "feat/t")
    _git(tmp_path, "config", "user.email", "t@example.com")
    _git(tmp_path, "config", "user.name", "T")
    (tmp_path / "a.py").write_text("".join(f"x{i} = {i}\n" for i in range(12)), newline="\n")
    (tmp_path / "gone.py").write_text("y = 1\n", newline="\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "init")
    monkeypatch.chdir(tmp_path)  # staged_files reads the process's repository
    return tmp_path


def test_a_renamed_and_edited_file_is_listed(repo: Path) -> None:
    _git(repo, "mv", "a.py", "b.py")
    with open(repo / "b.py", "a", newline="\n") as fh:
        fh.write("import os\n")
    _git(repo, "add", "b.py")
    assert _git(repo, "diff", "--cached", "--name-status").startswith("R"), "not staged as a rename"
    assert gitutil.staged_files() == ["b.py"]
    assert gitutil.staged_files(pathspec="*.py") == ["b.py"]


def test_a_pure_rename_is_listed_under_its_new_name(repo: Path) -> None:
    _git(repo, "mv", "a.py", "c.py")
    assert gitutil.staged_files() == ["c.py"]


def test_a_deletion_is_still_left_out(repo: Path) -> None:
    _git(repo, "rm", "-q", "gone.py")
    assert gitutil.staged_files() == []


@pytest.mark.parametrize(
    "command",
    [
        f"{GC} -m x",
        "git -C some/dir commit -m x",
        "git -c core.quotepath=off commit -m x",
        "git --no-pager commit -m x",
        f"cd somewhere && {GC} -m x",
    ],
)
def test_ruff_changed_acts_on_every_commit_form(
    command: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    looked: list[str | None] = []

    def fake_staged(diff_filter: str = "ACM", pathspec: str | None = None) -> list[str]:
        looked.append(pathspec)
        return ["bad.py"]

    monkeypatch.setattr(gitutil, "staged_files", fake_staged)
    monkeypatch.setattr(ruff_changed, "check_files", lambda files: GuardResult.block(str(files)))
    result = ruff_changed.claude_check({"tool_input": {"command": command}})
    assert looked == ["*.py"], command
    assert result.blocked, command


@pytest.mark.parametrize("command", ["git status", "git log --oneline -3", "ruff check ."])
def test_ruff_changed_ignores_what_is_not_a_commit(
    command: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gitutil, "staged_files", lambda **_: pytest.fail("looked at the index"))
    assert not ruff_changed.claude_check({"tool_input": {"command": command}}).blocked
