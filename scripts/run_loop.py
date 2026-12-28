"""The loop driver: one fresh headless Claude Code session per unit of a long run.

A session cannot reset its own context, and a session that orchestrates others grows until it
compacts. This driver has no context: it reads the run queue (``scripts/run_queue.py``), starts
the next unit, launches ``claude -p`` with a fixed orientation prompt, waits for it to exit,
then reads the queue again to decide whether to go on. It is one of the two loop shapes the
plan of 2026-12-14 rehearses; the owner picks between them on what the rehearsal shows.

**Start it from your own terminal, not from inside a Claude session.** The session harness
stops background commands of a session that sits idle under memory pressure (every run log
since 2026-12-08), and a driver waiting hours for its units is exactly that.

After each unit, by the unit's status in the queue:

- ``done``, ``gated`` or ``green``: go on to the next unit, if ``next`` gives one.
- ``parked``: go on to the next unit that does not depend on the parked one (the queue's
  ``after``); stop when every unit left depends on it.
- ``stopped``: stop.
- still ``active`` or ``pushed`` (the session ended without a final status: a pushed unit has
  no CI verdict yet), a non-zero exit, or a timeout: mark it ``stopped`` with the reason, and
  stop.

Exit codes: 0 every unit finished its work (the run is then closed, so the session-start hook
stops printing it), or the unit cap was reached with a unit still able to start; 3 the queue
says nothing may start (a stop, or a park every remaining unit depends on), the run left
active so the next session sees it; 4 a unit's session failed (non-zero exit or timeout); 5 a
unit ended without a final status (still active, or pushed with no CI verdict); 6 the preflight
refused the next unit, which is left ``pending`` and was never launched, or the run was refused
at the start because more units wait than ``--max-units`` allows; 2 a usage or setup error.

**The preflight** (``preflight``) runs before each unit is launched, so a unit never starts
under an approval it cannot edit with. Run loop-2026-12-18's first attempt stopped 1.1 minutes
in: its run branch had no commit of its own, so once the brief merged, the plan gate read the
branch as merged and retired the approval at the unit's first Write ("PLAN RETIRED",
``logs/runs/loop-2026-12-18/loop.log``). It refuses a missing branch, a branch with no commit
beyond ``main``, no live approval, and a stamp the gate would not honour for this branch. The
last two use ``scripts/enforcement/plan_gate.py``'s own state and ``_should_archive``, so the
check and the gate read the same thing. Stated limit (C-0): it reads the approval when a unit
starts; ``main`` moving while a unit runs is caught only at the next unit.

**The cap is checked at the start** (``over_cap``), and in ``--dry-run``. Run b-evalprep had 13
units against the default cap of 12: the loop stopped before the close-out unit with exit 0, and
nothing had said so when the run was set up. The count is every ``pending`` unit, including one
held back by a park.

**Permissions are passed, not inherited.** Each unit runs with ``--permission-mode auto`` and
``--permission-prompts none`` (``build_argv``). Relying on the clone's settings failed in the
first rehearsal: `.claude/settings.local.json` names bypassPermissions, yet the headless unit
started in ``default`` and every shell command was denied (run log
`docs/dev/diagnosis/run-rehearsal-loop-2026-12-14.md`, "Attempt 1"). Stated limit: under ``auto``
a classifier decides each call, so a unit can still be denied a command it needs; it then stops
or parks, and the queue shows it.

Usage::

    python scripts/run_loop.py --run R [--max-units N] [--unit-timeout-minutes M]
                               [--model opus] [--dry-run]
"""

from __future__ import annotations

import argparse
import contextlib
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

if __package__ in (None, ""):  # run as a script: make `scripts.*` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import run_queue as rq

ORIENT = "docs/dev/run-unit-orientation.md"

#: The only text the driver sends. Everything else the session reads from files, so a unit's
#: instructions are reviewable in the repo and identical for every unit.
PROMPT = (
    "You are one unit of an unattended run. Run: {run}. Unit: {unit}. "
    f"Read {ORIENT} first and follow it exactly. Do this one unit only, then end."
)

#: Launch seam: ``(argv, log_path, timeout_seconds) -> exit code, or None on timeout``.
Launcher = Callable[[list[str], Path, float], "int | None"]

#: Preflight seam: ``(branch) -> None to launch, or the reason not to``.
Preflight = Callable[[str], "str | None"]


