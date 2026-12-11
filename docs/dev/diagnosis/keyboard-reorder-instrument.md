# Diagnosis — the bounded pre-drain stall is counted by nothing, and its report line blinds the flake-rate parser

> **Status:** instrument only (owner decision 2026-12-11, question dialog: "Dossier and instrument
> only (Recommended)"). No mechanism for item 30's stall is claimed here. One new defect in the
> measuring tools is PROVEN (O-5, O-6): it is in `scripts/flake_rates.py`, not in the app.
> **Branch:** `fix/keyboard-reorder-instrument` (item 30, epic 19)

---

## Symptom

`test_keyboard_reorder_persists_and_reset_reverts` failed one attempt in about 3% of CI runs with
a 30 s timeout in a `networkidle` wait. Since 2026-10-15 that wait is bounded to 5 s and
swallowed, so a stall no longer fails an attempt. The only trace of one is the
`[ux] networkidle pre-drain:` line each UX run prints, and neither `scripts/ci_wait.py` nor
`scripts/flake_rates.py` reads it.

---

## Observed

Earlier records, cited and not re-run here:

- **O-1.** `docs/dev/work/items/0030-keyboard-reorder-load-state-timeout.md`, update "2026-10-02":
  `report --tier ux` gave `3.3%    1.4%     5/153       148      5` for the reorder test, five
  failed attempts, each a rerun-then-pass (CI runs `30859772069`, `31047661015`, `31449717508`,
  `33708934519`, `33805467341`).
- **O-2.** Same item, updates "2026-10-07", "2026-10-12", "2026-10-14": three more, on runs
  `37669157358`, `38310545397`, `38676437085`. The last two carry the instrument's record
  `'reach': 9 ... 'still_pending_requests': []` with `composeReady: True`.
- **O-3.** `docs/dev/diagnosis/reorder-networkidle-empty-census.md` (O-1 to O-20): with Playwright
  1.60.0, a main-frame request finishing and then a child-frame commit times out the main frame's
  `networkidle` with nothing pending. Shown as a capability; "Not established: that either
  happened on any CI run."
- **O-4.** `docs/dev/diagnosis/reorder-networkidle-bound.md` (O-1 to O-20) and
  `ui_pages/wizard_compose.py:50` (`predrain_networkidle`): the wait is bounded to 5 s for
  production and instrument alike; `tests/ux/conftest.py:78` (`_report_predrain_stalls`) prints
  the summary line and says of itself "nothing fails on it and neither tool parses it".

Seen on this branch, 2026-12-11:

- **O-5.** `python probe30.py <repo>` (session scratchpad; it calls `flake_rates.parse_session` on
  a two-test synthetic UX session, with and without the report line). Output, verbatim:

  ```
  without the line: tier=ux reconciled=True unparsed=0 anomalies=[]
  with the line: tier=ux reconciled=False unparsed=1 anomalies=['1 line(s) matched no known shape']
  ```

- **O-6.** The same parser on a real log. `gh run view 48868384694 --log` (the CI run of `main` at
  `b452c226`, 2026-12-11T20:24Z, conclusion `success`) saved to the scratchpad, then
  `python probe30b.py <repo> <log>`. Output, verbatim (the two long detail lines are cut by the
  probe at 160 characters):

  ```
  top-level unparsed lines: 0
  job='UX / a11y / PDF (Playwright, py3.12)' idx=0 tier=ux reconciled=False executed=197 unparsed=1
      anomaly: 1 line(s) matched no known shape
  job='UX / a11y / PDF (Playwright, py3.12)' idx=1 tier=pdf reconciled=True executed=6 unparsed=0
  job='Lint, type-check, test (py3.11)' idx=0 tier=quality-not-ux reconciled=True executed=4700 unparsed=0
  job='Lint, type-check, test (py3.11)' idx=1 tier=quality-ux-skip reconciled=True executed=0 unparsed=0
  job='Lint, type-check, test (py3.12)' idx=0 tier=quality-not-ux reconciled=True executed=4697 unparsed=0
  job='Lint, type-check, test (py3.12)' idx=1 tier=quality-ux-skip reconciled=True executed=0 unparsed=0
  job='Lint, type-check, test (py3.13)' idx=0 tier=quality-not-ux reconciled=True executed=4697 unparsed=0
  job='Lint, type-check, test (py3.13)' idx=1 tier=quality-ux-skip reconciled=True executed=0 unparsed=0
  raw lines that mention the pre-drain or a stall:
      'UX / a11y / PDF (Playwright, py3.12)' | '2026-12-11T20:30:04.6685923Z [ux] networkidle pre-drain: 2 stall(s) in 115 reach(es), 39.9 s waiting'
      'UX / a11y / PDF (Playwright, py3.12)' | '2026-12-11T20:30:04.6687528Z   tests/ux/regression/test_20260604_bullet_drag_reorder.py::test_diagnostic_p1_stalled_live_preview_iframe_vs_compose_reload_networ'
      'UX / a11y / PDF (Playwright, py3.12)' | '2026-12-11T20:30:04.6689442Z   tests/ux/regression/test_20261015_compose_predrain_bounded.py::test_predrain_stall_is_bounded_and_swallowed (call) - stalled 5.0 '
  ```

  The UX session is the only one not reconciled, and its only blocking anomaly is the one line.
  `scripts/flake_rates.py:563`: `if unparsed > 0:` sets `reconciled = False`; the docstring of
  `parse_session` (`scripts/flake_rates.py:438`) says such a session is "excluded from rates by
  the caller".
- **O-7.** The committed store, from the same `probe30.py` run, verbatim:

  ```
  ux sessions in the store, (month, reconciled) -> count:
     ('2026-08', False) 1
     ('2026-08', True) 91
     ('2026-09', True) 46
     ('2026-10', True) 37
  ```

  `ls docs/dev/flake-rates/runs` shows the newest shard dated `Oct  9`. No session in the store
  is from after the report line was added on 2026-10-15.
- **O-8.** The two stalls in O-6 are the two tests that stall on purpose:
  `test_diagnostic_p1_stalled_live_preview_iframe_vs_compose_reload_networkidle`
  (`tests/ux/regression/test_20260604_bullet_drag_reorder.py:475`) and
  `test_predrain_stall_is_bounded_and_swallowed`
  (`tests/ux/regression/test_20261015_compose_predrain_bounded.py`). The reorder test itself is not
  among them on this run.

- **O-9. A natural stall in the reorder test, seen locally, 2026-12-11.** A first loop of 8
  separate runs of
  `python -m pytest "tests/ux/regression/test_20260604_bullet_drag_reorder.py::test_keyboard_reorder_persists_and_reset_reverts" -m ux -q -n 0 -s`,
  each piped through a filter that kept the first 220 characters of the matching lines. Seven
  runs printed `[ux] networkidle pre-drain: 0 stall(s) in 12 reach(es)` and `1 passed`. The
  seventh run's kept text, verbatim and complete as kept:

  ```
  [settle-instrument] {'reach': 9, 'panel_visible_s': 0.028, 'networkidle_s': 5.025, 'networkidle_timed_out': True, 'stall': {'cascade_state': {'composeReady': True, 'bgPending': None, 'draftSummaryFiredForApp': 1, 'gapFil
  ```

  **The rest of that record was cut off by the filter and is lost**: the `awaiting_body` list, the
  frame timeline and the per-frame `networkidle` check that
  `docs/dev/diagnosis/reorder-networkidle-empty-census.md` says separate the two candidate
  mechanisms. Whether that run printed `1 stall(s)` on its summary line and whether it passed were
  also cut. Free memory read 2.41 GB at the start; another project's container job was running on
  the machine.
- **O-10.** A second loop straight after, 22 runs, each run's full output saved to the scratchpad
  (`loop30/run-01.log` to `run-22.log`): every run exited 0 with
  `pre-drain: 0 stall(s) in 12 reach(es)`. So 1 stall seen in 30 local runs of the test, and the
  one seen was not captured whole.

---

## Falsified

- _Nothing was tried and discarded on this branch._ The branch tests no hypothesis about why the
  stall happens.

---

## Inferred

- **I-1.** Every CI UX session since 2026-10-15 would be excluded from `flake_rates` once
  collected, because each prints the line (O-5, O-6) and none is in the store yet (O-7). Seen for
  one real run, not for every run since that date.
- **I-2.** So the tool that produced the 3.3% figure (O-1) cannot currently say whether the rate
  changed after the bound, in either direction, even for failures that still fail an attempt.
- **I-3.** A stall in the reorder test would appear on CI as a third detail line under the summary
  line with the reorder test's node id. Not observed on CI: the one run read has only the two
  deliberate stalls (O-8). O-9 shows the stall still happens, at the same reach (9) and with the
  same `composeReady: True` as the CI records in O-2.
- **I-4.** O-9 is the first natural capture off CI on record: the 2026-10-14 probe branch got 0 in
  30 under six CPU loaders. One event in 30 is too few to call a rate, and it says nothing about
  which mechanism it was, because the fields that would say were lost.

---

## Falsification

For the tool defect (the only causal claim here): a test that feeds `parse_session` a UX session
holding the report line and expects it reconciled, with the stall counts recorded.

- **If it fails on HEAD:** O-5 is confirmed as a test; build the parser change.
- **If it passes on HEAD:** O-5 and O-6 are wrong about the parser; stop and re-read the probe.

---

## The fix

Instrument only: `scripts/ci_wait.py`, `scripts/flake_rates.py`, their tests and docs. No change
to the app, to `ui_pages/`, or to the reorder test.

Red run, before `scripts/flake_rates.py` was touched:
`python -m pytest tests/test_flake_rates.py tests/test_ci_wait.py -n 0` gave `7 failed, 86 passed`.
The failures were the six new `TestPredrainReport` cases that need the parser (first among them
`test_a_session_that_prints_the_report_still_reconciles`) and the version assertion. After the
change: `93 passed`.

**Declared:** the `ci_wait` half was written before its tests, so those tests were never seen
red. Only the `flake_rates` half has a red run.

- **`scripts/ci_wait.py`**: `scan_predrain` reads the summary line and the per-test detail lines.
  `DELIBERATE_STALL_TESTS` names the two tests that stall on purpose, by full node id. A stall in
  any other test, or a count the detail lines do not account for, prints
  `PRE-DRAIN STALL ALARM` and gives exit 3, the code an absorbed rerun gives. A run log with no
  report prints "stalls NOT measured" and is not an alarm.
- **`scripts/flake_rates.py`**: the report line is a known line, so the session reconciles; the
  session record gains `predrain` (`null` when the session printed no report); `report` prints one
  `pre-drain (ux):` line and its JSON gains `predrain_ux`. `PARSER_VERSION` is 3. `slim` still
  writes 2, the shape it produces.

On the saved log of run `48868384694`, after the change (same probe as O-6, first lines verbatim):

```
top-level unparsed lines: 0
job='UX / a11y / PDF (Playwright, py3.12)' idx=0 tier=ux reconciled=True executed=197 unparsed=0
```

and `ci_wait`'s scan of that log: `ci-wait: pre-drain - 2 stall(s) in 115 reach(es) over 1 ux
session(s); 2 deliberate, 0 unintended`, no alarm.

`python -m scripts.flake_rates report --tier ux` on the committed store ends with
`pre-drain (ux): not measured - none of 175 ux session(s) in the store carries a report`. **No
`collect` was run on this branch**: the store is as it was, so the rate since 2026-10-15 is still
unmeasured. The next `collect` is what fills it.

**Limits:** `ci_wait` raises the alarm only for PRs it is run on; a stall on a push to `main` is
seen only by a later `collect`. The deliberate list is hand-kept; a test asserts both names still
exist, and a renamed one would raise the alarm on every run. The saved probe output for O-9 shows
that reading this instrument's record through a width filter loses it: read the job log whole.

---

## Acceptance bar

- The red tests fail before the change and pass after, with no retry.
- Run on the saved log of run `48868384694`, the UX session is reconciled and carries
  `2 stall(s) in 115 reach(es)`, both deliberate, 0 unintended.
- `ci_wait`'s scan of the same log reports the same counts and does not raise an alarm for the two
  deliberate stalls; a log with a third stall in another test does.
- A bounded local loop of the reorder test records how many reaches stalled. A datum, not a rate.
- **Item 30 is not closed by any of this.**
