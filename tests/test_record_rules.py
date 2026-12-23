"""Records are not rewritten: the rule, its guard and its gate check (item 206).

The owner's picks (sitting of 2026-12-21, plan of run `a2-guards`): frozen are a handoff once it
is on `main` (not the folder's `README.md`), a ledger shard except by appending, and a
`CHANGELOG*.md`'s released section. Everything else `scripts/doc_registry.py:is_record` names
stays writable (work items, the board, diagnosis entries, the unreleased CHANGELOG). A record
still being written on its own branch is exempt. One rule module (`scripts/enforcement/
record_rules.py`) is read by the Edit|Write guard, the git pre-commit adapter and the gate's
branch check, so the three cannot disagree. The way through is an owner's row in
`docs/dev/record-errata.md`, counted only on the branch that adds it.

The integration tests drive real throwaway repositories: the property is what git holds.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts.doc_registry import is_record
from scripts.enforcement import record_rules as rr
from scripts.enforcement.guards import block_record_rewrite as guard

_REPO_ROOT = Path(__file__).resolve().parent.parent

HANDOFF = "docs/dev/handoffs/some-branch.md"
LEDGER = "docs/dev/ledger/sess-1.jsonl"
CHANGELOG = "CHANGELOG.md"
ERRATA = "docs/dev/record-errata.md"

_CHANGELOG_BASE = (
    "# Changelog\n\n## [Unreleased]\n\n- a thing\n\n## [1.0.9] — 2026-07-10\n\n- shipped\n\n"
    "## [1.0.8] — 2026-07-09\n\n- older\n"
)
_ERRATA_BASE = (
    "# Record errata\n\n## Rewrites the owner approved\n\n"
    "| Date | Record | Reason | Decision |\n| --- | --- | --- | --- |\n\n"
    "## Errata\n\n| Date | Record and where | What is wrong | Correction | Found by |\n"
    "| --- | --- | --- | --- | --- |\n"
)


def _approved(path: str, decision: str = 'Owner, chat, 2026-12-22: "yes"') -> str:
    row = f"| 2026-12-22 | `{path}` | a real reason | {decision} |\n"
    return _ERRATA_BASE.replace(
        "| --- | --- | --- | --- |\n\n", f"| --- | --- | --- | --- |\n{row}\n"
    )


# --------------------------------------------------------------------------- #
# The rules, pure
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("path", "kind"),
    [
        (HANDOFF, "handoff"),
        ("docs/dev/handoffs/sub/dir.md", "handoff"),
        ("docs/dev/handoffs/README.md", None),
        (LEDGER, "ledger"),
        (CHANGELOG, "changelog"),
        ("CHANGELOG-archive.md", "changelog"),
        ("docs/CHANGELOG.md", None),
        ("docs/dev/work/items/0206-x.md", None),
        ("docs/dev/work/BOARD.md", None),
        ("docs/dev/diagnosis/run-a2-guards/record206.md", None),
        ("docs/dev/blast-radius/run-a2-guards.md", None),
        (ERRATA, None),
        ("scripts/gate.py", None),
        ("", None),
    ],
)
def test_which_paths_are_frozen(path: str, kind: str | None) -> None:
    assert rr.frozen_class(path) == kind


@pytest.mark.parametrize("path", [HANDOFF, LEDGER, CHANGELOG, "CHANGELOG-archive.md"])
def test_every_frozen_path_is_a_record_in_the_registry(path: str) -> None:
    """The frozen classes are a subset of `doc_registry.is_record`: one definition of a record."""
    assert rr.frozen_class(path) is not None
    assert is_record(path)


class TestJudge:
    def test_a_file_not_on_main_is_its_branchs_own(self) -> None:
        for path in (HANDOFF, LEDGER, CHANGELOG):
            assert rr.judge(path, None, "anything at all\n") is None

    def test_a_path_outside_the_frozen_classes_is_never_judged(self) -> None:
        assert rr.judge("docs/dev/work/BOARD.md", "a\n", "b\n") is None

    def test_a_merged_handoff_may_not_change(self) -> None:
        assert rr.judge(HANDOFF, "as written\n", "as written\n") is None
        assert "handoff" in (rr.judge(HANDOFF, "as written\n", "as rewritten\n") or "")
        assert rr.judge(HANDOFF, "as written\n", "as written\nand more\n") is not None
        assert rr.judge(HANDOFF, "as written\n", None) is not None

    def test_line_endings_alone_are_not_a_rewrite(self) -> None:
        assert rr.judge(HANDOFF, "a\nb\n", "a\r\nb\r\n") is None

    def test_a_ledger_shard_may_only_grow_at_the_end(self) -> None:
        base = '{"event": "consumed"}\n'
        assert rr.judge(LEDGER, base, base) is None
        assert rr.judge(LEDGER, base, base + '{"event": "compacted"}\n') is None
        assert "append" in (rr.judge(LEDGER, base, '{"event": "compacted"}\n' + base) or "")
        assert rr.judge(LEDGER, base, '{"event": "consume"}\n') is not None
        assert rr.judge(LEDGER, base, None) is not None

    def test_a_ledger_row_may_not_be_extended_in_place(self) -> None:
        base = '{"event": "consumed"}'  # no final newline
        assert rr.judge(LEDGER, base, base + " trailing") is not None
        assert rr.judge(LEDGER, base, base + '\n{"event": "compacted"}\n') is None

    def test_the_unreleased_section_is_writable(self) -> None:
        new = _CHANGELOG_BASE.replace("- a thing\n", "- a thing\n- another thing\n")
        assert rr.judge(CHANGELOG, _CHANGELOG_BASE, new) is None
        assert rr.judge(CHANGELOG, _CHANGELOG_BASE, new.replace("- a thing\n", "")) is None

    def test_a_release_puts_a_new_heading_above_the_released_ones(self) -> None:
        new = _CHANGELOG_BASE.replace(
            "## [1.0.9]", "## [1.1.0] — 2026-12-22\n\n- a thing\n\n## [1.0.9]"
        )
        assert rr.judge(CHANGELOG, _CHANGELOG_BASE, new) is None

    def test_a_released_entry_may_not_change(self) -> None:
        for old in ("- shipped\n", "- older\n", "## [1.0.8] — 2026-07-09\n"):
            verdict = rr.judge(CHANGELOG, _CHANGELOG_BASE, _CHANGELOG_BASE.replace(old, "- x\n"))
            assert "released" in (verdict or ""), old
        assert rr.judge(CHANGELOG, _CHANGELOG_BASE, _CHANGELOG_BASE + "- tail\n") is not None
        assert rr.judge(CHANGELOG, _CHANGELOG_BASE, None) is not None

    def test_a_changelog_with_no_release_yet_is_all_unreleased(self) -> None:
        assert rr.judge(CHANGELOG, "# Changelog\n\n## [Unreleased]\n- a\n", "# Changelog\n") is None


class TestErrata:
    def test_only_a_row_with_a_reason_and_a_decision_approves(self) -> None:
        assert rr.approved_rewrites(_ERRATA_BASE) == {}
        assert rr.approved_rewrites(_approved(HANDOFF)) == {HANDOFF: "a real reason"}
        assert rr.approved_rewrites(_approved(HANDOFF, decision="")) == {}
        assert rr.approved_rewrites(_approved(HANDOFF, decision="   ")) == {}

    def test_a_path_in_another_section_approves_nothing(self) -> None:
        text = _ERRATA_BASE + f"| 2026-12-22 | `{HANDOFF}`:3 | wrong | right | a branch |\n"
        assert rr.approved_rewrites(text) == {}
        assert rr.erratum_rows(text) == 1

    def test_a_row_already_on_main_is_spent(self) -> None:
        """A row lifts the refusal on the branch that adds it, never for good."""
        old = _approved(HANDOFF)
        assert rr.new_approvals(old, old) == {}
        assert rr.new_approvals(_ERRATA_BASE, old) == {HANDOFF: "a real reason"}
        assert rr.new_approvals(None, old) == {HANDOFF: "a real reason"}


def test_the_quote_check_tripwire() -> None:
    """Item 206's second check is watched, not built (the owner's pick, 2026-12-21: "Watch plus
    a tripwire test"). The first erratum row is the data it was waiting for."""
    text = (_REPO_ROOT / ERRATA).read_text(encoding="utf-8")
    assert "## Errata" in text and "## Rewrites the owner approved" in text
    assert rr.erratum_rows(text) == 0, (
        "docs/dev/record-errata.md now holds an erratum row. Item 206's quote check must be "
        "built now: a check that each row's quoted words still occur at the record it names. "
        "Build it (or have the owner defer it on item 206) before changing this test."
    )


