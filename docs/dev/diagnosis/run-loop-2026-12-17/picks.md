# Run loop-2026-12-17, unit picks

Branch `chore/run-loop-2026-12-17`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-17.md`.

## What was done

The owner's picks from the scope sitting of 2026-12-16 (session `dba396da`): "Close 205 + file remainder", "19
watching, 50 deferred", and for item 205's test, "Write it, red first (Rec.)". Rows are from
`docs/dev/diagnosis/board-reduction-options-2026-12-16.md` (47, 49, 60).

1. **Item 205 closed.** No new test was written: one already fails without the wiring. The three tests in
   `tests/test_handle_strip.py::TestTheCallsReturnCleanText` call `analyzer.clarify`, `clarify_iteration` and
   `recommend_bullets`. A scratch script (outside the repo) replaced `analyzer._strip_clarify_reasoning` and
   `analyzer._strip_shown_handles` with identity functions, then ran the class with pytest. That removes the wiring
   at `analyzer.py:3273`, `:3411` and `:4421` without editing a production file:

   ```
   FAILED tests/test_handle_strip.py::TestTheCallsReturnCleanText::test_clarify_reasoning
   FAILED tests/test_handle_strip.py::TestTheCallsReturnCleanText::test_clarify_iteration_reasoning
   FAILED tests/test_handle_strip.py::TestTheCallsReturnCleanText::test_recommend_rationale
   ======================== 3 failed, 1 warning in 1.67s =========================
   ```

   Unpatched: `3 passed, 1 warning in 34.82s`. That class is the `verified_by`. No production edit, so no park.
2. **Item 235 filed** for the remainder: `decision_owner = "user"`, `deferred`, `blocked_on` the owner's approval of
   a paid before-and-after probe of a prompt change.
3. **Item 19 to `watching`.** Re-checked: the files with `epic = 19` are 27, 28, 29, 31 `closed`; 30, 57, 222
   `watching`. Its summary was rewritten to fit the 120-character cap (the first draft, 135, was refused by
   `work_items check`).
4. **Item 50 to `deferred`**, `blocked_on` the governance-extraction decision, which waits on item 97 (checked:
   `blocked`).
5. `python -m scripts.work_items board --write`; `work_items: OK (235 files)`. Board line: Open 22 to 19, Deferred 11
   to 13, Closed 129 to 130.

Before changing any status, `tests/` and `scripts/` were grepped for the three item ids and file names: no test pins
them.

## Gate

Free memory just before the gate: 3.68 GB. The fast gate runs after this entry is committed, so its result lines are
in the queue's card and `mark` event, not here (u177's card: an entry committed after the gate makes the result
stale).

## Stops and refusals

The item-87 witness paused the first Edit once, as designed. `work_items check` refused the first item-19 summary
(135 characters). No hook refusal otherwise.

## Not seen

- The handle rate after the strip, in eval or product use: not re-measured (it needs a paid run).
- The wiring tests patch `_parse_or_retry`, so the guard's retry path is not exercised by them.
