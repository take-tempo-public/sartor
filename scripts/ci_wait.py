"""Deterministic CI-wait wrapper — the single definition of "this PR is green".

`scripts/gate.py` (PX-55) exists because "gate green" had been defined independently in
three places with nothing keeping them in sync. This module is the same move for the other
half of the close-out: **waiting for a PR's checks**. Before it, every session hand-rolled
its own watcher, and two of them failed in the same expensive way.

Two observed failures motivated it (both real, both on this repo); a third, below the
design commitments, motivated the branch-protection read:

1. **Silent watchers.** Two 30-minute `Monitor` watches on PR #99 emitted *zero* events
   while a required check was already red — ~1 hour lost, and the silence read as "still
   running, all fine". Contributing causes: the system `jq` binary does not exist on this
   machine, and `gh pr checks` exits **nonzero** on failure, so the common
   ``gh pr checks ... | jq ... || echo '[]'`` shape discards the real output at exactly
   the moment it matters.

2. **Green-after-retries is indistinguishable from green.** Verified directly against
   PR #99's ux job (`92148736760`): ``gh pr checks 99 --required`` reports bucket
   ``pass``, while that same job's log contains::

       [ux] rerun-rate alarm: 1 test(s) needed a retry this run:
         tests/ux/regression/test_20260708_busy_states_and_chip.py::
           test_scroll_spy_attributes_overlapping_refresh_corpus_calls - 2 attempt(s) failed

   The repo has emitted that alarm since `feat/rerun-rate-alarm` and **nothing read it**.
   Charter **C-7** rule 3 ("green CI is not evidence if the test needed a retry") was
   going unenforced at the point of use.

Design commitments, each traceable to one of the above:

* **The waiting is ``gh``'s, not ours.** ``gh pr checks --watch --required --fail-fast``
  does the polling. The one loop here re-enters that watch, and it exists for a gap
  ``gh`` cannot see (below). It is bounded by the single ``--timeout-minutes`` deadline and
  pauses at least ``_REWATCH_FLOOR_S`` between watches, so it cannot spin.
* **"Required" means branch protection, not "whatever has registered".** (Item 109, PR #135:
  ``--required`` only knows about check runs *already registered* on the PR. The CI
  workflow's jobs registered minutes after ``gh pr update-branch``, ``--watch`` returned once
  the four ``Analyze`` jobs passed, and the wrapper said GREEN with 4 of 6 protected
  contexts still pending.) The required set is the base branch's protection contexts,
  read once per run. A protected context with no registered check counts as *pending*.
  If the rule can't be read, the result is "unknown" (exit 2), never green.
* **Silence is structurally impossible.** `main` prints exactly one terminal
  ``ci-wait: <VERDICT> (exit N)`` line from a ``finally`` block — including on an
  unexpected exception.
* **A nonzero `gh` exit never discards output.** `_gh_checks` parses stdout regardless of
  return code, because nonzero is `gh`'s *normal* way of saying "failing" (1) or "pending"
  (8). Treating it as an error is precisely the PR #99 defect.
* **Never `jq`.** No system `jq` exists here, and even ``gh --jq`` is avoided: parsing is
  ``--json`` plus Python's `json`, so every decision is testable without a subprocess.
* **An unverifiable rerun scan never reads as clean.** The scan reads each required
  check's own job log, so an advisory job with no log cannot block it (item 261). A required
  check with no job id, or whose log cannot be fetched, exits 2 rather than reporting green.
* **A passing fault is not a verdict** (item 79). Every `gh` read that fails or comes back
  empty is tried ``_GH_READ_ATTEMPTS`` times, ``_GH_RETRY_PAUSE_S`` apart, before it counts:
  a TLS error on one poll had ended a wait with exit 2 while the checks were fine. A fault
  that outlasts the bound still exits 2. ``main`` sets both streams to UTF-8 with
  ``errors="replace"``, so a character the console cannot encode (a ``β`` in a failing log
  tail, on cp1252) can no longer turn exit 1 into exit 2.

A third observed failure (item 109, above) motivates the protection read:

3. **A verdict from a partial required set.** Green was computed over the checks that had
   registered by the time the watch started, not over the checks the merge actually needs.

Exit codes:

===  ============================================================================
  0  all required checks green, and zero reruns were absorbed
  1  a required check failed, was cancelled, or reported `skipping`
  2  wrapper error — `gh` missing, PR unresolvable, branch protection unreadable, or
     the rerun scan could not run
  3  all required checks green, **but** reruns were absorbed, or the ux tier's
     pre-drain report shows an unintended stall — stop and look
  4  not green: the PR's base branch is not ``CI_BASE`` (``main``). CI runs only on
     pull requests to ``main`` (``.github/workflows/ci.yml``), so no required check
     will report on it (item 224). Said in one line naming the base; nothing is watched
  8  still pending when the deadline expired: a required check, or a job outside the
     required set in the same run (``gh`` serves no log until the whole run finishes)
===  ============================================================================

Every exit but 0 is not green, and the last line is always ``ci-wait: <VERDICT> (exit N)``
(`verdict_line`); `scripts/run_queue.py` parses that line, so its shape is a contract.

The pre-drain arm (item 30, `docs/dev/diagnosis/keyboard-reorder-instrument.md`): since
2026-10-15 a stalled `networkidle` pre-drain costs 5 s and no longer fails an attempt, so
the rerun alarm cannot see it. The ux tier prints `[ux] networkidle pre-drain: N stall(s)
in M reach(es)` with one line per stalled test; a stall outside `DELIBERATE_STALL_TESTS`,
or a count its detail lines do not account for, exits 3. **Not covered:** a job log with
no report at all is said in the output and is not an alarm.

Exit 3 applies C-7 rule 3 at the wrapper boundary without disturbing CI's deliberately
report-only rerun policy (owner decision 2026-07-20, `docs/scroll-flake-ci-data-rerun-policy`):
the build still passes, the *caller* is simply told the difference.

Usage::

    python -m scripts.ci_wait            # the current branch's PR
    python -m scripts.ci_wait 101
    python -m scripts.ci_wait 101 --timeout-minutes 45

Known limit: ``…/protection/required_status_checks`` is a branch-protection endpoint, and
those are documented as needing repository administration access. That was verified only
for the maintainer's own token, never for a non-admin one. If a caller cannot read it,
every run exits 2 ("required set unknown"). That is the fail-closed direction, but it
would mean this wrapper certifies green only for a maintainer.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from urllib.parse import quote

EXIT_GREEN = 0
EXIT_FAILED = 1
EXIT_ERROR = 2
EXIT_GREEN_WITH_RERUNS = 3
EXIT_BASE_NOT_MAIN = 4
EXIT_PENDING = 8

_VERDICT_LABELS: dict[int, str] = {
    EXIT_GREEN: "GREEN",
    EXIT_FAILED: "NOT GREEN - required check failed",
    EXIT_ERROR: "ERROR",
    EXIT_GREEN_WITH_RERUNS: "GREEN WITH RERUNS OR A PRE-DRAIN STALL",
    EXIT_BASE_NOT_MAIN: "NOT GREEN - base is not main",
    EXIT_PENDING: "PENDING AT DEADLINE",
}

#: The only base branch CI runs on for a pull request: ``.github/workflows/ci.yml``'s
#: ``pull_request: branches: [main]``. A drift test reads the workflow and pins this.
CI_BASE = "main"

# Item 79: how often a failed or empty `gh` read is tried before it counts, and the pause
# between tries. Only a failure pays it; a clean read is one call, as before. The worst
# case adds (attempts - 1) * pause = 10 s per read to a run that would otherwise end in exit 2.
_GH_READ_ATTEMPTS = 3
_GH_RETRY_PAUSE_S = 5.0

# `gh pr checks --json link` yields either
#   .../actions/runs/<run_id>/job/<job_id>   (a workflow job)
#   .../runs/<check_run_id>                  (a bare check run, e.g. CodeQL's roll-up)
# so the job pattern must be anchored on `/job/`.
_JOB_LINK_RE = re.compile(r"/job/(\d+)")

# What `gh run view --log` says while any job of the run is unfinished, `--job` or not
# (gh 2.96.0, `pkg/cmd/run/view/view.go`, `runView`). Reworded by a later `gh`, it stops
# matching and the scan ends in exit 2 after its tries, as it did before item 261.
_UNFINISHED_RE = re.compile(r"(?:run|job) \d+ is still in progress")

# Emitted by `tests/ux/conftest.py::pytest_terminal_summary`. Deliberately matched with
# `search`, not `match`: `gh run view --log` prefixes every line with
# "<job name>\t<step>\t<timestamp> ". Deliberately the ASCII summary lines, NOT the
# sibling "[ux] RERUN - this attempt FAILED:" line, whose em dash is an encoding hazard
# on this machine's cp1252 console (the same hazard `main`'s stream setup absorbs, item 79).
_RERUN_ALARM_RE = re.compile(r"\[ux\] rerun-rate alarm: (\d+) test\(s\) needed a retry")
_RERUN_DETAIL_RE = re.compile(r"(\S+::\S+) - (\d+) attempt\(s\) failed")

# The ux tier's bounded-`networkidle` report (`tests/ux/conftest.py::_report_predrain_stalls`,
# item 30). Since 2026-10-15 a stall costs 5 s and no longer fails an attempt, so the rerun
# alarm above cannot see it; this line is the only place it shows.
_PREDRAIN_RE = re.compile(
    r"\[ux\] networkidle pre-drain: (\d+) stall\(s\) in (\d+) reach\(es\), (\d+(?:\.\d+)?) s waiting"
)
_PREDRAIN_DETAIL_RE = re.compile(r"(\S+::\S+)(?: \(\w+\))? - stalled (\d+(?:\.\d+)?) s")
#: The tests that stall the pre-drain ON PURPOSE (a capability probe and the bound's own
#: guard). A stall in any other test is unintended. Full node ids, matched exactly: renaming
#: one of these makes its stall read as unintended, which is the loud direction to fail in.
DELIBERATE_STALL_TESTS = frozenset(
    {
        "tests/ux/regression/test_20260604_bullet_drag_reorder.py::"
        "test_diagnostic_p1_stalled_live_preview_iframe_vs_compose_reload_networkidle",
        "tests/ux/regression/test_20261015_compose_predrain_bounded.py::"
        "test_predrain_stall_is_bounded_and_swallowed",
    }
)

_PASSING_BUCKETS = frozenset({"pass"})
_PENDING_BUCKETS = frozenset({"pending"})

# `state` of the synthetic row standing in for a protected context with no check run.
NOT_REGISTERED = "NOT REGISTERED"

# Minimum pause between re-entered watches. While a protected context is unregistered,
# `gh --watch` returns at once (everything it *can* see is settled), so without a floor the
# re-watch would cost three `gh` round-trips per `--interval` for however long CI takes to
# register. 30 s keeps that to ~6 calls/minute while adding at most 30 s of latency.
_REWATCH_FLOOR_S = 30.0

# Clock seams, module-level so tests substitute a fake clock instead of waiting.
_monotonic = time.monotonic
_sleep = time.sleep


@dataclass(frozen=True)
class Check:
    """One row of `gh pr checks --json name,state,bucket,link`."""

    name: str
    state: str
    bucket: str
    link: str


@dataclass(frozen=True)
class PredrainScan:
    """Every `[ux] networkidle pre-drain:` report in one log, summed.

    `lines` is how many reports were found: 0 means no ux session that reached Compose
    printed one, which is "not measured", never "no stalls". `declared_stalls` is what the
    summary lines say; `stalls` is what the detail lines under them name. Both are kept so
    a disagreement is reported instead of one number being trusted.
    """

    lines: int
    declared_stalls: int
    reaches: int
    waited_s: float
    stalls: tuple[tuple[str, float], ...]

    @property
    def unintended(self) -> tuple[tuple[str, float], ...]:
        """The stalls in tests that do not stall on purpose."""
        return tuple(s for s in self.stalls if s[0] not in DELIBERATE_STALL_TESTS)

    @property
    def consistent(self) -> bool:
        """Whether the detail lines account for every stall the summary lines declare."""
        return self.declared_stalls == len(self.stalls)


_NO_PREDRAIN = PredrainScan(lines=0, declared_stalls=0, reaches=0, waited_s=0.0, stalls=())


@dataclass(frozen=True)
class JobScan:
    """Result of scanning one required job's log for the ux rerun-rate alarm and the
    pre-drain report. `unfinished`: the deadline came before `gh` would serve the log."""

    name: str
    ok: bool
    error: str = ""
    declared: tuple[int, ...] = ()
    tests: tuple[tuple[str, int], ...] = ()
    predrain: PredrainScan = _NO_PREDRAIN
    unfinished: bool = False


def parse_checks(payload: str) -> list[Check]:
    """Parse `gh pr checks --json ...` output into `Check` rows.

    Raises `ValueError` on anything that is not a JSON list of objects — an unparseable
    payload must surface, never degrade to an empty list (the `|| echo '[]'` defect).
    """
    data = json.loads(payload)
    if not isinstance(data, list):
        raise ValueError(
            f"expected a JSON list from `gh pr checks --json`, got {type(data).__name__}"
        )
    return [
        Check(
            name=str(row.get("name", "")),
            state=str(row.get("state", "")),
            bucket=str(row.get("bucket", "")),
            link=str(row.get("link", "")),
        )
        for row in data
    ]


def parse_job_id(link: str) -> str | None:
    """Extract the workflow job id from a check's link, or `None` if it carries none."""
    match = _JOB_LINK_RE.search(link)
    return match.group(1) if match else None


