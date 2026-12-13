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

## Falsified

(none yet)

## Inferred

- **I-1.** A stall record from CI will stay unreadable while the test passes, unless the
  record is written somewhere a passing run keeps (the `[ux]` terminal summary, or a file the
  job uploads). Read from how pytest treats captured output; not tried.
