"""The run queue: the status of each unit of a long unattended run, changed only through here.

A long run is a list of units (a branch, or a phase of a large branch). Each unit is done by a
fresh context: a headless session started by ``scripts/run_loop.py``, or a builder subagent
under a conductor. The queue is what each fresh context reads to orient itself and what it
updates when it finishes. Design: the plan of 2026-12-14 (session ``3283f461``) and
``docs/dev/run-unit-orientation.md``.

**Why the status is written through a tool, not by hand.** The failure every long-run harness
names is a unit marked done without the evidence (Anthropic's "Effective harnesses for
long-running agents": declaring victory early). So a status that claims evidence checks it and
refuses otherwise: ``done`` needs HEAD on the unit's branch, a clean tree and
``python -m scripts.gate --result --fast`` to pass (every gate step but the UX tier);
``gated`` needs ``python -m scripts.gate --result`` (the full gate) to pass on HEAD; ``pushed``
needs the remote branch tip to equal HEAD; ``green`` needs the PR's head to be HEAD and
``scripts/ci_wait.py`` to exit 0 on it; ``parked`` and ``stopped`` need a note saying why. That
is the fail-closed part (charter C-11). A pushed unit is not finished until it is ``green``: a
red CI allows one fix round (``pushed`` back to ``gated``), and a second red must park. Between
a gate and a push only the unit's own run-log entry may be committed; anything else needs a new
gate. Run loop-2026-12-15 is why ``done`` needs the fast gate and ``pushed`` needs CI
(``docs/dev/blast-radius/run-loop-hardening.md``). Stated limits (C-0): it checks that the evidence exists now,
not that the unit's work is what the plan asked for; and the queue file under the git
directory can be edited by hand, which nothing here detects (``next_unit`` and the loop trust
the status strings they read).

**Why the queue lives under the git directory, not in the tree.** ``gate --result`` reads STALE
on any change to the working tree (``scripts/gate.py``, ``_tree_fingerprint``), so a tracked
queue updated mid-run would make every gate stale, which is what a ledger row did to a gate on
2026-12-14. It would also be missing from a branch cut from ``main`` after a park. So the queue
sits beside the gate's own result file, in ``<git-common-dir>/sartor-runs/<run>/queue.json``,
shared by every branch and worktree of the clone. The durable record is the run's brief,
``docs/dev/diagnosis/run-<run>.md`` (landed on ``main`` before the run; units do not edit it),
one entry file per unit, ``docs/dev/diagnosis/run-<run>/<unit>.md`` (so branches never append to
one shared file), and the queue snapshot ``export`` writes, ``docs/dev/diagnosis/run-<run>.queue.json``.

**Dependencies.** A unit may name ``after``: the earlier units it builds on. A unit starts only
once each of them finished; a park blocks its dependents (and theirs) and nothing else, so the
loop goes on to independent work. ``independent: true`` means ``after: []``. A unit with
neither depends on every earlier unit, which is what every queue made before ``after`` meant.

Usage::

    python scripts/run_queue.py init --run R --plan PLAN.md --units-file units.json
    python scripts/run_queue.py show [--run R]          # every card, oldest first
    python scripts/run_queue.py next [--run R]          # exit 0 + unit id, or 3 + reason
    python scripts/run_queue.py start UNIT [--run R]
    python scripts/run_queue.py mark UNIT STATUS [--note TEXT] [--pr N] [--run R]
    python scripts/run_queue.py card TEXT [--run R]     # the note for the next unit
    python scripts/run_queue.py entry UNIT [--run R]    # create the unit's run-log entry file
    python scripts/run_queue.py wait-gate LOG [--timeout-seconds N]
    python scripts/run_queue.py wait-ci LOG [--timeout-seconds N]
    python scripts/run_queue.py export [--run R]
    python scripts/run_queue.py close [--run R]

``--run`` defaults to the active run (the one ``init`` set; ``close`` clears it).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCHEMA = 1

STATUSES = ("pending", "active", "done", "gated", "pushed", "green", "parked", "stopped")

#: Where each status may go next. ``parked`` and ``stopped`` are final. ``pushed`` waits on CI:
#: it goes on to ``green``, back to ``gated`` once for a fix after a red CI, or to a park or stop.
#: ``green`` can still be stopped, e.g. when the owner must look before anything else runs.
TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"active", "stopped"}),
    "active": frozenset({"done", "gated", "parked", "stopped"}),
    "done": frozenset({"gated", "parked", "stopped"}),
    "gated": frozenset({"pushed", "parked", "stopped"}),
    "pushed": frozenset({"green", "gated", "parked", "stopped"}),
    "green": frozenset({"stopped"}),
    "parked": frozenset(),
    "stopped": frozenset(),
}

#: A unit in one of these finished its work; a unit that depends on it may start. ``pushed`` is
#: not here: a pushed unit has no CI verdict yet (run loop-2026-12-15: CodeQL's finding on a
#: pushed unit waited for the morning).
FINISHED = frozenset({"done", "gated", "green"})

#: How many times a pushed unit may go back to ``gated`` to fix a red CI before it must park.
MAX_CI_ROUNDS = 1

#: The longest card ``show`` and the session-start replay print, so a runaway card cannot
#: crowd the hook's 10,000-character output cap.
MAX_CARD_CHARS = 1_500

_GATE_END_MARKERS = ("gate: all steps passed", "gate: FAILED")

#: ``scripts/ci_wait.py``'s last line: ``ci-wait: <VERDICT> (exit N)``.
_CI_VERDICT = re.compile(r"ci-wait: .+ \(exit (\d+)\)\s*$")


class QueueError(Exception):
    """A refused change. The message says what was missing."""


# --------------------------------------------------------------------------- storage


def _git(repo: Path, *argv: str, timeout: float = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed binary, literal args
        ["git", "-C", str(repo), *argv],  # noqa: S607 - git from PATH (gitutil.py precedent)
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def runs_root(repo: Path) -> Path:
    """``<git-common-dir>/sartor-runs``: one per clone, shared by its worktrees."""
    out = _git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir", timeout=5)
    if out.returncode != 0 or not out.stdout.strip():
        raise QueueError(f"not a git checkout: {repo}")
    return Path(out.stdout.strip()) / "sartor-runs"


#: Run and unit ids: lowercase letters, digits, `.`, `_`, `-`, starting with a letter or digit.
#: A run id becomes a directory name (on Windows `D:foo` or `con` would escape or misbehave, and
#: `ACTIVE` would collide with the pointer file) and both ids go into the prompt the loop passes
#: to `claude`, which on this machine is a `.cmd` run through cmd.exe. So both are allow-listed,
#: not deny-listed (review of 66e8775a, findings 3 and 8).
_ID_RE = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
#: Branch names are passed to git as argv elements, never through a shell; this only keeps out
#: spaces, control characters and shell metacharacters that no branch of this repo uses.
_BRANCH_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,119}")


#: Windows device names: a directory named `con` (or `con.x`) cannot be made or opened normally.
_RESERVED = frozenset(
    {"con", "prn", "aux", "nul"}
    | {f"com{i}" for i in range(1, 10)}
    | {f"lpt{i}" for i in range(1, 10)}
)


def _check_id(kind: str, value: str) -> str:
    if not _ID_RE.fullmatch(value) or value.endswith("."):
        raise QueueError(f"bad {kind} id {value!r}: use lowercase letters, digits, '.', '_', '-'")
    if value.split(".")[0] in _RESERVED:
        raise QueueError(f"bad {kind} id {value!r}: a reserved device name on Windows")
    return value


def _queue_path(root: Path, run: str) -> Path:
    return root / _check_id("run", run) / "queue.json"


def close_run(root: Path, run: str) -> None:
    """Clear the active pointer if it names ``run``. The session-start hook prints the active
    run on every start, in every worktree, so a finished run must not stay active (review of
    66e8775a, finding 5). The loop calls this when every unit finished; a stopped or parked run
    stays active on purpose, so the next session sees it, and the owner closes it."""
    if active_run(root) == run:
        (root / "ACTIVE").unlink(missing_ok=True)


def active_run(root: Path) -> str | None:
    """The run ``init`` made active, or None."""
    try:
        text = (root / "ACTIVE").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text or None


def load(root: Path, run: str) -> dict[str, Any]:
    path = _queue_path(root, run)
    try:
        queue: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise QueueError(f"no queue for run {run!r} at {path}") from None
    except (OSError, ValueError) as exc:
        raise QueueError(f"unreadable queue {path}: {exc}") from None
    if queue.get("schema") != SCHEMA:
        raise QueueError(f"queue {path} has schema {queue.get('schema')!r}, expected {SCHEMA}")
    return queue


def save(root: Path, queue: dict[str, Any]) -> None:
    """Atomic: a reader never sees half a file."""
    path = _queue_path(root, queue["run"])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".tmp{os.getpid()}")
    tmp.write_bytes((json.dumps(queue, indent=2) + "\n").encode("utf-8"))
    # On Windows the replace fails while another process has the file open, and the
    # session-start hook reads it on every start (review of 66e8775a, finding 7, observed
    # `PermissionError [WinError 5]`). A short bounded retry; then a refusal, not a traceback.
    for attempt in range(40):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == 39:
                tmp.unlink(missing_ok=True)
                raise QueueError(f"could not replace {path}: another process holds it") from None
            time.sleep(0.05)


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# --------------------------------------------------------------------------- the model


def new_queue(run: str, plan: str, units: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """A fresh queue. Each unit needs ``id`` and ``branch``; ``title``, ``independent`` and
    ``after`` are optional. ``after`` lists earlier unit ids the unit builds on (only earlier
    ones, so there is no cycle); ``independent: true`` means ``after: []``; with neither the unit
    depends on every earlier unit."""
    _check_id("run", run)
    if not units:
        raise QueueError("a run needs at least one unit")
    seen: set[str] = set()
    rows: list[dict[str, Any]] = []
    for raw in units:
        after = raw.get("after")
        uid, branch = str(raw.get("id", "")).strip(), str(raw.get("branch", "")).strip()
        if not uid or not branch:
            raise QueueError(f"a unit needs an id and a branch: {raw!r}")
        _check_id("unit", uid)
        if not _BRANCH_RE.fullmatch(branch) or ".." in branch:
            raise QueueError(f"bad branch name {branch!r}")
        if uid in seen:
            raise QueueError(f"duplicate unit id {uid!r}")
        independent = bool(raw.get("independent", False))
        if after is None:
            deps = [] if independent else [r["id"] for r in rows]
        else:
            if not isinstance(after, list) or not all(isinstance(a, str) for a in after):
                raise QueueError(f"unit {uid}: after must be a list of unit ids, got {after!r}")
            if independent and after:
                raise QueueError(f"unit {uid}: independent and a non-empty after contradict")
            unknown = [a for a in after if a not in seen]
            if unknown:
                raise QueueError(
                    f"unit {uid}: after names {', '.join(unknown)}, which is not an earlier unit"
                )
            deps = list(dict.fromkeys(after))
        seen.add(uid)
        rows.append(
            {
                "id": uid,
                "branch": branch,
                "title": str(raw.get("title", "")),
                "independent": independent,
                "after": deps,
                "status": "pending",
                "head": None,
                "note": "",
                "events": [],
            }
        )
    return {
        "schema": SCHEMA,
        "run": run,
        "plan": plan,
        "created": _now(),
        "units": rows,
        "card": None,
        "cards": [],
    }


def unit(queue: dict[str, Any], uid: str) -> dict[str, Any]:
    rows: list[dict[str, Any]] = queue["units"]
    for row in rows:
        if row["id"] == uid:
            return row
    raise QueueError(f"no unit {uid!r} in run {queue['run']!r}")


def next_unit(queue: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
    """The unit to start next, or None and the reason none may start.

    One definition, used by the loop, the conductor and ``next``: nothing starts while a unit
    is active or after any unit stopped. Otherwise the first pending unit, in order, whose
    dependencies (``dependencies``) all finished. A unit behind a park, or behind a unit that is
    itself blocked, is skipped, so a park ends only its own line of work (run loop-2026-12-15:
    the scan used to stop at the first unit not marked independent).
    """
    rows = queue["units"]
    for row in rows:
        if row["status"] == "stopped":
            return None, f"unit {row['id']} is stopped: {row['note'] or 'no note'}"
        if row["status"] == "active":
            return None, f"unit {row['id']} is still active"
    status = {row["id"]: row["status"] for row in rows}
    blocked: list[str] = []
    for row in rows:
        if row["status"] != "pending":
            continue
        waiting = [d for d in dependencies(queue, row) if status[d] not in FINISHED]
        if not waiting:
            return row, ""
        blocked.append(f"{row['id']} waits on {', '.join(waiting)}")
    if blocked:
        parked = [row["id"] for row in rows if row["status"] == "parked"]
        return None, (
            "no unit can start: "
            + "; ".join(blocked)
            + (f" (parked: {', '.join(parked)})" if parked else "")
        )
    return None, "no pending unit: the run is finished"


def dependencies(queue: dict[str, Any], row: dict[str, Any]) -> list[str]:
    """The ids ``row`` waits on. A row from a queue made before ``after`` existed has no
    ``after`` key, and keeps the meaning it had: none if independent, else every earlier unit."""
    if "after" in row:
        return list(row["after"])
    if row["independent"]:
        return []
    ids = [r["id"] for r in queue["units"]]
    return ids[: ids.index(row["id"])]


def _event(row: dict[str, Any], status: str, note: str, head: str | None) -> None:
    row["events"].append({"ts": _now(), "status": status, "note": note, "head": head})


def start(queue: dict[str, Any], uid: str, note: str = "") -> dict[str, Any]:
    """pending -> active, only for the unit ``next_unit`` would pick."""
    row = unit(queue, uid)
    picked, reason = next_unit(queue)
    if picked is None or picked["id"] != uid:
        raise QueueError(f"unit {uid} may not start now: {reason or 'it is not next'}")
    row["status"] = "active"
    _event(row, "active", note, None)
    return row


@dataclass(frozen=True)
class Checks:
    """The evidence ``mark`` reads. Injected so tests need no gate run and no remote."""

    current_branch: Callable[[], str | None]
    head: Callable[[], str | None]
    tree_clean: Callable[[], bool]
    gate_passed: Callable[[], tuple[bool, str]]
    remote_tip: Callable[[str], str | None]
    #: Paths changed between a commit and HEAD, or None if that commit is not an ancestor.
    changed_since: Callable[[str], list[str] | None]
    #: ``gate --result --fast``. The defaults below fail closed, so a caller that does not
    #: supply the evidence cannot mark ``done`` or ``green``.
    fast_gate_passed: Callable[[], tuple[bool, str]] = lambda: (False, "no fast-gate check given")
    #: The PR's head commit, or None if it cannot be read.
    pr_head: Callable[[int], str | None] = lambda _pr: None
    #: ``ci_wait`` exited 0 on the PR, and its verdict line.
    ci_green: Callable[[int], tuple[bool, str]] = lambda _pr: (False, "no CI check given")


def entry_path(run: str, uid: str) -> str:
    """The unit's own run-log entry, repo-relative: one file per unit, so no two branches append
    to the same file (run loop-2026-12-15: three did, and conflicted at merge)."""
    return f"docs/dev/diagnosis/run-{run}/{uid}.md"


def portable_path(path: str, repo: Path, home: Path) -> str:
    """``path`` as the committed export may hold it: repo-relative under the repo, ``~/...``
    under the home directory, otherwise as given. The home directory holds the account name,
    which ``block-personal-detail`` refuses (item 225, run loop-2026-12-15's close). The repo
    is tried first: a clone may sit under the home directory."""
    p = Path(path)
    if not p.is_absolute():
        return path
    if p.is_relative_to(repo):
        return p.relative_to(repo).as_posix()
    if p.is_relative_to(home):
        return "~/" + p.relative_to(home).as_posix()
    return path


def run_log_paths(run: str, uid: str) -> frozenset[str]:
    """The only files a unit may commit between its gate and its push: its own entry and the
    queue export. Not the brief, and not another unit's entry."""
    return frozenset({entry_path(run, uid), f"docs/dev/diagnosis/run-{run}.queue.json"})


def mark(
    queue: dict[str, Any],
    uid: str,
    status: str,
    checks: Checks,
    note: str = "",
    pr: int | None = None,
) -> dict[str, Any]:
    """Move a unit to ``status`` if the move is allowed and its evidence holds."""
    if status not in STATUSES:
        raise QueueError(f"unknown status {status!r}; one of {', '.join(STATUSES)}")
    row = unit(queue, uid)
    if status not in TRANSITIONS[row["status"]]:
        raise QueueError(f"unit {uid} cannot go from {row['status']} to {status}")
    note = note.strip()
    head: str | None = None
    if status in ("parked", "stopped"):
        if not note:
            raise QueueError(f"marking {status} needs --note saying why")
        head = checks.head()
    else:
        if status == "active":
            raise QueueError("use start, not mark, to make a unit active")
        branch = checks.current_branch()
        if branch != row["branch"]:
            raise QueueError(
                f"unit {uid} is on branch {row['branch']!r}, but HEAD is on {branch!r}"
            )
        head = checks.head()
        if not head:
            raise QueueError("cannot read HEAD")
        # Every finished status needs the work committed: `gate --result` passes on a dirty
        # tree when the gate ran on that dirty tree (review of 66e8775a, finding 1, observed).
        if not checks.tree_clean():
            raise QueueError("the working tree has uncommitted changes; commit them first")
        if status == "done":
            ok, why = checks.fast_gate_passed()
            if not ok:
                raise QueueError(
                    "the fast gate has not passed on this tree (run "
                    f"`python -m scripts.gate --fast`): {why}"
                )
        if status == "gated":
            rounds = int(row.get("ci_rounds", 0))
            refixing = row["status"] == "pushed"  # a fix after a red CI
            if refixing and rounds >= MAX_CI_ROUNDS:
                raise QueueError(
                    f"unit {uid} already had {rounds} fix round(s); a second red CI parks it"
                )
            ok, why = checks.gate_passed()
            if not ok:
                raise QueueError(f"the gate has not passed on this tree: {why}")
            if refixing:
                row["ci_rounds"] = rounds + 1
        if status == "green":
            if pr is None:
                raise QueueError("marking green needs --pr N, the unit's pull request")
            if head != row["head"]:
                raise QueueError(
                    f"HEAD {head[:8]} is not the pushed commit {str(row['head'])[:8]}: "
                    "something was committed since the push; gate and push again"
                )
            pr_head = checks.pr_head(pr)
            if pr_head != head:
                raise QueueError(f"PR #{pr}'s head is {pr_head or 'unreadable'}, not HEAD {head}")
            ok, verdict = checks.ci_green(pr)
            if not ok:
                raise QueueError(f"CI is not green on PR #{pr}: {verdict}")
            row["pr"] = pr
            note = (note + " " if note else "") + verdict
        if status == "pushed":  # TRANSITIONS already admits it from `gated` only
            gated_head = row["head"]
            if head != gated_head:
                # The run log is written after the gate, as the orientation says; anything
                # else committed since would be pushed ungated (finding 2, observed).
                changed = checks.changed_since(gated_head)
                if changed is None:
                    raise QueueError(f"the gated commit {gated_head} is not an ancestor of HEAD")
                ungated = sorted(set(changed) - run_log_paths(queue["run"], uid))
                if ungated:
                    raise QueueError(
                        "committed since the gate, and not this unit's run-log entry: "
                        + ", ".join(ungated)
                        + "; gate again"
                    )
            tip = checks.remote_tip(row["branch"])
            if tip != head:
                raise QueueError(
                    f"origin/{row['branch']} is at {tip or 'nothing'}, HEAD is at {head}"
                )
    row["status"] = status
    row["head"] = head
    if note:
        row["note"] = note
    _event(row, status, note, head)
    return row


def cards(queue: dict[str, Any]) -> list[dict[str, Any]]:
    """Every card the run's units left, oldest first.

    A queue written before the history (run loop-2026-12-19 and earlier) holds one ``card``
    and no ``cards``; it reads as a history of that one card.
    """
    kept = queue.get("cards")
    if isinstance(kept, list):
        return kept
    card = queue.get("card")
    return [card] if card else []


def set_card(queue: dict[str, Any], text: str, by: str | None) -> None:
    """The note the finishing unit leaves for the next one (what is half-done, what to read).

    Appended to ``cards``, so no unit's card overwrites another's (owner, 2026-12-17: "Yes,
    keep all cards (Rec.)"). ``card`` stays the newest one, for a reader of the old shape:
    the queue is shared by every worktree of the clone, and one may run older code.
    """
    text = text.strip()
    if not text:
        raise QueueError("an empty card says nothing; give the text")
    card = {"text": text[:MAX_CARD_CHARS], "by": by, "ts": _now()}
    queue["cards"] = [*cards(queue), card]
    queue["card"] = card


def _card_lines(card: dict[str, Any]) -> list[str]:
    head = f"Card from {card.get('by') or '?'} at {card.get('ts')}:"
    return [head, *("  " + line for line in str(card["text"])[:MAX_CARD_CHARS].splitlines())]


def render(queue: dict[str, Any], *, all_cards: bool = False) -> str:
    """The short view a fresh context reads first: one line per unit plus the newest card.

    The session-start hook replays this default view, inside its 2,500-character cut, so it
    stays one card long. ``all_cards`` (what ``show`` prints) adds every card, oldest first.
    """
    lines = [f"Run {queue['run']}  (plan: {queue['plan']})"]
    for row in queue["units"]:
        deps = dependencies(queue, row)
        flag = f" [after {','.join(deps)}]" if deps else " [independent]"
        head = f" @{row['head'][:8]}" if row["head"] else ""
        title = f"  {row['title']}" if row["title"] else ""
        note = (
            f"  -- {row['note']}" if row["note"] and row["status"] in ("parked", "stopped") else ""
        )
        lines.append(
            f"  {row['id']:<6} {row['status']:<8} {row['branch']}{head}{flag}{title}{note}"
        )
    picked, reason = next_unit(queue)
    active = [row["id"] for row in queue["units"] if row["status"] == "active"]
    if active:
        lines.append(f"Active: {active[0]}")
    elif picked is not None:
        lines.append(f"Next: {picked['id']}")
    else:
        lines.append(f"Next: none ({reason})")
    kept = cards(queue)
    for card in kept if all_cards else kept[-1:]:
        lines.extend(_card_lines(card))
    return "\n".join(lines)


# --------------------------------------------------------------------------- real checks


def real_checks(repo: Path) -> Checks:
    def current_branch() -> str | None:
        out = _git(repo, "branch", "--show-current")
        return out.stdout.strip() or None if out.returncode == 0 else None

    def head() -> str | None:
        out = _git(repo, "rev-parse", "HEAD")
        return out.stdout.strip() or None if out.returncode == 0 else None

    def tree_clean() -> bool:
        out = _git(repo, "status", "--porcelain")
        return out.returncode == 0 and not out.stdout.strip()

    # The gate and ci_wait modules are this repo's; the tree or PR they judge is `repo`'s (cwd).
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])}

    def _module(argv: list[str], timeout: float) -> tuple[int, str]:
        out = subprocess.run(  # noqa: S603 - our own interpreter, fixed module argv
            [sys.executable, "-m", *argv],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        return out.returncode, (out.stdout + out.stderr).strip()

    def gate_passed() -> tuple[bool, str]:
        code, text = _module(["scripts.gate", "--result"], 60)
        return code == 0, text

    def fast_gate_passed() -> tuple[bool, str]:
        code, text = _module(["scripts.gate", "--result", "--fast"], 60)
        return code == 0, text

    def pr_head(pr: int) -> str | None:
        try:
            out = subprocess.run(  # noqa: S603 - gh from PATH, fixed argv, int PR number
                ["gh", "pr", "view", str(int(pr)), "--json", "headRefOid", "--jq", ".headRefOid"],  # noqa: S607
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        return out.stdout.strip() or None if out.returncode == 0 else None

    def ci_green(pr: int) -> tuple[bool, str]:
        # A re-check, not the wait: the unit waited with `wait-ci` first, so this settles in
        # seconds. ci_wait's own exits decide (0 green; 1, 2, 3 and 8 are not).
        code, text = _module(["scripts.ci_wait", str(int(pr)), "--timeout-minutes", "2"], 180)
        verdicts = [line for line in text.splitlines() if _CI_VERDICT.match(line)]
        return code == 0, verdicts[-1] if verdicts else f"ci_wait exit {code}: {text[-400:]}"

    def remote_tip(branch: str) -> str | None:
        out = _git(repo, "ls-remote", "origin", f"refs/heads/{branch}", timeout=60)
        if out.returncode != 0 or not out.stdout.strip():
            return None
        return out.stdout.split()[0]

    def changed_since(base: str) -> list[str] | None:
        if _git(repo, "merge-base", "--is-ancestor", base, "HEAD").returncode != 0:
            return None
        # NUL-separated and with renames off, so a path with a space stays whole and a file
        # renamed onto the run log's path shows its old path too (security review of 8c7a5034).
        out = _git(repo, "diff", "--name-only", "-z", "--no-renames", "--no-ext-diff", base, "HEAD")
        if out.returncode != 0:
            return None
        return [p for p in out.stdout.split(chr(0)) if p]

    return Checks(
        current_branch,
        head,
        tree_clean,
        gate_passed,
        remote_tip,
        changed_since,
        fast_gate_passed=fast_gate_passed,
        pr_head=pr_head,
        ci_green=ci_green,
    )


def toplevel(start: Path) -> Path:
    """The checkout's top directory, so a command run from a subdirectory writes where the
    rest of the run does (review of 66e8775a, finding 8)."""
    out = _git(start, "rev-parse", "--show-toplevel", timeout=5)
    if out.returncode != 0 or not out.stdout.strip():
        raise QueueError(f"not a git checkout: {start}")
    return Path(out.stdout.strip())


def wait_for_gate(log: Path, timeout_seconds: float, poll_seconds: float = 5.0) -> int:
    """Block until the gate log shows its end line: 0 passed, 1 failed, 2 not yet (timeout).

    For a session that started the gate in the background: wait in the foreground, in
    stretches shorter than the tool timeout, instead of ending the turn to wait for a
    notification that a headless or subagent context may never get.
    """
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            text = log.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        for line in text.splitlines():
            if line.startswith(_GATE_END_MARKERS[0]):
                return 0
            if line.startswith(_GATE_END_MARKERS[1]):
                return 1
        if time.monotonic() >= deadline:
            return 2
        time.sleep(poll_seconds)


def wait_for_ci(log: Path, timeout_seconds: float, poll_seconds: float = 10.0) -> int:
    """Block until a background ``ci_wait`` log shows its verdict line: 0 green, 1 any other
    verdict, 2 not yet. The ``wait-gate`` shape: CI outlasts the tool's foreground limit."""
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            text = log.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        for line in text.splitlines():
            match = _CI_VERDICT.match(line)
            if match:
                return 0 if match.group(1) == "0" else 1
        if time.monotonic() >= deadline:
            return 2
        time.sleep(poll_seconds)


# --------------------------------------------------------------------------- CLI


def _resolve_run(root: Path, run: str | None) -> str:
    run = run or active_run(root)
    if not run:
        raise QueueError("no --run given and no active run")
    return run


def main(argv: Sequence[str] | None = None, repo: Path | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(
        prog="run_queue.py", description=(__doc__ or "").split("\n")[0]
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("--run", required=True)
    p.add_argument("--plan", required=True)
    p.add_argument("--units-file", required=True)
    for name in ("show", "next", "export", "close"):
        sub.add_parser(name).add_argument("--run")
    p = sub.add_parser("start")
    p.add_argument("unit")
    p.add_argument("--run")
    p.add_argument("--note", default="")
    p = sub.add_parser("mark")
    p.add_argument("unit")
    p.add_argument("status", choices=STATUSES)
    p.add_argument("--note", default="")
    p.add_argument("--pr", type=int, help="the unit's pull request (for green)")
    p.add_argument("--run")
    p = sub.add_parser("card")
    p.add_argument("text")
    p.add_argument("--run")
    p.add_argument("--by")
    p = sub.add_parser("entry")
    p.add_argument("unit")
    p.add_argument("--run")
    for name in ("wait-gate", "wait-ci"):
        p = sub.add_parser(name)
        p.add_argument("log")
        p.add_argument("--timeout-seconds", type=float, default=540)
    args = parser.parse_args(argv)

    try:
        if args.cmd == "wait-gate":
            code = wait_for_gate(Path(args.log), args.timeout_seconds)
            print(("gate passed", "gate FAILED", "gate still running")[code])
            return code
        if args.cmd == "wait-ci":
            code = wait_for_ci(Path(args.log), args.timeout_seconds)
            print(
                ("CI green", "CI NOT GREEN (read the log's last lines)", "CI still running")[code]
            )
            return code
        repo = repo or toplevel(Path.cwd())
        root = runs_root(repo)
        if args.cmd == "init":
            units = json.loads(Path(args.units_file).read_text(encoding="utf-8"))
            queue = new_queue(args.run, args.plan, units)
            if _queue_path(root, args.run).exists():
                raise QueueError(f"run {args.run!r} already exists")
            save(root, queue)
            (root / "ACTIVE").write_text(args.run + "\n", encoding="utf-8")
            print(render(queue))
            return 0
        run = _resolve_run(root, args.run)
        queue = load(root, run)
        if args.cmd == "show":
            print(render(queue, all_cards=True))
            return 0
        if args.cmd == "next":
            picked, reason = next_unit(queue)
            if picked is None:
                print(reason)
                return 3
            print(picked["id"])
            return 0
        if args.cmd == "start":
            row = start(queue, args.unit, args.note)
        elif args.cmd == "mark":
            row = mark(queue, args.unit, args.status, real_checks(repo), args.note, args.pr)
        elif args.cmd == "entry":
            row = unit(queue, args.unit)
            rel = entry_path(run, row["id"])
            dest = repo / rel
            if dest.exists():
                raise QueueError(f"{rel} already exists; append to it")
            dest.parent.mkdir(parents=True, exist_ok=True)
            text = (
                f"# Run {run}, unit {row['id']}\n\nBranch `{row['branch']}`. "
                f"The run's brief is `docs/dev/diagnosis/run-{run}.md`.\n"
            )
            dest.write_bytes(text.encode("utf-8"))  # bytes: no CRLF on Windows
            print(rel)
            return 0
        elif args.cmd == "card":
            set_card(queue, args.text, args.by)
            save(root, queue)
            print(render(queue))
            return 0
        elif args.cmd == "export":
            dest = repo / "docs" / "dev" / "diagnosis" / f"run-{run}.queue.json"
            dest.parent.mkdir(parents=True, exist_ok=True)
            # The live queue (untracked) keeps the absolute plan path; the committed export
            # must not hold the account name.
            exported = {**queue, "plan": portable_path(queue["plan"], repo, Path.home())}
            # Bytes, so Windows text mode does not turn the newlines into CRLF.
            dest.write_bytes((json.dumps(exported, indent=2) + "\n").encode("utf-8"))
            print(f"exported to {dest.relative_to(repo).as_posix()}")
            return 0
        else:  # close
            close_run(root, run)
            print(f"run {run} is no longer active")
            return 0
        save(root, queue)
        print(f"{row['id']}: {row['status']}" + (f" @{row['head'][:8]}" if row["head"] else ""))
        return 0
    except QueueError as exc:
        print(f"run_queue: REFUSED -- {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"run_queue: ERROR -- {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
