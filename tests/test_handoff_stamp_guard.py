"""The commit-time handoff-stamp guard (`block-stale-handoff-stamp`, item 58).

A handoff edited after `verify_doc_template.py --event generated` recorded its fingerprint
fails the next session's consume. These tests drive the real pre-commit entry
(`git_hook.main`) over a throwaway repository, so each one says whether a commit goes through.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts.enforcement.adapters import git_hook
from scripts.verify_doc_template import fingerprint

_GUARD = "block-stale-handoff-stamp"
_DOC = "docs/dev/handoffs/feat-x.md"
_LEDGER = "docs/dev/ledger/s1.jsonl"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout


@pytest.fixture(scope="module")
def seeded(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The starting repository, built once: on `feat/x`, level with `main`. Only copied."""
    root = tmp_path_factory.mktemp("seed") / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "core.autocrlf", "false")
    _write(root, "seed.txt", "seed\n")
    _git(root, "add", "seed.txt")
    _git(root, "commit", "-q", "-m", "seed", "--no-verify")
    _git(root, "checkout", "-q", "-b", "feat/x")
    return root


@pytest.fixture
def repo(seeded: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """This test's own copy of the starting repository, with the hook run from its root."""
    root = tmp_path / "repo"
    shutil.copytree(seeded, root)
    monkeypatch.chdir(root)
    return root


def _write(repo: Path, name: str, content: str) -> Path:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode("utf-8"))
    return path


def _record(
    repo: Path,
    doc: str = _DOC,
    *,
    event: str = "generated",
    ts: str = "2026-12-23T10:00:00Z",
    shard: str = _LEDGER,
) -> None:
    """Append the row the validator would write for `doc` as it is in the working tree."""
    path = repo / shard
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"event": event, "doc": doc, "ts": ts, "fingerprint": fingerprint(repo / doc)}
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row) + "\n")


def _pre_commit() -> int:
    return git_hook.main(["git_hook.py", "pre-commit"])


