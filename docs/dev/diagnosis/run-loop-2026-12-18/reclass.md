# Run loop-2026-12-18, unit reclass

Branch `chore/run-loop-2026-12-18`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-18.md`.

## What was done

The owner's answer 8 ("The report's list (Rec.)"): items 107, 171, 199, 201, 206, 207, 209, 215, 216 and 217 moved
from `open` to `blocked`, each with the `blocked_on` text of its row in
`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:52-66`, and an Updates entry citing the row and the answer.

- Item 207: the row was conditional on PR #285 merging. `gh pr view 285 --json state,mergedAt` gave
  `{"mergedAt":"2026-12-16T19:31:13Z","state":"MERGED"}`, so the row applies.
- Item 209: the brief's wording, not the report's (the report named a branch that was never cut):
  "the owner's decision on the two trap cells (handoff run-loop-2026-12-17.md part 1 line 2)".
- Item 171, re-measured: `gh pr list --state open --author app/dependabot --limit 200` lists **20** open PRs
  (report 19 on 2026-12-16; the summary said 16), oldest created 2026-07-13T18:40:02Z. Summary corrected to 20.
- Item 217, re-measured: `gh api "repos/{owner}/{repo}/code-scanning/alerts?state=open&per_page=100" --paginate`
  returns **311** open alerts: 48 high, 38 medium, 225 with no security severity (same as the report). Summary
  corrected from 276/46 to 311/48.

`python -m scripts.work_items check`: `work_items: OK (237 files)` (after `board --write`; the first check, run
before the board was rewritten, failed only on "BOARD.md is stale"). Board header after `board --write`:

    **Open 10 / 10 ceiling** | Blocked 14 | Deferred 13 | Watching 53 | Epics 7 | Closed 131

The plan expected about 10; the figure is 10, at the ceiling. (The motion unit's card said "Open 20"; 20 − 10 = 10.)

The edits were made by one throwaway script (not committed) that rewrote the ten item files; no gated surface was
touched. Free memory before the fast gate: 3.39 GB.

## Stops and refusals

The item-87 witness paused the first Write once (expected); re-run. No other refusal.

## Not seen

Whether each `blocked_on` reason is still what blocks the item today was not re-checked beyond 207's merge and the
two counts; the rows' other evidence is the report's of 2026-12-16. No item's content beyond the header and the
Updates section was read or changed.
