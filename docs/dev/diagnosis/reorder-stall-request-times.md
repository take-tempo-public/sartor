# Item 30: request times at a pre-drain stall (`test/reorder-stall-request-times`)

> **Purpose:** the evidence record of one capture campaign on item 30's bounded `networkidle`
> stall: what the PR #260 CI log holds, what the widened instrument prints, and what order the
> requests, frame events and reaches take at each captured stall. Evidence only. No fix is
> built on this branch (owner, question dialog, 2026-12-13: "Report only (Recommended)").
> **Audience:** `dev` — whoever designs item 30's fix.
> **Authoritative for:** the observations below, as of the dates on them. Earlier records:
> [`reorder-stall-capture.md`](reorder-stall-capture.md),
> [`reorder-networkidle-empty-census.md`](reorder-networkidle-empty-census.md),
> [`reorder-networkidle-bound.md`](reorder-networkidle-bound.md).

## Observed

- **O-1. The PR #260 CI log holds no stall record, only the summary lines.** Read on
  2026-12-13 with `gh run view 49120841493 --job 151101568405 --log` (the job
  `UX / a11y / PDF (Playwright, py3.12)`, 1,245 lines). The only lines that mention a stall:

  ```
  [ux] networkidle pre-drain: 5 stall(s) in 115 reach(es), 53.4 s waiting
    tests/ux/regression/test_20260604_bullet_drag_reorder.py::test_keyboard_reorder_persists_and_reset_reverts (call) - stalled 5.0 s
    tests/ux/regression/test_20260604_bullet_drag_reorder.py::test_keyboard_reorder_persists_and_reset_reverts (call) - stalled 5.0 s
    tests/ux/regression/test_20260604_bullet_drag_reorder.py::test_keyboard_reorder_persists_and_reset_reverts (call) - stalled 5.0 s
    tests/ux/regression/test_20260604_bullet_drag_reorder.py::test_diagnostic_p1_stalled_live_preview_iframe_vs_compose_reload_networkidle (call) - stalled 5.0 s
    tests/ux/regression/test_20261015_compose_predrain_bounded.py::test_predrain_stall_is_bounded_and_swallowed (call) - stalled 5.0 s
  ```

  A search of the log for `still_pending`, `awaiting_body` and `NOT_REACHED` finds nothing.
  The test passed, and pytest prints a passing test's captured output nowhere, so the
  `[settle-instrument]` dump that the test printed at each stall is not in the log.
- **O-2. That run uploaded no artifact.** `gh api repos/{owner}/{repo}/actions/runs/49120841493/artifacts`
  returned a count of `0`.

**What O-1 and O-2 mean, and no more:** whether the three CI stalls of 2026-12-13 have the shape
of the 2026-12-12 local capture cannot be learned from anything that run kept. The three stalls
are in one test invocation (one node id, `(call)` phase, three lines).

- **O-3. The instrument now prints every request's times and stamps reaches on the frame
  timeline's clock** (`tests/ux/regression/test_20260604_bullet_drag_reorder.py`,
  `_NetworkCensus.request_timeline` and `now_s`; commit `7dc5b290`). One clean run, read with a
  scratch script from the run's `KEYBOARD_REORDER_SETTLE_LOG` (routes only; query strings and
  the host dropped), around the reach that follows `compose.reload()`:

  ```
  t_request t_headers t_finished  method type      route                           frame
  2.845     2.909     3.017       GET    fetch     /api/applications/1/preview     /
  2.909     2.971     3.008       GET    document  /api/applications/1/preview     (livePreviewFrame)
  2.954     3.017     3.017       GET    fetch     /api/applications/1/composition /
  2.972     2.997     2.997       GET    script    /static/vendor/paged.polyfill.js (livePreviewFrame)
  frame event: 2.971 navigated livePreviewFrame /api/applications/1/preview
  reach 7:  t_start 2.954, pre-drain 2.981 to 3.524 (0.543 s)
  reaches 8 to 10: pre-drain 0.006 to 0.007 s each
  ```

  In this run the last main-frame request (`composition`) finished at 3.017, after the
  preview frame navigated at 2.971.
- **O-4. Sixty local runs of the reorder test, no stall.** 2026-12-13, 10:20 to 10:36 local,
  one pytest process per run, one at a time, no gate running:
  `python -m pytest "tests/ux/regression/test_20260604_bullet_drag_reorder.py::test_keyboard_reorder_persists_and_reset_reverts" -m ux -q -n 0 -s`.
  All 60 exited 0 and each printed `0 stall(s) in 12 reach(es)`; run time 10.3 s to 25.5 s,
  median 17.0 s. The loop's cap was 5 stalled runs, 60 runs or 90 minutes; the run cap ended it.
  (2026-12-11: 1 stalled run in 30. 2026-12-12: 1 in 2. These are counts, not a rate.)
