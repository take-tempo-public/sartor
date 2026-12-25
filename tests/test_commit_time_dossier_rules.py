"""C-7 and C-10 at `git commit` (item 50, the local half).

The two dossier rules ran only inside Claude Code's Edit/Write hook, so another agent, a person
on the command line, or a shell write went unchecked. These tests drive the real pre-commit entry
(`git_hook.main`) over a throwaway repository, so each one says whether a commit goes through.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from scripts.enforcement.adapters import git_hook

_REPO_ROOT = Path(__file__).resolve().parents[1]
_EVIDENCE = "require-evidence-before-fix"
_CONSUMERS = "require-consumer-enumeration"
_GATED = "db/models.py"
_OBSERVED = (
    "# D\n\n## Observed\n\nThe run failed: `app.py:12` raised, see `tests/test_x.py::test_y`.\n"
)
_NAMES_IT = (
    "# B\n\n## Consumers\n\n| 1 | `db/models.py:88` | update | the column is declared here |\n"
)


def _git(repo: Path, *args: str, ok: tuple[int, ...] = (0,)) -> str:
    done = subprocess.run(  # noqa: S603
        ["git", *args],
        cwd=repo,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert done.returncode in ok, done.stderr
    return done.stdout


def _write(repo: Path, name: str, content: str) -> None:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode("utf-8"))


@pytest.fixture(scope="module")
def seeded(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The starting repository, built once and only copied: `main`, one plain and one gated file."""
    root = tmp_path_factory.mktemp("seed") / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "core.autocrlf", "false")
    _write(root, "plain.txt", "one\n")
    _write(root, _GATED, "x = 1\n")
    for kind in ("diagnosis", "blast-radius"):
        name = f"docs/dev/{kind}/TEMPLATE.md"
        _write(root, name, (_REPO_ROOT / name).read_text(encoding="utf-8"))
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "seed", "--no-verify")
    return root


