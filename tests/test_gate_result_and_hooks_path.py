"""scripts/gate.py: the hooksPath preflight (item 150) and the result file (item 151).

Item 150: `core.hooksPath` was unset on the owner's clone, so `.githooks/pre-merge-commit` and
`pre-push` never ran and nothing failed. Item 151: a background gate run was reported
`exit 0` while its log ended `exit=1`, three times; the gate wrote no result of its own, so only
the log could contradict the notification. These tests stub git and the steps — no real gate
run, no real git config read.

Item 52: the untracked-files preflight and the Linux mypy step. A gate passed with five new
files untracked, and CI failed on them; another passed on Windows and CI's Linux mypy failed.
The preflight is tested against a real throwaway repository.
"""

from __future__ import annotations

import json
import platform
import subprocess
from pathlib import Path

import pytest

from scripts import gate


class TestHooksPathPreflight:
    def test_skipped_under_ci_without_reading_git(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def no_git(*args: str) -> str | None:
            raise AssertionError("CI must not read git config")

        monkeypatch.setattr(gate, "_git_out", no_git)
        assert gate._check_hooks_path({"CI": "true"}) == 0

    @pytest.mark.parametrize("value", [None, "", "hooks", ".claude-plugin/hooks"])
    def test_refuses_when_not_githooks(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], value: str | None
    ) -> None:
        monkeypatch.setattr(gate, "_git_out", lambda *args: value)
        assert gate._check_hooks_path({}) == 1
        assert "git config core.hooksPath .githooks" in capsys.readouterr().err

    def test_passes_when_githooks(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(gate, "_git_out", lambda *args: ".githooks")
        assert gate._check_hooks_path({}) == 0


@pytest.fixture
def stubbed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """Gate with every external effect stubbed; `state` drives the fingerprint and steps."""
    state: dict[str, object] = {"fingerprint": ("abc1234", "d1"), "fail": None}
    monkeypatch.setattr(gate, "_result_path", lambda: tmp_path / "gate-result.json")
    monkeypatch.setattr(gate, "_tree_fingerprint", lambda: state["fingerprint"])
    monkeypatch.setattr(gate, "_check_hooks_path", lambda: 0)
    monkeypatch.setattr(gate, "_check_untracked", lambda: 0)
    monkeypatch.setattr(gate, "_check_memory_preflight", lambda: 0)

    def run_step(name: str, cmd: list[str]) -> int:
        if state["fail"] == name:
            return 3
        if state["fail"] == "interrupt":
            raise KeyboardInterrupt
        return 0

    monkeypatch.setattr(gate, "_run_step", run_step)
    state["path"] = tmp_path / "gate-result.json"
    return state


def _record(state: dict[str, object]) -> dict[str, object]:
    path = state["path"]
    assert isinstance(path, Path)
    loaded = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


@pytest.fixture
def small_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A real git repository with one ignore rule, as the current directory."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    (repo / ".gitignore").write_text("*.log\n", encoding="utf-8")
    subprocess.run(["git", "add", ".gitignore"], cwd=repo, check=True, capture_output=True)
    monkeypatch.chdir(repo)
    return repo


class TestUntrackedPreflight:
    def test_refuses_and_names_the_file_until_it_is_added(
        self, small_repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        (small_repo / "new_module.py").write_text("x = 1\n", encoding="utf-8")
        assert gate._check_untracked() == 1
        err = capsys.readouterr().err
        assert "new_module.py" in err and "git add" in err and ".gitignore" in err

        subprocess.run(["git", "add", "new_module.py"], check=True, capture_output=True)
        assert gate._check_untracked() == 0

    def test_an_ignored_file_is_allowed(self, small_repo: Path) -> None:
        (small_repo / "gate.log").write_text("", encoding="utf-8")
        assert gate._check_untracked() == 0

    def test_a_file_above_the_current_folder_is_seen(
        self, small_repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        (small_repo / "new_module.py").write_text("", encoding="utf-8")
        (small_repo / "sub").mkdir()
        monkeypatch.chdir(small_repo / "sub")
        assert gate._check_untracked() == 1

    def test_a_long_list_is_cut_and_counted(
        self, small_repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        for n in range(gate._UNTRACKED_SHOWN + 3):
            (small_repo / f"f{n:03}.txt").write_text("", encoding="utf-8")
        assert gate._check_untracked() == 1
        assert "and 3 more" in capsys.readouterr().err

    def test_refuses_when_git_cannot_list(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr(gate, "_git_out", lambda *args: None)
        assert gate._check_untracked() == 1
        assert "could not list" in capsys.readouterr().err

    @pytest.mark.parametrize("argv", [[], ["--fast"]])
    def test_main_refuses_before_any_step(
        self,
        stubbed: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        argv: list[str],
    ) -> None:
        def no_step(name: str, cmd: list[str]) -> int:
            raise AssertionError(f"{name} ran")

        monkeypatch.setattr(gate, "_check_untracked", lambda: 1)
        monkeypatch.setattr(gate, "_run_step", no_step)
        assert gate.main(argv) == 1
        assert _record(stubbed)["failed_step"] == "untracked files preflight"
        assert "\ngate: FAILED at `untracked files preflight` (exit 1)" in capsys.readouterr().err


class TestLinuxMypyStep:
    """PR #204: `sys.platform` narrowing passed mypy on Windows and failed it on CI's Linux."""

    @pytest.mark.parametrize(("host", "runs"), [("Windows", 1), ("Darwin", 1), ("Linux", 0)])
    def test_runs_only_off_linux(
        self,
        stubbed: dict[str, object],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        host: str,
        runs: int,
    ) -> None:
        ran: list[str] = []

        def run_step(name: str, _cmd: list[str]) -> int:
            ran.append(name)
            return 0

        monkeypatch.setattr(platform, "system", lambda: host)
        monkeypatch.setattr(gate, "_run_step", run_step)
        assert gate.main([]) == 0
        assert ran.count("mypy --platform linux .") == runs
        assert ran.count("mypy .") == 1
        assert ("host is Linux" in capsys.readouterr().out) == (host == "Linux")

    def test_checks_the_whole_tree_with_its_own_cache(self) -> None:
        cmd = dict(gate._STEPS)["mypy --platform linux ."]
        assert cmd[cmd.index("--platform") + 1] == "linux" and cmd[-1] == "."
        assert cmd[cmd.index("--cache-dir") + 1] == ".mypy_cache/linux"


class TestResultFile:
    def test_pass_is_recorded_and_checks_green_on_the_same_tree(
        self, stubbed: dict[str, object]
    ) -> None:
        assert gate.main([]) == 0
        record = _record(stubbed)
        assert record["exit"] == 0 and record["failed_step"] is None
        assert record["head"] == "abc1234" and record["finished_at"]
        assert gate.main(["--result"]) == 0

    def test_a_changed_tree_makes_the_result_stale(self, stubbed: dict[str, object]) -> None:
        assert gate.main([]) == 0
        stubbed["fingerprint"] = ("abc1234", "d2")
        assert gate.main(["--result"]) == 1
        stubbed["fingerprint"] = ("fff9999", "d1")
        assert gate.main(["--result"]) == 1

    def test_a_failing_step_is_recorded_with_its_name(self, stubbed: dict[str, object]) -> None:
        stubbed["fail"] = "mypy ."
        assert gate.main([]) == 3
        record = _record(stubbed)
        assert record["exit"] == 3 and record["failed_step"] == "mypy ."
        assert gate.main(["--result"]) == 1

    def test_a_refusal_is_recorded(
        self, stubbed: dict[str, object], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(gate, "_check_hooks_path", lambda: 1)
        assert gate.main([]) == 1
        assert _record(stubbed)["failed_step"] == "hooksPath preflight"

    def test_an_interrupt_is_recorded_as_no_exit(self, stubbed: dict[str, object]) -> None:
        stubbed["fail"] = "interrupt"
        with pytest.raises(KeyboardInterrupt):
            gate.main([])
        record = _record(stubbed)
        assert record["exit"] is None and record["failed_step"] == "interrupted"
        assert gate.main(["--result"]) == 1

    def test_no_record_is_not_a_pass(self, stubbed: dict[str, object]) -> None:
        assert gate.main(["--result"]) == 1

    def test_unknown_flag_is_a_usage_error(self, stubbed: dict[str, object]) -> None:
        assert gate.main(["--fastest"]) == 2
        assert gate.main(["--fast", "--fast"]) == 2


class TestFastScope:
    """Run loop-2026-12-15: a unit's `done` needs every step but the UX tier
    (docs/dev/blast-radius/run-loop-hardening.md). A fast run must never pass for the gate."""

    def test_fast_skips_only_the_ux_tier_and_records_its_scope(
        self, stubbed: dict[str, object], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ran: list[str] = []

        def run_step(name: str, _cmd: list[str]) -> int:
            ran.append(name)
            return 0

        monkeypatch.setattr(gate, "_run_step", run_step)
        monkeypatch.setattr(platform, "system", lambda: "Windows")  # Linux skips one more step
        assert gate.main(["--fast"]) == 0
        assert ran == [name for name, _ in gate._STEPS if name != "pytest -m ux"]
        assert _record(stubbed)["scope"] == "fast"

    def test_a_full_run_records_full(self, stubbed: dict[str, object]) -> None:
        assert gate.main([]) == 0
        assert _record(stubbed)["scope"] == "full"

    def test_the_full_result_refuses_a_fast_run(self, stubbed: dict[str, object]) -> None:
        assert gate.main(["--fast"]) == 0
        assert gate.main(["--result"]) == 1
        assert gate.main(["--result", "--fast"]) == 0
        assert gate.main(["--fast", "--result"]) == 0

    def test_the_fast_result_accepts_a_full_or_unscoped_run(
        self, stubbed: dict[str, object]
    ) -> None:
        assert gate.main([]) == 0
        assert gate.main(["--result", "--fast"]) == 0
        path = stubbed["path"]
        assert isinstance(path, Path)
        record = _record(stubbed)
        del record["scope"]
        path.write_text(json.dumps(record), encoding="utf-8")
        assert gate.main(["--result"]) == 0  # a record from before scopes reads as full

    def test_a_failed_fast_run_is_not_a_fast_pass(self, stubbed: dict[str, object]) -> None:
        stubbed["fail"] = "mypy ."
        assert gate.main(["--fast"]) == 3
        assert gate.main(["--result", "--fast"]) == 1