def distinct_job_checks(checks: Sequence[Check]) -> list[Check]:
    """`checks` with repeats of one job dropped, in first-seen order.

    One log per **job**, not per run (item 261): `gh` refuses a whole run's log when any one
    job in it has none, and an advisory job cancelled before it got a runner never has one.
    The cost is one `gh` call per required job instead of one per run: 9 against 3 on PR #310,
    at 1.5 to 2.1 s each (measured 2026-12-28). They run one at a time because `gh` keeps the
    run's log in an on-disk cache that every job of the run shares.

    A check whose link carries no job id is kept, so the scan refuses it by name.
    """
    seen: dict[str, Check] = {}
    for check in checks:
        seen.setdefault(parse_job_id(check.link) or f"no job id: {check.name}", check)
    return list(seen.values())


def scan_reruns(log_text: str) -> tuple[list[int], list[tuple[str, int]]]:
    """Find the ux tier's rerun-rate alarm in a fetched job/run log.

    Returns `(declared_counts, tests)` — the counts each alarm line *declares*, and the
    `(nodeid, failed_attempts)` pairs parsed from the detail lines beneath them. Both are
    returned rather than reconciled here so the caller can report a disagreement instead
    of silently trusting one; a parser that quietly picked one number would be the same
    class of defect this whole module exists to fix.
    """
    declared = [int(m.group(1)) for m in _RERUN_ALARM_RE.finditer(log_text)]
    tests: dict[str, int] = {}
    for match in _RERUN_DETAIL_RE.finditer(log_text):
        nodeid, attempts = match.group(1), int(match.group(2))
        tests[nodeid] = max(tests.get(nodeid, 0), attempts)
    return declared, sorted(tests.items())


