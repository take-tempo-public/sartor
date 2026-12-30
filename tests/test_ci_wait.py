"""Tests for `scripts/ci_wait.py`'s pure decision logic.

Most functions under test are pure — parsing, classification, log scanning — so this suite
needs no network, no `gh`, and no live PR. The one exception is
`TestRunVerdictAgainstProtection` (item 109), which drives `_run` end to end with the
network seam (`scripts.ci_wait._gh`) and the `--watch` subprocess replaced by scripted fakes.

Two of these tests are load-bearing rather than incidental:

* `TestScanRerunsAgainstRealLogText` uses **verbatim captured output** from PR #99's ux job
  (`92148736760`), the run whose `gh pr checks --required` bucket said `pass` while its log
  recorded two failed attempts. That case is the reason the module exists.
* `TestEmitterScannerContract` reads `tests/ux/conftest.py` as text and asserts the format
  strings it prints are the ones these regexes match — so the emitter and the scanner
  cannot drift apart silently. Same shape as the maintained-list + audit-test pattern in
  `tests/test_egress_allowlist.py` and `scripts/wiki_relevance.py`.
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from scripts import ci_wait
from scripts.ci_wait import (
    EXIT_ERROR,
    EXIT_FAILED,
    EXIT_GREEN,
    EXIT_PENDING,
    Check,
    classify,
    distinct_job_checks,
    parse_checks,
    parse_job_id,
    scan_reruns,
)

_REPO_ROOT = Path(__file__).resolve().parent.parent

_JOB_LINK = "https://github.com/take-tempo-public/sartor/actions/runs/30955903558/job/92148736760"
_BARE_RUN_LINK = "https://github.com/take-tempo-public/sartor/runs/92190739902"

# Verbatim from `gh run view --job 92148736760 --log` (PR #99, 2026-08-04). Tab-separated
# "<job name>\t<step>\t<timestamp> " prefix is exactly what `gh` emits — the scanner must
# match mid-line, which is the whole reason these samples are kept unedited.
_JOB = "UX / a11y / PDF (Playwright, py3.12)"
_NODEID = (
    "tests/ux/regression/test_20260708_busy_states_and_chip.py::"
    "test_scroll_spy_attributes_overlapping_refresh_corpus_calls"
)
_REAL_RERUN_LOG = (
    f"{_JOB}\tUNKNOWN STEP\t2026-08-04T22:23:00.8958304Z [ux] RERUN — "
    f"this attempt FAILED: {_NODEID}\n"
    f"{_JOB}\tUNKNOWN STEP\t2026-08-04T22:23:00.8987315Z RERUN [ 87%]\n"
    f"{_JOB}\tUNKNOWN STEP\t2026-08-04T22:23:32.8937172Z [ux] rerun-rate alarm: "
    f"1 test(s) needed a retry this run:\n"
    f"{_JOB}\tUNKNOWN STEP\t2026-08-04T22:23:32.8938235Z   {_NODEID} - 2 attempt(s) failed\n"
)

# A clean ux job's shape (PR #100, job 92190542690 — verified to contain zero markers).
_CLEAN_LOG = (
    f"{_JOB}\tUNKNOWN STEP\t2026-08-04T23:10:01.0000000Z 138 passed, 1 xfailed in 297.11s\n"
    f"{_JOB}\tUNKNOWN STEP\t2026-08-04T23:10:02.0000000Z Post job cleanup.\n"
)


def _check(name: str, bucket: str, link: str = _JOB_LINK) -> Check:
    return Check(name=name, state=bucket.upper(), bucket=bucket, link=link)


class TestParseLinks:
    def test_job_link_yields_the_job_id(self) -> None:
        assert parse_job_id(_JOB_LINK) == "92148736760"

    def test_bare_run_link_has_no_job_id(self) -> None:
        """CodeQL's roll-up check links to /runs/<id> with no /job/ segment.

        The wrapper must report "no job log available" for these rather than skip them
        silently, so `parse_job_id` returning None is the contract, not an oversight.
        """
        assert parse_job_id(_BARE_RUN_LINK) is None

    def test_empty_link_is_tolerated(self) -> None:
        assert parse_job_id("") is None


class TestParseChecks:
    def test_parses_rows(self) -> None:
        checks = parse_checks(
            '[{"name":"Lint","state":"SUCCESS","bucket":"pass","link":"' + _JOB_LINK + '"}]'
        )
        assert checks == [Check(name="Lint", state="SUCCESS", bucket="pass", link=_JOB_LINK)]

    def test_missing_fields_default_to_empty(self) -> None:
        assert parse_checks('[{"name":"X"}]') == [Check(name="X", state="", bucket="", link="")]

    def test_non_list_payload_raises(self) -> None:
        """An unparseable payload must surface, never degrade to an empty list.

        Degrading to `[]` is the PR #99 defect (`|| echo '[]'`) — it converts "I could not
        tell" into "nothing is wrong".
        """
        with pytest.raises(ValueError, match="expected a JSON list"):
            parse_checks('{"name":"X"}')


class TestDistinctJobChecks:
    def test_dedupes_by_job_not_run(self) -> None:
        """Two jobs of one run are two logs; one job registered twice is one."""
        base = "https://github.com/take-tempo-public/sartor/actions/runs"
        py311 = _check("py3.11", "pass", f"{base}/1/job/11")
        ux = _check("ux", "pass", f"{base}/1/job/14")
        codeql = _check("codeql-py", "pass", f"{base}/2/job/21")
        assert distinct_job_checks([py311, ux, codeql, codeql]) == [py311, ux, codeql]

    def test_checks_without_a_job_id_are_kept(self) -> None:
        """Dropping one would leave a required check unscanned under a green verdict."""
        bare = [_check(name, "pass", _BARE_RUN_LINK) for name in ("a", "b")]
        assert distinct_job_checks(bare) == bare


class TestClassify:
    def test_all_pass_is_green(self) -> None:
        verdict, offenders = classify([_check("a", "pass"), _check("b", "pass")])
        assert (verdict, offenders) == (EXIT_GREEN, [])

    def test_one_failure_is_failed(self) -> None:
        verdict, offenders = classify([_check("a", "pass"), _check("b", "fail")])
        assert verdict == EXIT_FAILED
        assert [c.name for c in offenders] == ["b"]

    def test_cancelled_is_failed(self) -> None:
        verdict, offenders = classify([_check("a", "cancel")])
        assert verdict == EXIT_FAILED
        assert [c.name for c in offenders] == ["a"]

    def test_pending_is_pending(self) -> None:
        verdict, offenders = classify([_check("a", "pass"), _check("b", "pending")])
        assert verdict == EXIT_PENDING
        assert [c.name for c in offenders] == ["b"]

    def test_failure_outranks_pending(self) -> None:
        """A red check must not be reported as merely 'still waiting'."""
        verdict, _ = classify([_check("a", "pending"), _check("b", "fail")])
        assert verdict == EXIT_FAILED

    def test_required_skipping_is_not_green(self) -> None:
        """Branch protection will not accept a skipped required context.

        Calling it green would hand the caller a merge that cannot actually happen.
        """
        verdict, offenders = classify([_check("a", "pass"), _check("b", "skipping")])
        assert verdict == EXIT_FAILED
        assert [c.name for c in offenders] == ["b"]

    def test_empty_required_set_is_an_error(self) -> None:
        assert classify([])[0] == EXIT_ERROR


class TestScanRerunsAgainstRealLogText:
    """The case that motivates the module: bucket `pass`, log says two attempts failed."""

    def test_finds_the_absorbed_rerun(self) -> None:
        declared, tests = scan_reruns(_REAL_RERUN_LOG)
        assert declared == [1]
        assert tests == [(_NODEID, 2)]

    def test_clean_log_scans_to_zero(self) -> None:
        """Negative control.

        Without this, a scanner that matched nothing at all would look identical to a
        clean result — the inert-instrument trap item 44's own probe hit before its
        control arm caught it.
        """
        assert scan_reruns(_CLEAN_LOG) == ([], [])

    def test_rerun_marker_line_alone_yields_no_detail_row(self) -> None:
        """The em-dash `[ux] RERUN` line contains `::` but is not a detail line.

        It is deliberately not the scan target — its em dash is an encoding hazard on this
        machine's cp1252 console.
        """
        only_marker = (
            f"{_JOB}\tUNKNOWN STEP\t2026-08-04T22:23:00Z [ux] RERUN — "
            f"this attempt FAILED: {_NODEID}\n"
        )
        assert scan_reruns(only_marker) == ([], [])

    def test_multiple_tests_are_sorted_and_deduped(self) -> None:
        log = (
            "x\t y\t z [ux] rerun-rate alarm: 2 test(s) needed a retry this run:\n"
            "x\t y\t z   pkg/b.py::test_b - 1 attempt(s) failed\n"
            "x\t y\t z   pkg/a.py::test_a - 2 attempt(s) failed\n"
            "x\t y\t z   pkg/a.py::test_a - 1 attempt(s) failed\n"
        )
        declared, tests = scan_reruns(log)
        assert declared == [2]
        assert tests == [("pkg/a.py::test_a", 2), ("pkg/b.py::test_b", 1)]


class TestEmitterScannerContract:
    """Drift guard: the scanner's regexes vs. the format strings `conftest.py` prints.

    `tests/ux/conftest.py` is read as **text** rather than imported — importing it would
    pull in `playwright.sync_api` at module scope, which this non-ux test must not require.
    """

    CONFTEST = _REPO_ROOT / "tests" / "ux" / "conftest.py"

    def test_emitter_still_prints_the_strings_the_scanner_matches(self) -> None:
        source = self.CONFTEST.read_text(encoding="utf-8")
        alarm = "[ux] rerun-rate alarm: {len(reruns)} test(s) needed a retry this run:"
        detail = "  {nodeid} - {failed} attempt(s) failed"
        assert alarm in source, "conftest's rerun-alarm summary line was reworded"
        assert detail in source, "conftest's rerun detail line was reworded"

    def test_rendering_the_emitters_literals_round_trips_through_the_scanner(self) -> None:
        """Substitute real values into conftest's own literals and scan the result."""
        source = self.CONFTEST.read_text(encoding="utf-8")
        alarm_literal = re.search(r"\[ux\] rerun-rate alarm: \{[^}]+\} test\(s\)[^\"']*", source)
        detail_literal = re.search(r"\{nodeid\} - \{failed\} attempt\(s\) failed", source)
        assert alarm_literal is not None and detail_literal is not None

        rendered = (
            f"job\tstep\tts {alarm_literal.group(0).replace('{len(reruns)}', '1')}\n"
            f"job\tstep\tts   "
            f"{detail_literal.group(0).replace('{nodeid}', _NODEID).replace('{failed}', '2')}\n"
        )
        declared, tests = scan_reruns(rendered)
        assert declared == [1]
        assert tests == [(_NODEID, 2)]


