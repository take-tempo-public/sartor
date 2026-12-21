"""The run queue refuses a status its evidence does not back, and picks the next unit by one rule.

`scripts/run_queue.py` is what each fresh context of a long run reads and updates. The failure
every long-run harness names is a unit marked done without the evidence; these tests pin the
refusals (charter C-11: the status is a mechanism, not a promise).
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from scripts import run_queue as rq


def _units() -> list[dict[str, object]]:
    return [
        {"id": "u1", "branch": "feat/a", "title": "first"},
        {"id": "u2", "branch": "feat/b"},
        {"id": "u3", "branch": "feat/c", "independent": True},
    ]


def _checks(
    *,
    branch: str | None = "feat/a",
    head: str | None = "a" * 40,
    clean: bool = True,
    gate: tuple[bool, str] = (True, "PASSED"),
    remote: str | None = "a" * 40,
    changed: list[str] | None = None,
    fast: tuple[bool, str] = (True, "PASSED (fast)"),
    pr_head: str | None = "a" * 40,
    ci: tuple[bool, str] = (True, "ci-wait: GREEN (exit 0)"),
) -> rq.Checks:
    return rq.Checks(
        current_branch=lambda: branch,
        head=lambda: head,
        tree_clean=lambda: clean,
        gate_passed=lambda: gate,
        remote_tip=lambda _b: remote,
        changed_since=lambda _b: [] if changed is None else changed,
        fast_gate_passed=lambda: fast,
        pr_head=lambda _pr: pr_head,
        ci_green=lambda _pr: ci,
    )


@pytest.fixture
def queue() -> dict[str, object]:
    return rq.new_queue("r1", "plan.md", _units())


class TestNewQueue:
    def test_every_unit_starts_pending(self, queue: dict) -> None:
        assert [u["status"] for u in queue["units"]] == ["pending"] * 3

    @pytest.mark.parametrize(
        "units",
        [
            [],
            [{"id": "u1"}],
            [{"branch": "x"}],
            [{"id": "u1", "branch": "a"}, {"id": "u1", "branch": "b"}],
        ],
    )
    def test_bad_unit_lists_are_refused(self, units: list) -> None:
        with pytest.raises(rq.QueueError):
            rq.new_queue("r1", "plan.md", units)


class TestNextUnit:
    def test_the_first_pending_unit_is_next(self, queue: dict) -> None:
        picked, _ = rq.next_unit(queue)
        assert picked is not None and picked["id"] == "u1"

    def test_nothing_starts_while_a_unit_is_active(self, queue: dict) -> None:
        rq.start(queue, "u1")
        picked, reason = rq.next_unit(queue)
        assert picked is None and "active" in reason

    def test_nothing_starts_after_a_stop(self, queue: dict) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "stopped", _checks(), "hook refused")
        picked, reason = rq.next_unit(queue)
        assert picked is None and "stopped" in reason

    def test_after_a_park_a_dependent_unit_waits_and_a_later_independent_one_starts(
        self, queue: dict
    ) -> None:
        """Run loop-2026-12-15 (failure 8): the scan used to stop at the first dependent unit."""
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "parked", _checks(), "gate stopped twice")
        picked, _ = rq.next_unit(queue)
        assert picked is not None and picked["id"] == "u3"
        rq.start(queue, "u3")
        rq.mark(queue, "u3", "done", _checks(branch="feat/c"))
        picked, reason = rq.next_unit(queue)
        assert picked is None and "u2" in reason and "u1" in reason

    def test_after_a_park_an_independent_unit_may_start(self, queue: dict) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "parked", _checks(), "gate stopped twice")
        rq.mark(queue, "u2", "stopped", _checks(), "depends on u1")  # pending -> stopped
        picked, reason = rq.next_unit(queue)
        # a stop anywhere ends the run, independent or not
        assert picked is None and "stopped" in reason

    def test_an_independent_unit_after_a_park_and_a_finish(self) -> None:
        q = rq.new_queue(
            "r1",
            "p",
            [
                {"id": "u1", "branch": "feat/a"},
                {"id": "u2", "branch": "feat/b", "independent": True},
            ],
        )
        rq.start(q, "u1")
        rq.mark(q, "u1", "parked", _checks(), "two failures")
        picked, _ = rq.next_unit(q)
        assert picked is not None and picked["id"] == "u2"

    def test_a_finished_run_says_so(self, queue: dict) -> None:
        for uid, branch in (("u1", "feat/a"), ("u2", "feat/b"), ("u3", "feat/c")):
            rq.start(queue, uid)
            rq.mark(queue, uid, "done", _checks(branch=branch))
        picked, reason = rq.next_unit(queue)
        assert picked is None and "finished" in reason


class TestStart:
    def test_only_the_next_unit_may_start(self, queue: dict) -> None:
        with pytest.raises(rq.QueueError, match="may not start"):
            rq.start(queue, "u2")

    def test_start_makes_it_active(self, queue: dict) -> None:
        assert rq.start(queue, "u1")["status"] == "active"


class TestMarkRefusals:
    def test_unknown_status(self, queue: dict) -> None:
        rq.start(queue, "u1")
        with pytest.raises(rq.QueueError, match="unknown status"):
            rq.mark(queue, "u1", "finished", _checks())

    def test_a_pending_unit_cannot_be_marked_done(self, queue: dict) -> None:
        with pytest.raises(rq.QueueError, match="cannot go from pending to done"):
            rq.mark(queue, "u1", "done", _checks())

    def test_active_is_reached_only_by_start(self, queue: dict) -> None:
        with pytest.raises(rq.QueueError):
            rq.mark(queue, "u1", "active", _checks())

    def test_done_needs_a_clean_tree(self, queue: dict) -> None:
        rq.start(queue, "u1")
        with pytest.raises(rq.QueueError, match="uncommitted"):
            rq.mark(queue, "u1", "done", _checks(clean=False))

    def test_done_needs_the_units_branch(self, queue: dict) -> None:
        rq.start(queue, "u1")
        with pytest.raises(rq.QueueError, match="HEAD is on 'main'"):
            rq.mark(queue, "u1", "done", _checks(branch="main"))

    def test_gated_needs_the_gate_to_have_passed(self, queue: dict) -> None:
        rq.start(queue, "u1")
        with pytest.raises(rq.QueueError, match="STALE"):
            rq.mark(queue, "u1", "gated", _checks(gate=(False, "gate --result: STALE")))

    def test_pushed_needs_gated_first(self, queue: dict) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "done", _checks())
        with pytest.raises(rq.QueueError, match="cannot go from done to pushed"):
            rq.mark(queue, "u1", "pushed", _checks())

    def test_pushed_needs_the_remote_tip_to_be_head(self, queue: dict) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "gated", _checks())
        with pytest.raises(rq.QueueError, match="origin/feat/a is at nothing"):
            rq.mark(queue, "u1", "pushed", _checks(remote=None))
        with pytest.raises(rq.QueueError, match="is at " + "b" * 40):
            rq.mark(queue, "u1", "pushed", _checks(remote="b" * 40))

    @pytest.mark.parametrize("status", ["parked", "stopped"])
    def test_park_and_stop_need_a_reason(self, queue: dict, status: str) -> None:
        rq.start(queue, "u1")
        with pytest.raises(rq.QueueError, match="--note"):
            rq.mark(queue, "u1", status, _checks(), "   ")

    @pytest.mark.parametrize("status", ["parked", "stopped"])
    def test_park_and_stop_are_final(self, queue: dict, status: str) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", status, _checks(), "why")
        with pytest.raises(rq.QueueError, match="cannot go from"):
            rq.mark(queue, "u1", "done", _checks())


class TestMarkRecords:
    def test_the_full_path_records_head_and_events(self, queue: dict) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "done", _checks())
        rq.mark(queue, "u1", "gated", _checks())
        row = rq.mark(queue, "u1", "pushed", _checks(), "PR #1")
        assert row["status"] == "pushed" and row["head"] == "a" * 40
        assert [e["status"] for e in row["events"]] == ["active", "done", "gated", "pushed"]
        assert row["note"] == "PR #1"


class TestCardAndRender:
    def test_render_shows_units_next_and_card(self, queue: dict) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "done", _checks())
        rq.set_card(queue, "u2: read the dossier first", by="u1")
        text = rq.render(queue)
        assert "u1     done" in text and "Next: u2" in text
        assert "u2: read the dossier first" in text and "[independent]" in text

    def test_an_empty_card_is_refused(self, queue: dict) -> None:
        with pytest.raises(rq.QueueError):
            rq.set_card(queue, "  ", by=None)

    def test_a_long_card_is_bounded(self, queue: dict) -> None:
        rq.set_card(queue, "x" * 10_000, by="u1")
        assert len(rq.render(queue)) < rq.MAX_CARD_CHARS + 1_000


class TestCardHistory:
    """Owner, 2026-12-17: "Yes, keep all cards (Rec.)"; answer 4 of 2026-12-20: "show = all;
    replay = newest (Rec.)". A card used to overwrite the one before it."""

    def test_every_card_is_kept_in_order(self, queue: dict) -> None:
        rq.set_card(queue, "first card", by="u1")
        rq.set_card(queue, "second card", by="u2")
        assert [c["text"] for c in queue["cards"]] == ["first card", "second card"]
        assert [c["by"] for c in queue["cards"]] == ["u1", "u2"]
        # The single newest card stays where a reader of the old shape looks for it.
        assert queue["card"]["text"] == "second card"

    def test_the_default_view_prints_the_newest_card_only(self, queue: dict) -> None:
        rq.set_card(queue, "first card", by="u1")
        rq.set_card(queue, "second card", by="u2")
        text = rq.render(queue)
        assert "second card" in text and "Card from u2" in text
        assert "first card" not in text

    def test_the_full_view_prints_every_card_oldest_first(self, queue: dict) -> None:
        rq.set_card(queue, "first card", by="u1")
        rq.set_card(queue, "second card", by="u2")
        text = rq.render(queue, all_cards=True)
        assert "first card" in text and "second card" in text
        assert text.index("first card") < text.index("second card")

    def test_a_queue_written_before_the_history_still_loads(self, tmp_path: Path) -> None:
        old = rq.new_queue("r1", "plan.md", _units())
        old.pop("cards", None)
        old["card"] = {"text": "the only card", "by": "u0", "ts": "2026-12-19T00:00:00Z"}
        rq.save(tmp_path, old)
        queue = rq.load(tmp_path, "r1")
        assert "the only card" in rq.render(queue)
        assert "the only card" in rq.render(queue, all_cards=True)
        rq.set_card(queue, "the next card", by="u1")
        assert [c["text"] for c in queue["cards"]] == ["the only card", "the next card"]

    def test_show_prints_every_card(
        self, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        units = tmp_path / "units.json"
        units.write_text(json.dumps(_units()), encoding="utf-8")
        rq.main(["init", "--run", "r1", "--plan", "p.md", "--units-file", str(units)], repo)
        assert rq.main(["card", "first card", "--by", "u1"], repo) == 0
        assert rq.main(["card", "second card", "--by", "u2"], repo) == 0
        capsys.readouterr()
        assert rq.main(["show"], repo) == 0
        out = capsys.readouterr().out
        assert out.index("first card") < out.index("second card")


class TestWaitForGate:
    def test_pass_fail_and_still_running(self, tmp_path: Path) -> None:
        log = tmp_path / "gate.log"
        log.write_text("=== gate: ruff ===\n", encoding="utf-8")
        assert rq.wait_for_gate(log, 0, poll_seconds=0) == 2
        log.write_text("x\ngate: FAILED at pytest (exit 1)\n", encoding="utf-8")
        assert rq.wait_for_gate(log, 0, poll_seconds=0) == 1
        log.write_text("x\ngate: all steps passed.\n", encoding="utf-8")
        assert rq.wait_for_gate(log, 0, poll_seconds=0) == 0

    def test_a_missing_log_is_still_running(self, tmp_path: Path) -> None:
        assert rq.wait_for_gate(tmp_path / "nope.log", 0, poll_seconds=0) == 2


def _write_gate_record(repo: Path, *, scope: str | None) -> None:
    """A passing gate record for the tree as it is now, as `scripts.gate` writes it."""
    from scripts import gate

    cwd = os.getcwd()
    os.chdir(repo)
    try:
        head, digest = gate._tree_fingerprint()
    finally:
        os.chdir(cwd)
    record: dict[str, object] = {
        "exit": 0,
        "failed_step": None,
        "head": head,
        "tree_digest": digest,
    }
    if scope is not None:
        record["scope"] = scope
    (repo / ".git" / gate._RESULT_NAME).write_text(json.dumps(record), encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    for argv in (
        ["init", "-q", "-b", "feat/a"],
        ["config", "user.email", "t@example.com"],
        ["config", "user.name", "t"],
        ["commit", "-q", "--allow-empty", "-m", "c0"],
    ):
        subprocess.run(["git", "-C", str(path), *argv], check=True)  # noqa: S603
    return path


class TestCli:
    def _init(self, repo: Path, tmp_path: Path) -> None:
        units = tmp_path / "units.json"
        units.write_text(json.dumps(_units()), encoding="utf-8")
        assert (
            rq.main(["init", "--run", "r1", "--plan", "p.md", "--units-file", str(units)], repo)
            == 0
        )

    def test_the_queue_lives_under_the_git_dir_not_the_tree(
        self, repo: Path, tmp_path: Path
    ) -> None:
        self._init(repo, tmp_path)
        assert (repo / ".git" / "sartor-runs" / "r1" / "queue.json").is_file()
        status = subprocess.run(  # noqa: S603 - fixed argv, local git only
            ["git", "-C", str(repo), "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
        )
        assert status.stdout == ""

    def test_init_sets_the_active_run_and_close_clears_it(self, repo: Path, tmp_path: Path) -> None:
        self._init(repo, tmp_path)
        root = rq.runs_root(repo)
        assert rq.active_run(root) == "r1"
        assert rq.main(["close"], repo) == 0
        assert rq.active_run(root) is None

    def test_a_run_cannot_be_initialised_twice(self, repo: Path, tmp_path: Path) -> None:
        self._init(repo, tmp_path)
        units = tmp_path / "units.json"
        assert (
            rq.main(["init", "--run", "r1", "--plan", "p.md", "--units-file", str(units)], repo)
            == 1
        )

    def test_next_start_mark_done_through_the_cli(
        self, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        self._init(repo, tmp_path)
        capsys.readouterr()
        assert rq.main(["next"], repo) == 0
        assert capsys.readouterr().out.strip() == "u1"
        assert rq.main(["start", "u1"], repo) == 0
        assert rq.main(["next"], repo) == 3
        assert rq.main(["mark", "u1", "done"], repo) == 1  # no fast gate has run here
        _write_gate_record(repo, scope="fast")
        assert rq.main(["mark", "u1", "done"], repo) == 0
        assert rq.load(rq.runs_root(repo), "r1")["units"][0]["status"] == "done"

    def test_a_refusal_exits_1_and_changes_nothing(self, repo: Path, tmp_path: Path) -> None:
        self._init(repo, tmp_path)
        rq.main(["start", "u1"], repo)
        (repo / "dirty.txt").write_text("x", encoding="utf-8")
        assert rq.main(["mark", "u1", "done"], repo) == 1
        assert rq.load(rq.runs_root(repo), "r1")["units"][0]["status"] == "active"

    def test_gated_through_the_cli_reads_the_real_gate_result(
        self, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """No gate has run in this throwaway repo, so `gate --result` cannot pass; the refusal
        must come from the gate's own check, not from the module failing to import."""
        self._init(repo, tmp_path)
        rq.main(["start", "u1"], repo)
        capsys.readouterr()
        assert rq.main(["mark", "u1", "gated"], repo) == 1
        assert "no recorded gate run" in capsys.readouterr().err

    @pytest.mark.parametrize("bad", ["", "../x", "a/b", ".hidden"])
    def test_bad_run_ids_are_refused(self, repo: Path, bad: str) -> None:
        with pytest.raises(rq.QueueError):
            rq._queue_path(rq.runs_root(repo), bad)


class TestReviewFindings:
    """Review of 66e8775a: each finding that was fixed has a test that fails without the fix."""

    @pytest.mark.parametrize("status", ["gated"])
    def test_gated_needs_a_clean_tree_too(self, queue: dict, status: str) -> None:
        rq.start(queue, "u1")
        with pytest.raises(rq.QueueError, match="uncommitted"):
            rq.mark(queue, "u1", status, _checks(clean=False))

    def test_pushed_needs_a_clean_tree_too(self, queue: dict) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "gated", _checks())
        with pytest.raises(rq.QueueError, match="uncommitted"):
            rq.mark(queue, "u1", "pushed", _checks(clean=False))

    def test_a_push_after_only_the_run_log_changed_is_allowed(self, queue: dict) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "gated", _checks(head="a" * 40))
        row = rq.mark(
            queue,
            "u1",
            "pushed",
            _checks(head="b" * 40, remote="b" * 40, changed=["docs/dev/diagnosis/run-r1/u1.md"]),
        )
        assert row["status"] == "pushed" and row["head"] == "b" * 40

    def test_a_push_after_other_files_changed_needs_a_new_gate(self, queue: dict) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "gated", _checks(head="a" * 40))
        changed = ["docs/dev/diagnosis/run-r1/u1.md", "scripts/x.py"]
        with pytest.raises(rq.QueueError, match=r"scripts/x\.py; gate again"):
            rq.mark(queue, "u1", "pushed", _checks(head="b" * 40, remote="b" * 40, changed=changed))

    def test_a_push_whose_gated_commit_is_not_an_ancestor_is_refused(self) -> None:
        q = rq.new_queue("r1", "p", [{"id": "u1", "branch": "feat/a"}])
        rq.start(q, "u1")
        rq.mark(q, "u1", "gated", _checks(head="a" * 40))
        checks = rq.Checks(
            current_branch=lambda: "feat/a",
            head=lambda: "b" * 40,
            tree_clean=lambda: True,
            gate_passed=lambda: (True, ""),
            remote_tip=lambda _b: "b" * 40,
            changed_since=lambda _b: None,
        )
        with pytest.raises(rq.QueueError, match="not an ancestor"):
            rq.mark(q, "u1", "pushed", checks)

    @pytest.mark.parametrize(
        "bad", ["D:foo", "a:b", "ACTIVE", "con", "nul.txt", "com1", "x ", "a&b", "a\nb", "-x", "x."]
    )
    def test_run_ids_are_allow_listed(self, bad: str) -> None:
        with pytest.raises(rq.QueueError, match="bad run id"):
            rq.new_queue(bad, "p", [{"id": "u1", "branch": "feat/a"}])

    @pytest.mark.parametrize("bad", ["u&1", "U1", "u 1", "u|1", "u^1", "u%1"])
    def test_unit_ids_cannot_carry_shell_characters(self, bad: str) -> None:
        with pytest.raises(rq.QueueError, match="bad unit id"):
            rq.new_queue("r1", "p", [{"id": bad, "branch": "feat/a"}])

    @pytest.mark.parametrize("bad", ["feat a", "feat/a&b", "../x", "-x", "a..b"])
    def test_branch_names_are_checked(self, bad: str) -> None:
        with pytest.raises(rq.QueueError, match="bad branch"):
            rq.new_queue("r1", "p", [{"id": "u1", "branch": bad}])

    def test_a_held_queue_file_is_retried_then_refused(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls = []

        def held(_src: object, _dst: object) -> None:
            calls.append(1)
            raise PermissionError("held")

        monkeypatch.setattr("scripts.run_queue.os.replace", held)
        monkeypatch.setattr("scripts.run_queue.time.sleep", lambda _s: None)
        with pytest.raises(rq.QueueError, match="another process holds it"):
            rq.save(tmp_path, rq.new_queue("r1", "p", [{"id": "u1", "branch": "feat/a"}]))
        assert len(calls) == 40
        assert not list((tmp_path / "r1").glob("*.tmp*"))

    def test_a_held_queue_file_that_frees_up_is_written(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        real = os.replace
        calls = []

        def flaky(src: str, dst: str) -> None:
            calls.append(1)
            if len(calls) < 3:
                raise PermissionError("held")
            real(src, dst)

        monkeypatch.setattr("scripts.run_queue.os.replace", flaky)
        monkeypatch.setattr("scripts.run_queue.time.sleep", lambda _s: None)
        rq.save(tmp_path, rq.new_queue("r1", "p", [{"id": "u1", "branch": "feat/a"}]))
        assert rq.load(tmp_path, "r1")["run"] == "r1"


class TestRealChecks:
    """`real_checks` read the real repo; the `mark` tests above inject lambdas (finding 11)."""

    def test_branch_head_and_clean_tree(self, repo: Path) -> None:
        checks = rq.real_checks(repo)
        assert checks.current_branch() == "feat/a"
        head = checks.head()
        assert head is not None and len(head) == 40
        assert checks.tree_clean()
        (repo / "new.txt").write_text("x", encoding="utf-8")
        assert not checks.tree_clean()

    def test_changed_since(self, repo: Path) -> None:
        checks = rq.real_checks(repo)
        base = checks.head()
        assert base is not None
        (repo / "a.md").write_text("x", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "a.md"], check=True)  # noqa: S603
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "c1"], check=True)  # noqa: S603
        assert checks.changed_since(base) == ["a.md"]
        assert checks.changed_since("0" * 40) is None

    def test_changed_since_shows_both_sides_of_a_rename_and_spaces(self, repo: Path) -> None:
        """Security review of 8c7a5034: with rename detection, renaming a source file onto the
        run log's path listed only the run log, so `pushed` let an ungated change through."""
        git = ["git", "-C", str(repo)]
        body = "print('a source file long enough to be detected as a rename')" + chr(10)
        (repo / "src.py").write_text(body * 5, encoding="utf-8")
        subprocess.run([*git, "add", "src.py"], check=True)  # noqa: S603
        subprocess.run([*git, "commit", "-q", "-m", "src"], check=True)  # noqa: S603
        checks = rq.real_checks(repo)
        base = checks.head()
        assert base is not None
        (repo / "docs" / "dev" / "diagnosis").mkdir(parents=True)
        subprocess.run([*git, "mv", "src.py", "docs/dev/diagnosis/run-r1.md"], check=True)  # noqa: S603
        (repo / "a b.md").write_text("x", encoding="utf-8")
        subprocess.run([*git, "add", "a b.md"], check=True)  # noqa: S603
        subprocess.run([*git, "commit", "-q", "-m", "mv"], check=True)  # noqa: S603
        assert sorted(checks.changed_since(base) or []) == [
            "a b.md",
            "docs/dev/diagnosis/run-r1.md",
            "src.py",
        ]

    def test_remote_tip(self, repo: Path, tmp_path: Path) -> None:
        bare = tmp_path / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)  # noqa: S603
        subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", str(bare)], check=True)  # noqa: S603
        checks = rq.real_checks(repo)
        assert checks.remote_tip("feat/a") is None
        subprocess.run(["git", "-C", str(repo), "push", "-q", "origin", "feat/a"], check=True)  # noqa: S603
        assert checks.remote_tip("feat/a") == checks.head()

    def test_gate_passed_reads_this_repos_result(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from scripts import gate

        monkeypatch.chdir(repo)
        head, digest = gate._tree_fingerprint()
        (repo / ".git" / gate._RESULT_NAME).write_text(
            json.dumps({"exit": 0, "failed_step": None, "head": head, "tree_digest": digest}),
            encoding="utf-8",
        )
        ok, text = rq.real_checks(repo).gate_passed()
        assert ok, text
        (repo / "dirty.txt").write_text("x", encoding="utf-8")
        ok, text = rq.real_checks(repo).gate_passed()
        assert not ok and "STALE" in text

    def test_the_cli_works_from_a_subdirectory(self, repo: Path, tmp_path: Path) -> None:
        sub = repo / "deep" / "er"
        sub.mkdir(parents=True)
        assert rq.toplevel(sub).resolve() == repo.resolve()


# --------------------------------------------------------------------------- run loop-2026-12-15
# Each class below pins one mechanism the run's record asked for (plan of session 0c15a064,
# docs/dev/blast-radius/run-loop-hardening.md).


def _to_pushed(queue: dict, uid: str = "u1") -> None:
    rq.start(queue, uid)
    rq.mark(queue, uid, "gated", _checks())
    rq.mark(queue, uid, "pushed", _checks())


class TestDoneNeedsAFastGate:
    """Failures 1 and 2: b1 ended `done` on a hand-picked test list; b2's mypy covered two files."""

    def test_done_is_refused_without_a_fast_pass(self, queue: dict) -> None:
        rq.start(queue, "u1")
        with pytest.raises(rq.QueueError, match="fast gate has not passed"):
            rq.mark(queue, "u1", "done", _checks(fast=(False, "gate --result: STALE")))

    def test_done_is_accepted_with_one(self, queue: dict) -> None:
        rq.start(queue, "u1")
        assert rq.mark(queue, "u1", "done", _checks())["status"] == "done"

    def test_the_default_check_fails_closed(self, queue: dict) -> None:
        rq.start(queue, "u1")
        bare = rq.Checks(
            current_branch=lambda: "feat/a",
            head=lambda: "a" * 40,
            tree_clean=lambda: True,
            gate_passed=lambda: (True, ""),
            remote_tip=lambda _b: "a" * 40,
            changed_since=lambda _b: [],
        )
        with pytest.raises(rq.QueueError, match="fast gate"):
            rq.mark(queue, "u1", "done", bare)


class TestGreenNeedsCi:
    """Failure 4: no pushed unit waited on CI, so CodeQL's finding waited for the morning."""

    def test_green_is_a_finished_status_and_pushed_is_not(self) -> None:
        assert "green" in rq.FINISHED and "pushed" not in rq.FINISHED

    def test_green_needs_a_pr_number(self, queue: dict) -> None:
        _to_pushed(queue)
        with pytest.raises(rq.QueueError, match="--pr"):
            rq.mark(queue, "u1", "green", _checks())

    def test_green_needs_the_prs_head_to_be_the_units_head(self, queue: dict) -> None:
        _to_pushed(queue)
        with pytest.raises(rq.QueueError, match="PR #7's head"):
            rq.mark(queue, "u1", "green", _checks(pr_head="b" * 40), pr=7)
        with pytest.raises(rq.QueueError, match="PR #7's head"):
            rq.mark(queue, "u1", "green", _checks(pr_head=None), pr=7)

    @pytest.mark.parametrize(
        "verdict",
        [
            "ci-wait: NOT GREEN - required check failed (exit 1)",
            "ci-wait: ERROR (exit 2)",
            "ci-wait: GREEN WITH RERUNS OR A PRE-DRAIN STALL (exit 3)",
            "ci-wait: PENDING AT DEADLINE (exit 8)",
        ],
    )
    def test_green_is_refused_on_any_ci_wait_verdict_but_0(self, queue: dict, verdict: str) -> None:
        _to_pushed(queue)
        with pytest.raises(rq.QueueError, match="CI is not green"):
            rq.mark(queue, "u1", "green", _checks(ci=(False, verdict)), pr=7)

    def test_green_is_refused_after_a_commit_since_the_push(self, queue: dict) -> None:
        _to_pushed(queue)
        with pytest.raises(rq.QueueError, match="since the push"):
            rq.mark(queue, "u1", "green", _checks(head="c" * 40, pr_head="c" * 40), pr=7)

    def test_green_records_the_pr_and_the_verdict(self, queue: dict) -> None:
        _to_pushed(queue)
        row = rq.mark(queue, "u1", "green", _checks(), pr=7)
        assert row["status"] == "green" and row["pr"] == 7
        assert "GREEN (exit 0)" in row["events"][-1]["note"]

    def test_green_is_reached_only_from_pushed(self, queue: dict) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "gated", _checks())
        with pytest.raises(rq.QueueError, match="cannot go from gated to green"):
            rq.mark(queue, "u1", "green", _checks(), pr=7)

    def test_one_fix_round_after_a_red_ci_then_it_must_park(self, queue: dict) -> None:
        _to_pushed(queue)
        assert rq.mark(queue, "u1", "gated", _checks())["ci_rounds"] == 1
        rq.mark(queue, "u1", "pushed", _checks())
        with pytest.raises(rq.QueueError, match="second red CI"):
            rq.mark(queue, "u1", "gated", _checks())
        assert rq.mark(queue, "u1", "parked", _checks(), "CI red twice")["status"] == "parked"