def scan_predrain(log_text: str) -> PredrainScan:
    """Find the ux tier's pre-drain report in a fetched job/run log (item 30).

    One pass per pattern over the text. Stalls are kept one per detail line, not
    de-duplicated by test: a test that stalls twice is two stalls.
    """
    lines = declared = reaches = 0
    waited = 0.0
    for match in _PREDRAIN_RE.finditer(log_text):
        lines += 1
        declared += int(match.group(1))
        reaches += int(match.group(2))
        waited += float(match.group(3))
    stalls = tuple(
        (match.group(1), float(match.group(2))) for match in _PREDRAIN_DETAIL_RE.finditer(log_text)
    )
    return PredrainScan(
        lines=lines,
        declared_stalls=declared,
        reaches=reaches,
        waited_s=round(waited, 1),
        stalls=stalls,
    )


def parse_protected_contexts(payload: str) -> frozenset[str]:
    """Parse `GET .../branches/<base>/protection/required_status_checks` into context names.

    Takes the union of the legacy ``contexts`` list and ``checks[].context``: GitHub returns
    both and either can be the populated one. An empty result raises. A base branch with
    no required checks has nothing for this wrapper to certify, and "nothing required"
    must not turn into "green".
    """
    data = json.loads(payload)
    if not isinstance(data, dict):
        raise ValueError(
            f"expected a JSON object from the protection endpoint, got {type(data).__name__}"
        )
    names = {str(c) for c in data.get("contexts") or []}
    names |= {str(c.get("context", "")) for c in data.get("checks") or [] if isinstance(c, dict)}
    names.discard("")
    if not names:
        raise ValueError("branch protection lists no required status checks")
    return frozenset(names)