# --- item 109: the verdict against branch protection ------------------------------------
#
# PR #135 (head 865f714, 2026-09-22): `gh pr checks --required` listed only the four
# `Analyze` jobs because the CI workflow's jobs had not registered on the PR yet; `--watch`
# returned once those passed and `_run` reported GREEN with 4 of the 6 protected contexts
# still pending. The payloads below replay that shape. These tests drive the real `_run`
# with the two seams faked: `_gh` (every captured `gh` call) and `subprocess.run` (the
# un-captured `--watch`). Both are module attributes of `scripts.ci_wait`, so patching them
# there is effective — no function-local import rebinds them.

_ANALYZE = ("Analyze (javascript-typescript)", "Analyze (python)")
_LATE = (
    "Lint, type-check, test (py3.11)",
    "Lint, type-check, test (py3.12)",
    "Lint, type-check, test (py3.13)",
    "UX / a11y / PDF (Playwright, py3.12)",
)
# Verbatim context list from
# `gh api repos/take-tempo-public/sartor/branches/main/protection/required_status_checks`
# (read 2026-09-22): strict=true, these six.
_PROTECTED = _LATE + _ANALYZE
_CODEQL_LINK = "https://github.com/take-tempo-public/sartor/actions/runs/111/job/222"
_CI_LINK = "https://github.com/take-tempo-public/sartor/actions/runs/333/job/444"