class TestAfter:
    """Failure 8: a park blocks only the units that depend on it."""

    @pytest.mark.parametrize(
        "units",
        [
            [{"id": "u1", "branch": "a", "after": ["u2"]}, {"id": "u2", "branch": "b"}],
            [{"id": "u1", "branch": "a", "after": ["u1"]}],
            [{"id": "u1", "branch": "a"}, {"id": "u2", "branch": "b", "after": ["zz"]}],
            [{"id": "u1", "branch": "a"}, {"id": "u2", "branch": "b", "after": "u1"}],
            [
                {"id": "u1", "branch": "a"},
                {"id": "u2", "branch": "b", "after": ["u1"], "independent": True},
            ],
        ],
    )
    def test_bad_after_lists_are_refused(self, units: list) -> None:
        with pytest.raises(rq.QueueError, match="after"):
            rq.new_queue("r1", "p", units)

    def test_a_park_blocks_its_dependents_transitively_and_nothing_else(self) -> None:
        q = rq.new_queue(
            "r1",
            "p",
            [
                {"id": "u1", "branch": "a"},
                {"id": "u2", "branch": "a", "after": ["u1"]},
                {"id": "u3", "branch": "c", "after": []},
                {"id": "u4", "branch": "a", "after": ["u2"]},
                {"id": "u5", "branch": "e", "after": ["u3"]},
            ],
        )
        rq.start(q, "u1")
        rq.mark(q, "u1", "parked", _checks(branch="a"), "two failures")
        ran = []
        reason = ""
        while True:
            picked, reason = rq.next_unit(q)
            if picked is None:
                break
            ran.append(picked["id"])
            rq.start(q, picked["id"])
            rq.mark(q, picked["id"], "done", _checks(branch=picked["branch"]))
        assert ran == ["u3", "u5"]
        assert "u2" in reason and "u4" in reason

    def test_a_unit_starts_once_its_dependency_finished(self) -> None:
        q = rq.new_queue(
            "r1", "p", [{"id": "u1", "branch": "a"}, {"id": "u2", "branch": "b", "after": ["u1"]}]
        )
        rq.start(q, "u1")
        rq.mark(q, "u1", "done", _checks(branch="a"))
        picked, _ = rq.next_unit(q)
        assert picked is not None and picked["id"] == "u2"

    def test_an_old_queue_row_with_no_after_keeps_its_meaning(self, queue: dict) -> None:
        for row in queue["units"]:
            row.pop("after", None)
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "parked", _checks(), "why")
        picked, _ = rq.next_unit(queue)
        assert picked is not None and picked["id"] == "u3"  # u2 depended on u1; u3 independent
        for row in queue["units"]:
            assert "after" not in row  # read, never rewritten

    def test_render_names_each_units_dependencies(self) -> None:
        q = rq.new_queue(
            "r1", "p", [{"id": "u1", "branch": "a"}, {"id": "u2", "branch": "b", "after": ["u1"]}]
        )
        assert "[after u1]" in rq.render(q)


