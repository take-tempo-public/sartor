"""Wiki-freshness gate — `ci/doc-merge-gate` merge=publish item 5.

WHY: `docs/dev/documentation-architecture.md` ("Gates — merge = publish") lists
"wiki-freshness: the wiki is staler than threshold vs HEAD" as a merge-blocking check, with
the explicit nuance that it *checks* the checkpoint, never runs the LLM ingest itself.
`scripts/wiki_freshness.py` is that deterministic (stdlib + git only, no LLM, no network)
checker — see its module docstring for the threshold rationale and the merge-hook wiring in
`scripts/enforcement/guards/block_merge_to_main.py`. This test (a) exercises `drift_count`/
`check` against synthetic `tmp_path` git repos so the block/allow boundary has real teeth,
then (b) re-runs the real gate as a subprocess against this repo's actual HEAD, matching the
`tests/test_doc_links.py` pattern so it rides the existing `pytest` gate with no new CI job.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
CHECKER = REPO_ROOT / "scripts" / "wiki_freshness.py"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import wiki_freshness as _wiki_freshness  # noqa: E402 - path insert must precede this


def _git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert result.returncode == 0, f"git {args} failed: {result.stderr}"
    return result


def _make_repo_with_wiki(tmp_path: Path, drift_file_count: int) -> tuple[Path, str]:
    """A throwaway repo with a `docs/wiki/.last_ingest_sha` checkpoint, then
    `drift_file_count` additional non-wiki commits after it. Returns (repo, checkpoint_sha)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(["init", "-q", "-b", "main"], cwd=repo)
    _git(["config", "user.email", "test@example.com"], cwd=repo)
    _git(["config", "user.name", "Test"], cwd=repo)

    wiki_dir = repo / "docs" / "wiki"
    wiki_dir.mkdir(parents=True)
    (wiki_dir / "overview.md").write_text("wiki placeholder\n", encoding="utf-8")
    _git(["add", "."], cwd=repo)
    _git(["commit", "-q", "-m", "seed wiki"], cwd=repo)
    checkpoint_sha = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
    (wiki_dir / ".last_ingest_sha").write_text(f"{checkpoint_sha}\n", encoding="utf-8")
    _git(["add", "."], cwd=repo)
    _git(["commit", "-q", "-m", "record checkpoint"], cwd=repo)

    # One commit carrying all N drift files — drift_count() counts changed FILES, not
    # commits, and batching keeps this fixture fast (a 75-commit sequential loop measurably
    # slows the suite; 75 files in a single commit produces an identical git-diff result).
    if drift_file_count:
        for i in range(drift_file_count):
            (repo / f"drift_{i}.md").write_text(f"drift file {i}\n", encoding="utf-8")
        _git(["add", "."], cwd=repo)
        _git(["commit", "-q", "-m", f"{drift_file_count} drift file(s)"], cwd=repo)

    return repo, checkpoint_sha


