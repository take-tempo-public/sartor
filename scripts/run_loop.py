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
unit ended without a final status (still active, or pushed with no CI verdict); 2 a usage or
setup error.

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
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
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


#: The owner's pick for unattended units (2026-12-15); see ``build_argv``.
PERMISSION_MODE = "auto"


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
        rq.load(root, run)  # fail at start, not mid-run, on a missing or corrupt queue
    except rq.QueueError as exc:
        print(f"run_loop: {exc}", file=sys.stderr)
        return 2
    claude = shutil.which("claude")
    if claude is None:
        print("run_loop: 'claude' is not on PATH", file=sys.stderr)
        return 2
    if args.dry_run:
        picked, reason = rq.next_unit(rq.load(root, run))
        print(
            build_argv(claude, run, picked["id"], args.model)
            if picked
            else f"nothing to run: {reason}"
        )
        return 0
    return run_loop(
        repo,
        run,
        max_units=args.max_units,
        unit_timeout_seconds=args.unit_timeout_minutes * 60,
        model=args.model,
        claude=claude,
    )


if __name__ == "__main__":
    sys.exit(main())