class TestPerUnitRunLog:
    """Failure 7: three branches appended to one run log and conflicted at merge."""

    def test_only_the_units_own_entry_and_the_export_may_follow_the_gate(self) -> None:
        assert rq.run_log_paths("r1", "u1") == frozenset(
            {"docs/dev/diagnosis/run-r1/u1.md", "docs/dev/diagnosis/run-r1.queue.json"}
        )

    def test_a_push_after_another_units_entry_or_the_brief_changed_needs_a_new_gate(
        self, queue: dict
    ) -> None:
        rq.start(queue, "u1")
        rq.mark(queue, "u1", "gated", _checks())
        b = "b" * 40
        for other in ("docs/dev/diagnosis/run-r1/u2.md", "docs/dev/diagnosis/run-r1.md"):
            with pytest.raises(rq.QueueError, match="gate again"):
                rq.mark(queue, "u1", "pushed", _checks(head=b, remote=b, changed=[other]))
        own = ["docs/dev/diagnosis/run-r1/u1.md"]
        row = rq.mark(queue, "u1", "pushed", _checks(head=b, remote=b, changed=own))
        assert row["status"] == "pushed"


class TestWaitForCi:
    def test_the_verdict_line_decides(self, tmp_path: Path) -> None:
        log = tmp_path / "ci.log"
        assert rq.wait_for_ci(log, 0, poll_seconds=0) == 2
        log.write_text("ci-wait: gh pr checks 7 --watch  (deadline 30 min)\n", encoding="utf-8")
        assert rq.wait_for_ci(log, 0, poll_seconds=0) == 2
        log.write_text("x\nci-wait: GREEN (exit 0)\n", encoding="utf-8")
        assert rq.wait_for_ci(log, 0, poll_seconds=0) == 0
        for code in (1, 2, 3, 8):
            log.write_text(f"x\nci-wait: SOMETHING (exit {code})\n", encoding="utf-8")
            assert rq.wait_for_ci(log, 0, poll_seconds=0) == 1

    def test_every_real_ci_wait_verdict_parses_and_only_exit_0_is_green(
        self, tmp_path: Path
    ) -> None:
        """Built from `ci_wait`'s own lines, so a new exit (item 224's 4) is covered."""
        from scripts import ci_wait

        assert ci_wait.EXIT_BASE_NOT_MAIN in ci_wait._VERDICT_LABELS
        log = tmp_path / "ci.log"
        for code in ci_wait._VERDICT_LABELS:
            line = ci_wait.verdict_line(code)
            match = rq._CI_VERDICT.match(line)
            assert match and match.group(1) == str(code), line
            log.write_text(f"x\n{line}\n", encoding="utf-8")
            assert rq.wait_for_ci(log, 0, poll_seconds=0) == (0 if code == 0 else 1), line


