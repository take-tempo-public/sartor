"""A guard that could not read what it judges refuses, and says so (item 251).

`staged_files` and `staged_content` gave an empty list and an empty string when git failed, so
four guards read a broken index as nothing to check. The CI secrets scan skipped a file it could
not read and still counted it as scanned. Real git in throwaway repositories throughout.
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from scripts.enforcement import ci_backstop, gitutil
from scripts.enforcement.guards import (
    block_secrets,
    require_consumer_enumeration,
    require_evidence_before_fix,
    route_security_lint,
    ruff_changed,
    validate_context,
)
from scripts.enforcement.guards.result import GuardResult

# Put together at run time: written out whole, this file would trip the check it tests.
_KEY = "sk-" + "ant-" + "a1B2" * 8
_COMMIT = {"tool_input": {"command": "git " + "commit -m x"}}
_ACCENTED = "café.txt"

_PRECOMMIT: dict[str, Callable[[], GuardResult]] = {
    "block-secrets": block_secrets.git_precommit_check,
    "route-security-lint": route_security_lint.git_precommit_check,
    "ruff-changed": ruff_changed.git_precommit_check,
    "validate-context": lambda: validate_context.git_precommit_check(Path.cwd()),
}


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603 - fixed argv, local git
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout


def _stage(repo: Path, name: str, content: str) -> None:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    _git(repo, "add", "--", name)


@pytest.fixture(scope="module")
def seeded(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The starting repository, one commit: built once and only copied."""
    root = tmp_path_factory.mktemp("seed") / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "feat/t")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "T")
    _git(root, "config", "core.autocrlf", "false")
    _stage(root, "seed.txt", "seed\n")
    _git(root, "commit", "-q", "-m", "seed", "--no-verify")
    return root


