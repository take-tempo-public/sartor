```toml
schema = 1
id = 62
kind = "item"
title = "A scroll-creep xfail flips to xpass between runs — nondeterministic, currently invisible because the marker is non-strict"
status = "closed"
resolution = "The two non-strict xfail instruments are removed and one strict test replaces them (chore/scroll-creep-xfail-counts, 2026-12-13). The review found both read the page's scroll limit (194), not their baseline of 300, and found that an explicit scroll made from an ordinary task during the wizard's smooth scroll did not hold; static/app.js now applies such a scroll once more in the next animation frame. Not covered by this close: why the old first instrument failed on CI was never observed; only Chromium, and only one position in the frame, was measured; a person's own wheel or touch scroll was not examined."
verified_by = [
  "tests/ux/regression/test_20260708_busy_states_and_chip.py::test_explicit_scroll_during_wizard_smooth_scroll_is_final[ordinary-task]",
  "tests/ux/regression/test_20260708_busy_states_and_chip.py::test_explicit_scroll_during_wizard_smooth_scroll_is_final[frame-callback]",
]
decision_owner = "agent"
branches = ["chore/scroll-creep-xfail-counts"]
refs = [
  "tests/ux/regression/test_20260708_busy_states_and_chip.py",
  "static/app.js",
  "docs/dev/diagnosis/ux-scroll-wizard-rail-flake.md",
]
summary = "Two ignored xfail instruments replaced by one strict test; an explicit scroll during a smooth scroll now holds."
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

### 2026-12-13 - the close review: what the two instruments measure today, and a browser behaviour found while building their replacement (`chore/scroll-creep-xfail-counts`)

Owner, chat, 2026-12-13: "tests that we simply ignore should either be fixed so they serve
the prupose intended or removed"; then, on the proposal to delete the second instrument and
replace the first with one strict test: "build as proposed". **The build is not finished: see
the last block. Status stays `watching`.**

**Corrections to the entry above.**

- "CI: XFAIL in 10 of 10" for the first test was a short window. The committed flake-rate
  records (`docs/dev/flake-rates/runs/*.jsonl`, counted by a scratch script over
  `xpassed_nodeids`) hold 353 CI UX sessions that ran the pair: the second test XPASSed in
  353, the first in 65.
- The reviewer (a subagent told to refute; its checks are its own except where I say I
  re-ran them) found 56 of those sessions on commits that do not contain `3cfb98da`, so the
  second test was already passing on CI before the applications panel left the Tailor page. I
  re-ran the 353 and 65 counts; I did not re-run the 56.

**What the two instruments measure today (local, 18 runs with `SCROLL_SPY_ALWAYS=1`, 8 mine
and 10 the reviewer's).**

- The settled page is 1094px tall in a 900px viewport, so its scroll limit is 194.
  `window.scrollTo(0, 300)` lands at 194 in every run. The baseline of 300 both tests assume
  is not reachable.
- Second test: baseline 194, after 194, in 18 of 18. Its baseline is the limit, so the late
  render cannot move it.
- First test: in both XFAIL runs that have values, the baseline was read while the page was
  still shrinking (`before=197` at `h=1097`; `before=213` at `h=1133`) and the page then
  pulled it to 194 at `h=1094`. No scroll call sits between the two reads.
- The element that shrinks is `#panelUser` (one scratch run recording every id'd element's
  height per frame: `panelUser` 169 -> 115 -> 96 while the document went 1113 -> 1094).
- Not shown: why CI fails. No CI value has been captured since July, and one July value in
  the dossier's O-15 (`308 -> 294`) does not fit a shrink alone.

**Found while building the replacement test: an explicit scroll made during the wizard's
smooth scroll holds or does not hold depending on where in the frame it is made.**

- A scratch probe (one page, a 3000px spacer so nothing is clamped; `_wizardRender()`, wait
  frame by frame until the viewport has moved, then `window.scrollTo(0, target)`; 12 cycles
  for each of 16 conditions): made **inside the animation-frame callback**, the explicit
  scroll held in 96 of 96. Made **from a `setTimeout(0)` scheduled in that callback**, it held
  in 0 of 96.
- In the failing cycles `window.scrollY` read the target immediately after the call and the
  page then came to rest elsewhere, for example target 0 from y=34 rested at 129, 196, 196;
  target 300 from y=230 rested at 397, 375, 397. Changing the page height in the same task
  made no difference, nor did how far the animation had got.
- The same thing seen without the probe: the replacement test's own setup called
  `scrollTo(0, 0)` from a Playwright evaluate while the select tail's smooth scroll was at
  y=103, and the page rested at 91 (spy dump read). The new test failed in 3 of 8 whole-file
  runs and in 0 of 30 runs alone. Two of the three failures were read and both are this
  setup (rested at 149 and at 91); the first failure's output was not kept.
- This qualifies the dossier's O-1 ("the explicit `window.scrollTo(0, 300)` ... cleanly
  CANCELLED the in-flight animation"): true in the runs taken then, not true in general.
- Not examined: a headed browser, another browser, a person's own wheel or touch scroll, and
  which product callers make an explicit scroll outside an animation-frame callback while a
  smooth scroll may be running. `switchTopTab` (`static/app.js`, the raw
  `scrollTo(window.scrollX, window.scrollY)` cancel and the `window.scrollTo(0, 0)` after it)
  runs in a click handler; its test (`test_tab_switch_cancels_inflight_smooth_scroll`) starts
  the smooth scroll and the switch in the same task, before the animation has begun.

**State of the build, uncommitted in the working tree.**

- Both instruments are removed from
  `tests/ux/regression/test_20260708_busy_states_and_chip.py` and
  `test_explicit_scroll_during_wizard_smooth_scroll_is_final` is added in their place.
- Its main arm makes the explicit scroll inside the frame callback, the one position where
  the probe shows it holds. It passed 30 of 30 alone, and two mutations failed as intended
  (no explicit scroll: rested at 400, not 300; `scrollIntoView` a no-op: control arm rested
  at 300, not 400).
- **It is not fit to land as it stands**, for two reasons: its setup has the race described
  above, and a test that passes only in the frame position where the browser behaves would
  read as "an explicit scroll during the wizard's smooth scroll is final", which the probe
  shows is false from an ordinary task. What the test should assert is put to the owner.
- Scratch only (session scratchpad): the probes, the mutation script, the loop logs.

### 2026-12-13 - the owner picks a strict test and a product fix; the test is committed red; which fix holds (`chore/scroll-creep-xfail-counts`)

Owner, chat, 2026-12-13, on "assert the ordinary-task case, strictly, and fix the product to
make it pass": "1". **No product code is changed in this commit.**

- **The test as committed:** `test_explicit_scroll_during_wizard_smooth_scroll_is_final`, two
  arms. `[frame-callback]` passed in 3 of 3 runs. `[ordinary-task]` failed in 3 of 3:
  `an explicit scrollTo(0, 300) made while the wizard's smooth scroll was in flight (at y=34)
  did not hold: the page rested at 496` (also 492, 496). Its setup now waits for the select
  tail to come to rest before it touches the page, which removes the race the entry above
  describes; that has not yet been looped in whole-file runs.
- **Which way of making the explicit scroll holds from an ordinary task** (a scratch probe,
  one page, 10 cycles each for targets 0 and 300):

  | How the explicit scroll is made | Held |
  |---|---|
  | `window.scrollTo(0, target)` alone | 0 of 20 |
  | raw `scrollTo(scrollX, scrollY)` first, then the scroll (what `switchTopTab` does) | 0 of 20 |
  | `scrollTo({top, behavior: 'instant'})` | 0 of 20 |
  | `documentElement.scrollTop = target` | 0 of 20 |
  | toggle `overflow: hidden` on the root, then the scroll | 0 of 20 |
  | a smooth scroll to the current position first, then the scroll | 0 of 20 |
  | the scroll, then the same position applied again in the next animation frame | 20 of 20 |

- **Design this points to, not built:** in the wrapped `window.scrollTo` / `scroll` /
  `scrollBy` (`static/app.js`, beside `_scrollInterruptGen`), when a smooth scroll launched
  through the product's own wrappers may still be moving, apply the resulting position once
  more in the next animation frame through the raw call, and skip that if another explicit
  scroll has happened since (the generation counter already there).
- **Read from this, not tested:** `switchTopTab`'s raw cancel does not stop a smooth scroll
  that is already moving when it is called from this position in the frame; the wrapped
  `window.scrollTo(0, 0)` that follows it would get the same guard.

### 2026-12-13 - the fix, and the close (`chore/scroll-creep-xfail-counts`)

Owner, chat, 2026-12-13, asked "Shall I merge PR #264 into `main` ... and build the scroll fix
in `static/app.js` as described?": "yes". The close follows the proposal the owner approved
earlier the same day ("build as proposed"), which ended "close item 62 on the new test".

- **The fix** (`static/app.js`, beside `_scrollInterruptGen`): a smooth scroll launched
  through the wrapped `scrollIntoView` or `window.scrollTo` arms a flag. While it is armed,
  an explicit `window.scrollTo` / `scroll` / `scrollBy` reads the position it produced and
  applies it once more, through the raw call, in the next animation frame; that second
  application is skipped if the scroll generation has changed since, and it disarms the flag.
- **Red before, green after.** Without the fix the `[ordinary-task]` arm failed in 3 of 3
  runs (commit before this one). With it, both arms passed in 30 of 30 runs of the test
  alone, and the whole file read `20 passed` in 10 of 10 runs. The earlier version of the
  test had failed 3 of 8 whole-file runs.
- **The database failure that blocked this branch's gate** (a test reaching the checkout's
  `db/resume.sqlite`, which was at migration `0017` while `main` stopped at `0016`) went
  away when PR #264 merged and this branch was rebased:
  `tests/test_app_security.py::TestConfigRouteContainment::test_reaching_value_writes_inside_configs_dir`
  failed 5 of 5 before and passed after. The cause, a test that can reach the real database
  at all, is not fixed and is not this item.
- **Not seen when this was written:** any CI run of the new test or of the fix.
- **Left open, not filed as items:** the CI behaviour of the removed first instrument was
  never observed; `switchTopTab`'s raw cancel line is, by the probe, not what stops a moving
  scroll, and was left as it is; none of the four smooth `scrollIntoView` sites honours
  `prefers-reduced-motion` (the dossier's O-4 already says so).
