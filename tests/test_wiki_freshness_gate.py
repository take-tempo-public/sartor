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

    def test_stale_line_names_what_clears_it_today(self, tmp_path: Path) -> None:
        """Item 98: a scoped pass's coverage record clears the block without moving the
        checkpoint, so the STALE line names `record`, not only a checkpoint advance."""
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
        assert "python scripts/wiki_freshness.py record" in result.stdout
        assert "to advance docs/wiki/.last_ingest_sha before merging" not in result.stdout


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


def _run_cli(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - static, trusted argv
        [sys.executable, str(CHECKER), *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
    )


def _head(repo: Path) -> str:
    return _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()


def _stamped_doc(commit: str, *body: str) -> str:
    stamp = (
        f"<!-- provenance: schema=1 session=s branch=b commit={commit[:8]} "
        "actor=a agent=human generated_at=2026-12-15 -->"
    )
    return "\n".join([stamp, "", "# A handoff", "", *body, ""])


class TestMeasureAt:
    """Item 98 option 2: the figure at one commit, read from git objects only, so the
    handoff validator can recompute it later."""

    def test_matches_coverage_on_a_clean_tree(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=3)
        m = _wiki_freshness.measure_at(repo)
        assert m.at == _head(repo)
        assert m.anchor == sha
        assert m.coverage == _wiki_freshness.coverage(repo)
        assert (m.coverage.relevant, m.coverage.uninspected) == (3, 3)

    def test_reads_the_ledger_as_committed_not_the_working_tree(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=2)
        _wiki_freshness.append_record(
            repo, base=sha, tip="HEAD", branch="b", verdicts={"drift_0.md": "edited"}, pages=[]
        )
        assert _wiki_freshness.measure_at(repo).coverage.covered == 0
        _git(["add", "-A"], cwd=repo)
        _git(["commit", "-q", "-m", "ledger"], cwd=repo)
        assert _wiki_freshness.measure_at(repo).coverage.covered == 1

    def test_an_older_commit_is_measured_as_it_was(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=2)
        old = _head(repo)
        _commit_files(repo, {"later.md": "later\n"}, "later")
        assert _wiki_freshness.measure_at(repo).coverage.relevant == 3
        m = _wiki_freshness.measure_at(repo, old[:12])
        assert (m.at, m.coverage.relevant) == (old, 2)

    def test_no_baseline_has_no_figures(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        _commit_files(repo, {"docs/wiki/.last_ingest_sha": None}, "drop checkpoint")
        m = _wiki_freshness.measure_at(repo)
        assert (m.anchor, m.coverage) == (None, None)

    def test_an_unresolvable_commit_is_refused(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        with pytest.raises(ValueError, match="does not resolve"):
            _wiki_freshness.measure_at(repo, "f" * 12)


class TestFormatLine:
    def test_the_measured_line_is_pinned(self) -> None:
        m = _wiki_freshness.Measurement(
            at="a" * 40, anchor="b" * 40, coverage=_wiki_freshness.Coverage(3, 1, 2)
        )
        assert _wiki_freshness.format_line(m) == (
            "**Wiki freshness** (generated by `python scripts/wiki_freshness.py --line`; "
            "do not edit): 3 relevant / 1 covered / 2 un-inspected wiki-relevant file(s) at "
            f"`{'a' * 12}`, since the full ingest at `{'b' * 12}` (block threshold "
            f"{_wiki_freshness.BLOCK_THRESHOLD})."
        )

    def test_a_ledger_error_is_said(self) -> None:
        cov = _wiki_freshness.Coverage(3, 0, 3, ledger_error="coverage.jsonl:1: not JSON")
        m = _wiki_freshness.Measurement(at="a" * 40, anchor="b" * 40, coverage=cov)
        assert _wiki_freshness.format_line(m).endswith(
            " Ledger error at this commit: nothing counted as covered."
        )

    def test_the_no_baseline_line(self) -> None:
        m = _wiki_freshness.Measurement(at="a" * 40, anchor=None, coverage=None)
        assert _wiki_freshness.format_line(m) == (
            "**Wiki freshness** (generated by `python scripts/wiki_freshness.py --line`; "
            f"do not edit): no full-ingest baseline at `{'a' * 12}`; nothing to measure."
        )


class TestJsonAndLineCli:
    def test_json(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=3)
        result = _run_cli(repo, "--json")
        assert result.returncode == 0, result.stdout + result.stderr
        assert json.loads(result.stdout) == {
            "schema": 1,
            "at": _head(repo),
            "anchor": sha,
            "relevant": 3,
            "covered": 0,
            "uninspected": 3,
            "block_threshold": _wiki_freshness.BLOCK_THRESHOLD,
            "ok": True,
            "ledger_error": None,
        }

    def test_json_at_an_older_commit(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        old = _head(repo)
        _commit_files(repo, {"later.md": "x\n"}, "later")
        out = json.loads(_run_cli(repo, "--json", "--at", old[:10]).stdout)
        assert (out["at"], out["relevant"]) == (old, 1)

    def test_line_prints_the_formatted_measurement(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=2)
        result = _run_cli(repo, "--line")
        assert result.returncode == 0, result.stdout + result.stderr
        expected = _wiki_freshness.format_line(_wiki_freshness.measure_at(repo))
        assert result.stdout == expected + "\n"

    def test_line_at_an_unknown_commit_prints_no_line(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        result = _run_cli(repo, "--line", "--at", "f" * 12)
        assert result.returncode == 2
        assert "**Wiki freshness**" not in result.stdout
        assert "does not resolve" in result.stdout + result.stderr


class TestRefuterFindings:
    """The branch refuter's findings (unit b2), each pinned."""

    def test_json_is_not_ok_with_a_ledger_error(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        _commit_files(repo, {"docs/wiki/coverage.jsonl": "not json\n"}, "bad ledger")
        out = json.loads(_run_cli(repo, "--json").stdout)
        assert out["ledger_error"] is not None
        assert out["ok"] is False

    def test_record_from_a_subdirectory_writes_the_repo_ledger(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        sub = repo / "docs"
        result = _run_cli(
            sub, "record", "--base", sha, "--tip", "HEAD", "--branch", "b", "--edited",
            "drift_0.md",
        )  # fmt: skip
        assert result.returncode == 0, result.stdout + result.stderr
        assert not (sub / "docs" / "wiki" / "coverage.jsonl").exists()
        assert _wiki_freshness.coverage(repo).covered == 1

    def test_a_path_at_neither_base_nor_tip_is_refused(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        with pytest.raises(ValueError, match="neither base nor tip"):
            _wiki_freshness.append_record(
                repo, base=sha, tip="HEAD", branch="b", verdicts={"typo.md": "edited"}, pages=[]
            )
        assert not (repo / "docs" / "wiki" / "coverage.jsonl").exists()

    def test_a_renamed_path_counts_under_its_new_name(self, tmp_path: Path) -> None:
        repo, sha = _make_repo_with_wiki(tmp_path, drift_file_count=0)
        _commit_files(repo, {"old_name.md": "body that stays the same\n" * 5}, "add")
        _git(["mv", "old_name.md", "new_name.md"], cwd=repo)
        _git(["commit", "-q", "-m", "rename"], cwd=repo)
        # Re-anchor between add and rename, so the diff holds an R entry.
        anchor = _git(["rev-parse", "HEAD~1"], cwd=repo).stdout.strip()
        changed = _wiki_freshness._changed_relevant(repo, anchor)
        assert list(changed) == ["new_name.md"]
        _wiki_freshness.append_record(
            repo, base=sha, tip="HEAD", branch="b", verdicts={"new_name.md": "edited"}, pages=[]
        )
        _git(["add", "-A"], cwd=repo)
        _git(["commit", "-q", "-m", "ledger"], cwd=repo)
        cov = _wiki_freshness.coverage(repo, anchor)
        assert (cov.relevant, cov.covered) == (1, 1)


class TestCheckDocLine:
    """The refusal `verify_doc_template.py` runs for a template carrying
    `<!-- generated-line: wiki-freshness -->`."""

    @staticmethod
    def _line(repo: Path) -> str:
        return _wiki_freshness.format_line(_wiki_freshness.measure_at(repo))

    def test_the_tools_line_at_the_stamp_commit_passes(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=3)
        doc = _stamped_doc(_head(repo), "Some text.", "", self._line(repo))
        assert _wiki_freshness.check_doc_line(doc, _head(repo)[:8], repo) == []

    def test_a_bullet_before_the_line_is_allowed(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        doc = _stamped_doc(_head(repo), "- " + self._line(repo))
        assert _wiki_freshness.check_doc_line(doc, _head(repo)[:8], repo) == []

    def test_a_missing_line_is_refused(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        errors = _wiki_freshness.check_doc_line(_stamped_doc(_head(repo)), _head(repo), repo)
        assert len(errors) == 1
        assert "no generated wiki-freshness line" in errors[0]

    def test_two_lines_are_refused(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        line = self._line(repo)
        errors = _wiki_freshness.check_doc_line(
            _stamped_doc(_head(repo), line, "", line), _head(repo), repo
        )
        assert any("2 wiki-freshness lines" in e for e in errors), errors

    def test_an_edited_figure_is_refused(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=3)
        line = self._line(repo).replace("3 un-inspected", "0 un-inspected")
        errors = _wiki_freshness.check_doc_line(_stamped_doc(_head(repo), line), _head(repo), repo)
        assert len(errors) == 1
        assert "does not match the tool's output" in errors[0]

    def test_a_line_without_a_measured_commit_is_refused(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        line = "**Wiki freshness**: about fine."
        errors = _wiki_freshness.check_doc_line(_stamped_doc(_head(repo), line), _head(repo), repo)
        assert len(errors) == 1
        assert "names no measured commit" in errors[0]

    def test_a_line_measured_at_another_commit_than_the_stamp_is_refused(
        self, tmp_path: Path
    ) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        old_line = self._line(repo)
        _commit_files(repo, {"later.md": "x\n"}, "later")
        errors = _wiki_freshness.check_doc_line(
            _stamped_doc(_head(repo), old_line), _head(repo)[:8], repo
        )
        assert len(errors) == 1
        assert "the doc's stamp names" in errors[0]

    def test_a_doc_with_no_stamp_is_refused(self, tmp_path: Path) -> None:
        """Refuter finding (b2): without a stamp, a true line from any old commit passed."""
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        old_line = self._line(repo)
        _commit_files(repo, {"later.md": "x\n"}, "later")
        errors = _wiki_freshness.check_doc_line("# Doc\n\n" + old_line + "\n", None, repo)
        assert len(errors) == 1
        assert "no provenance stamp" in errors[0]

    def test_an_unknown_measured_commit_is_refused(self, tmp_path: Path) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        line = self._line(repo).replace(_head(repo)[:12], "f" * 12)
        errors = _wiki_freshness.check_doc_line("# Doc\n\n" + line + "\n", None, repo)
        assert len(errors) == 1
        assert "cannot recompute" in errors[0]

    @pytest.mark.parametrize(
        "typed",
        [
            "- the wiki checkpoint is 64 commits behind the epic base",
            "- a 64-commit un-ingested window",
            "- the wiki is 73 commits behind",
            "- `python -m scripts.wiki_freshness` -> OK, 20 file(s) changed since the last ingest",
            "- wiki: 48 relevant / 0 covered / 48 un-inspected",
            "- wiki: 48 relevant / 0 covered",
            "- the wiki's 64-commit window",
            "- still 12 un-inspected after the pass",
            "- the guard said 30 file(s) stale vs HEAD",
            "- the guard said docs/wiki/ has 30 un-inspected wiki-relevant file(s)",
        ],
    )
    def test_a_hand_typed_figure_is_refused(self, tmp_path: Path, typed: str) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        doc = _stamped_doc(_head(repo), self._line(repo), "", typed)
        errors = _wiki_freshness.check_doc_line(doc, _head(repo), repo)
        assert len(errors) == 1, errors
        assert "drift figure not produced by the tool" in errors[0]
        assert "line 7" in errors[0]

    @pytest.mark.parametrize(
        "prose",
        [
            "- `origin/main` sat 14 commits behind local `main`",
            "- 368 distinct runs, 354 ingested",
            "- 3 relevant tests were added",
            "- the freshness counter re-diverges on the next scoped pass",
        ],
    )
    def test_prose_that_is_not_a_drift_figure_passes(self, tmp_path: Path, prose: str) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=1)
        doc = _stamped_doc(_head(repo), self._line(repo), "", prose)
        assert _wiki_freshness.check_doc_line(doc, _head(repo), repo) == []


class TestValidatorEndToEnd:
    """`verify_doc_template.py` on a template carrying the marker runs the check above."""

    _TEMPLATE = (
        "# Template\n\n## Landed\n\n<!-- generated-line: wiki-freshness -->\n"
        "<!-- paste the tool's line -->\n"
    )

    def _run(self, repo: Path, doc: str) -> tuple[int, str]:
        from scripts import verify_doc_template

        (repo / "docs" / "dev" / "handoffs").mkdir(parents=True, exist_ok=True)
        doc_path = repo / "docs" / "dev" / "handoffs" / "h.md"
        doc_path.write_text(doc, encoding="utf-8")
        template = repo / "T.md"
        template.write_text(self._TEMPLATE, encoding="utf-8")
        code = verify_doc_template.main([str(doc_path), str(template)], repo_root=repo)
        return code, doc_path.read_text(encoding="utf-8")

    def test_the_tools_line_passes_and_an_edited_one_fails(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo, _sha = _make_repo_with_wiki(tmp_path, drift_file_count=2)
        line = _wiki_freshness.format_line(_wiki_freshness.measure_at(repo))
        assert self._run(repo, _stamped_doc(_head(repo), "## Landed", "", line))[0] == 0
        edited = line.replace("2 relevant", "1 relevant")
        assert self._run(repo, _stamped_doc(_head(repo), "## Landed", "", edited))[0] == 1
        assert "does not match the tool's output" in capsys.readouterr().err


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
        "threshold (its output below says what clears it):\n" + output
    )
