```toml
schema = 1
id = 246
kind = "item"
title = "run-unit-orientation.md says to start the gate \"in the background\" and names no method; n1-baseline-pipeline.md names one and forbids the harness's background mode"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-19", "chore/run-a4-leftovers"]
refs = [
  "docs/dev/run-unit-orientation.md:88",
  "docs/dev/n1-baseline-pipeline.md:206-219",
  "docs/dev/diagnosis/run-loop-2026-12-19/limits.md",
]
summary = "Two pages a unit reads disagree on how to launch the gate; the orientation should cite the one method."
resolution = "The orientation's gate step gives the nohup launch line, says never the harness's run_in_background, and cites the n1 page's Gate #1. A test keeps the two pages in agreement."
verified_by = [
  "tests/test_n1_pipeline.py::TestRunbookDoc::test_the_unit_orientation_cites_this_launch_method",
]
```

Filed on 2026-12-20 on `chore/run-loop-2026-12-19` (unattended run `loop-2026-12-19`, unit `closeout`), from unit
`limits`' entry ("Not acted on, and why", third bullet), which left it for the close-out because neither page was that
unit's to rewrite.

## Seen (read at `d0c0aa2a`)

- `docs/dev/run-unit-orientation.md:88` (§4 step 1): "Then start the gate in the background, its output to a log file
  in your scratchpad." No method is named.
- `docs/dev/n1-baseline-pipeline.md:206-219` (Gate #1): "in the main loop, literally this, no variants": `nohup python
  -m scripts.gate > gate1.log 2>&1 &` from a foreground call, and "**never** the harness's `run_in_background`". The
  waiting half on the headless loop is `python scripts/run_queue.py wait-gate <log>`, which both pages name.
- Item 83 (closed, the owner accepted the prose launch method as a limit on 2026-12-18) is why there is no launcher
  script to cite instead.

## What it means

Watching. Every unit of run `loop-2026-12-19` gated and passed, so the gap cost nothing that night; a unit that picks
the harness's background mode meets item 83's old findings (a wrapper exit read as the gate's). The fix is one
sentence in the orientation citing the n1 page's launch line, or the reverse; a doc-only change with no test to make
red, unless a doc lint pins the cite.

## Updates

- **2026-12-24 (run `a4-leftovers`, unit `orient246`): closed.** The texts did not conflict: "in the background" left the
  method open, and the n1 page fills it. The practice did conflict. The seven units of run A3 that ran a gate all
  used the harness's background mode (read from the session logs), and none of those gates was killed.
  The kill that made the n1 page forbid that mode is F13 in `docs/dev/epic-a-chain-design-corrections.md`. The test checks the text; nothing checks
  which method a unit uses.