def reconcile_required(
    protected: frozenset[str], gh_required: Sequence[Check], everything: Sequence[Check]
) -> list[Check]:
    """The required-check set a merge actually needs (item 109).

    * every registered row whose name is a protected context, **including duplicates**
      (CodeQL registers each `Analyze` job once per triggering event, and all of them
      must pass, exactly as `gh --required` already treats them);
    * any row `gh --required` marks required that protection does not list (e.g. a
      repository ruleset), so the set only ever widens;
    * one synthetic `pending` row per protected context with no registered check, so
      `classify` can never call a partial set green.
    """
    required = [c for c in everything if c.name in protected]
    required += [c for c in gh_required if c.name not in protected]
    registered = {c.name for c in everything} | {c.name for c in gh_required}
    required += [
        Check(name=name, state=NOT_REGISTERED, bucket="pending", link="")
        for name in sorted(protected - registered)
    ]
    return required


def classify(required: Sequence[Check]) -> tuple[int, list[Check]]:
    """Map the required-check set to a verdict exit code plus the offending rows.

    A required check reporting `skipping` counts as **not green**: branch protection will
    not accept a skipped required context, so calling it green would hand the caller a
    merge that cannot happen.
    """
    if not required:
        return EXIT_ERROR, []
    blocking = [c for c in required if c.bucket not in _PASSING_BUCKETS | _PENDING_BUCKETS]
    if blocking:
        return EXIT_FAILED, blocking
    pending = [c for c in required if c.bucket in _PENDING_BUCKETS]
    if pending:
        return EXIT_PENDING, pending
    return EXIT_GREEN, []