def _rows(names: tuple[str, ...], bucket: str, link: str) -> list[dict[str, str]]:
    # PR #135's CodeQL run registered each Analyze job twice (push + pull_request).
    return [{"name": n, "state": bucket.upper(), "bucket": bucket, "link": link} for n in names]


class _FakeGh:
    """Scripted stand-in for `scripts.ci_wait._gh`, keyed on the subcommand."""

    def __init__(
        self,
        *,
        registered: list[dict[str, str]],
        required: list[dict[str, str]],
        protection: str | None,
        base: str = "main",
    ) -> None:
        self.registered = registered
        self.required = required
        self.protection = protection
        self.base = base
        self.calls: list[list[str]] = []

    def __call__(
        self, args: list[str], *, timeout: float | None = None
    ) -> subprocess.CompletedProcess[str]:
        self.calls.append(args)
        if args[:2] == ["pr", "checks"]:
            rows = self.required if "--required" in args else self.registered
            return subprocess.CompletedProcess(args, 0, json.dumps(rows), "")
        if args[:2] == ["pr", "view"]:
            return subprocess.CompletedProcess(args, 0, json.dumps({"baseRefName": self.base}), "")
        if args[:1] == ["api"]:
            if self.protection is None:
                return subprocess.CompletedProcess(args, 1, "", "HTTP 404: Branch not protected")
            return subprocess.CompletedProcess(args, 0, self.protection, "")
        if args[:2] == ["run", "view"]:
            return subprocess.CompletedProcess(args, 0, _CLEAN_LOG, "")
        raise AssertionError(f"unexpected gh call: {args}")


def _protection_payload(contexts: tuple[str, ...] = _PROTECTED) -> str:
    return json.dumps(
        {
            "strict": True,
            "contexts": list(contexts),
            "checks": [{"context": c, "app_id": 15368} for c in contexts],
        }
    )