- **O-5. In all 720 reaches of those 60 clean runs, a main-frame request finished after the
  last preview-frame navigation.** Counted by a scratch script over the 60 settle logs: for
  each reach, the latest `t_finished_s` among requests whose frame is the top document against
  the latest `navigated` event of a named child frame, both at or before the pre-drain's end.
  `main request last`: 720. `child navigation last`: 0. The pre-drain took 0.3 s or more in 79
  reaches, all of them reach 1 (29 runs) or reach 7 (50 runs), the two that follow a page of
  requests; the longest was 1.008 s.
- **O-6. A stall record now reaches the run's terminal summary.** The instrument's dump is
  captured output, which pytest shows only for a failing test (O-1). The record is now also
  kept on `PREDRAIN.records` (`ui_pages/wizard_compose.py`) and printed by
  `tests/ux/conftest.py` after the report as one line, `[ux] stall-record <n>/<N>: {json}`.
  Checked end to end with a scratch plugin (not committed) that set the pre-drain bound to
  1 ms: `1 stall(s) in 12 reach(es)`, one `[ux] stall-record 1/1:` line of 12,533 characters
  holding `request_timeline`, `frame_timeline`, `frames` and the reach's three clock stamps;
  the test passed. `scripts/flake_rates.py` knows the line, so a session that prints it still
  reconciles (`tests/test_flake_rates.py::TestPredrainReport::test_a_stall_record_line_changes_nothing`),
  and `ci_wait.scan_predrain` reads the same with it as without
  (`tests/test_ci_wait.py::TestPredrainScan::test_a_stall_record_line_is_not_a_stall`).

- **O-7. The two other tests that stall on CI, 20 local runs each, no stall.** 2026-12-13,
  10:40 to 10:51 local, the same one-process loop, the tests as they are (no instrument):
  `tests/ux/regression/test_20260611_compose_order_no_recommendations.py::test_no_recommendations_order_persists_on_reload`,
  20 runs, each `0 stall(s) in 9 reach(es)`;
  `tests/ux/regression/test_20260611_compose_add_title.py::test_add_title_then_pin_persists`,
  20 runs, each `0 stall(s) in 15 reach(es)`. All 40 exited 0.

The per-run index of each loop (run, exit code, seconds, stalls, the report line) and the
output of the O-5 count are in [`reorder-stall-request-times/`](reorder-stall-request-times/).
The 60 settle logs themselves are not committed: they hold no stall, and each carries this
machine's temp path in its request URLs.

## Falsified

(none on this branch)

## Inferred

- **I-1. The order in O-5 is the opposite of the one stalled run on record, and that is all
  it is.** The 2026-12-12 capture ([`reorder-stall-capture.md`](reorder-stall-capture.md) O-9)
  showed, in the server's log at one-second resolution, the `composition` read between the two
  preview requests, and its last frame event was a commit of `livePreviewFrame`: a child-frame
  navigation with no main-frame request after it. Sixty clean runs show the other order every
  time. That fits the hypothesis in
  [`reorder-networkidle-empty-census.md`](reorder-networkidle-empty-census.md) I-8 (the main
  frame's idle timer is not re-armed by a child-frame commit until a later main-frame request).
  **It does not show it.** No stalled run has been read with the new instrument: one stalled
  run and sixty clean ones cannot say the order causes the stall, only that it has not yet been
  seen without one.
- **I-2. What would refute it:** a stall record whose `request_timeline` shows a main-frame
  request finishing after the last `navigated livePreviewFrame` event and before the stalled
  pre-drain began; or a clean reach with the child navigation last. Either is now readable from
  one record.

## Limits

- No stall was captured on this branch. O-3 to O-5 describe clean runs.
- Local only, Windows. The stalls on record since 2026-12-12 are from CI (Linux).
- O-5's "main frame" is "the request's frame URL is the top document"; a request with no frame
  is counted with neither side.
- The two other tests that stall on CI do not carry the instrument, so a stall in them still
  leaves only its count (see the count-only loops below).
- The forced stall in O-6 exercises the printing, not the mechanism: with a 1 ms bound the
  page is simply still loading.

## Proposed next step (for the owner; nothing here is built)

1. **Wait for the next CI stall and read its record.** It costs nothing: by the history on
   item 30 about one UX run in four stalls, and after this branch the record is in the job log
   (`gh run view <run> --job <ux job> --log`, the `[ux] stall-record` lines). One record
   settles I-2 either way.
2. **Only then choose a fix.** If the order repeats, the two candidates are a change to how
   the tests wait ([`reorder-networkidle-bound.md`](reorder-networkidle-bound.md) O-1, O-3 and
   O-4 record that the settle gate had already held when the unbounded wait timed out; I did
   not re-check that here) or a change to the page so the preview reload cannot land
   after the last main-frame request. The first is test-side; the second is product code.
   Neither is designed here.
3. **If it helps to have the record sooner,** give the two other stalling tests the same
   instrument. That is a test edit of the size of this branch's.