class TestHardeningCli:
    def _init(self, repo: Path, tmp_path: Path) -> None:
        units = tmp_path / "units.json"
        units.write_text(json.dumps(_units()), encoding="utf-8")
        assert (
            rq.main(["init", "--run", "r1", "--plan", "p.md", "--units-file", str(units)], repo)
            == 0
        )

    def test_entry_scaffolds_the_units_own_file_once(self, repo: Path, tmp_path: Path) -> None:
        self._init(repo, tmp_path)
        assert rq.main(["entry", "u1"], repo) == 0
        path = repo / "docs" / "dev" / "diagnosis" / "run-r1" / "u1.md"
        text = path.read_bytes().decode("utf-8")
        assert text.startswith("# Run r1, unit u1") and "\r" not in text
        assert rq.main(["entry", "u1"], repo) == 1  # never overwritten
        assert rq.main(["entry", "nope"], repo) == 1

    def test_the_full_gate_check_refuses_a_fast_record(self, repo: Path) -> None:
        _write_gate_record(repo, scope="fast")
        checks = rq.real_checks(repo)
        ok, text = checks.fast_gate_passed()
        assert ok, text
        ok, text = checks.gate_passed()
        assert not ok and "--fast" in text

    def test_the_fast_check_accepts_a_full_record(self, repo: Path) -> None:
        _write_gate_record(repo, scope=None)
        ok, text = rq.real_checks(repo).fast_gate_passed()
        assert ok, text


