"""The CI secrets scan refuses when it has no files to scan (item 250).

Each case runs the real `git ls-files` in a real directory; nothing about git is faked.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts.enforcement import ci_backstop


@pytest.fixture
def scan_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty directory the scan takes for the repository, inside no repository."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(ci_backstop, "_REPO_ROOT", tmp_path)
    return tmp_path


def _git(root: Path, *args: str) -> None:
    subprocess.run(  # noqa: S603 - fixed test-only git argv, never user input
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
    )


def test_a_failed_listing_is_refused_with_gits_own_reason(
    scan_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert ci_backstop.check_secrets() == 1
    captured = capsys.readouterr()
    assert "BLOCKED (ci_backstop)" in captured.err
    assert "not a git repository" in captured.err
    assert "clean" not in captured.out


def test_an_empty_listing_is_refused(scan_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _git(scan_root, "init", "-q")
    assert ci_backstop.check_secrets() == 1
    captured = capsys.readouterr()
    assert "BLOCKED (ci_backstop)" in captured.err
    assert "clean" not in captured.out


def test_a_listing_with_files_still_passes(
    scan_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git(scan_root, "init", "-q")
    (scan_root / "a.txt").write_text("nothing secret\n", encoding="utf-8")
    _git(scan_root, "add", "a.txt")
    assert ci_backstop.check_secrets() == 0
    assert "1 tracked files scanned, clean" in capsys.readouterr().out
