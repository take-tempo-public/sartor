```toml
schema = 1
id = 258
kind = "item"
title = "Run state on the page outlives its run: an undecided refinement survives Start new tailoring, and a late generate lands under another profile"
status = "open"
decision_owner = "agent"
branches = ["chore/run-d1-correctness"]
refs = [
  "static/app.js",
  "docs/dev/diagnosis/run-d1-correctness/page228.md",
  "docs/dev/handoffs/run-d1-correctness.md",
]
summary = "A pending refinement shows in the next application; a late generate shows the old profile's document."
```

Filed on 2026-12-28 on `chore/run-d1-correctness`, at the close-out of run `d1-correctness`, on the owner's pick
"Bundle into 4 items (Recommended)" (question dialog, 2026-12-28). It bundles lines 2 and 3 of part 1 of
`docs/dev/handoffs/run-d1-correctness.md` as that handoff stood at `8bb894b1`. The evidence is unit `page228`'s entry.

## Seen

1. **An undecided refinement proposal survives "Start new tailoring".** The next application's Compose shows it, with
   its Accept button. Seen by unit `page228` with the page's two variables set by hand; Accept was not clicked.
2. **A generate that answers after a profile switch opens step 6 with the old profile's document under the new
   profile.** Seen by unit `page228` with a held request. Older than run `d1-correctness`.

## Read, not run

- The likely fix for point 1 moves two lines from `onUserSelect` into `_resetRunState` (`static/app.js`).
- Since item 228's fix, a generate still running when a new run is started comes back without its application id, so
  no styled preview and no Mark submitted.

## What would close it

A browser test for each point that fails on today's code, and the fix. Point 1 was recommended as the first unit of
the next unattended run. Point 2 is a concurrency fault and was recommended for run E (`fix/*`, evidence first); if
it is left there, this item says so when point 1 closes.

## Updates