def _gh(args: list[str], *, timeout: float | None = None) -> subprocess.CompletedProcess[str]:
    """Run a `gh` subcommand, capturing output. The single network seam in this module."""
    return subprocess.run(  # noqa: S603 - fixed argv, no shell, no untrusted input
        ["gh", *args],  # noqa: S607 - `gh` intentionally resolved from PATH
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=timeout,
    )


def _ok_and_nonempty(result: subprocess.CompletedProcess[str]) -> bool:
    return result.returncode == 0 and bool(result.stdout.strip())


def _gh_read(
    args: list[str], usable: Callable[[subprocess.CompletedProcess[str]], bool]
) -> subprocess.CompletedProcess[str]:
    """Run a read-only `gh` query, trying again while `usable` says the answer is not one.

    Item 79: a single dropped connection (``tls: failed to verify certificate``) or empty
    answer had ended a whole wait in exit 2. Bounded at ``_GH_READ_ATTEMPTS`` tries, paused
    through the `_sleep` seam; the last answer is returned whatever it is, so the caller's
    own fail-closed handling still decides what a fault that persists means.
    """
    for attempt in range(1, _GH_READ_ATTEMPTS + 1):
        result = _gh(args)
        if attempt == _GH_READ_ATTEMPTS or usable(result):
            return result
        reason = (result.stderr.strip().splitlines() or [f"exit {result.returncode}, no output"])[0]
        print(
            f"ci-wait: `gh {' '.join(args[:2])}` read failed (try {attempt} of "
            f"{_GH_READ_ATTEMPTS}): {reason} - trying again in {_GH_RETRY_PAUSE_S:g} s",
            flush=True,
        )
        _sleep(_GH_RETRY_PAUSE_S)
    raise AssertionError("unreachable: the loop returns on its last attempt")


def _gh_checks(pr_args: list[str], *, required: bool) -> list[Check]:
    """Query check state as JSON.

    **A nonzero return code is not an error here.** `gh pr checks` documents exit 8 for
    "checks pending" and exits nonzero on failure — both are states this wrapper must
    report, not states it may discard. So stdout is parsed whenever it is non-empty, and
    only an unparseable/empty payload raises.

    One empty payload is a real state, not a failure: `gh`'s "no checks reported" (a PR
    whose checks have not registered yet). That becomes `[]`. It is safe *only because*
    `reconcile_required` turns every unregistered protected context into a pending row,
    so an empty list can no longer reach `classify` as a vacuous green.

    Any other empty answer is retried first (`_gh_read`, item 79); that state is not.
    """
    args = ["pr", "checks", *pr_args, "--json", "name,state,bucket,link"]
    if required:
        args.append("--required")
    result = _gh_read(args, lambda r: bool(r.stdout.strip()) or "no checks reported" in r.stderr)
    stdout = result.stdout.strip()
    if not stdout and "no checks reported" in result.stderr:
        return []
    if not stdout:
        raise RuntimeError(
            f"`gh {' '.join(args)}` produced no JSON (exit {result.returncode}): "
            f"{result.stderr.strip() or '<no stderr>'}"
        )
    return parse_checks(stdout)


def _pr_base(pr_args: list[str]) -> str:
    """The PR's base branch name. Any failure raises (exit 2)."""
    view = _gh_read(["pr", "view", *pr_args, "--json", "baseRefName"], _ok_and_nonempty)
    base = ""
    if view.returncode == 0 and view.stdout.strip():
        data = json.loads(view.stdout)
        if isinstance(data, dict):
            base = str(data.get("baseRefName", ""))
    if not base:
        raise RuntimeError(
            f"could not resolve the PR's base branch: {view.stderr.strip() or '<no stderr>'}"
        )
    return base