class _Clock:
    """Fake monotonic clock; `sleep` advances it instead of waiting."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> _Clock:
    fake = _Clock()
    # `raising=False`: on the pre-fix module these seams do not exist yet, and the
    # reproduction must still run against it.
    monkeypatch.setattr(ci_wait, "_monotonic", fake.monotonic, raising=False)
    monkeypatch.setattr(ci_wait, "_sleep", fake.sleep, raising=False)
    return fake


def _install(monkeypatch: pytest.MonkeyPatch, fake: _FakeGh) -> list[list[str]]:
    watches: list[list[str]] = []

    def _watch(argv: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        watches.append(argv)
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(ci_wait, "_gh", fake)
    # The same module object `scripts.ci_wait` calls `subprocess.run` through.
    monkeypatch.setattr(subprocess, "run", _watch)
    return watches


def _pr135_before_registration() -> _FakeGh:
    analyze = _rows(_ANALYZE, "pass", _CODEQL_LINK) * 2
    return _FakeGh(
        registered=analyze + _rows(_LATE, "pending", _CI_LINK),
        required=analyze,
        protection=_protection_payload(),
    )


class TestRunVerdictAgainstProtection:
    """Item 109: "required" is branch protection's context list, not whatever registered."""

    def test_pr135_shape_is_not_green(self, monkeypatch: pytest.MonkeyPatch, clock: _Clock) -> None:
        """The reproduction (xfail on the pre-fix commit): never GREEN, pending at deadline."""
        watches = _install(monkeypatch, _pr135_before_registration())
        code = ci_wait._run(ci_wait._parse_args(["135", "--timeout-minutes", "5"]))
        assert code != EXIT_GREEN, (
            "ci_wait reported GREEN while 4 protected contexts were pending (item 109)"
        )
        assert code == EXIT_PENDING
        # Bounded re-watch: a floor-length pause between watches, never past the deadline.
        assert clock.sleeps and all(s >= ci_wait._REWATCH_FLOOR_S for s in clock.sleeps)
        assert len(watches) == len(clock.sleeps) + 1
        assert clock.now < 5 * 60

    def test_rewatches_until_late_checks_register_then_green(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock
    ) -> None:
        fake = _pr135_before_registration()
        watches = _install(monkeypatch, fake)
        all_pass = _rows(_ANALYZE, "pass", _CODEQL_LINK) + _rows(_LATE, "pass", _CI_LINK)

        def _register(_: float) -> None:
            fake.registered = fake.required = all_pass

        monkeypatch.setattr(ci_wait, "_sleep", _register)
        code = ci_wait._run(ci_wait._parse_args(["135"]))
        assert code == EXIT_GREEN
        assert len(watches) == 2

    def test_nothing_registered_yet_is_pending_not_error(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock
    ) -> None:
        """`gh`'s "no checks reported" (empty stdout) is a state, and it is not green."""
        fake = _FakeGh(registered=[], required=[], protection=_protection_payload())

        def _no_checks(args: list[str], *, timeout: float | None = None) -> object:
            if args[:2] == ["pr", "checks"]:
                return subprocess.CompletedProcess(
                    args, 1, "", "no checks reported on the 'fix/x' branch"
                )
            return fake(args, timeout=timeout)

        _install(monkeypatch, fake)
        monkeypatch.setattr(ci_wait, "_gh", _no_checks)
        assert ci_wait._run(ci_wait._parse_args(["135", "--timeout-minutes", "2"])) == (
            EXIT_PENDING
        )

    def test_protected_failure_not_flagged_required_by_gh_is_failed(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock
    ) -> None:
        analyze = _rows(_ANALYZE, "pass", _CODEQL_LINK)
        fake = _FakeGh(
            registered=analyze
            + _rows(_LATE[:1], "fail", _CI_LINK)
            + _rows(_LATE[1:], "pass", _CI_LINK),
            required=analyze,
            protection=_protection_payload(),
        )
        _install(monkeypatch, fake)
        assert ci_wait._run(ci_wait._parse_args(["135"])) == EXIT_FAILED

    def test_unreadable_protection_is_an_error_before_any_watch(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock
    ) -> None:
        """Unknown required set: exit 2, never a verdict, and no watch is started."""
        fake = _FakeGh(registered=[], required=[], protection=None)
        watches = _install(monkeypatch, fake)
        assert ci_wait.main(["135"]) == EXIT_ERROR
        assert watches == []


class TestParseProtectedContexts:
    def test_real_payload_yields_the_six_contexts(self) -> None:
        assert ci_wait.parse_protected_contexts(_protection_payload()) == frozenset(_PROTECTED)

    def test_contexts_and_checks_are_unioned(self) -> None:
        payload = json.dumps({"contexts": ["a"], "checks": [{"context": "b", "app_id": 1}]})
        assert ci_wait.parse_protected_contexts(payload) == frozenset({"a", "b"})

    def test_no_contexts_raises(self) -> None:
        """ "Nothing required" must never become "green"."""
        with pytest.raises(ValueError, match="no required status checks"):
            ci_wait.parse_protected_contexts('{"strict": true, "contexts": [], "checks": []}')

    def test_non_object_raises(self) -> None:
        with pytest.raises(ValueError, match="expected a JSON object"):
            ci_wait.parse_protected_contexts("[]")


class TestReconcileRequired:
    PROTECTED = frozenset({"a", "b"})

    def test_all_present(self) -> None:
        rows = [_check("a", "pass"), _check("b", "pending"), _check("x", "fail")]
        required = ci_wait.reconcile_required(self.PROTECTED, [], rows)
        assert [c.name for c in required] == ["a", "b"]

    def test_missing_context_becomes_a_pending_row(self) -> None:
        required = ci_wait.reconcile_required(self.PROTECTED, [], [_check("a", "pass")])
        assert required[-1] == Check(
            name="b", state=ci_wait.NOT_REGISTERED, bucket="pending", link=""
        )
        assert classify(required)[0] == EXIT_PENDING

    def test_gh_required_outside_protection_is_kept(self) -> None:
        """A ruleset-required check protection does not list still gates: widen, never narrow."""
        extra = _check("ruleset-check", "fail")
        rows = [_check("a", "pass"), _check("b", "pass"), extra]
        required = ci_wait.reconcile_required(self.PROTECTED, [extra], rows)
        assert extra in required
        assert classify(required)[0] == EXIT_FAILED

    def test_duplicate_names_all_count(self) -> None:
        rows = [_check("a", "pass"), _check("a", "fail"), _check("b", "pass")]
        required = ci_wait.reconcile_required(self.PROTECTED, [], rows)
        assert classify(required)[0] == EXIT_FAILED


