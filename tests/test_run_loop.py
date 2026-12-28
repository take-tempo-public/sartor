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
    monkeypatch.setattr("scripts.run_loop.preflight", lambda *_a: None)
    assert rl.main(["--run", "r1", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Unit: u1" in out and "preflight: ok" in out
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


# --------------------------------------------------------------------------- run loop-2026-12-18
# Attempt 1 stopped 1.1 min in: the run branch had no commit of its own, so once the brief merged
# the plan gate read it as merged and retired the approval at the first unit's first Write
# (`logs/runs/loop-2026-12-18/loop.log`, "PLAN RETIRED"). The preflight refuses that, and the
# other approval states a unit cannot edit under, before any unit is launched.


def _git(repo: Path, *argv: str) -> str:
    out = subprocess.run(  # noqa: S603 - fixed argv
        ["git", "-C", str(repo), *argv], check=True, capture_output=True, text=True
    )
    return out.stdout.strip()


def _approve(repo: Path, plans: Path, branch: str | None) -> dict[str, str]:
    """A live approval for `repo` in a test plans dir, stamped to `branch` (None: no stamp)."""
    from scripts.enforcement import plan_gate

    env = {plan_gate.PLANS_DIR_ENV: str(plans), "CLAUDE_PROJECT_DIR": str(repo)}
    state = plan_gate._State(env)
    plans.mkdir(parents=True, exist_ok=True)
    state.marker.write_text(str(plans / "plan.md") + "\n", encoding="utf-8")
    if branch is not None:
        base = _git(repo, "rev-parse", "main")
        state.stamp.write_text(f"branch={branch}\nbase={base}\n", encoding="utf-8")
    return env


def _run_branch(repo: Path, *, own_commit: bool) -> None:
    """`chore/run-x` cut from `main`; with `own_commit`, one commit main does not hold."""
    _git(repo, "branch", "chore/run-x", "main")
    if own_commit:
        _git(repo, "checkout", "-q", "chore/run-x")
        _git(repo, "commit", "-q", "--allow-empty", "-m", "start run")
        _git(repo, "checkout", "-q", "main")


def test_preflight_passes_a_run_branch_with_its_own_commit_and_a_live_stamp(
    repo: Path, tmp_path: Path
) -> None:
    _run_branch(repo, own_commit=True)
    env = _approve(repo, tmp_path / "plans", "chore/run-x")
    assert rl.preflight(repo, "chore/run-x", env) is None


def test_preflight_passes_with_no_stamp_yet(repo: Path, tmp_path: Path) -> None:
    """The unit's first edit binds the stamp; no stamp is not a refusal."""
    _run_branch(repo, own_commit=True)
    env = _approve(repo, tmp_path / "plans", None)
    assert rl.preflight(repo, "chore/run-x", env) is None


def test_preflight_refuses_a_branch_with_no_commit_of_its_own(repo: Path, tmp_path: Path) -> None:
    """The loop-2026-12-18 case: the run branch's tip is already in main."""
    _run_branch(repo, own_commit=False)
    env = _approve(repo, tmp_path / "plans", "chore/run-x")
    why = rl.preflight(repo, "chore/run-x", env)
    assert why is not None and "no commit of its own" in why


def test_preflight_refuses_a_missing_branch(repo: Path, tmp_path: Path) -> None:
    env = _approve(repo, tmp_path / "plans", None)
    why = rl.preflight(repo, "chore/run-x", env)
    assert why is not None and "does not exist" in why


def test_preflight_refuses_with_no_live_approval(repo: Path, tmp_path: Path) -> None:
    _run_branch(repo, own_commit=True)
    from scripts.enforcement import plan_gate

    env = {plan_gate.PLANS_DIR_ENV: str(tmp_path / "plans"), "CLAUDE_PROJECT_DIR": str(repo)}
    why = rl.preflight(repo, "chore/run-x", env)
    assert why is not None and "no live plan approval" in why


def test_preflight_refuses_a_stamp_on_another_branch(repo: Path, tmp_path: Path) -> None:
    _run_branch(repo, own_commit=True)
    env = _approve(repo, tmp_path / "plans", "chore/other")
    why = rl.preflight(repo, "chore/run-x", env)
    assert why is not None and "chore/other" in why


def test_preflight_refuses_a_stamp_the_gate_would_retire(repo: Path, tmp_path: Path) -> None:
    """Stamped to the right branch, but merged into main past the stamp's base."""
    _run_branch(repo, own_commit=True)
    env = _approve(repo, tmp_path / "plans", "chore/run-x")
    _git(repo, "merge", "-q", "--no-ff", "-m", "merge", "chore/run-x")
    why = rl.preflight(repo, "chore/run-x", env)
    assert why is not None


def test_a_preflight_refusal_launches_nothing_and_leaves_the_unit_pending(repo: Path) -> None:
    root = _init(repo, _THREE)
    launcher = _session(root, {})
    code = rl.run_loop(
        repo,
        "r1",
        max_units=10,
        unit_timeout_seconds=60,
        model="opus",
        claude="claude",
        launcher=launcher,
        preflight=lambda _b: "the approval would be retired",
    )
    assert code == 6
    assert launcher.calls == []  # type: ignore[attr-defined]
    assert _statuses(root) == ["pending", "pending", "pending"]
    log = (repo / "logs" / "runs" / "r1" / "loop.log").read_text(encoding="utf-8")
    assert "stop: preflight: unit u1 (feat/a): the approval would be retired" in log


def test_the_preflight_runs_before_every_unit(repo: Path) -> None:
    """main can move mid-run; each unit is checked just before its launch."""
    root = _init(repo, _THREE)
    seen: list[str] = []

    def check(branch: str) -> str | None:
        seen.append(branch)
        return "late refusal" if len(seen) == 2 else None

    code = rl.run_loop(
        repo,
        "r1",
        max_units=10,
        unit_timeout_seconds=60,
        model="opus",
        claude="claude",
        launcher=_session(root, {"u1": ("done", 0)}),
        preflight=check,
    )
    assert code == 6
    assert seen == ["feat/a", "feat/b"]
    assert _statuses(root) == ["done", "pending", "pending"]


def test_main_dry_run_prints_a_preflight_refusal(
    repo: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _init(repo, _THREE)
    monkeypatch.chdir(repo)
    monkeypatch.setattr("scripts.run_loop.shutil.which", lambda _n: "claude")
    monkeypatch.setenv("SARTOR_PLANS_DIR", str(tmp_path / "plans"))
    assert rl.main(["--run", "r1", "--dry-run"]) == 6
    out = capsys.readouterr().out
    assert "preflight" in out and "does not exist" in out


def _many(count: int) -> list[dict[str, Any]]:
    return [{"id": f"u{n}", "branch": "chore/run-x"} for n in range(1, count + 1)]


@pytest.mark.parametrize("extra", [[], ["--dry-run"]])
def test_main_refuses_more_waiting_units_than_the_cap(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    extra: list[str],
) -> None:
    """Run b-evalprep had 13 units against the default cap of 12: the loop stopped before the
    close-out, with exit 0, and nothing had said so when the run was set up."""
    root = _init(repo, _many(13))
    monkeypatch.chdir(repo)
    monkeypatch.setattr("scripts.run_loop.shutil.which", lambda _n: "claude")
    monkeypatch.setattr("scripts.run_loop.preflight", lambda *_a: None)
    started: list[str] = []

    def fake_loop(*_a: Any, **_k: Any) -> int:
        started.append("loop")
        return 0

    monkeypatch.setattr("scripts.run_loop.run_loop", fake_loop)
    assert rl.main(["--run", "r1", *extra]) == 6
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last.startswith("preflight: REFUSED: ")
    assert "13 units" in last and "--max-units is 12" in last
    assert started == []
    assert set(_statuses(root)) == {"pending"}


@pytest.mark.parametrize(
    ("units", "finished", "argv"),
    [
        (12, 0, []),  # as many as the cap
        (13, 1, []),  # a resumed run: a finished unit no longer counts
        (13, 0, ["--max-units", "13"]),  # the way through the message names
    ],
)
def test_main_starts_when_the_cap_covers_the_waiting_units(
    repo: Path, monkeypatch: pytest.MonkeyPatch, units: int, finished: int, argv: list[str]
) -> None:
    root = _init(repo, _many(units))
    queue = rq.load(root, "r1")
    for row in queue["units"][:finished]:
        row["status"] = "done"
    rq.save(root, queue)
    monkeypatch.chdir(repo)
    monkeypatch.setattr("scripts.run_loop.shutil.which", lambda _n: "claude")
    monkeypatch.setattr("scripts.run_loop.preflight", lambda *_a: None)
    caps: list[int] = []

    def fake_loop(*_a: Any, max_units: int, **_k: Any) -> int:
        caps.append(max_units)
        return 0

    monkeypatch.setattr("scripts.run_loop.run_loop", fake_loop)
    assert rl.main(["--run", "r1", *argv]) == 0
    assert rl.main(["--run", "r1", "--dry-run", *argv]) == 0
    assert len(caps) == 1  # the real start, not the dry run