@pytest.fixture
def repo(seeded: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "repo"
    shutil.copytree(seeded, root)
    monkeypatch.chdir(root)
    return root


def _pre_commit() -> int:
    return git_hook.main(["git_hook.py", "pre-commit"])


class TestEvidenceBeforeAFix:
    @pytest.fixture(autouse=True)
    def on_a_fix_branch(self, repo: Path) -> None:
        _git(repo, "checkout", "-q", "-b", "fix/thing")

    def test_no_dossier_is_refused(self, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
        _write(repo, "plain.txt", "two\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        err = capsys.readouterr().err
        assert _EVIDENCE in err
        assert "docs/dev/diagnosis/thing.md" in err
        assert "plain.txt" in err

    def test_an_untouched_template_is_refused(self, repo: Path) -> None:
        shutil.copy("docs/dev/diagnosis/TEMPLATE.md", "docs/dev/diagnosis/thing.md")
        _write(repo, "plain.txt", "two\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1

    def test_a_deletion_is_refused(self, repo: Path) -> None:
        _git(repo, "rm", "-q", "plain.txt")
        assert _pre_commit() == 1

    def test_a_written_dossier_passes(self, repo: Path) -> None:
        _write(repo, "docs/dev/diagnosis/thing.md", _OBSERVED)
        _write(repo, "plain.txt", "two\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 0

    def test_the_instrument_and_the_notes_pass_without_one(self, repo: Path) -> None:
        _write(repo, "tests/probe.txt", "probe\n")
        _write(repo, "docs/note.txt", "n\n")
        _write(repo, "r\u00e9sum\u00e9.md", "n\n")  # git quotes this name unless asked not to
        _git(repo, "add", ".")
        assert _pre_commit() == 0

    def test_an_unstaged_edit_is_not_judged(self, repo: Path) -> None:
        _write(repo, "plain.txt", "two\n")
        assert _pre_commit() == 0

    def test_every_refused_file_is_listed_once(
        self, repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _write(repo, "a.txt", "a\n")
        _write(repo, "b.txt", "b\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        err = capsys.readouterr().err
        assert "a.txt, b.txt" in err
        assert err.count("BLOCKED") == 1


class TestConsumersBeforeAContract:
    @pytest.fixture(autouse=True)
    def on_a_feature_branch(self, repo: Path) -> None:
        _git(repo, "checkout", "-q", "-b", "feat/thing")

    def test_no_dossier_is_refused(self, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
        _write(repo, _GATED, "x = 2\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        err = capsys.readouterr().err
        assert _CONSUMERS in err
        assert "docs/dev/blast-radius/thing.md" in err

    def test_a_dossier_that_does_not_name_it_is_refused(self, repo: Path) -> None:
        other = _NAMES_IT.replace("db/models.py", "db/other.py")
        _write(repo, "docs/dev/blast-radius/thing.md", other)
        _write(repo, _GATED, "x = 2\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1

    def test_deleting_or_renaming_it_away_is_refused(self, repo: Path) -> None:
        _git(repo, "mv", _GATED, "db/elsewhere.py")
        assert _pre_commit() == 1

    def test_a_dossier_that_names_it_passes(self, repo: Path) -> None:
        _write(repo, "docs/dev/blast-radius/thing.md", _NAMES_IT)
        _write(repo, _GATED, "x = 2\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 0

    def test_an_ordinary_file_passes(self, repo: Path) -> None:
        _write(repo, "plain.txt", "two\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 0


class TestAMergeConcludedByHand:
    """`git commit` after a conflict stages everything the other side changed."""

    @pytest.fixture(autouse=True)
    def conflicted(self, repo: Path) -> None:
        _git(repo, "checkout", "-q", "-b", "fix/thing")
        _write(repo, "docs/clash.md", "ours\n")
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "ours", "--no-verify")
        _git(repo, "checkout", "-q", "main")
        _write(repo, "docs/clash.md", "theirs\n")
        _write(repo, _GATED, "x = 2\n")
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "theirs", "--no-verify")
        _git(repo, "checkout", "-q", "fix/thing")
        _git(repo, "merge", "-q", "--no-verify", "main", ok=(1,))
        _write(repo, "docs/clash.md", "both\n")
        _git(repo, "add", ".")

    def test_what_the_other_side_changed_is_not_this_branchs(self, repo: Path) -> None:
        assert _git(repo, "diff", "--cached", "--name-only").split() == [_GATED, "docs/clash.md"]
        assert _pre_commit() == 0

    def test_a_change_made_while_merging_is(self, repo: Path) -> None:
        _write(repo, _GATED, "x = 3\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1


class TestItRefusesWhenItCannotRead:
    @pytest.mark.parametrize(
        ("branch", "guard"), [("fix/thing", _EVIDENCE), ("feat/thing", _CONSUMERS)]
    )
    def test_a_failed_listing_is_a_refusal(
        self, repo: Path, branch: str, guard: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from scripts.enforcement import gitutil
        from scripts.enforcement.guards import (
            require_consumer_enumeration,
            require_evidence_before_fix,
        )

        def broken(cwd: str | None = None) -> list[str]:
            raise gitutil.StagedReadError("git said no")

        _git(repo, "checkout", "-q", "-b", branch)
        monkeypatch.setattr(gitutil, "staged_changes", broken)
        modules = {
            _EVIDENCE: require_evidence_before_fix,
            _CONSUMERS: require_consumer_enumeration,
        }
        result = modules[guard].git_precommit_check()
        assert result.blocked
        assert guard in result.messages[0]
        assert "git said no" in result.messages[0]

    @pytest.mark.parametrize(
        ("branch", "guard", "dossier", "text", "changed"),
        [
            ("fix/thing", _EVIDENCE, "docs/dev/diagnosis/thing.md", _OBSERVED, "plain.txt"),
            ("feat/thing", _CONSUMERS, "docs/dev/blast-radius/thing.md", _NAMES_IT, _GATED),
        ],
        ids=["evidence", "consumers"],
    )
    def test_a_dossier_that_is_not_utf8_is_refused_by_name(
        self,
        repo: Path,
        branch: str,
        guard: str,
        dossier: str,
        text: str,
        changed: str,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A complete dossier saved as UTF-16, as Windows PowerShell's `>` writes it."""
        _git(repo, "checkout", "-q", "-b", branch)
        path = repo / dossier
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-16"))
        _write(repo, changed, "x = 2\n")
        _git(repo, "add", ".")
        assert _pre_commit() == 1
        err = capsys.readouterr().err
        assert guard in err
        assert f"{dossier} is not valid UTF-8" in err


class TestTheCost:
    @pytest.mark.parametrize("branch", ["fix/thing", "feat/thing"])
    def test_git_calls_do_not_grow_with_the_commit(
        self, repo: Path, branch: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from scripts.enforcement import gitutil
        from scripts.enforcement.guards import (
            require_consumer_enumeration,
            require_evidence_before_fix,
        )

        _git(repo, "checkout", "-q", "-b", branch)
        for n in range(30):
            _write(repo, f"many/f{n}.txt", "x\n")
        _git(repo, "add", ".")
        calls: list[list[str]] = []
        real = gitutil._run

        def counted(args: list[str], cwd: str | None = None) -> subprocess.CompletedProcess[str]:
            calls.append(args)
            return real(args, cwd)

        monkeypatch.setattr(gitutil, "_run", counted)
        require_evidence_before_fix.git_precommit_check()
        require_consumer_enumeration.git_precommit_check()
        assert 0 < len(calls) <= 6