def _protected_contexts(base: str) -> frozenset[str]:
    """Read `base`'s required status-check contexts. Fetched once per run.

    Any failure raises (exit 2). An unreadable rule means the required set is *unknown*,
    and unknown must never be reported as green (item 109's fail-closed direction).
    `{owner}/{repo}` is `gh api`'s own placeholder for the current repository.
    """
    endpoint = (
        f"repos/{{owner}}/{{repo}}/branches/{quote(base, safe='')}"
        "/protection/required_status_checks"
    )
    result = _gh_read(["api", endpoint], _ok_and_nonempty)
    if result.returncode != 0 or not result.stdout.strip():
        detail = result.stderr.strip() or f"exit {result.returncode}"
        raise RuntimeError(
            f"could not read branch protection for `{base}` ({detail}) - the required "
            "set is UNKNOWN, so no verdict can be green"
        )
    return parse_protected_contexts(result.stdout)


def _run_unfinished(result: subprocess.CompletedProcess[str]) -> bool:
    return result.returncode != 0 and _UNFINISHED_RE.search(result.stderr) is not None


def _scan_job(check: Check, *, deadline: float, pause: float) -> JobScan:
    """Fetch one required check's own job log and scan it for the rerun alarm.

    `--log` (not `--log-failed`): on a green job there are no failed steps, so
    `--log-failed` returns nothing and the scan would pass vacuously — the inert-instrument
    trap that item 44's own probe hit before its control arm caught it.

    `gh` serves no job's log until the whole run has finished, so an advisory job still
    queued or running holds this one back. That is a wait, not a failed read (item 261): it
    is said, and tried again every `pause` seconds inside `deadline`.
    """
    job_id = parse_job_id(check.link)
    if job_id is None:
        return JobScan(name=check.name, ok=False, error="its link carries no job id")
    while True:
        result = _gh_read(
            ["run", "view", "--job", job_id, "--log"],
            lambda r: _ok_and_nonempty(r) or _run_unfinished(r),
        )
        if not _run_unfinished(result):
            break
        reason = result.stderr.strip()
        if _monotonic() + pause >= deadline:
            return JobScan(name=check.name, ok=False, error=reason, unfinished=True)
        print(
            f"ci-wait: every required check is green, but {reason} - a job outside the "
            f"required set has not finished; trying again in {pause:g} s",
            flush=True,
        )
        _sleep(pause)
    if not _ok_and_nonempty(result):
        return JobScan(
            name=check.name,
            ok=False,
            error=result.stderr.strip() or f"exit {result.returncode}, empty log",
        )
    declared, tests = scan_reruns(result.stdout)
    return JobScan(
        name=check.name,
        ok=True,
        declared=tuple(declared),
        tests=tuple(tests),
        predrain=scan_predrain(result.stdout),
    )


def _predrain_alarm(scans: Sequence[JobScan]) -> bool:
    """Print what the pre-drain reports say; True when a stall needs a look (item 30).

    An unintended stall is the flake the 5 s bound hides from the rerun alarm, so it gets
    the same exit. So does a report whose detail lines do not account for its own count:
    a stall that cannot be attributed is not known to be deliberate.

    No report in any log is said, and is NOT an alarm: this function cannot tell a run
    whose ux job never reached Compose from one whose recorder is dead.
    """
    reports = [scan.predrain for scan in scans if scan.predrain.lines]
    if not reports:
        print("ci-wait: no pre-drain report in any required job log - stalls NOT measured")
        return False
    stalls = [stall for report in reports for stall in report.stalls]
    unintended = [stall for report in reports for stall in report.unintended]
    declared = sum(report.declared_stalls for report in reports)
    reaches = sum(report.reaches for report in reports)
    print(
        f"ci-wait: pre-drain - {declared} stall(s) in {reaches} reach(es) over "
        f"{sum(report.lines for report in reports)} ux session(s); "
        f"{len(stalls) - len(unintended)} deliberate, {len(unintended)} unintended"
    )
    alarm = False
    if unintended:
        alarm = True
        print(f"ci-wait: PRE-DRAIN STALL ALARM - {len(unintended)} unintended stall(s)")
        for nodeid, seconds in unintended:
            print(f"    {nodeid} - stalled {seconds:g} s")
    if declared != len(stalls):
        alarm = True
        print(
            f"ci-wait: PRE-DRAIN STALL ALARM - the report declares {declared} stall(s) but "
            f"{len(stalls)} detail line(s) parsed; the difference cannot be attributed"
        )
    return alarm


def _print_checks(label: str, checks: Sequence[Check]) -> None:
    if not checks:
        print(f"ci-wait: {label}: (none)")
        return
    print(f"ci-wait: {label}:")
    for check in sorted(checks, key=lambda c: c.name):
        print(f"    [{check.bucket:>8}] {check.name}")


