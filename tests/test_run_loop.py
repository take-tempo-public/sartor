"""The loop driver goes on, or stops, by the queue's status after each session.

`scripts/run_loop.py` launches one headless session per unit. The sessions are replaced here by
a fake launcher that does to the queue what a session would; no `claude` process starts.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from scripts import run_loop as rl
from scripts import run_queue as rq

_OK = rq.Checks(
    current_branch=lambda: "",  # replaced per unit below
    head=lambda: "a" * 40,
    tree_clean=lambda: True,
    gate_passed=lambda: (True, "PASSED"),
    remote_tip=lambda _b: "a" * 40,
    changed_since=lambda _b: [],
)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    for argv in (
        ["init", "-q", "-b", "main"],
        ["config", "user.email", "t@example.com"],
        ["config", "user.name", "t"],
        ["commit", "-q", "--allow-empty", "-m", "c0"],
    ):
        subprocess.run(["git", "-C", str(path), *argv], check=True)  # noqa: S603
    return path


def _init(repo: Path, units: Sequence[Mapping[str, Any]]) -> Path:
    root = rq.runs_root(repo)
    rq.save(root, rq.new_queue("r1", "plan.md", units))
    return root


def _session(root: Path, actions: dict[str, tuple[str, int | None]]) -> Callable[..., int | None]:
    """A fake launcher: for unit U, set the status `actions[U][0]` (or leave it) and return
    `actions[U][1]` as the exit code (None = timed out)."""
    calls: list[list[str]] = []

    def launcher(argv: list[str], log_path: Path, _timeout: float) -> int | None:
        calls.append(argv)
        uid = argv[2].split("Unit: ")[1].split(".")[0]
        status, code = actions[uid]
        if status != "active":
            queue = rq.load(root, "r1")
            row = rq.unit(queue, uid)
            checks = rq.Checks(
                current_branch=lambda: row["branch"],
                head=_OK.head,
                tree_clean=_OK.tree_clean,
                gate_passed=_OK.gate_passed,
                remote_tip=_OK.remote_tip,
                changed_since=_OK.changed_since,
                fast_gate_passed=lambda: (True, "PASSED (fast)"),
                pr_head=lambda _pr: "a" * 40,
                ci_green=lambda _pr: (True, "ci-wait: GREEN (exit 0)"),
            )
            # A session reaches `pushed` or `green` through the statuses before it.
            path = {"pushed": ["gated", "pushed"], "green": ["gated", "pushed", "green"]}
            for step in path.get(status, [status]):
                note = "why" if step in ("parked", "stopped") else ""
                rq.mark(queue, uid, step, checks, note, pr=7 if step == "green" else None)
            rq.save(root, queue)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text("{}\n", encoding="utf-8")
        return code

    launcher.calls = calls  # type: ignore[attr-defined]
    return launcher


def _run(repo: Path, launcher: Callable[..., int | None], max_units: int = 10) -> int:
    return rl.run_loop(
        repo,
        "r1",
        max_units=max_units,
        unit_timeout_seconds=60,
        model="opus",
        claude="claude",
        launcher=launcher,
    )


def _statuses(root: Path) -> list[str]:
    return [u["status"] for u in rq.load(root, "r1")["units"]]


_THREE = [
    {"id": "u1", "branch": "feat/a"},
    {"id": "u2", "branch": "feat/b"},
    {"id": "u3", "branch": "feat/c"},
]


def test_a_run_whose_units_all_finish_exits_0(repo: Path) -> None:
    root = _init(repo, _THREE)
    launcher = _session(root, {"u1": ("done", 0), "u2": ("gated", 0), "u3": ("done", 0)})
    assert _run(repo, launcher) == 0
    assert _statuses(root) == ["done", "gated", "done"]
    assert len(launcher.calls) == 3  # type: ignore[attr-defined]


def test_a_park_stops_before_a_dependent_unit(repo: Path) -> None:
    root = _init(repo, _THREE)
    launcher = _session(root, {"u1": ("parked", 0)})
    assert _run(repo, launcher) == 3
    assert _statuses(root) == ["parked", "pending", "pending"]


def test_a_park_goes_on_to_an_independent_unit(repo: Path) -> None:
    root = _init(repo, [_THREE[0], {**_THREE[1], "independent": True}])
    launcher = _session(root, {"u1": ("parked", 0), "u2": ("done", 0)})
    assert _run(repo, launcher) == 3  # finished, but not every unit finished its work
    assert _statuses(root) == ["parked", "done"]


def test_a_unit_the_session_stopped_stops_the_run(repo: Path) -> None:
    root = _init(repo, _THREE)
    launcher = _session(root, {"u1": ("stopped", 0)})
    assert _run(repo, launcher) == 3
    assert len(launcher.calls) == 1  # type: ignore[attr-defined]


def test_a_unit_left_active_is_stopped_and_the_run_stops(repo: Path) -> None:
    root = _init(repo, _THREE)
    launcher = _session(root, {"u1": ("active", 0)})
    assert _run(repo, launcher) == 5
    row = rq.load(root, "r1")["units"][0]
    assert row["status"] == "stopped" and "without marking" in row["note"]


@pytest.mark.parametrize(("code", "words"), [(1, "exited 1"), (None, "time limit")])
def test_a_failed_or_timed_out_session_stops_the_run(
    repo: Path, code: int | None, words: str
) -> None:
    root = _init(repo, _THREE)
    launcher = _session(root, {"u1": ("active", code)})
    assert _run(repo, launcher) == 4
    row = rq.load(root, "r1")["units"][0]
    assert row["status"] == "stopped" and words in row["note"]


def test_a_failed_session_after_marking_done_still_stops_the_run(repo: Path) -> None:
    root = _init(repo, _THREE)
    launcher = _session(root, {"u1": ("done", 1)})
    assert _run(repo, launcher) == 4
    assert _statuses(root)[:2] == ["stopped", "pending"]


def test_the_unit_cap_is_respected(repo: Path) -> None:
    root = _init(repo, _THREE)
    launcher = _session(root, {"u1": ("done", 0), "u2": ("done", 0), "u3": ("done", 0)})
    assert _run(repo, launcher, max_units=2) == 0
    assert _statuses(root) == ["done", "done", "pending"]


def test_the_loop_log_records_each_unit(repo: Path) -> None:
    root = _init(repo, _THREE[:1])
    _run(repo, _session(root, {"u1": ("done", 0)}))
    text = (repo / "logs" / "runs" / "r1" / "loop.log").read_text(encoding="utf-8")
    assert "unit u1 (feat/a): launched" in text and "status done" in text


def test_the_command_keeps_hooks_and_names_the_unit() -> None:
    argv = rl.build_argv("claude", "r1", "u2", "opus")
    assert argv[:2] == ["claude", "-p"] and "--bare" not in argv
    assert "Run: r1. Unit: u2." in argv[2] and rl.ORIENT in argv[2]
    assert argv[argv.index("--model") + 1] == "opus"
    # Rehearsal attempt 1 (2026-12-15): with no flag the unit started in mode `default` and
    # every shell command was denied. The owner picked `auto`; nothing may wait on a prompt.
    assert argv[argv.index("--permission-mode") + 1] == "auto"
    assert argv[argv.index("--permission-prompts") + 1] == "none"
    assert not any(a.startswith("--dangerously") for a in argv)


def test_the_real_launcher_times_out_and_returns_none(tmp_path: Path) -> None:
    import sys

    argv = [sys.executable, "-c", "import time; time.sleep(30)"]
    assert rl.launch(argv, tmp_path / "x.log", 1) is None


def test_the_real_launcher_returns_the_exit_code_and_keeps_output(tmp_path: Path) -> None:
    import sys

    log = tmp_path / "x.log"
    argv = [sys.executable, "-c", "print('hello'); raise SystemExit(7)"]
    assert rl.launch(argv, log, 30) == 7
    assert "hello" in log.read_text(encoding="utf-8")


def test_main_refuses_an_unknown_run(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(repo)
    assert rl.main(["--run", "nope"]) == 2


def test_main_dry_run_launches_nothing(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _init(repo, _THREE)
    monkeypatch.chdir(repo)
    monkeypatch.setattr("scripts.run_loop.shutil.which", lambda _n: "claude")
    assert rl.main(["--run", "r1", "--dry-run"]) == 0
    assert "Unit: u1" in capsys.readouterr().out
    assert (
        json.loads((rq.runs_root(repo) / "r1" / "queue.json").read_text())["units"][0]["status"]
        == "pending"
    )


def test_a_stop_on_the_last_capped_unit_is_still_a_stop(repo: Path) -> None:
    """Review of 66e8775a, finding 6: the cap fell through to exit 0 after a stop."""
    root = _init(repo, _THREE)
    launcher = _session(root, {"u1": ("stopped", 0)})
    assert _run(repo, launcher, max_units=1) == 3


def test_a_park_on_the_last_capped_unit_with_a_dependent_next_is_a_stop(repo: Path) -> None:
    root = _init(repo, _THREE)
    launcher = _session(root, {"u1": ("parked", 0)})
    assert _run(repo, launcher, max_units=1) == 3


def test_a_finished_run_is_closed(repo: Path) -> None:
    """Finding 5: the hook printed a finished run on every start until someone closed it."""
    root = _init(repo, _THREE[:1])
    (root / "ACTIVE").write_text("r1\n", encoding="utf-8")
    assert _run(repo, _session(root, {"u1": ("done", 0)})) == 0
    assert rq.active_run(root) is None


def test_a_stopped_run_stays_active_for_the_next_session(repo: Path) -> None:
    root = _init(repo, _THREE)
    (root / "ACTIVE").write_text("r1\n", encoding="utf-8")
    assert _run(repo, _session(root, {"u1": ("stopped", 0)})) == 3
    assert rq.active_run(root) == "r1"


def test_the_session_gets_no_stdin(tmp_path: Path) -> None:
    """Finding 8: a headless child must not wait on, or read, the driver's own stdin.

    The driver runs here in a child whose stdin holds data; the session it launches must
    still read nothing. (With an empty inherited stdin the two cases look alike.)"""
    import sys

    log = tmp_path / "x.log"
    driver = (
        "import sys; from pathlib import Path; from scripts import run_loop as rl; "
        "argv = [sys.executable, '-c', 'import sys; print(repr(sys.stdin.read()))']; "
        f"sys.exit(rl.launch(argv, Path({str(log)!r}), 30))"
    )
    result = subprocess.run(  # noqa: S603 - fixed argv
        [sys.executable, "-c", driver],
        input="DRIVER-STDIN",
        text=True,
        capture_output=True,
        cwd=Path(__file__).resolve().parents[1],
        check=False,
    )
    assert result.returncode == 0, result.stderr
    text = log.read_text(encoding="utf-8")
    assert "''" in text and "DRIVER-STDIN" not in text


# --------------------------------------------------------------------------- run loop-2026-12-15


def test_a_unit_that_ends_at_pushed_is_stopped(repo: Path) -> None:
    """Failure 4: a pushed unit with no CI verdict is not finished; the run stops (exit 5)."""
    root = _init(repo, _THREE)
    launcher = _session(root, {"u1": ("pushed", 0)})
    assert _run(repo, launcher) == 5
    row = rq.load(root, "r1")["units"][0]
    assert row["status"] == "stopped" and "no CI verdict" in row["note"]
    assert len(launcher.calls) == 1  # type: ignore[attr-defined]


def test_a_green_unit_is_finished_and_the_run_closes(repo: Path) -> None:
    root = _init(repo, _THREE[:2])
    (root / "ACTIVE").write_text("r1\n", encoding="utf-8")
    assert _run(repo, _session(root, {"u1": ("green", 0), "u2": ("done", 0)})) == 0
    assert _statuses(root) == ["green", "done"]
    assert rq.active_run(root) is None


def test_a_park_skips_its_dependents_and_runs_later_independent_units(repo: Path) -> None:
    """Failure 8: the run used to end at the first unit behind a park."""
    units: list[dict[str, Any]] = [
        {"id": "u1", "branch": "feat/a"},
        {"id": "u2", "branch": "feat/a", "after": ["u1"]},
        {"id": "u3", "branch": "feat/c", "after": []},
    ]
    root = _init(repo, units)
    launcher = _session(root, {"u1": ("parked", 0), "u3": ("done", 0)})
    assert _run(repo, launcher) == 3
    assert _statuses(root) == ["parked", "pending", "done"]
