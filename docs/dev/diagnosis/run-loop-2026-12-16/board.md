# Run loop-2026-12-16, unit board

Branch `docs/board-reduction-options`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-16.md`.

## What was done

The board-reduction options report, `docs/dev/diagnosis/board-reduction-options-2026-12-16.md`, commit `48a22778`.
One recommendation for each of the 23 `open` files (20 items, epics 19, 36 and 180), with evidence and what the
change needs. **No item's status was changed** (owner: "Options report only (Recommended)").

- If every recommendation were taken: close 4 (7, 36, 105, 205), watching 1 (19), deferred 1 (50), blocked 10
  (owner decisions already written as options), and open drops to 7. Without the `blocked` reclassification, 17.
  The report puts that reclassification to the owner as a choice, with its risk.
- **Brief vs. tree:** the brief asked to propose closing item 34; item 34 was already `closed` on 2026-12-14
  (`docs/dev/work/items/0034-corpus-blueprints-get-client-unpatched-in-ux-harness.md:6-11`). Not a stop: it rules
  out nothing, and it makes epic 36 closable now.
- Found while reading: item 105's PR #264 merged on 2026-12-14 though the item says "Open PR"; item 171's count is
  19 Dependabot PRs, not 16; item 217's alert count is 311 open, 48 high, not 276 / 46. Reported, not edited.

## Gate

Full gate on `48a22778` (the unit is pushed, so `gated`). Free memory at the gate's start: 3.28 GB (the gate's own
preflight; 3.34 GB read just before). The entry file was moved out of the tree during the gate so the tree was clean.

```
gate: 3.28 GB free (floor 1.00 GB) -- proceeding.
All checks passed!
================ 5289 passed, 11 skipped in 452.14s (0:07:32) =================
============== 221 passed, 5300 deselected in 524.16s (0:08:44) ===============
work_items: OK (234 files)
gate: all steps passed.
gate --result: PASSED on this tree -- exit 0, failed step None, finished 2026-12-16T01:29:14-0800, HEAD 48a2277
```

The UX tier's pre-drain report: 2 stalls, both in tests that stall on purpose
(`test_diagnostic_p1_stalled_live_preview_iframe_vs_compose_reload_networkidle`,
`test_predrain_stall_is_bounded_and_swallowed`).

## Stops and refusals

None. One item-87 witness pause on the first Write, re-run as the orientation says.

## Not seen

- The `watching`, `blocked` and `deferred` sections were not reviewed.
- Item 105's and item 205's proposed `verified_by` tests were named from their files, not run alone, and not
  checked to fail without the fix.
- The four other branches of this run are not on `main`, so the item files read here do not show them; the queue was
  cited instead.
