```toml
schema = 1
id = 62
kind = "item"
title = "A scroll-creep xfail flips to xpass between runs — nondeterministic, currently invisible because the marker is non-strict"
status = "watching"
decision_owner = "agent"
refs = [
  "tests/ux/regression/test_20260708_busy_states_and_chip.py",
]
summary = "Two gate runs over the same code gave `1 xfailed, 1 xpassed` then `2 xfailed` — the xfail is nondeterministic."
```

**Observed during sprint A1b's close-out**, across the two full gate runs this
session made. Not caused by this branch — it touches no scroll code.

Two consecutive `pytest -m ux` runs reported different outcomes for the same pair
of tests:

```
staged tree:     138 passed, 2388 deselected, 1 xfailed, 1 xpassed in 524.75s
committed tree:  138 passed, 2388 deselected, 2 xfailed        in 463.57s
```

The pair, both in `tests/ux/regression/test_20260708_busy_states_and_chip.py`:

- `test_wizard_render_smooth_scroll_creeps_explicit_baseline`
- `test_wizard_render_firing_after_baseline_creeps_it`

The only diff between the two trees is a test-file fix in
`tests/test_proposal_review_bridge.py` plus docs — nothing either scroll test
reads. So one of the two **xpasses on some runs and xfails on others**.

**Why it is currently invisible.** The marker is non-strict, so an xpass is not a
failure and the gate stays green either way. Nothing surfaces the flip; it is
visible only by diffing two summary lines by eye, which is how it was caught.

**Why it is worth tracking anyway.** An xfail that sometimes passes is either (a)
a genuinely nondeterministic behavior under test, or (b) a condition that has been
fixed and the marker is now stale — and those two want opposite responses. Until
someone checks which, the marker asserts something that is not reliably true. If
the marker were ever made `strict=True` (the usual hardening move), the gate would
start failing intermittently for reasons unrelated to whatever branch tripped it.

**Not investigated.** Which of the two flipped was not determined — the summary
line reports only counts, and the per-test XFAIL/XPASS lines were captured for the
committed run only (both XFAIL there). Establishing it needs a repeat-run loop over
just this file, comparing per-test outcomes:
`python -m pytest tests/ux/regression/test_20260708_busy_states_and_chip.py -p no:randomly -rxX` across N runs.

**Related:** epic 19 (UX-flake umbrella) and item 47 (unaudited sibling scroll-spy
tests). This is the scroll-creep family that
[[reference-scroll-anchoring-dy-equals-dh]] and the chip0 anchoring work touched;
whether it is the same mechanism is **not** established here.

## Updates

### 2026-08-08 — filed on `fix/experience-soft-retire` (close-out observation, not branch-caused)

### 2026-12-13 - the repeat-run loop, 30 local runs and 10 CI runs; a correction to a handoff (`chore/scroll-creep-xfail-counts`)

Owner's instruction, pasted 2026-12-13: run this item's own first step, report "counts and not
rates", "Evidence only. Do not change either marker, a tolerance, or any product code, and do
not take the tests out of the gate." **Nothing was changed. Status stays `watching`.**

**Correction to a record.** `docs/dev/handoffs/reorder-stall-request-times.md`, under "Seen and
not explained", says the UX tier read `2 xpassed` and that this was not explained; the handoffs
before it carry the same line. It is this item: the two non-strict xfail instruments named
above. The count in those handoffs is accurate. The handoffs are records and were not edited
(owner: "Do not edit the handoff (it is a record)").

**Counts.** "First" is `test_wizard_render_smooth_scroll_creeps_explicit_baseline` (marker at
`tests/ux/regression/test_20260708_busy_states_and_chip.py:731`); "second" is
`test_wizard_render_firing_after_baseline_creeps_it` (marker at `:826`).

| Where | Runs | First: XFAIL | First: XPASS | Second: XFAIL | Second: XPASS |
|---|---|---|---|---|---|
| Local loop, Windows, the one file | 30 | 6 | 24 | 0 | 30 |
| CI, `main`, UX job, whole tier | 10 | 10 | 0 | 0 | 10 |

