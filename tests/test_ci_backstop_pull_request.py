"""C-7 and C-10 on a pull request (item 50, the half that binds everyone).

The local `pre-commit` check runs only in a clone that turned the hooks on. `ci_backstop` asks the
same two guards about every file the pull request changes. Each test builds what GitHub checks out
for a pull request, a detached merge of the head branch into the base, and reads the exit code.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from scripts.enforcement import ci_backstop

_REPO_ROOT = Path(__file__).resolve().parents[1]
_EVIDENCE = "require-evidence-before-fix"
_CONSUMERS = "require-consumer-enumeration"
_GATED = "db/models.py"
_DIAGNOSIS = "docs/dev/diagnosis/thing.md"
_DOSSIER = "docs/dev/blast-radius/thing.md"
_OBSERVED = (
    "# D\n\n## Observed\n\nThe run failed: `app.py:12` raised, see `tests/test_x.py::test_y`.\n"
)
_NAMES_IT = (
    "# B\n\n## Consumers\n\n| 1 | `db/models.py:88` | update | the column is declared here |\n"
)


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(  # noqa: S603
        ["git", *args],
        cwd=repo,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert done.returncode == 0, done.stderr
    return done.stdout


def _commit(repo: Path, files: dict[str, str]) -> None:
    for name, content in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "--no-verify", "-m", "c")


@pytest.fixture(scope="module")
def seeded(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The starting repository, built once and only copied: `main` and its `origin/main`."""
    root = tmp_path_factory.mktemp("seed") / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "core.autocrlf", "false")
    templates = [f"docs/dev/{kind}/TEMPLATE.md" for kind in ("diagnosis", "blast-radius")]
    _commit(
        root,
        {"plain.txt": "one\n", _GATED: "x = 1\n"}
        | {name: (_REPO_ROOT / name).read_text(encoding="utf-8") for name in templates},
    )
    _git(root, "update-ref", "refs/remotes/origin/main", "main")
    return root


@pytest.fixture
def repo(seeded: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "repo"
    shutil.copytree(seeded, root)
    monkeypatch.chdir(root)
    monkeypatch.setattr(ci_backstop, "_REPO_ROOT", root)
    return root


def _event(monkeypatch: pytest.MonkeyPatch, event: str, head: str, base: str) -> None:
    monkeypatch.setenv("GITHUB_EVENT_NAME", event)
    monkeypatch.setenv("GITHUB_HEAD_REF", head)
    monkeypatch.setenv("GITHUB_BASE_REF", base)


def _pull_request(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    branch: str,
    files: dict[str, str],
    main_moves: dict[str, str] | None = None,
) -> None:
    """Commit `files` on `branch`, then check out its merge into `main`, as GitHub does."""
    _git(repo, "checkout", "-q", "-b", branch)
    _commit(repo, files)
    _git(repo, "checkout", "-q", "main")
    if main_moves:
        _commit(repo, main_moves)
        _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "checkout", "-q", "--detach")
    _git(repo, "merge", "-q", "--no-ff", "--no-verify", "-m", "merge", branch)
    _event(monkeypatch, "pull_request", branch, "main")


class TestAFixBranch:
    def test_no_dossier_is_refused(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _pull_request(repo, monkeypatch, "fix/thing", {"plain.txt": "two\n"})
        assert ci_backstop.main() == 1
        err = capsys.readouterr().err
        assert _EVIDENCE in err
        assert _DIAGNOSIS in err
        assert "plain.txt" in err

    def test_a_committed_dossier_passes(self, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        files = {"plain.txt": "two\n", _DIAGNOSIS: _OBSERVED}
        _pull_request(repo, monkeypatch, "fix/thing", files)
        assert ci_backstop.main() == 0


class TestAGatedSurface:
    def test_no_dossier_is_refused(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _pull_request(repo, monkeypatch, "feat/thing", {_GATED: "x = 2\n"})
        assert ci_backstop.main() == 1
        err = capsys.readouterr().err
        assert _CONSUMERS in err
        assert _DOSSIER in err

    def test_renaming_it_away_is_refused(self, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _git(repo, "checkout", "-q", "-b", "feat/thing")
        _git(repo, "mv", _GATED, "db/elsewhere.py")
        _git(repo, "commit", "-q", "--no-verify", "-m", "mv")
        _event(monkeypatch, "pull_request", "feat/thing", "main")
        assert ci_backstop.main() == 1

    def test_a_dossier_that_names_it_passes(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        files = {_GATED: "x = 2\n", _DOSSIER: _NAMES_IT}
        _pull_request(repo, monkeypatch, "feat/thing", files)
        assert ci_backstop.main() == 0

    def test_what_main_changed_meanwhile_is_not_judged(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _pull_request(repo, monkeypatch, "feat/thing", {"plain.txt": "two\n"}, {_GATED: "x = 3\n"})
        assert ci_backstop.main() == 0

    def test_a_dependabot_branch_gets_no_exemption(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _pull_request(repo, monkeypatch, "dependabot/pip/x-1.2", {_GATED: "x = 2\n"})
        assert ci_backstop.main() == 1


class TestWhichRunsAreJudged:
    @pytest.mark.parametrize("event", ["push", ""])
    def test_a_run_with_no_pull_request_says_it_judged_nothing(
        self,
        repo: Path,
        event: str,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _pull_request(repo, monkeypatch, "feat/thing", {_GATED: "x = 2\n"})
        _event(monkeypatch, event, "", "")
        assert ci_backstop.main() == 0
        assert "no pull request" in capsys.readouterr().out

    @pytest.mark.parametrize(
        ("event", "head", "base"),
        [
            ("pull_request", "", "main"),
            ("pull_request", "HEAD", "main"),  # a guard reads "HEAD" as "don't know, allow"
            ("pull_request", "feat/thing", ""),
            ("pull_request", "feat/thing", "no-such-base"),
            ("merge_group", "", ""),
        ],
    )
    def test_a_run_it_cannot_judge_is_refused(
        self,
        repo: Path,
        event: str,
        head: str,
        base: str,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _pull_request(repo, monkeypatch, "feat/thing", {"plain.txt": "two\n"})
        _event(monkeypatch, event, head, base)
        assert ci_backstop.main() == 1
        assert "not checked" in capsys.readouterr().err