# Verbatim from `gh run view 48868384694 --log` (main at b452c226, 2026-12-11).
_P1 = (
    "tests/ux/regression/test_20260604_bullet_drag_reorder.py::"
    "test_diagnostic_p1_stalled_live_preview_iframe_vs_compose_reload_networkidle"
)
_GUARD = (
    "tests/ux/regression/test_20261015_compose_predrain_bounded.py::"
    "test_predrain_stall_is_bounded_and_swallowed"
)
_REORDER = (
    "tests/ux/regression/test_20260604_bullet_drag_reorder.py::"
    "test_keyboard_reorder_persists_and_reset_reverts"
)
_REAL_PREDRAIN_LOG = (
    f"{_JOB}\tUNKNOWN STEP\t2026-12-11T20:30:04.6685923Z "
    "[ux] networkidle pre-drain: 2 stall(s) in 115 reach(es), 39.9 s waiting\n"
    f"{_JOB}\tUNKNOWN STEP\t2026-12-11T20:30:04.6687528Z   {_P1} (call) - stalled 5.0 s\n"
    f"{_JOB}\tUNKNOWN STEP\t2026-12-11T20:30:04.6689442Z   {_GUARD} (call) - stalled 5.0 s\n"
)


def _scan(log: str) -> ci_wait.JobScan:
    return ci_wait.JobScan(name="ux", ok=True, predrain=ci_wait.scan_predrain(log))