- **Local loop.** Command, run 30 times one after another on `8ca4c97e`, no gate or other
  pytest running:
  `python -m pytest tests/ux/regression/test_20260708_busy_states_and_chip.py -m ux -p no:randomly -rxX`.
  Every run exited 0 with a summary line; the other 18 tests of the file passed in all 30. No
  `RERUN` line in any log. Per run, in order (`F` = XFAIL, `P` = XPASS):
  ```
  first:  PPPFPFPPPPPPPPPPPFPPPPPFFPPPFP
  second: PPPPPPPPPPPPPPPPPPPPPPPPPPPPPP
  ```
  The first test read XFAIL in runs 4, 6, 18, 24, 25 and 29.
- **CI.** The last 10 `push` runs of `ci.yml` on `main`, UX job log of each
  (`gh run view <run> --job <job> --log`), newest first: 49160769326 (`d7ed8b7f`), 49142373719
  (`ce7f9102`), 49141406554 (`121cc493`), 49120817177 (`e3c041f9`), 49119897205 (`5c98008b`),
  49095705531 (`85a175ac`), 49094984148 (`0994bdd6`), 49094199092 (`83b73662`), 49093449097
  (`2285c36c`), 49067430449 (`0e3c2db1`). Each reads first `XFAIL`, second `XPASS`, summary
  `1 xfailed, 1 xpassed`, and holds no `RERUN` line.
- **Earlier sightings, as given by the owner and not re-read here:** three local gates on
  2026-12-13 read `2 xpassed`; PR #262's CI run read `1 xfailed, 1 xpassed` (first failed as
  expected, second passed).

**Against the markers.**

- **Second marker: the loop does not agree with it.** The marker says the effect "reproduces
  ~9/10, not 10/10, so it may legitimately xpass". The test read XFAIL in 0 of 30 local runs
  and 0 of 10 CI runs. This item's filing entry (2026-08-08) records a run where both tests
  read XFAIL, so the second test did fail as expected then. When it stopped, and why, is not
  known. `_wizardRender` still ends in a smooth `scrollIntoView` (`static/app.js:7715-7716`,
  read, not traced further).
- **First marker: CI agrees, local does not.** The marker says "passes locally 5/5 but fails
  on CI 3/3". CI: XFAIL in 10 of 10. Local: XPASS in 24 and XFAIL in 6 of 30. So the flip this
  item was filed for is the first test, on this machine. The marker's point that the outcome
  depends on the environment stands; "passes locally 5/5" does not describe 30 runs.

**Limits.** The loop ran the one file alone; a gate runs the whole tier. Local is Windows; CI
is Linux and runs `pytest -m ux --reruns 2 --reruns-delay 1`. 30 and 10 are small numbers. The
drift values behind each XFAIL were not captured (the tests print them only into captured
output, and no run set `SCROLL_SPY_ALWAYS`). No cause was looked for.

**Options put to the owner. None chosen, none built.**

1. **Leave as is.** Costs nothing. Both markers then keep saying things the counts above do
   not support, and every handoff keeps meeting an `xpassed` count it has to explain.
2. **Correct the marker text only** (no `strict` change, no tolerance, no assertion). The
   second marker would say what was counted here in place of "~9/10"; the first would give the
   local counts in place of "5/5". The tests keep running in the gate and on CI.
3. **Move both behind an on-request marker.** Removes the `xfailed`/`xpassed` counts from every
   gate and CI summary and about 5 to 10 seconds of a UX run (an estimate, not timed). Loses
   the first test's standing CI-against-local reading, which nothing reads today except by eye.

My recommendation, as a judgment: option 2. It is the smallest change that makes the two
markers true. The second test's silence (0 of 40) is the one thing here that may be worth a
look of its own before anyone moves or deletes it: either the page changed so that a late
render no longer moves the baseline, or the instrument no longer forces what it claims to.
Raw per-run logs and the two scratch scripts are in the session scratchpad, not in the repo.