class TestExportWritesNoAccountPath:
    """Item 225 (2026-12-15): ``export`` wrote the plan's absolute path, account name
    included, so ``block-personal-detail`` refused the run's close-out commit."""

    def _export(self, repo: Path, tmp_path: Path, plan: Path, monkeypatch) -> tuple[str, dict]:
        home = tmp_path / "home-acct"
        monkeypatch.setenv("HOME", str(home))
        monkeypatch.setenv("USERPROFILE", str(home))
        units = tmp_path / "units.json"
        units.write_text(json.dumps(_units()), encoding="utf-8")
        argv = ["init", "--run", "r1", "--plan", str(plan), "--units-file", str(units)]
        assert rq.main(argv, repo) == 0
        assert rq.main(["export", "--run", "r1"], repo) == 0
        text = (repo / "docs" / "dev" / "diagnosis" / "run-r1.queue.json").read_text("utf-8")
        return text, json.loads(text)

    def test_a_plan_under_home_is_written_with_a_tilde(
        self, repo: Path, tmp_path: Path, monkeypatch
    ) -> None:
        plan = tmp_path / "home-acct" / ".claude" / "plans" / "p.md"
        text, data = self._export(repo, tmp_path, plan, monkeypatch)
        assert data["plan"] == "~/.claude/plans/p.md"
        assert "home-acct" not in text
        assert str(tmp_path) not in text
        assert tmp_path.as_posix() not in text

    def test_a_plan_under_the_repo_is_written_repo_relative(
        self, repo: Path, tmp_path: Path, monkeypatch
    ) -> None:
        text, data = self._export(repo, tmp_path, repo / "docs" / "plan.md", monkeypatch)
        assert data["plan"] == "docs/plan.md"
        assert tmp_path.as_posix() not in text

    def test_the_live_queue_keeps_the_absolute_path(
        self, repo: Path, tmp_path: Path, monkeypatch
    ) -> None:
        plan = tmp_path / "home-acct" / "p.md"
        self._export(repo, tmp_path, plan, monkeypatch)
        assert rq.load(rq.runs_root(repo), "r1")["plan"] == str(plan)

    def test_a_relative_or_outside_path_is_left_as_given(self, tmp_path: Path) -> None:
        home, repo = tmp_path / "h", tmp_path / "r"
        assert rq.portable_path("p.md", repo, home) == "p.md"
        outside = (tmp_path / "x" / "p.md").as_posix()
        assert rq.portable_path(outside, repo, home) == outside