def _report_failures(blocking: Sequence[Check], tail_lines: int) -> None:
    """Print each failing required check with the tail of its own failed-step log."""
    for check in blocking:
        print(f"\nci-wait: FAILING REQUIRED CHECK - {check.name} ({check.state})")
        print(f"    {check.link}")
        job_id = parse_job_id(check.link)
        if job_id is None:
            print("    (no job log available - this check's link carries no /job/<id>)")
            continue
        result = _gh_read(["run", "view", "--job", job_id, "--log-failed"], _ok_and_nonempty)
        if result.returncode != 0 or not result.stdout.strip():
            print(f"    (could not fetch failed-step log: {result.stderr.strip() or 'empty'})")
            continue
        lines = result.stdout.splitlines()
        shown = lines[-tail_lines:]
        if len(lines) > tail_lines:
            print(f"    ... ({len(lines) - tail_lines} earlier lines omitted)")
        for line in shown:
            print(f"    {line}")


def _announce(pr_args: list[str], target: str, protected: frozenset[str]) -> None:
    """Print the protected contexts and which have registered. Best-effort — never fatal.

    This runs in the wrapper's **primary** use: immediately after `gh pr create`, when a
    PR can legitimately have no check runs registered yet. Its only job is to show the
    caller what is about to be watched, so a failure here must not abort before the
    watch has even started. The authoritative read is the post-watch query in `_run`.
    """
    print(f"ci-wait: {len(protected)} required context(s) from branch protection on {target}")
    try:
        registered = {c.name for c in _gh_checks(pr_args, required=False)}
    except (RuntimeError, ValueError) as exc:
        print(f"    (could not list registered checks yet: {exc})")
        registered = set()
    for name in sorted(protected):
        mark = "" if name in registered else "  <- not registered yet"
        print(f"    {name}{mark}")