def _git_ok(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed argv, local git only
        ["git", "-C", str(repo), *args],  # noqa: S607
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def preflight(repo: Path, branch: str, env: Mapping[str, str]) -> str | None:
    """None when a unit on ``branch`` can edit under the live plan approval; else why not.

    Each refusal is a state in which the plan gate (``scripts/enforcement/plan_gate.py``) would
    block the unit's first Edit or Write, read before the unit is launched instead of at that
    edit. ``CLAUDE_PROJECT_DIR`` is set to ``repo``: the units are sessions in this clone, so
    their approval is this project's.
    """
    # The module, not the package: this depends on plan_gate alone, and the package spelling
    # counts as importing scripts/enforcement/__init__.py (tests/test_blast_radius_classification.py).
    import scripts.enforcement.plan_gate as plan_gate

    ref = f"refs/heads/{branch}"
    if _git_ok(repo, "show-ref", "--verify", "--quiet", ref).returncode != 0:
        return f"branch {branch!r} does not exist; cut it before starting the loop"
    count = _git_ok(repo, "rev-list", "--count", f"refs/heads/main..{ref}")
    if count.returncode != 0:
        return f"could not count {branch!r}'s own commits: {count.stderr.strip()}"
    if count.stdout.strip() == "0":
        return (
            f"branch {branch!r} has no commit of its own beyond main: once main holds its tip, "
            "the plan gate reads it as merged and retires the approval at the unit's first "
            "edit (run loop-2026-12-18, attempt 1). Commit a run-start commit on it first"
        )
    state = plan_gate._State({**env, "CLAUDE_PROJECT_DIR": str(repo)})
    if not state.marker.is_file():
        return "no live plan approval for this project: approve the run's plan (ExitPlanMode)"
    lines = [*plan_gate._read_lines(state.stamp), "", ""]
    stamped = lines[0].removeprefix("branch=")
    base = lines[1].removeprefix("base=")
    if not stamped:
        return None  # the unit's first edit binds the stamp to its branch
    if stamped != branch:
        return (
            f"the approval is stamped to {stamped!r}, not {branch!r}: a unit's edit would "
            "reconcile that branch first. Make the main session's first edit on the run branch"
        )
    gitdir = repo / ".git"
    if plan_gate._should_archive(str(repo), gitdir, "main", branch, base):
        return f"the plan gate would retire the approval: {branch!r} has merged into main"
    return None


#: The owner's pick for unattended units (2026-12-15); see ``build_argv``.
PERMISSION_MODE = "auto"


def over_cap(queue: Mapping[str, Any], max_units: int) -> str | None:
    """Why this run may not start under ``max_units``, or None: the cap would end the loop with
    units still waiting."""
    waiting = sum(1 for row in queue["units"] if row["status"] == "pending")
    if waiting <= max_units:
        return None
    return (
        f"{waiting} units are waiting and --max-units is {max_units}, so the loop would stop "
        f"before the last {waiting - max_units}; pass --max-units {waiting}"
    )


def build_argv(claude: str, run: str, unit: str, model: str) -> list[str]:
    """No ``--bare`` (it would skip the repo's hooks). The permission mode is passed, not left to
    the clone's settings: with none, rehearsal attempt 1 (2026-12-15) started in ``default`` and
    every shell command was denied. ``auto`` is the owner's pick (question dialog, 2026-12-15),
    the mode their interactive sessions here run in; ``--permission-prompts none`` turns any
    prompt into a denial, so a unit never waits on a human who is not there."""
    return [
        claude,
        "-p",
        PROMPT.format(run=run, unit=unit),
        "--model",
        model,
        "--permission-mode",
        PERMISSION_MODE,
        "--permission-prompts",
        "none",
        "--output-format",
        "stream-json",
        "--verbose",
    ]


def _kill_tree(proc: subprocess.Popen[bytes]) -> None:
    if sys.platform == "win32":
        subprocess.run(  # noqa: S603 - fixed binary, pid from our own Popen
            ["taskkill", "/T", "/F", "/PID", str(proc.pid)],  # noqa: S607
            capture_output=True,
            check=False,
        )
    else:
        proc.kill()
    with contextlib.suppress(subprocess.TimeoutExpired):  # the caller reports a timeout anyway
        proc.wait(timeout=30)


def launch(argv: list[str], log_path: Path, timeout_seconds: float) -> int | None:
    """Run one session, its output to ``log_path``; None if it outran the timeout."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("wb") as log:
        # stdin closed: a headless session must never wait on the driver's terminal.
        proc = subprocess.Popen(  # noqa: S603
            argv, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT
        )
        try:
            return proc.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            return None


def _say(loop_log: Path, text: str) -> None:
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {text}"
    print(line, flush=True)
    loop_log.parent.mkdir(parents=True, exist_ok=True)
    with loop_log.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def run_loop(
    repo: Path,
    run: str,
    *,
    max_units: int,
    unit_timeout_seconds: float,
    model: str,
    claude: str,
    launcher: Launcher = launch,
    preflight: Preflight | None = None,
) -> int:
    root = rq.runs_root(repo)
    out_dir = repo / "logs" / "runs" / run
    loop_log = out_dir / "loop.log"
    for _ in range(max_units):
        queue = rq.load(root, run)
        picked, reason = rq.next_unit(queue)
        if picked is None:
            return _end(root, run, queue, reason, loop_log)
        uid = picked["id"]
        refusal = preflight(picked["branch"]) if preflight is not None else None
        if refusal is not None:
            _say(loop_log, f"stop: preflight: unit {uid} ({picked['branch']}): {refusal}")
            return 6
        rq.start(queue, uid, note="started by run_loop")
        rq.save(root, queue)
        log_path = out_dir / f"{uid}.jsonl"
        _say(loop_log, f"unit {uid} ({picked['branch']}): launched, output {log_path.name}")
        began = time.monotonic()
        code = launcher(build_argv(claude, run, uid, model), log_path, unit_timeout_seconds)
        minutes = (time.monotonic() - began) / 60
        queue = rq.load(root, run)
        row = rq.unit(queue, uid)
        _say(loop_log, f"unit {uid}: exit {code}, status {row['status']}, {minutes:.1f} min")
        if code != 0 or row["status"] in ("active", "pushed"):
            failed = code != 0
            why = (
                "the session outran its time limit"
                if code is None
                else f"the session exited {code}"
                if failed
                else "the session ended at pushed with no CI verdict (green or a park)"
                if row["status"] == "pushed"
                else "the session ended without marking the unit"
            )
            if row["status"] not in ("parked", "stopped"):
                checks = rq.real_checks(repo)
                rq.mark(queue, uid, "stopped", checks, f"run_loop: {why}")
                rq.save(root, queue)
            _say(loop_log, f"stop: unit {uid}: {why}")
            return 4 if failed else 5
    queue = rq.load(root, run)
    picked, reason = rq.next_unit(queue)
    if picked is None:  # the last unit the cap allowed also ended the run
        return _end(root, run, queue, reason, loop_log)
    _say(loop_log, f"stop: the cap of {max_units} unit(s) was reached; {picked['id']} is next")
    return 0


def _end(root: Path, run: str, queue: dict[str, Any], reason: str, loop_log: Path) -> int:
    """Nothing may start: 0 and close the run if every unit finished its work, else 3 (a stop,
    or a park with a dependent unit next), leaving the run active for the next session."""
    _say(loop_log, f"stop: {reason}")
    if all(u["status"] in rq.FINISHED for u in queue["units"]):
        rq.close_run(root, run)
        return 0
    return 3


def main(argv: Sequence[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="run_loop.py")
    parser.add_argument("--run")
    parser.add_argument("--max-units", type=int, default=12)
    parser.add_argument("--unit-timeout-minutes", type=float, default=150)
    parser.add_argument("--model", default="opus")
    parser.add_argument(
        "--dry-run", action="store_true", help="print the first command; launch nothing"
    )
    args = parser.parse_args(argv)

    try:
        repo = rq.toplevel(Path.cwd())
        root = rq.runs_root(repo)
        run = args.run or rq.active_run(root)
        if not run:
            print("run_loop: no --run and no active run", file=sys.stderr)
            return 2
        queue = rq.load(root, run)  # fail at start, not mid-run, on a missing or corrupt queue
    except rq.QueueError as exc:
        print(f"run_loop: {exc}", file=sys.stderr)
        return 2
    claude = shutil.which("claude")
    if claude is None:
        print("run_loop: 'claude' is not on PATH", file=sys.stderr)
        return 2

    capped = over_cap(queue, args.max_units)
    if capped is not None:
        print(f"preflight: REFUSED: {capped}")
        return 6

    def check(branch: str) -> str | None:
        return preflight(repo, branch, os.environ)

    if args.dry_run:
        picked, reason = rq.next_unit(queue)
        if picked is None:
            print(f"nothing to run: {reason}")
            return 0
        print(build_argv(claude, run, picked["id"], args.model))
        refusal = check(picked["branch"])
        print(f"preflight: {'ok' if refusal is None else 'REFUSED: ' + refusal}")
        return 0 if refusal is None else 6
    return run_loop(
        repo,
        run,
        max_units=args.max_units,
        unit_timeout_seconds=args.unit_timeout_minutes * 60,
        model=args.model,
        claude=claude,
        preflight=check,
    )


if __name__ == "__main__":
    sys.exit(main())