@pytest.fixture
def repo(seeded: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A copy of it as the working directory: these guards read the index from there."""
    root = tmp_path / "repo"
    shutil.copytree(seeded, root)
    monkeypatch.chdir(root)
    return root


def _break_index(repo: Path) -> None:
    (repo / ".git" / "index").write_bytes(b"not an index")


def _lose_blob(repo: Path, name: str) -> None:
    """Delete the object behind a staged file, so the listing works and the read does not."""
    blob = _git(repo, "rev-parse", f":{name}").strip()
    stored = repo / ".git" / "objects" / blob[:2] / blob[2:]
    stored.chmod(0o600)
    stored.unlink()


class TestAFailedListingIsARefusal:
    @pytest.mark.parametrize("guard", sorted(_PRECOMMIT))
    def test_at_pre_commit(self, repo: Path, guard: str) -> None:
        _break_index(repo)
        result = _PRECOMMIT[guard]()
        assert result.blocked
        assert guard in result.messages[0]
        assert "could not be read" in result.messages[0]

    def test_ruff_changed_in_the_bash_hook(self, repo: Path) -> None:
        _break_index(repo)
        result = ruff_changed.claude_check(_COMMIT)
        assert result.blocked
        assert "ruff-changed" in result.messages[0]
        assert "could not be read" in result.messages[0]

    @pytest.mark.parametrize("guard", sorted(_PRECOMMIT))
    def test_git_that_cannot_start(
        self, repo: Path, guard: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def missing(*_args: object, **_kwargs: object) -> None:
            raise FileNotFoundError("git")

        monkeypatch.setattr(subprocess, "run", missing)
        result = _PRECOMMIT[guard]()
        assert result.blocked
        assert "could not be started" in result.messages[0]


class TestAFailedReadOfOneFileIsARefusal:
    @pytest.mark.parametrize(
        ("guard", "name"),
        [
            ("block-secrets", "notes.txt"),
            ("route-security-lint", "blueprints/thing.py"),
            ("validate-context", "output/someone/context_1.json"),
        ],
    )
    def test_a_staged_file_git_cannot_hand_over(self, repo: Path, guard: str, name: str) -> None:
        _stage(repo, name, '{"a": 1}\n')
        _lose_blob(repo, name)
        result = _PRECOMMIT[guard]()
        assert result.blocked
        assert guard in result.messages[0]
        assert "could not be read" in result.messages[0]


class TestOrdinaryWorkStillPasses:
    """What a raise alone would have refused on every commit."""

    def test_a_secret_under_a_name_outside_ascii_is_found(self, repo: Path) -> None:
        """Before the change git's quoted form of the name was read, failed, and passed."""
        _stage(repo, _ACCENTED, f"key {_KEY}\n")
        result = block_secrets.git_precommit_check()
        assert result.blocked
        assert "API key detected" in result.messages[0]

    @pytest.mark.parametrize("guard", sorted(_PRECOMMIT))
    def test_a_clean_file_with_such_a_name_passes(self, repo: Path, guard: str) -> None:
        _stage(repo, _ACCENTED, "nothing secret\n")
        assert gitutil.staged_files() == [_ACCENTED]
        assert not _PRECOMMIT[guard]().blocked

    @pytest.mark.parametrize("guard", sorted(_PRECOMMIT))
    def test_a_submodule_entry_passes(self, repo: Path, guard: str) -> None:
        """Its id names a commit in another repository; there is no staged text to read."""
        _git(repo, "update-index", "--add", "--cacheinfo", f"160000,{'a' * 40},sub")
        assert not _PRECOMMIT[guard]().blocked

    @pytest.mark.parametrize("guard", sorted(_PRECOMMIT))
    def test_nothing_staged_passes(self, repo: Path, guard: str) -> None:
        assert not _PRECOMMIT[guard]().blocked

    def test_a_folder_in_no_repository_passes_the_bash_hook(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
        monkeypatch.chdir(tmp_path)
        assert not ruff_changed.claude_check(_COMMIT).blocked

    def test_one_process_reads_every_staged_file(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """`block-secrets` ran one `git show` a file, so 25 files cost 26 processes."""
        for index in range(25):
            (repo / f"f{index}.txt").write_text("x\n", encoding="utf-8")
        _git(repo, "add", ".")
        started: list[object] = []
        real = subprocess.Popen

        def counted(*args: object, **kwargs: object) -> object:
            started.append(args)
            return real(*args, **kwargs)  # type: ignore[call-overload]

        monkeypatch.setattr(subprocess, "Popen", counted)
        assert not block_secrets.git_precommit_check().blocked
        assert len(started) == 2


class TestTheCiSecretsScan:
    @pytest.fixture
    def scan_root(self, repo: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        monkeypatch.setattr(ci_backstop, "_REPO_ROOT", repo)
        return repo

    def test_a_listed_file_it_cannot_read_is_refused_by_name(
        self, scan_root: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        (scan_root / "seed.txt").unlink()
        assert ci_backstop.check_secrets() == 1
        captured = capsys.readouterr()
        assert "BLOCKED (ci_backstop)" in captured.err
        assert "seed.txt" in captured.err
        assert "clean" not in captured.out

    def test_a_name_outside_ascii_is_scanned(
        self, scan_root: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _stage(scan_root, _ACCENTED, f"key {_KEY}\n")
        assert ci_backstop.check_secrets() == 1
        assert "secret-shaped content" in capsys.readouterr().err


class TestATemplateThatIsNotUtf8:
    @pytest.mark.parametrize(
        ("rule", "branch", "kind", "text", "changed"),
        [
            (
                require_evidence_before_fix.decide,
                "fix/thing",
                "diagnosis",
                "# D\n\n## Observed\n\nThe run failed: `app.py:12` raised, see the log.\n",
                "app.py",
            ),
            (
                require_consumer_enumeration.decide,
                "feat/thing",
                "blast-radius",
                "# B\n\n## Consumers\n\n| 1 | `db/models.py:88` | update | declared here |\n",
                "db/models.py",
            ),
        ],
        ids=["evidence", "consumers"],
    )
    def test_it_is_refused_by_name(
        self,
        repo: Path,
        rule: Callable[..., GuardResult],
        branch: str,
        kind: str,
        text: str,
        changed: str,
    ) -> None:
        folder = repo / "docs" / "dev" / kind
        folder.mkdir(parents=True)
        (folder / "thing.md").write_text(text, encoding="utf-8")
        (folder / "TEMPLATE.md").write_bytes("# T\n".encode("utf-16"))
        result = rule(changed, {}, branch)
        assert result.blocked
        assert f"docs/dev/{kind}/TEMPLATE.md is not valid UTF-8" in result.messages[0]
