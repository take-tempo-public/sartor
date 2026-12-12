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

Seen on this branch, 2026-12-12. The files are committed under
`docs/dev/diagnosis/reorder-stall-capture/` (commit `9ad8efa8`). They were first committed
locally before they were read; that commit was replaced before any push so that this machine's
temp-directory prefix could be taken out. **The one change to the captured text:** that prefix is
replaced by `<TMP>` in 54 places, in all three spellings the logs hold (single backslashes,
doubled backslashes, URL-encoded). No line was added or removed, so the line numbers below are
the captured ones.

- **O-4. The second run of the loop stalled twice.** `docs/dev/diagnosis/reorder-stall-capture/index.tsv`:
  run 1 `0 stall(s) in 12 reach(es), 0.6 s waiting` (exit 0, 3.06 GB free before);
  run 2 `2 stall(s) in 12 reach(es), 11.4 s waiting` (exit 0, 3.22 GB free before). The loop
  stopped there, as the method says. Two runs in all.
- **O-5. The stalls are reach 9 and reach 10, back to back.**
  `docs/dev/diagnosis/reorder-stall-capture/run-002.log:70` and `:71`: `'reach': 9 ...
  'networkidle_s': 5.016, 'networkidle_timed_out': True` and `'reach': 10 ... 'networkidle_s':
  5.013, 'networkidle_timed_out': True`. Reach 11 (`:72`) took `'networkidle_s': 0.48`; reach 12
  `0.009`. The test passed (`:96`, `1 passed in 23.37s`).
- **O-6. Both stall records are whole and say the same thing** (`run-002.log:56` and `:58`; the
  same two records are in `run-002.settle.log`): `'still_pending_requests': []`,
  `'awaiting_body': []`, `'failed_requests': []`; `cascade_state` is `'composeReady': True,
  'bgPending': None, ... 'previewFrameReadyState': 'complete'`; the per-frame check gives the main
  frame `'networkidle': 'NOT_REACHED', 'readyState': 'complete'` and `livePreviewFrame`,
  `outputPreviewFrame` and `coverPreviewFrame` each `'networkidle': 'reached'`.
- **O-7. The last frame event before the stall is a commit of the preview iframe.**
  `run-002.log:89`: `{'t_s': 3.919, 'event': 'navigated', 'url': '.../api/applications/1/preview?...',
  'name': 'livePreviewFrame'}` is the last of 13 events; the main-frame `navigated` events are at
  0.146, 0.783, 1.697, 3.478 and 3.709, all before it. In the clean run the same iframe commit is
  at 3.593 and a main-frame `navigated` follows it at 4.855 (`run-001.log:84` and `:85`).
- **O-8. No request was made between the two stalled reaches, and the next one came after them.**
  The `hit_counts` in the reach 9 and reach 10 records are identical (`run-002.log:56`, `:58`).
  The server's next line is `POST /api/applications/1/composition` at `00:38:37`, printed after
  the reach 10 record (`run-002.log:58`). The reach after that request is the 0.48 s one (O-5).
- **O-9. The server logged the requests around the preview refresh in a different order in the two
  runs.** Stalled run, `run-002.log:50-54`: `GET personas`, `GET .../preview` (application),
  `GET .../composition`, `GET .../preview`, `GET paged.polyfill.js 304`, then nothing until O-8's
  POST. Clean run, `run-001.log:50-55`: `GET personas`, `GET .../preview`, `GET .../preview`,
  `GET paged.polyfill.js 304`, then `GET .../composition`, then the POST. So in the stalled run
  the `composition` read is logged between the two preview requests, and in the clean run after
  both. **Limits of this reading:** it is the server's log order at one-second resolution, not
  the browser's order of "request finished" and "frame committed"; and it is one stalled run
  against one clean run.

---

## Falsified

- **For this one event, a held or slow response body is not what kept `networkidle` from being
  reached** (census dossier I-1, I-4 and I-7, which predict `awaiting_body` filled, and for I-7
  the preview frame not reached). The record has `'awaiting_body': []` and the preview frame
  `reached` at both stalled reaches (O-6). This says nothing about other events.
- **"The stall needs low free memory"** is not supported by this pair: the stalled run started
  with more free memory (3.22 GB) than the clean one (3.06 GB) (O-4). One pair; it does not rule
  out machine load as a contributor.

---

## Inferred

**Every entry below is a hypothesis, not a finding.**

- **I-1. This event has the shape the census dossier's I-8 said would confirm it**
  (`docs/dev/diagnosis/reorder-networkidle-empty-census.md:246`: "a natural capture whose frame
  timeline shows a preview-iframe `framenavigated` after reach 8 with the main frame `NOT_REACHED`
  and every child reached"). O-6 and O-7 match that, with one gap: the record does not place the
  iframe commit relative to reach 8, because reaches carry no timestamp on the timeline's clock.
  The server log puts the preview requests after the POST that precedes reach 9's reload
  (`run-002.log:49-53`), which is consistent and is not the same clock.
- **I-2. The order in O-9 is the order I-8 says hangs.** I-8: a main-frame request finishes, then
  a child frame commits, and nothing re-arms the main frame's idle timer until a later main-frame
  request finishes. In the stalled run the last main-frame request logged (`composition`) comes
  before the iframe's document request; in the clean run it comes after. The recovery fits too:
  no request for two reaches, then one POST, then `networkidle` in 0.48 s, about one 500 ms timer
  (O-5, O-8; compare the census dossier's O-16, 0.513 s). **Unproven:** the browser's own order
  was not recorded, and one pair of runs cannot separate this from coincidence.
- **I-3. Census I-2 (something Playwright counts that never surfaces as a `request` event) is
  not excluded.** An empty census is what it predicts as well. The instrument cannot see it.
- **I-4. If I-2 holds, the race is in the app's preview refresh** (the probe `fetch`, the
  `composition` reload and the iframe `location.replace`, census dossier O-7), and the two other
  tests that stall on CI would be reaching the same refresh. Not looked at.

**What would settle I-2, cheaply:** the stall record carrying each request's `t_request` and
`t_finished` on the same clock as the frame timeline (the census already holds them; the dump
prints only the three slowest), and a few more captures to see whether the order repeats. Both
are a change to the test's instrument and more loop runs. Neither is in this branch's approved
scope.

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

Caught on run 2 of the loop, 2026-12-12 00:38 local, on local Windows with Playwright as
installed. Files, all under `docs/dev/diagnosis/reorder-stall-capture/`:

- `run-002.log` and `run-002.settle.log`: the stalled run, whole. The settle log holds the two
  stall records and ends with the `SUMMARY` line.
- `run-001.log` and `run-001.settle.log`: the clean run just before it, as the baseline.
- `index.tsv`: one row per run.

What the record shows is under `## Observed` (O-4 to O-9). 148 of the 150 approved runs were not
used. One stalled run in 2 here and 1 in 30 on 2026-12-11 are counts, not a rate.

The instrument's census does hold each request's `t_request` and `t_finished` on the frame
timeline's clock (`tests/ux/regression/test_20260604_bullet_drag_reorder.py:157`, `:168`,
`:143`); the stall record prints only the three slowest
(`tests/ux/regression/test_20260604_bullet_drag_reorder.py:306`). That is why O-9 rests on the
server's log order.

---

## The fix

None on this branch.

---

## Acceptance bar

- A natural stall record committed whole (its settle log ends with the `SUMMARY` line and the
  stall record carries `awaiting_body`, `frame_timeline` and `frames`), or the count of clean
  runs out of 150 recorded as a datum.
- **Item 30 is not closed by any of this.**