class TestPredrainScan:
    """Item 30: a bounded pre-drain stall fails no attempt, so only this report shows it."""

    def test_reads_the_real_report(self) -> None:
        scan = ci_wait.scan_predrain(_REAL_PREDRAIN_LOG)
        assert (scan.lines, scan.declared_stalls, scan.reaches, scan.waited_s) == (1, 2, 115, 39.9)
        assert scan.stalls == ((_P1, 5.0), (_GUARD, 5.0))
        assert scan.unintended == ()
        assert scan.consistent

    def test_a_stall_record_line_is_not_a_stall(self) -> None:
        """The whole-record line printed after the report (item 30,
        docs/dev/diagnosis/reorder-stall-request-times.md) names a test and holds times,
        and must add no stall of its own."""
        record = (
            f"{_JOB}\tUNKNOWN STEP\t2026-12-13T20:30:04.6690000Z [ux] stall-record 1/1: "
            f'{{"test":"{_P1} (call)","reach":9,"networkidle_s":5.004,'
            '"networkidle_timed_out":true}\n'
        )
        assert ci_wait.scan_predrain(_REAL_PREDRAIN_LOG + record) == ci_wait.scan_predrain(
            _REAL_PREDRAIN_LOG
        )

    def test_a_log_without_the_report_is_not_measured(self) -> None:
        scan = ci_wait.scan_predrain(_CLEAN_LOG)
        assert scan.lines == 0
        assert scan.stalls == ()

    def test_the_rerun_alarm_detail_line_is_not_a_stall(self) -> None:
        assert ci_wait.scan_predrain(_REAL_RERUN_LOG).stalls == ()

    def test_two_deliberate_stalls_raise_no_alarm(self, capsys: pytest.CaptureFixture[str]) -> None:
        assert ci_wait._predrain_alarm([_scan(_REAL_PREDRAIN_LOG)]) is False
        out = capsys.readouterr().out
        assert "2 stall(s) in 115 reach(es) over 1 ux session(s); 2 deliberate, 0 unintended" in out
        assert "ALARM" not in out

    def test_a_stall_in_the_reorder_test_is_an_alarm(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        log = _REAL_PREDRAIN_LOG.replace("2 stall(s)", "3 stall(s)") + (
            f"{_JOB}\tUNKNOWN STEP\t2026-12-11T20:30:04.6690000Z   {_REORDER} (call) - stalled 5.0 s\n"
        )
        assert ci_wait._predrain_alarm([_scan(log)]) is True
        out = capsys.readouterr().out
        assert "PRE-DRAIN STALL ALARM - 1 unintended stall(s)" in out
        assert f"{_REORDER} - stalled 5 s" in out

    def test_a_stall_the_detail_lines_do_not_name_is_an_alarm(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """`<unknown test> - stalled` names no test, so that stall cannot be called deliberate."""
        log = _REAL_PREDRAIN_LOG.replace("2 stall(s)", "3 stall(s)") + (
            f"{_JOB}\tUNKNOWN STEP\t2026-12-11T20:30:04.6690000Z   <unknown test> - stalled 5.0 s\n"
        )
        assert ci_wait._predrain_alarm([_scan(log)]) is True
        assert "declares 3 stall(s) but 2 detail line(s) parsed" in capsys.readouterr().out

    def test_no_report_anywhere_is_said_and_is_not_an_alarm(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert ci_wait._predrain_alarm([_scan(_CLEAN_LOG)]) is False
        assert "stalls NOT measured" in capsys.readouterr().out

    def test_run_exits_3_on_an_unintended_stall_with_every_check_green(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock, capsys: pytest.CaptureFixture[str]
    ) -> None:
        stalled = _REAL_PREDRAIN_LOG.replace("2 stall(s)", "3 stall(s)") + (
            f"{_JOB}\tUNKNOWN STEP\t2026-12-11T20:30:04.6690000Z   {_REORDER} (call) - stalled 5.0 s\n"
        )
        rows = _rows(_ANALYZE, "pass", _CODEQL_LINK) * 2 + _rows(_LATE, "pass", _CI_LINK)
        fake = _FakeGh(registered=rows, required=rows, protection=_protection_payload())

        def _gh(
            args: list[str], *, timeout: float | None = None
        ) -> subprocess.CompletedProcess[str]:
            if args[:2] == ["run", "view"]:
                return subprocess.CompletedProcess(args, 0, stalled, "")
            return fake(args, timeout=timeout)

        _install(monkeypatch, fake)
        monkeypatch.setattr(ci_wait, "_gh", _gh)
        assert ci_wait._run(ci_wait._parse_args(["135"])) == ci_wait.EXIT_GREEN_WITH_RERUNS
        assert "PRE-DRAIN STALL ALARM" in capsys.readouterr().out


# --------------------------------------------------------------------------- item 79
# A passing fault in `gh` (a TLS error, an empty answer) and a character the Windows console
# cannot encode each ended a wait with exit 2 while the verdict was already knowable.

# Verbatim from item 79's fault 2 (the stderr of the failed `gh pr checks` read).
_TLS_FAULT = (
    'Post "https://api.github.com/graphql": tls: failed to verify certificate: '
    "x509: certificate signed by unknown authority"
)


class _FlakyGh:
    """Wrap a `_FakeGh`: the first `faults[prefix]` calls matching `prefix` fail the way
    `gh` does on a dropped connection (exit 1, no stdout, the TLS line on stderr)."""

    def __init__(self, inner: _FakeGh, faults: dict[tuple[str, ...], int]) -> None:
        self.inner = inner
        self.faults = dict(faults)
        self.calls: list[list[str]] = []

    def __call__(
        self, args: list[str], *, timeout: float | None = None
    ) -> subprocess.CompletedProcess[str]:
        self.calls.append(args)
        for prefix, left in self.faults.items():
            if tuple(args[: len(prefix)]) == prefix and left > 0:
                self.faults[prefix] = left - 1
                return subprocess.CompletedProcess(args, 1, "", _TLS_FAULT)
        return self.inner(args, timeout=timeout)


def _all_green(base: str = "main") -> _FakeGh:
    rows = _rows(_ANALYZE, "pass", _CODEQL_LINK) * 2 + _rows(_LATE, "pass", _CI_LINK)
    return _FakeGh(registered=rows, required=rows, protection=_protection_payload(), base=base)


class TestGhReadRetries:
    """Item 79, fault 2: a failed or empty `gh` read is retried, a bounded number of times."""

    @pytest.mark.parametrize(
        "prefix",
        [("pr", "checks"), ("pr", "view"), ("api",), ("run", "view")],
        ids=["checks", "base", "protection", "run-log"],
    )
    def test_one_passing_fault_does_not_end_the_wait(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock, prefix: tuple[str, ...]
    ) -> None:
        # Two faults on `pr checks`: `_announce` swallows its own read's fault, so the
        # second one is the one that reaches the post-watch read.
        flaky = _FlakyGh(_all_green(), {prefix: 2 if prefix == ("pr", "checks") else 1})
        _install(monkeypatch, flaky.inner)
        monkeypatch.setattr(ci_wait, "_gh", flaky)
        assert ci_wait.main(["135"]) == EXIT_GREEN

    def test_a_fault_that_persists_is_still_an_error_after_the_bound(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock
    ) -> None:
        flaky = _FlakyGh(_all_green(), {("api",): 1000})
        watches = _install(monkeypatch, flaky.inner)
        monkeypatch.setattr(ci_wait, "_gh", flaky)
        assert ci_wait.main(["135"]) == EXIT_ERROR
        assert watches == []
        attempts = getattr(ci_wait, "_GH_READ_ATTEMPTS", 1)
        assert attempts > 1
        assert sum(1 for c in flaky.calls if c[:1] == ["api"]) == attempts
        # The retries pause through the clock seam, never a real wait.
        assert len(clock.sleeps) == attempts - 1

    def test_gh_saying_no_checks_yet_is_a_state_and_is_not_retried(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock
    ) -> None:
        calls: list[list[str]] = []

        def _no_checks(args: list[str], *, timeout: float | None = None) -> object:
            calls.append(args)
            return subprocess.CompletedProcess(args, 1, "", "no checks reported on the 'x' branch")

        monkeypatch.setattr(ci_wait, "_gh", _no_checks)
        assert ci_wait._gh_checks(["135"], required=False) == []
        assert len(calls) == 1
        assert clock.sleeps == []


class TestConsoleSafePrints:
    """Item 79, fault 1: `UnicodeEncodeError: 'charmap' codec can't encode character 'β'`
    while printing a failing check's log tail turned exit 1 into exit 2."""

    def test_a_log_tail_the_console_cannot_encode_still_reports_the_failure(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock
    ) -> None:
        # A cp1252 console with strict errors: what Windows gives a redirected stdout.
        out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")
        err = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")
        monkeypatch.setattr(sys, "stdout", out)
        monkeypatch.setattr(sys, "stderr", err)
        rows = _rows(_ANALYZE, "pass", _CODEQL_LINK) + _rows(_LATE, "fail", _CI_LINK)
        fake = _FakeGh(registered=rows, required=rows, protection=_protection_payload())

        def _gh(
            args: list[str], *, timeout: float | None = None
        ) -> subprocess.CompletedProcess[str]:
            if "--log-failed" in args:
                return subprocess.CompletedProcess(args, 0, "FAILED test_\u03b2 \u2192 boom\n", "")
            return fake(args, timeout=timeout)

        _install(monkeypatch, fake)
        monkeypatch.setattr(ci_wait, "_gh", _gh)
        code = ci_wait.main(["135"])
        out.flush()
        text = out.buffer.getvalue().decode(out.encoding, errors="replace")
        assert code == EXIT_FAILED, text
        assert "boom" in text
        assert text.rstrip().splitlines()[-1] == (
            "ci-wait: NOT GREEN - required check failed (exit 1)"
        )


# --------------------------------------------------------------------------- item 224
# `.github/workflows/ci.yml` runs on pull requests to `main` only, so a PR stacked on another
# branch gets no required checks, and `ci_wait` ended in a bare exit 2.

_BASE_NOT_MAIN = getattr(ci_wait, "EXIT_BASE_NOT_MAIN", 4)


class TestNonMainBase:
    def test_a_stacked_pr_is_named_in_one_line_with_its_own_exit(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock, capsys: pytest.CaptureFixture[str]
    ) -> None:
        fake = _all_green(base="feat/unattended-run-method")
        watches = _install(monkeypatch, fake)
        code = ci_wait.main(["270"])
        out = capsys.readouterr().out
        assert code == _BASE_NOT_MAIN, out
        assert code not in (EXIT_GREEN, EXIT_FAILED, EXIT_ERROR, EXIT_PENDING, 3)
        # No watch and no protection read: nothing will report on this PR.
        assert watches == []
        assert not any(c[:1] == ["api"] for c in fake.calls)
        named = [line for line in out.splitlines() if "'feat/unattended-run-method'" in line]
        assert len(named) == 1, out
        assert "'main'" in named[0] and "PR #270" in named[0]
        assert out.splitlines()[-1] == f"ci-wait: NOT GREEN - base is not main (exit {code})"

    def test_the_new_exit_is_documented_in_the_docstring(self) -> None:
        assert re.search(rf"^\s+{_BASE_NOT_MAIN}\s+.*base", ci_wait.__doc__ or "", re.MULTILINE)

    def test_the_base_ci_wait_expects_is_the_one_the_workflow_runs_on(self) -> None:
        """Drift guard: if `ci.yml`'s pull_request filter changes, `CI_BASE` must too."""
        workflow = yaml.safe_load(
            (_REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        )
        triggers = workflow.get("on", workflow.get(True))  # YAML 1.1 reads `on:` as True
        assert triggers["pull_request"]["branches"] == [getattr(ci_wait, "CI_BASE", None)]


# --------------------------------------------------------------------------- item 261
# A cancelled advisory job that never got a runner has no log, and `gh run view <run> --log`
# refuses the whole run for it, so a pull request with every required check green ended in
# exit 2 for good.

_RUN_261 = "52340550858"
# The jobs of CI run 52340550858 (PR #310), read 2026-12-28 with
# `gh run view 52340550858 --json jobs`: (job id, conclusion, name).
_JOBS_261 = (
    ("161882477755", "success", "UX / a11y / PDF (Playwright, py3.12)"),
    ("161882477921", "success", "Starter: Linux"),
    ("161882477956", "success", "Container image: build, start, PDF, data"),
    ("161882478066", "success", "Lint, type-check, test (py3.13)"),
    ("161882478178", "success", "Wheel build + install smoke"),
    ("161882478205", "success", "Starter: Windows"),
    ("161882478221", "failure", "pip-audit (advisory, non-blocking)"),
    ("161882478540", "success", "Lint, type-check, test (py3.12)"),
    ("161882478644", "cancelled", "Starter: macOS"),
    ("161882494119", "success", "Lint, type-check, test (py3.11)"),
    ("161884883971", "skipped", "Smoke eval (synthetic, label-gated)"),
)
_UX_JOB = "161882477755"
_NO_LOG_JOB = "161882478644"
_BUCKET = {"success": "pass", "failure": "fail", "cancelled": "cancel", "skipped": "skipping"}
_PROTECTED_261 = (*_PROTECTED, "Container image: build, start, PDF, data")


class _Pr310Gh(_FakeGh):
    """PR #310's checks, with `gh run view --log` answering as gh 2.96.0 does.

    A whole-run read fails when any job of the run has no log; `--job` reads one job. Both
    refuse while any job of the run is unfinished (`pkg/cmd/run/view/view.go`, `runView`).
    """

    def __init__(self) -> None:
        base = f"https://github.com/take-tempo-public/sartor/actions/runs/{_RUN_261}/job"
        rows = [
            {"name": n, "state": c.upper(), "bucket": _BUCKET[c], "link": f"{base}/{j}"}
            for j, c, n in _JOBS_261
        ] + _rows(_ANALYZE, "pass", _CODEQL_LINK)
        super().__init__(
            registered=rows,
            required=[r for r in rows if r["name"] in _PROTECTED_261],
            protection=_protection_payload(_PROTECTED_261),
        )
        self.no_log = {_NO_LOG_JOB}
        self.logs: dict[str, str] = {}
        self.run_in_progress = False

    def __call__(
        self, args: list[str], *, timeout: float | None = None
    ) -> subprocess.CompletedProcess[str]:
        if args[:2] != ["run", "view"]:
            return super().__call__(args, timeout=timeout)
        self.calls.append(args)
        if self.run_in_progress:
            reason = (
                f"run {_RUN_261} is still in progress; logs will be available when it is complete"
            )
            return subprocess.CompletedProcess(args, 1, "", reason)
        wanted = [args[args.index("--job") + 1]] if "--job" in args else [j[0] for j in _JOBS_261]
        for job in wanted:
            if job in self.no_log:
                return subprocess.CompletedProcess(args, 1, "", f"log not found: {job}")
        log = "".join(self.logs.get(job, _CLEAN_LOG) for job in wanted)
        return subprocess.CompletedProcess(args, 0, log, "")

    def job_reads(self) -> list[str]:
        return [c[c.index("--job") + 1] for c in self.calls if "--job" in c]


class TestRerunScanReadsJobByJob:
    """Item 261: only a required job's missing log may stop a green verdict."""

    def test_an_advisory_job_with_no_log_does_not_block_green(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock
    ) -> None:
        fake = _Pr310Gh()
        _install(monkeypatch, fake)
        assert ci_wait.main(["310"]) == EXIT_GREEN
        required = {j for j, _, n in _JOBS_261 if n in _PROTECTED_261} | {"222"}
        # Each required job once (the two Analyze rows share a link here), nothing else.
        assert sorted(fake.job_reads()) == sorted(required)

    def test_a_required_job_with_no_log_still_refuses(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock, capsys: pytest.CaptureFixture[str]
    ) -> None:
        fake = _Pr310Gh()
        fake.no_log = {_UX_JOB}
        _install(monkeypatch, fake)
        assert ci_wait.main(["310"]) == EXIT_ERROR
        out = capsys.readouterr().out
        assert f"log not found: {_UX_JOB}" in out
        assert "refusing to report a clean green" in out

    def test_a_required_check_with_no_job_id_refuses_and_is_named(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock, capsys: pytest.CaptureFixture[str]
    ) -> None:
        fake = _Pr310Gh()
        fake.no_log = set()
        for row in fake.registered:
            if row["name"] == "Analyze (python)":
                row["link"] = _BARE_RUN_LINK
        _install(monkeypatch, fake)
        assert ci_wait.main(["310"]) == EXIT_ERROR
        assert re.search(r"Analyze \(python\).*no job id", capsys.readouterr().out)

    @pytest.mark.parametrize(
        ("log", "said"),
        [
            (_REAL_RERUN_LOG, "RERUN ALARM"),
            (
                _REAL_PREDRAIN_LOG.replace("2 stall(s)", "3 stall(s)")
                + f"{_JOB}\tUNKNOWN STEP\t2026-12-11T20:30:04.6690000Z   "
                f"{_REORDER} (call) - stalled 5.0 s\n",
                "PRE-DRAIN STALL ALARM",
            ),
        ],
        ids=["rerun", "pre-drain-stall"],
    )
    def test_the_ux_jobs_own_log_is_still_read(
        self,
        monkeypatch: pytest.MonkeyPatch,
        clock: _Clock,
        capsys: pytest.CaptureFixture[str],
        log: str,
        said: str,
    ) -> None:
        fake = _Pr310Gh()
        fake.logs = {_UX_JOB: log}
        _install(monkeypatch, fake)
        assert ci_wait.main(["310"]) == ci_wait.EXIT_GREEN_WITH_RERUNS
        assert said in capsys.readouterr().out


class TestScanWaitsForAnUnfinishedRun:
    """Item 261, second half: `gh` serves no job's log until the whole run has finished, so
    an advisory job still queued is a wait, not a failed read."""

    def test_it_waits_past_the_read_retries_then_reports_green(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock, capsys: pytest.CaptureFixture[str]
    ) -> None:
        fake = _Pr310Gh()
        fake.run_in_progress = True
        _install(monkeypatch, fake)

        def _sleep(seconds: float) -> None:
            clock.sleep(seconds)
            fake.run_in_progress = clock.now < 600

        monkeypatch.setattr(ci_wait, "_sleep", _sleep)
        assert ci_wait.main(["310"]) == EXIT_GREEN
        assert all(s >= ci_wait._REWATCH_FLOOR_S for s in clock.sleeps)
        assert "still in progress" in capsys.readouterr().out

    def test_a_run_unfinished_at_the_deadline_is_pending_never_green(
        self, monkeypatch: pytest.MonkeyPatch, clock: _Clock
    ) -> None:
        fake = _Pr310Gh()
        fake.run_in_progress = True
        _install(monkeypatch, fake)
        assert ci_wait.main(["310", "--timeout-minutes", "5"]) == EXIT_PENDING
        assert clock.sleeps and clock.now < 5 * 60
