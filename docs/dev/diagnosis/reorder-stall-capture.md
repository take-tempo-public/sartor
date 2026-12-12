# Diagnosis — the reorder test's pre-drain stall has never been captured whole

> **Status:** hypothesis only. No mechanism is claimed. This branch captures; it does not fix
> (owner, 2026-12-11: "item 30 capture loop first next run"; 2026-12-12, question dialog:
> "Reorder test, cap 150 runs (Recommended)").
> **Branch:** `fix/reorder-stall-capture` (item 30, epic 19)

---

## Symptom

`test_keyboard_reorder_persists_and_reset_reverts` sometimes spends the full 5 s bound in its
`networkidle` pre-drain wait. The wait is swallowed, so the test passes; the UX run prints a
stall on its `[ux] networkidle pre-drain:` line, and `python -m scripts.ci_wait` exits 3 on it,
which stops the PR.

---

## Observed

Earlier records, cited and not re-run here:

- **O-1.** `docs/dev/work/items/0030-keyboard-reorder-load-state-timeout.md:477`, the refreshed
  flake store: `pre-drain (ux): 40 unintended stall(s) in 17020 reach(es) over 148 session(s)`,
  the reorder test `stalled in 19 session(s)`.
- **O-2.** `docs/dev/diagnosis/keyboard-reorder-instrument.md:95` (its O-9): one natural stall
  seen locally on 2026-12-11 at `'reach': 9`, `'networkidle_s': 5.025`, `composeReady: True`.
  The record was cut at 220 characters by an output filter; `awaiting_body`, the frame timeline
  and the per-frame check are lost.
- **O-3.** `docs/dev/diagnosis/keyboard-reorder-instrument.md:112` (its O-10): 22 more runs with
  full output, all `0 stall(s) in 12 reach(es)`. So 1 stall in 30 local runs.

Seen on this branch: see "The capture" below. Nothing is entered here until a run has produced it.

---

## Falsified

- _Nothing yet. This branch tests no hypothesis until a record exists._

---

## Inferred

- _Nothing yet._

---

## Falsification

Not a fix branch, so no red test. What the capture is for: the candidate readings in
`docs/dev/diagnosis/reorder-networkidle-empty-census.md` predict different fields in a natural
stall record (`awaiting_body` filled or empty, `t_finished` set or not, a child-frame commit in
the frame timeline, the per-frame `networkidle` check). One whole record says which of them the
event is compatible with. It cannot prove a mechanism from one event.

### Method (written before the first run)

- One pytest process per run, one at a time, never while a gate runs:
  `python -m pytest "tests/ux/regression/test_20260604_bullet_drag_reorder.py::test_keyboard_reorder_persists_and_reset_reverts" -m ux -q -n 0 -s`
- Each run's full stdout and stderr go to `run-NNN.log`. The test's own instrument also writes
  its records to `run-NNN.settle.log` through `KEYBOARD_REORDER_SETTLE_LOG`
  (`tests/ux/regression/test_20260604_bullet_drag_reorder.py:287`). No output filter anywhere.
- One index row per run: number, start time, duration, exit code, free physical memory before
  the run, and the run's pre-drain line. Memory is recorded because O-2 happened with another
  project's job running on the machine; it is a rival reading, not the theory under test.
- The loop stops at the first run whose pre-drain line is not `0 stall(s)`, whose line is
  missing, or whose exit code is not 0. Cap: 150 runs.
- The loop script is a scratch file, not committed. No test, app or `ui_pages/` code is changed.
- On a capture: that run's two files, the nearest clean run's two files and the index are
  committed under `docs/dev/diagnosis/reorder-stall-capture/` before the record is read.

---

## The capture

_Nothing yet._

---

## The fix

None on this branch.

---

## Acceptance bar

- A natural stall record committed whole (its settle log ends with the `SUMMARY` line and the
  stall record carries `awaiting_body`, `frame_timeline` and `frames`), or the count of clean
  runs out of 150 recorded as a datum.
- **Item 30 is not closed by any of this.**