def _run(args: argparse.Namespace) -> int:
    pr_args: list[str] = [str(args.pr)] if args.pr else []
    target = f"PR #{args.pr}" if args.pr else "the current branch's PR"

    base = _pr_base(pr_args)
    if base != CI_BASE:
        # Item 224: nothing will ever report on this PR, so there is nothing to watch.
        print(
            f"ci-wait: {target}'s base is '{base}', not '{CI_BASE}': CI runs only on pull "
            f"requests to '{CI_BASE}' (.github/workflows/ci.yml), so no required check will "
            "report on it (item 224)"
        )
        return EXIT_BASE_NOT_MAIN
    protected = _protected_contexts(base)
    _announce(pr_args, target, protected)

    deadline = _monotonic() + args.timeout_minutes * 60.0
    pause = max(float(args.interval), _REWATCH_FLOOR_S)
    watch_cmd = [
        "pr",
        "checks",
        *pr_args,
        "--watch",
        "--required",
        "--fail-fast",
        "--interval",
        str(args.interval),
    ]
    # Flushed: the un-captured `gh --watch` child writes straight to the terminal, so a
    # piped (block-buffered) stdout would otherwise print this preview *after* it.
    print(f"ci-wait: gh {' '.join(watch_cmd)}  (deadline {args.timeout_minutes:g} min)", flush=True)
    while True:
        try:
            # Output is deliberately NOT captured — `--watch` renders live progress, and
            # passing it through untouched matches `scripts/gate.py`'s convention.
            subprocess.run(  # noqa: S603 - fixed argv, no shell, no untrusted input
                ["gh", *watch_cmd],  # noqa: S607 - `gh` intentionally resolved from PATH
                check=False,
                timeout=max(deadline - _monotonic(), 1.0),
            )
        except subprocess.TimeoutExpired:
            print(
                f"\nci-wait: deadline of {args.timeout_minutes:g} min expired "
                "while checks were running"
            )
            return EXIT_PENDING

        # `gh`'s own exit code is deliberately ignored: re-query and decide from the
        # authoritative JSON, so the verdict never depends on interpreting a watch exit.
        everything = _gh_checks(pr_args, required=False)
        required = reconcile_required(protected, _gh_checks(pr_args, required=True), everything)
        verdict, offenders = classify(required)
        if verdict != EXIT_PENDING:
            break
        # The watch returned with a required context still unsettled: it could not see
        # that context (not registered yet, or not flagged required). Watch again.
        if _monotonic() + pause >= deadline:
            break
        print(f"\nci-wait: {len(offenders)} required context(s) not settled - re-watching:")
        for check in offenders:
            print(f"    [{check.state}] {check.name}")
        _sleep(pause)

    required_names = {c.name for c in required}
    advisory = [c for c in everything if c.name not in required_names]
    print()
    _print_checks("required (final)", required)
    _print_checks("advisory (reported, never gating)", advisory)

    if verdict == EXIT_ERROR:
        # Unreachable while `protected` is non-empty (every protected context yields at
        # least a synthetic row); kept so an empty set can never fall through to green.
        print("ci-wait: no required checks found - is branch protection configured?")
        return EXIT_ERROR
    if verdict == EXIT_FAILED:
        _report_failures(offenders, args.tail)
        return EXIT_FAILED
    if verdict == EXIT_PENDING:
        print(f"ci-wait: deadline of {args.timeout_minutes:g} min reached; still pending:")
        for check in offenders:
            print(f"    [{check.state}] {check.name}")
        return EXIT_PENDING

    if args.no_rerun_scan:
        print(
            "ci-wait: rerun scan SKIPPED (--no-rerun-scan) - absorbed reruns and "
            "pre-drain stalls NOT ruled out"
        )
        return EXIT_GREEN

    jobs = distinct_job_checks(required)
    print(f"\nci-wait: scanning {len(jobs)} required job log(s) for absorbed reruns", flush=True)
    scans: list[JobScan] = []
    for check in jobs:
        scan = _scan_job(check, deadline=deadline, pause=pause)
        if scan.unfinished:
            print(
                f"ci-wait: deadline of {args.timeout_minutes:g} min reached before the logs "
                f"could be read: {scan.error} - absorbed reruns NOT ruled out"
            )
            return EXIT_PENDING
        scans.append(scan)

    broken = [s for s in scans if not s.ok]
    if broken:
        for scan in broken:
            print(f"ci-wait: could not read the log of {scan.name}: {scan.error}")
        print("ci-wait: rerun scan incomplete - refusing to report a clean green")
        return EXIT_ERROR

    stalled = _predrain_alarm(scans)
    tests = sorted({t for scan in scans for t in scan.tests})
    declared_total = sum(sum(scan.declared) for scan in scans)
    if not tests and declared_total == 0:
        print("ci-wait: no absorbed reruns found in any required job log")
        return EXIT_GREEN_WITH_RERUNS if stalled else EXIT_GREEN

    print(f"ci-wait: RERUN ALARM - {len(tests)} test(s) needed a retry")
    for nodeid, attempts in tests:
        print(f"    {nodeid} - {attempts} of 3 attempts failed")
    if declared_total != len(tests):
        print(
            f"ci-wait: NOTE - alarm lines declared {declared_total} test(s) but "
            f"{len(tests)} detail line(s) parsed; reporting both rather than guessing"
        )
    return EXIT_GREEN_WITH_RERUNS


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.ci_wait",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("pr", nargs="?", default=None, help="PR number (default: current branch)")
    parser.add_argument("--timeout-minutes", type=float, default=30.0, help="hard deadline")
    parser.add_argument("--interval", type=int, default=10, help="gh watch poll interval, seconds")
    parser.add_argument("--tail", type=int, default=60, help="failed-log tail lines to print")
    parser.add_argument(
        "--no-rerun-scan",
        action="store_true",
        help="skip the absorbed-rerun scan (saves round-trips; says so loudly)",
    )
    return parser.parse_args(argv)


def verdict_line(code: int) -> str:
    """The terminal line, ``ci-wait: <VERDICT> (exit N)``. `scripts/run_queue.py` parses it."""
    return f"ci-wait: {_VERDICT_LABELS.get(code, 'UNKNOWN')} (exit {code})"


def _console_safe_streams() -> None:
    """Item 79: a character the console cannot encode must not crash a report.

    UTF-8 with ``errors="replace"``, as `scripts/run_queue.py`'s `main` does, so a log
    redirected to a file keeps the character and `run_queue.py wait-ci` (which reads the
    log as UTF-8) reads it back. A stream with no `reconfigure` is left alone.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def main(argv: Sequence[str] | None = None) -> int:
    """Wait for a PR's required checks and report a single, never-silent verdict."""
    _console_safe_streams()
    args = _parse_args(argv)
    code = EXIT_ERROR
    try:
        code = _run(args)
    except FileNotFoundError:
        print("ci-wait: `gh` not found on PATH - install the GitHub CLI", file=sys.stderr)
        code = EXIT_ERROR
    except KeyboardInterrupt:
        print("\nci-wait: interrupted", file=sys.stderr)
        code = EXIT_ERROR
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"ci-wait: {type(exc).__name__}: {exc}", file=sys.stderr)
        code = EXIT_ERROR
    finally:
        # The one guarantee this module makes: exactly one terminal line, always.
        # Silence is the defect being fixed, so it is made structurally impossible.
        print(verdict_line(code))
    return code


if __name__ == "__main__":
    sys.exit(main())