class TestWikiFreshnessUnit:
    """`drift_count`/`check` block/allow matrix against synthetic repos."""

    def test_no_baseline_file_is_ok(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        _git(["init", "-q", "-b", "main"], cwd=repo)
        _git(["config", "user.email", "test@example.com"], cwd=repo)
        _git(["config", "user.name", "Test"], cwd=repo)
        _git(["commit", "-q", "--allow-empty", "-m", "init"], cwd=repo)

        ok, drift = _wiki_freshness.check(repo)
        assert ok
        assert drift is None

    def test_sentinel_baseline_is_ok(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "docs" / "wiki").mkdir(parents=True)
        # The real sentinel convention (docs/wiki/SCHEMA.md "Source model", the literal
        # content of docs/wiki/.last_ingest_sha before the first real /wiki-ingest): prose
        # with no 40-char hex substring at all.
        (repo / "docs" / "wiki" / ".last_ingest_sha").write_text(
            "# no code ingest yet — first /wiki-ingest performs a full cold pass\n",
            encoding="utf-8",
        )
        _git(["init", "-q", "-b", "main"], cwd=repo)
        _git(["config", "user.email", "test@example.com"], cwd=repo)
        _git(["config", "user.name", "Test"], cwd=repo)
        _git(["add", "."], cwd=repo)
        _git(["commit", "-q", "-m", "init"], cwd=repo)

        assert _wiki_freshness.last_ingest_sha(repo) is None
        ok, drift = _wiki_freshness.check(repo)
        assert ok
        assert drift is None

    def test_small_drift_is_ok(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=3)
        ok, drift = _wiki_freshness.check(repo)
        assert ok
        assert drift == 3

    def test_drift_at_or_above_threshold_is_stale(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(
            tmp_path, drift_file_count=_wiki_freshness.BLOCK_THRESHOLD
        )
        ok, drift = _wiki_freshness.check(repo)
        assert not ok
        assert drift == _wiki_freshness.BLOCK_THRESHOLD

    def test_wiki_only_changes_excluded_from_drift(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=0)
        (repo / "docs" / "wiki" / "another_page.md").write_text("more wiki\n", encoding="utf-8")
        _git(["add", "."], cwd=repo)
        _git(["commit", "-q", "-m", "wiki-only edit"], cwd=repo)

        ok, drift = _wiki_freshness.check(repo)
        assert ok
        assert drift == 0

    def test_docs_site_changes_excluded_from_drift(self, tmp_path: Path) -> None:
        """`docs-site/` is the Fumadocs static export — an L3 projection of the wiki, not a
        wiki source (Carry-forward ledger #1). Its churn must not count as wiki drift, same
        as `docs/wiki/` itself."""
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=0)
        docs_site = repo / "docs-site" / "content"
        docs_site.mkdir(parents=True)
        for i in range(10):
            (docs_site / f"page_{i}.mdx").write_text(f"projected page {i}\n", encoding="utf-8")
        _git(["add", "."], cwd=repo)
        _git(["commit", "-q", "-m", "docs-site regeneration"], cwd=repo)

        ok, drift = _wiki_freshness.check(repo)
        assert ok
        assert drift == 0


class TestWikiFreshnessMain:
    """The CLI's exit code follows `check()`."""

    def test_main_exits_zero_when_fresh(
        self, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        result = subprocess.run(  # noqa: S603 - static, trusted argv
            [sys.executable, str(CHECKER)],
            cwd=str(repo),
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0
        assert "OK" in result.stdout

    def test_main_exits_one_when_stale(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(
            tmp_path, drift_file_count=_wiki_freshness.BLOCK_THRESHOLD
        )
        result = subprocess.run(  # noqa: S603 - static, trusted argv
            [sys.executable, str(CHECKER)],
            cwd=str(repo),
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 1
        assert "STALE" in result.stdout


def _commit_files(repo: Path, files: dict[str, str | None], message: str) -> str:
    """Write (or, for a None body, delete) each file, commit, return the new HEAD sha."""
    for rel, body in files.items():
        target = repo / rel
        if body is None:
            target.unlink()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body, encoding="utf-8")
    _git(["add", "-A"], cwd=repo)
    _git(["commit", "-q", "-m", message], cwd=repo)
    return _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()


class TestCoverageLedger:
    """Item 98 option 1: drift = relevant paths since the checkpoint minus the paths a
    coverage-ledger record inspected at their current content."""

    def test_no_ledger_means_nothing_covered(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=3)
        cov = _wiki_freshness.coverage(repo)
        assert (cov.relevant, cov.covered, cov.uninspected) == (3, 0, 3)
        assert _wiki_freshness.drift_count(repo) == 3

    def test_recorded_path_is_covered(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=3)
        tip = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
        _wiki_freshness.append_record(
            repo,
            base=sha,
            tip=tip,
            branch="feat/x",
            verdicts={"drift_0.md": "edited", "drift_1.md": "verified-no-edit"},
            pages=["pages/some-page.md"],
        )
        cov = _wiki_freshness.coverage(repo)
        assert (cov.relevant, cov.covered, cov.uninspected) == (3, 2, 1)
        assert _wiki_freshness.check(repo) == (True, 1)

    def test_ledger_commit_itself_is_not_drift(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        tip = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
        _wiki_freshness.append_record(
            repo, base=sha, tip=tip, branch="b", verdicts={"drift_0.md": "edited"}, pages=[]
        )
        _git(["add", "-A"], cwd=repo)
        _git(["commit", "-q", "-m", "ledger"], cwd=repo)
        cov = _wiki_freshness.coverage(repo)
        assert (cov.relevant, cov.covered, cov.uninspected) == (1, 1, 0)

    def test_edit_after_record_uncovers_path(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=2)
        tip = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
        _wiki_freshness.append_record(
            repo,
            base=sha,
            tip=tip,
            branch="b",
            verdicts={"drift_0.md": "edited", "drift_1.md": "edited"},
            pages=[],
        )
        _commit_files(repo, {"drift_1.md": "changed after the inspection\n"}, "later edit")
        cov = _wiki_freshness.coverage(repo)
        assert (cov.relevant, cov.covered, cov.uninspected) == (2, 1, 1)

    def test_deletion_record_covers_absent_path(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=0)
        _commit_files(repo, {"gone.md": "here for now\n"}, "add before checkpoint")
        base = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
        (repo / "docs" / "wiki" / ".last_ingest_sha").write_text(base + "\n", encoding="utf-8")
        tip = _commit_files(repo, {"gone.md": None}, "delete it")
        _wiki_freshness.append_record(
            repo, base=base, tip=tip, branch="b", verdicts={"gone.md": "edited"}, pages=[]
        )
        cov = _wiki_freshness.coverage(repo)
        assert (cov.relevant, cov.covered, cov.uninspected) == (1, 1, 0)
        line = (repo / "docs" / "wiki" / "coverage.jsonl").read_text(encoding="utf-8")
        assert json.loads(line)["paths"] == [{"path": "gone.md", "verdict": "edited", "blob": None}]

    def test_record_shape(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        tip = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
        blob = _git(["rev-parse", "HEAD:drift_0.md"], cwd=repo).stdout.strip()
        _wiki_freshness.append_record(
            repo,
            base=sha,
            tip=tip,
            branch="feat/x",
            verdicts={"drift_0.md": "verified-no-edit"},
            pages=["pages/a.md"],
        )
        lines = (repo / "docs" / "wiki" / "coverage.jsonl").read_text(encoding="utf-8")
        assert lines.endswith("\n") and lines.count("\n") == 1
        record = json.loads(lines)
        assert record["schema"] == _wiki_freshness.LEDGER_SCHEMA == 1
        assert (record["branch"], record["base"], record["tip"]) == ("feat/x", sha, tip)
        assert record["paths"] == [
            {"path": "drift_0.md", "verdict": "verified-no-edit", "blob": blob}
        ]
        assert record["pages"] == ["pages/a.md"]
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", record["date"])

    def test_record_refuses_non_relevant_path(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        tip = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
        with pytest.raises(ValueError, match="not wiki-relevant"):
            _wiki_freshness.append_record(
                repo, base=sha, tip=tip, branch="b", verdicts={"tests/t.py": "edited"}, pages=[]
            )
        assert not (repo / "docs" / "wiki" / "coverage.jsonl").exists()

    def test_record_refuses_unknown_verdict(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        tip = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
        with pytest.raises(ValueError, match="verdict"):
            _wiki_freshness.append_record(
                repo, base=sha, tip=tip, branch="b", verdicts={"drift_0.md": "looked"}, pages=[]
            )

    def test_record_refuses_unresolvable_tip(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        with pytest.raises(ValueError, match="tip"):
            _wiki_freshness.append_record(
                repo,
                base=sha,
                tip="f" * 40,
                branch="b",
                verdicts={"drift_0.md": "edited"},
                pages=[],
            )

    @staticmethod
    def _defect(record: dict, defect: str) -> str:
        """A copy of a valid record with exactly one defect, as a ledger line."""
        rec = json.loads(json.dumps(record))
        if defect == "not-json":
            return "not json\n"
        if defect == "schema":
            rec["schema"] = 2
        elif defect == "missing-blob":
            del rec["paths"][0]["blob"]
        elif defect == "verdict":
            rec["paths"][0]["verdict"] = "looked"
        elif defect == "blob-value":
            rec["paths"][0]["blob"] = "xyz"
        elif defect == "missing-branch":
            del rec["branch"]
        elif defect == "empty-paths":
            rec["paths"] = []
        return json.dumps(rec) + "\n"

    @pytest.mark.parametrize(
        ("defect", "named"),
        [
            ("not-json", "not JSON"),
            ("schema", "schema 2"),
            ("missing-blob", "exactly path, verdict, blob"),
            ("verdict", "bad path or verdict"),
            ("blob-value", "blob must be"),
            ("missing-branch", "missing key(s) branch"),
            ("empty-paths", "non-empty list"),
        ],
    )
    def test_malformed_ledger_covers_nothing_and_fails_cli(
        self, tmp_path: Path, defect: str, named: str
    ) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        tip = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
        record = _wiki_freshness.append_record(
            repo, base=sha, tip=tip, branch="b", verdicts={"drift_0.md": "edited"}, pages=[]
        )
        with (repo / "docs" / "wiki" / "coverage.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(self._defect(record, defect))
        cov = _wiki_freshness.coverage(repo)
        # A broken ledger can never make the gate more permissive: nothing counts as covered.
        assert (cov.relevant, cov.covered, cov.uninspected) == (1, 0, 1)
        assert cov.ledger_error and "coverage.jsonl:2" in cov.ledger_error
        assert named in cov.ledger_error
        result = subprocess.run(  # noqa: S603 - static, trusted argv
            [sys.executable, str(CHECKER)],
            cwd=str(repo),
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 1
        assert "coverage.jsonl:2" in result.stdout

    def test_main_prints_three_figures(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=3)
        tip = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
        _wiki_freshness.append_record(
            repo, base=sha, tip=tip, branch="b", verdicts={"drift_2.md": "edited"}, pages=[]
        )
        result = subprocess.run(  # noqa: S603 - static, trusted argv
            [sys.executable, str(CHECKER)],
            cwd=str(repo),
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0
        assert "3 relevant / 1 covered / 2 un-inspected" in result.stdout

    def test_record_subcommand_appends(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=2)
        tip = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
        result = subprocess.run(  # noqa: S603 - static, trusted argv
            [
                sys.executable,
                str(CHECKER),
                "record",
                "--base",
                sha,
                "--tip",
                tip,
                "--branch",
                "feat/y",
                "--edited",
                "drift_0.md",
                "--verified-no-edit",
                "drift_1.md",
                "--page",
                "pages/p.md",
            ],
            cwd=str(repo),
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        cov = _wiki_freshness.coverage(repo)
        assert (cov.relevant, cov.covered, cov.uninspected) == (2, 2, 0)
        record = json.loads((repo / "docs" / "wiki" / "coverage.jsonl").read_text("utf-8"))
        assert [p["verdict"] for p in record["paths"]] == ["edited", "verified-no-edit"]

    def test_record_subcommand_refusal_exits_nonzero(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        result = subprocess.run(  # noqa: S603 - static, trusted argv
            [
                sys.executable,
                str(CHECKER),
                "record",
                "--base",
                sha,
                "--tip",
                "HEAD",
                "--branch",
                "b",
                "--edited",
                "tests/t.py",
            ],
            cwd=str(repo),
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 2
        assert "not wiki-relevant" in result.stdout + result.stderr
        assert not (repo / "docs" / "wiki" / "coverage.jsonl").exists()


def test_this_repos_ledger_is_well_formed() -> None:
    """The committed ledger parses (a broken one would silently cover nothing)."""
    cov = _wiki_freshness.coverage(REPO_ROOT)
    assert cov is None or cov.ledger_error is None, cov.ledger_error


def test_checker_script_exists() -> None:
    """Sanity teeth: a moved/deleted checker script fails loudly, not silently."""
    assert CHECKER.is_file(), f"{CHECKER} is missing — the wiki-freshness gate has nothing to run."


def test_this_repos_wiki_is_fresh_enough_to_merge() -> None:
    """Re-run the bare CLI against this repo's actual HEAD, exactly as CI/the merge hook do.

    Exit 0 = fresh enough (or no baseline yet); exit 1 = run /wiki-self-update or
    /wiki-ingest before merging to main (see scripts/wiki_freshness.py's module docstring).
    """
    result = subprocess.run(  # noqa: S603 - static, trusted argv (sys.executable + a repo-relative path)
        [sys.executable, str(CHECKER)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, (
        "scripts/wiki_freshness.py reports the wiki is stale past the merge-blocking "
        "threshold — run /wiki-self-update (or /wiki-ingest) to advance "
        "docs/wiki/.last_ingest_sha before merging to main:\n" + output
    )