# --------------------------------------------------------------------------- #
# On a real repository
# --------------------------------------------------------------------------- #


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert result.returncode == 0, f"git {args} failed: {result.stderr}"
    return result.stdout


def _write(repo: Path, rel: str, text: str) -> Path:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """`main` holds a merged handoff, a ledger shard, a changelog and the errata file; HEAD is
    on a feature branch cut from it."""
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test")
    _git(root, "config", "core.autocrlf", "false")
    _write(root, HANDOFF, "as written\n")
    _write(root, "docs/dev/handoffs/README.md", "index\n")
    _write(root, LEDGER, '{"event": "consumed"}\n')
    _write(root, CHANGELOG, _CHANGELOG_BASE)
    _write(root, ERRATA, _ERRATA_BASE)
    _write(root, "docs/dev/work/BOARD.md", "board\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    _git(root, "checkout", "-q", "-b", "chore/work")
    return root


def _edit(repo: Path, rel: str, old: str, new: str) -> dict[str, object]:
    return {
        "tool_name": "Edit",
        "cwd": str(repo),
        "tool_input": {"file_path": str(repo / rel), "old_string": old, "new_string": new},
    }


def _write_payload(repo: Path, rel: str, content: str) -> dict[str, object]:
    return {
        "tool_name": "Write",
        "cwd": str(repo),
        "tool_input": {"file_path": str(repo / rel), "content": content},
    }


class TestTheGuard:
    def test_an_edit_to_a_merged_handoff_is_refused(self, repo: Path) -> None:
        """**The RED**: nothing refused this."""
        result = guard.claude_check(_edit(repo, HANDOFF, "as written", "as rewritten"))
        assert result.blocked
        text = "\n".join(result.messages)
        assert "block-record-rewrite" in text and HANDOFF in text and ERRATA in text

    def test_a_write_over_a_merged_handoff_is_refused(self, repo: Path) -> None:
        assert guard.claude_check(_write_payload(repo, HANDOFF, "new text\n")).blocked

    def test_a_write_of_the_same_text_is_allowed(self, repo: Path) -> None:
        assert not guard.claude_check(_write_payload(repo, HANDOFF, "as written\n")).blocked

    def test_the_branchs_own_handoff_is_writable(self, repo: Path) -> None:
        own = "docs/dev/handoffs/chore-work.md"
        assert not guard.claude_check(_write_payload(repo, own, "v1\n")).blocked
        _write(repo, own, "v1\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-q", "-m", "handoff")
        assert not guard.claude_check(_edit(repo, own, "v1", "v2")).blocked

    def test_the_handoffs_readme_is_writable(self, repo: Path) -> None:
        payload = _edit(repo, "docs/dev/handoffs/README.md", "index", "index, longer")
        assert not guard.claude_check(payload).blocked

    def test_the_ledger_takes_an_append_and_nothing_else(self, repo: Path) -> None:
        base = '{"event": "consumed"}\n'
        assert not guard.claude_check(_write_payload(repo, LEDGER, base + "{}\n")).blocked
        assert guard.claude_check(_write_payload(repo, LEDGER, "{}\n")).blocked
        assert guard.claude_check(_edit(repo, LEDGER, "consumed", "generated")).blocked

    def test_the_changelog_is_split_at_its_first_release(self, repo: Path) -> None:
        assert not guard.claude_check(_edit(repo, CHANGELOG, "- a thing", "- two things")).blocked
        assert guard.claude_check(_edit(repo, CHANGELOG, "- shipped", "- shipped, really")).blocked

    def test_replace_all_is_judged_on_every_occurrence(self, repo: Path) -> None:
        payload = _edit(repo, CHANGELOG, "- ", "* ")
        payload["tool_input"]["replace_all"] = True  # type: ignore[index]
        assert guard.claude_check(payload).blocked
        payload["tool_input"]["replace_all"] = False  # type: ignore[index]
        assert not guard.claude_check(payload).blocked  # the first `- ` is unreleased

    @pytest.mark.parametrize(
        "rel", ["docs/dev/work/BOARD.md", "docs/dev/diagnosis/x.md", "scripts/x.py", ERRATA]
    )
    def test_living_paths_cost_no_git_call(
        self, repo: Path, rel: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def no_git(*_args: object, **_kwargs: object) -> None:
            raise AssertionError("a path outside the frozen classes must not reach git")

        monkeypatch.setattr(rr, "_git", no_git)
        assert not guard.claude_check(_write_payload(repo, rel, "anything\n")).blocked

    def test_an_owners_row_added_on_this_branch_lifts_it(self, repo: Path) -> None:
        payload = _edit(repo, HANDOFF, "as written", "as rewritten")
        assert guard.claude_check(payload).blocked
        _write(repo, ERRATA, _approved(HANDOFF))
        assert not guard.claude_check(payload).blocked
        assert guard.claude_check(_edit(repo, CHANGELOG, "- shipped", "- x")).blocked

    def test_a_row_already_on_main_lifts_nothing(self, repo: Path) -> None:
        _git(repo, "checkout", "-q", "main")
        _write(repo, ERRATA, _approved(HANDOFF))
        _git(repo, "commit", "-q", "-am", "an old approval")
        _git(repo, "checkout", "-q", "-b", "chore/later")
        assert guard.claude_check(_edit(repo, HANDOFF, "as written", "as rewritten")).blocked

    def test_on_main_itself_a_merged_handoff_is_still_frozen(self, repo: Path) -> None:
        _git(repo, "checkout", "-q", "main")
        assert guard.claude_check(_edit(repo, HANDOFF, "as written", "as rewritten")).blocked

    def test_a_repository_with_no_main_is_left_alone(self, tmp_path: Path) -> None:
        """Declared limit: with no `main` or `origin/main` there is nothing to compare to."""
        root = tmp_path / "other"
        root.mkdir()
        _git(root, "init", "-q", "-b", "trunk")
        _write(root, HANDOFF, "x\n")
        assert not guard.claude_check(_write_payload(root, HANDOFF, "y\n")).blocked

    @pytest.mark.parametrize(
        "payload",
        [
            {},
            {"tool_input": None},
            {"tool_input": {"file_path": None}},
            {"tool_input": {"file_path": 3}},
            {"tool_input": "x"},
        ],
    )
    def test_a_payload_with_no_usable_path_is_allowed(self, payload: dict[str, object]) -> None:
        assert not guard.claude_check(payload).blocked

    def test_an_edit_whose_old_text_is_absent_is_left_to_the_tool(self, repo: Path) -> None:
        """The Edit tool fails such a call itself; the guard does not guess its result."""
        assert not guard.claude_check(_edit(repo, HANDOFF, "not in the file", "x")).blocked

    def test_it_runs_inside_the_edit_write_dispatcher(self) -> None:
        from scripts.enforcement.adapters import claude_dispatcher, claude_hook

        assert "block-record-rewrite" in claude_dispatcher._GUARD_ORDER
        assert claude_dispatcher._GUARD_ORDER[-1] == "interrogative-witness"
        assert claude_hook._GUARD_MODULES["block-record-rewrite"] == guard.__name__


class TestTheBranchCheck:
    """What the gate runs: the branch's commits against its merge-base with `main`."""

    def test_a_clean_branch_passes(self, repo: Path) -> None:
        _write(repo, "docs/dev/handoffs/chore-work.md", "mine\n")
        _write(repo, LEDGER, '{"event": "consumed"}\n{"event": "compacted"}\n')
        _write(repo, CHANGELOG, _CHANGELOG_BASE.replace("- a thing\n", "- a thing\n- more\n"))
        _write(repo, "docs/dev/work/BOARD.md", "board, regenerated\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-q", "-m", "ordinary work")
        report = rr.check_branch(repo)
        assert report.violations == [] and report.error is None

    def test_a_rewrite_made_with_sed_is_seen(self, repo: Path) -> None:
        """**The RED** for the gate half: a write no PreToolUse Edit|Write hook sees."""
        _write(repo, HANDOFF, "as rewritten\n")
        _write(repo, CHANGELOG, _CHANGELOG_BASE.replace("- shipped", "- shipped, really"))
        _git(repo, "commit", "-q", "-am", "a rewrite by script")
        report = rr.check_branch(repo)
        assert sorted(v.path for v in report.violations) == [CHANGELOG, HANDOFF]

    def test_a_deleted_or_renamed_record_is_seen(self, repo: Path) -> None:
        _git(repo, "mv", HANDOFF, "docs/dev/handoffs/renamed.md")
        _git(repo, "rm", "-q", LEDGER)
        _git(repo, "commit", "-q", "-m", "moved and removed")
        assert sorted(v.path for v in rr.check_branch(repo).violations) == [HANDOFF, LEDGER]

    def test_an_owners_row_on_the_branch_is_reported_as_used(self, repo: Path) -> None:
        _write(repo, HANDOFF, "as rewritten\n")
        _write(repo, ERRATA, _approved(HANDOFF))
        _git(repo, "commit", "-q", "-am", "an approved rewrite")
        report = rr.check_branch(repo)
        assert report.violations == []
        assert [a.path for a in report.approved] == [HANDOFF]

    def test_on_main_there_is_nothing_to_judge(self, repo: Path) -> None:
        _git(repo, "checkout", "-q", "main")
        report = rr.check_branch(repo)
        assert report.violations == [] and report.error is None

    def test_no_main_ref_is_an_error_not_a_pass(self, tmp_path: Path) -> None:
        root = tmp_path / "other"
        root.mkdir()
        _git(root, "init", "-q", "-b", "trunk")
        _git(root, "config", "user.email", "test@example.com")
        _git(root, "config", "user.name", "Test")
        _git(root, "commit", "-q", "--allow-empty", "-m", "x")
        report = rr.check_branch(root)
        assert report.error is not None
        assert rr.main(["--repo", str(root)]) == 2

    def test_the_cli_exits_1_on_a_violation_and_names_it(
        self, repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert rr.main(["--repo", str(repo)]) == 0
        _write(repo, HANDOFF, "as rewritten\n")
        _git(repo, "commit", "-q", "-am", "a rewrite")
        assert rr.main(["--repo", str(repo)]) == 1
        out = capsys.readouterr().out
        assert HANDOFF in out and ERRATA in out


class TestThePreCommitCheck:
    def test_a_staged_rewrite_is_refused(self, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(repo)
        assert not guard.git_precommit_check().blocked
        _write(repo, HANDOFF, "as rewritten\n")
        assert not guard.git_precommit_check().blocked  # not staged yet
        _git(repo, "add", "-A")
        result = guard.git_precommit_check()
        assert result.blocked and HANDOFF in "\n".join(result.messages)

    def test_staged_ordinary_work_is_allowed(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(repo)
        _write(repo, LEDGER, '{"event": "consumed"}\n{"event": "compacted"}\n')
        _write(repo, "docs/dev/handoffs/chore-work.md", "mine\n")
        _git(repo, "add", "-A")
        assert not guard.git_precommit_check().blocked


def test_this_branch_rewrites_no_record() -> None:
    """The gate half (the owner's answer 4, "Both"): this runs in `python -m scripts.gate` and
    in CI, on the branch's commits, so a rewrite by Bash, sed, a script or a subagent fails
    here whatever tool made it. An owner-approved rewrite is listed in the failure-free
    report (`python -m scripts.enforcement.record_rules`)."""
    report = rr.check_branch(_REPO_ROOT)
    assert report.error is None, report.error
    assert report.violations == [], "\n".join(rr.format_report(report))
