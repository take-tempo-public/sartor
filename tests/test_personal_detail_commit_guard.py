"""The commit-time personal-detail guard (`block-personal-detail`).

The gate test in `tests/test_personal_detail_check.py` stops a finding before a merge. This
guard stops it before the commit exists: it reads the staged version of each staged file and
refuses the commit when the item 213 check finds something there.

Every test works on a throwaway repository under `tmp_path`. Every sample value is put
together from pieces at run time: written out whole, this file would be a finding of the
check it tests.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from scripts.enforcement import gitutil, personal_detail
from scripts.enforcement.adapters import bash_dispatcher, claude_hook, git_hook
from scripts.enforcement.guards import block_personal_detail

# A made-up account name that is on no allow-list.
_NAME = "qzmorgan"
_USERS = "Users"
_FINDING = f"log at C:/{_USERS}/{_NAME}/AppData/x.log"
_CLEAN = "nothing to see here"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)  # noqa: S603


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """An empty repository with one commit, so `git diff --cached` has a HEAD to compare."""
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "core.autocrlf", "false")
    (root / "seed.txt").write_text("seed\n", encoding="utf-8")
    _git(root, "add", "seed.txt")
    _git(root, "commit", "-q", "-m", "seed", "--no-verify")
    return root


def _stage(repo: Path, name: str, content: str | bytes) -> None:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")
    _git(repo, "add", "--", name)


class TestStagedContentDecides:
    def test_a_staged_finding_blocks(self, repo: Path) -> None:
        _stage(repo, "notes.md", f"line one\n{_FINDING}\n")
        result = block_personal_detail.check_staged(str(repo))
        assert result.blocked
        assert result.messages[0].startswith("BLOCKED (block-personal-detail)")
        assert any(line == "notes.md:2: profile-path" for line in result.messages)

    def test_a_clean_commit_is_allowed(self, repo: Path) -> None:
        _stage(repo, "notes.md", _CLEAN)
        assert not block_personal_detail.check_staged(str(repo)).blocked

    def test_nothing_staged_is_allowed(self, repo: Path) -> None:
        assert not block_personal_detail.check_staged(str(repo)).blocked

    def test_the_staged_version_is_judged_not_the_working_file(self, repo: Path) -> None:
        """Staged with a finding, then cleaned in the working tree only: still blocked."""
        _stage(repo, "notes.md", _FINDING)
        (repo / "notes.md").write_text(_CLEAN, encoding="utf-8")
        assert block_personal_detail.check_staged(str(repo)).blocked

    def test_a_finding_in_the_working_file_only_is_allowed(self, repo: Path) -> None:
        """Staged clean, then a finding written and not staged: this commit does not hold it."""
        _stage(repo, "notes.md", _CLEAN)
        (repo / "notes.md").write_text(_FINDING, encoding="utf-8")
        assert not block_personal_detail.check_staged(str(repo)).blocked

    def test_an_unchanged_tracked_file_is_not_read(self, repo: Path) -> None:
        """Only the staged change is in scope; the gate test covers the whole tree."""
        _stage(repo, "old.md", _FINDING)
        _git(repo, "commit", "-q", "-m", "old", "--no-verify")
        _stage(repo, "new.md", _CLEAN)
        assert not block_personal_detail.check_staged(str(repo)).blocked

    def test_a_staged_deletion_is_skipped(self, repo: Path) -> None:
        _stage(repo, "old.md", _FINDING)
        _git(repo, "commit", "-q", "-m", "old", "--no-verify")
        _git(repo, "rm", "-q", "old.md")
        assert not block_personal_detail.check_staged(str(repo)).blocked

    def test_a_renamed_and_edited_file_is_read(self, repo: Path) -> None:
        _stage(repo, "old.md", "a\nb\nc\nd\ne\nf\ng\nh\n")
        _git(repo, "commit", "-q", "-m", "old", "--no-verify")
        _git(repo, "mv", "old.md", "new.md")
        _stage(repo, "new.md", f"a\nb\nc\nd\ne\nf\ng\nh\n{_FINDING}\n")
        result = block_personal_detail.check_staged(str(repo))
        assert result.blocked
        assert any(line.startswith("new.md:9:") for line in result.messages)

    def test_a_binary_blob_is_skipped(self, repo: Path) -> None:
        _stage(repo, "blob.bin", b"\0\0" + _FINDING.encode())
        assert not block_personal_detail.check_staged(str(repo)).blocked

    def test_an_exempt_path_is_skipped(self, repo: Path) -> None:
        exempt = next(path for path in personal_detail.EXEMPT_PATHS if not path.endswith("/"))
        _stage(repo, exempt, _FINDING)
        assert not block_personal_detail.check_staged(str(repo)).blocked

    def test_every_staged_file_with_a_finding_is_named(self, repo: Path) -> None:
        _stage(repo, "a.md", _FINDING)
        _stage(repo, "sub/b c.md", f"x\ntmp is pytest-of-{_NAME}\n")
        _stage(repo, "clean.md", _CLEAN)
        messages = block_personal_detail.check_staged(str(repo)).messages
        assert "a.md:1: profile-path" in messages
        assert "sub/b c.md:2: pytest-temp" in messages
        assert not any(line.startswith("clean.md") for line in messages)

    def test_a_path_outside_ascii_is_read(self, repo: Path) -> None:
        _stage(repo, "r\u00e9sum\u00e9.md", _FINDING)
        assert block_personal_detail.check_staged(str(repo)).blocked

    def test_the_block_message_never_holds_the_value(self, repo: Path) -> None:
        _stage(repo, "notes.md", f"{_FINDING}\nmail {_NAME}@{_NAME}.io\n")
        result = block_personal_detail.check_staged(str(repo))
        assert result.blocked
        assert _NAME not in "\n".join(result.messages)

    def test_outside_a_repository_is_allowed(self, tmp_path: Path) -> None:
        """Nothing to read means nothing to refuse; the gate test is the backstop."""
        assert not block_personal_detail.check_staged(str(tmp_path)).blocked


def _stage_under_raw_name(repo: Path, raw_name: bytes, content: str) -> None:
    """Put `content` in the index under a name no working file needs to carry."""
    (repo / "payload.tmp").write_text(content, encoding="utf-8")
    blob_id = subprocess.run(
        ["git", "hash-object", "-w", "payload.tmp"],
        cwd=repo,
        check=True,
        capture_output=True,
    ).stdout.strip()
    (repo / "payload.tmp").unlink()
    subprocess.run(  # noqa: S603
        ["git", "update-index", "--add", "--cacheinfo", b"100644," + blob_id + b"," + raw_name],
        cwd=repo,
        check=True,
        capture_output=True,
    )


class TestNothingIsSkippedQuietly:
    """The blob is asked for by its id, so the name it is staged under cannot hide it."""

    # Both odd-name tests run on Linux and macOS only (CI): git on Windows refuses to stage
    # a name with a newline (exit 128, seen 2026-12-12) and Windows passes arguments as text.
    @pytest.mark.skipif(sys.platform == "win32", reason="git on Windows refuses the name")
    def test_a_name_holding_a_newline_is_read(self, repo: Path) -> None:
        _stage_under_raw_name(repo, b"odd\nname.md", _FINDING)
        assert block_personal_detail.check_staged(str(repo)).blocked

    @pytest.mark.skipif(sys.platform == "win32", reason="Windows passes arguments as text")
    def test_a_name_that_is_not_utf8_is_read(self, repo: Path) -> None:
        _stage_under_raw_name(repo, b"caf\xe9.md", _FINDING)
        result = block_personal_detail.check_staged(str(repo))
        assert result.blocked
        assert any("profile-path" in line for line in result.messages)

    def test_a_blob_longer_than_the_cap_keeps_the_stream_in_step(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The unread tail of one blob must not be taken for the header of the next."""
        monkeypatch.setattr(block_personal_detail, "MAX_SCAN_BYTES", 64)
        _stage(repo, "a-long.md", "x" * 500 + "\n")
        _stage(repo, "b-late.md", "y" * 200 + f"\n{_FINDING}\n")
        _stage(repo, "c-early.md", f"{_FINDING}\n" + "z" * 500)
        messages = block_personal_detail.check_staged(str(repo)).messages
        assert "c-early.md:1: profile-path" in messages
        # Past the cap: not searched at commit time. The gate test reads whole files.
        assert not any(line.startswith(("a-long.md", "b-late.md")) for line in messages)

    def test_an_unreadable_answer_is_a_refusal_not_an_exception(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An exception would stop the other Bash guards, which share the process."""
        _stage(repo, "notes.md", _CLEAN)

        def broken(*_args: object, **_kwargs: object) -> Iterator[tuple[str, bytes]]:
            raise gitutil.StagedReadError("git's answer ended early")
            yield  # pragma: no cover - makes this a generator, as the real one is

        monkeypatch.setattr(gitutil, "staged_blobs", broken)
        result = block_personal_detail.check_staged(str(repo))
        assert result.blocked
        assert "could not be read" in result.messages[0]

    def test_an_index_git_cannot_read_is_a_refusal(self, repo: Path) -> None:
        (repo / ".git" / "index").write_bytes(b"not an index")
        result = block_personal_detail.check_staged(str(repo))
        assert result.blocked
        assert "could not be read" in result.messages[0]

    def test_a_blob_id_git_does_not_have_is_a_refusal(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _stage(repo, "notes.md", _CLEAN)
        monkeypatch.setattr(
            gitutil, "staged_blob_ids", lambda cwd=None: [("notes.md", "0" * 39 + "1")]
        )
        result = block_personal_detail.check_staged(str(repo))
        assert result.blocked
        assert "could not be read" in result.messages[0]


class TestCostIsFixed:
    def test_two_git_processes_whatever_the_file_count(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """One listing and one batched read: a hook that outruns its timeout is an open gate."""
        for index in range(25):
            _stage(repo, f"f{index}.md", _CLEAN if index else _FINDING)
        started: list[list[str]] = []
        real_popen = subprocess.Popen

        def counting_popen(args: Any, *rest: Any, **kwargs: Any) -> subprocess.Popen[bytes]:
            started.append(list(args))
            return real_popen(args, *rest, **kwargs)

        # `subprocess.run` starts its process through this same name, so every git process
        # the guard starts is counted, whichever call it uses.
        monkeypatch.setattr(subprocess, "Popen", counting_popen)
        assert block_personal_detail.check_staged(str(repo)).blocked
        assert len(started) == 2, started
        assert all(args[0] == "git" for args in started), started


class TestClaudeAdapter:
    def test_a_commit_command_is_checked(self, repo: Path) -> None:
        _stage(repo, "notes.md", _FINDING)
        payload = {"cwd": str(repo), "tool_input": {"command": "git commit -m x"}}
        assert block_personal_detail.claude_check(payload).blocked

    @pytest.mark.parametrize(
        "command",
        [
            "git -C . commit -m x",
            "git -c user.name=t commit -m x",
            "git --no-pager commit -m x",
            "git add notes.md && git commit -m x",
            "cd . ; git  commit --amend --no-edit",
        ],
    )
    def test_a_commit_behind_git_options_is_checked(self, repo: Path, command: str) -> None:
        _stage(repo, "notes.md", _FINDING)
        payload = {"cwd": str(repo), "tool_input": {"command": command}}
        assert block_personal_detail.claude_check(payload).blocked

    def test_another_command_is_not(self, repo: Path) -> None:
        _stage(repo, "notes.md", _FINDING)
        for command in (
            "git status",
            "git add notes.md",
            "echo commit",
            "git status && echo commit",
            "git log --oneline | grep commit",
            "",
        ):
            payload = {"cwd": str(repo), "tool_input": {"command": command}}
            assert not block_personal_detail.claude_check(payload).blocked, command

    def test_an_empty_payload_is_allowed(self) -> None:
        assert not block_personal_detail.claude_check({}).blocked


class TestWiring:
    def test_it_runs_in_the_bash_dispatcher(self) -> None:
        assert "block-personal-detail" in bash_dispatcher._GUARD_ORDER
        assert claude_hook._GUARD_MODULES["block-personal-detail"] == (
            block_personal_detail.__name__
        )

    def test_it_runs_in_the_git_pre_commit_hook(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The git hook is what covers a commit made outside Claude Code."""
        assert vars(git_hook)["block_personal_detail"] is block_personal_detail
        _git(repo, "checkout", "-q", "-b", "feat/x")
        _stage(repo, "notes.md", _FINDING)
        monkeypatch.chdir(repo)
        assert git_hook.main(["git_hook.py", "pre-commit"]) == 1
        err = capsys.readouterr().err
        assert "block-personal-detail" in err
        assert _NAME not in err