class TestHonestCommitsPass:
    def test_a_stamped_handoff_and_its_ledger_together(self, repo: Path) -> None:
        _write(repo, _DOC, "# H\n")
        _record(repo)
        _git(repo, "add", ".")
        assert _pre_commit() == 0

    def test_a_ledger_row_committed_earlier(self, repo: Path) -> None:
        _write(repo, _DOC, "# H\n")
        _record(repo)
        _git(repo, "add", _LEDGER)
        _git(repo, "commit", "-q", "-m", "ledger", "--no-verify")
        _git(repo, "add", _DOC)
        assert _pre_commit() == 0

    def test_an_edit_stamped_again_even_in_another_shard(self, repo: Path) -> None:
        _write(repo, _DOC, "# H\n")
        _record(repo)
        _write(repo, _DOC, "# H\nmore\n")
        _record(repo, ts="2026-12-23T11:00:00Z", shard="docs/dev/ledger/a0.jsonl")
        _git(repo, "add", ".")
        assert _pre_commit() == 0

    def test_a_crlf_working_copy(self, repo: Path) -> None:
        """The staged bytes may end lines differently from the file that was stamped."""
        _write(repo, _DOC, "# H\r\nbody\r\n")
        _record(repo)
        _write(repo, _DOC, "# H\nbody\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 0

    def test_a_name_outside_ascii(self, repo: Path) -> None:
        doc = "docs/dev/handoffs/r\u00e9sum\u00e9.md"
        _write(repo, doc, "# H\n")
        _record(repo, doc)
        _git(repo, "add", ".")
        assert _pre_commit() == 0

    @pytest.mark.parametrize("name", ["docs/dev/handoffs/README.md", "docs/dev/other.md"])
    def test_a_doc_that_is_not_a_handoff(self, repo: Path, name: str) -> None:
        _write(repo, name, "# not one\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 0

    def test_a_deleted_handoff_that_never_reached_main(self, repo: Path) -> None:
        _write(repo, _DOC, "# H\n")
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "h", "--no-verify")
        _git(repo, "rm", "-q", _DOC)
        assert _pre_commit() == 0


class TestADriftedHandoffIsRefused:
    def test_edited_after_its_stamp(self, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
        """Item 58 as observed: stamped, amended, committed with no new `generated` row."""
        _write(repo, _DOC, "# H\n")
        _record(repo)
        _write(repo, _DOC, "# H\nfinding 10\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        err = capsys.readouterr().err
        assert _GUARD in err and _DOC in err
        assert f"python scripts/verify_doc_template.py {_DOC}" in err
        assert "--event generated" in err

    def test_never_stamped(self, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
        _write(repo, _DOC, "# H\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        assert _GUARD in capsys.readouterr().err

    def test_the_row_is_written_but_not_staged(self, repo: Path) -> None:
        """The commit would hold the handoff without its row; the ledger is read as staged."""
        _write(repo, _DOC, "# H\n")
        _record(repo)
        _git(repo, "add", _DOC)
        assert _pre_commit() == 1

    @pytest.mark.parametrize("event", ["failed", "consumed", "blocked"])
    def test_only_a_generated_row_counts(self, repo: Path, event: str) -> None:
        _write(repo, _DOC, "# H\n")
        _record(repo, event=event)
        _git(repo, "add", ".")
        assert _pre_commit() == 1

    def test_the_staged_version_is_judged_not_the_working_file(self, repo: Path) -> None:
        _write(repo, _DOC, "# H\nstale\n")
        _git(repo, "add", _DOC)
        _write(repo, _DOC, "# H\n")
        _record(repo)
        _git(repo, "add", _LEDGER)
        assert _pre_commit() == 1

    def test_another_handoffs_row_does_not_count(self, repo: Path) -> None:
        other = "docs/dev/handoffs/feat-x.md.md"
        _write(repo, other, "# H\n")
        _record(repo, other)
        _write(repo, _DOC, "# H\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1

    def test_every_drifted_handoff_is_named(
        self, repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        second = "docs/dev/handoffs/feat-y.md"
        _write(repo, _DOC, "# H\n")
        _write(repo, second, "# H\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        err = capsys.readouterr().err
        assert _DOC in err and second in err

    def test_an_unreadable_ledger_row_is_a_refusal(
        self, repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _write(repo, _DOC, "# H\n")
        _write(repo, _LEDGER, f'{{"event": "generated", "doc": "{_DOC}", \n')
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        assert "could not be checked" in capsys.readouterr().err


class TestItRefusesWhenGitFails:
    def test_an_index_git_cannot_read(self, repo: Path) -> None:
        """Called directly: in the whole hook an earlier guard refuses the same index first."""
        from scripts.enforcement.guards import block_stale_handoff_stamp as guard

        (repo / ".git" / "index").write_bytes(b"not an index")
        result = guard.git_precommit_check()
        assert result.blocked
        assert "could not be checked" in result.messages[0]


class TestAHandoffOnMainIsNotThisGuardsBusiness:
    def test_an_old_one_arriving_with_a_merge_of_main(self, repo: Path) -> None:
        """14 handoffs on main have no `generated` row; merging main must not trip on them."""
        _git(repo, "checkout", "-q", "main")
        _write(repo, _DOC, "# old\n")
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "old handoff", "--no-verify")
        _git(repo, "checkout", "-q", "feat/x")
        _git(repo, "merge", "-q", "--no-ff", "--no-commit", "main")
        assert _DOC in _git(repo, "diff", "--cached", "--name-only")
        assert _pre_commit() == 0

    def test_an_edit_to_one_is_refused_by_the_record_guard(
        self, repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _git(repo, "checkout", "-q", "main")
        _write(repo, _DOC, "# old\n")
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "old handoff", "--no-verify")
        _git(repo, "checkout", "-q", "-B", "feat/x")
        _write(repo, _DOC, "# new\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        err = capsys.readouterr().err
        assert "block-record-rewrite" in err and _GUARD not in err


class TestCost:
    def test_a_commit_with_no_handoff_never_reads_the_ledger(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from scripts.enforcement.guards import block_stale_handoff_stamp as guard

        _write(repo, "a.txt", "a\n")
        _git(repo, "add", ".")
        monkeypatch.setattr(guard, "_ledger_rows", lambda *_a: pytest.fail("ledger read"))
        assert not guard.git_precommit_check().blocked

    def test_the_ledger_is_read_once_for_many_handoffs(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from scripts.enforcement.guards import block_stale_handoff_stamp as guard

        for i in range(5):
            _write(repo, f"docs/dev/handoffs/h{i}.md", f"# {i}\n")
            _record(repo, f"docs/dev/handoffs/h{i}.md")
        _git(repo, "add", ".")
        calls: list[int] = []
        real = guard._ledger_rows

        def counted(root: Path, docs: list[str]) -> list[dict[str, str]]:
            calls.append(len(docs))
            return real(root, docs)

        monkeypatch.setattr(guard, "_ledger_rows", counted)
        assert not guard.git_precommit_check().blocked
        assert calls == [5]
