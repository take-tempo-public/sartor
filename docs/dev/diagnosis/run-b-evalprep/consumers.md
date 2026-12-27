# Run b-evalprep, unit consumers

Branch `chore/run-b-evalprep`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`. The work is item 194 scope 5's
list only: what uses `evals/fixtures/synthetic/`. **No consumer was changed**, no paid call, no golden cell went stale.

## What was done

- The list was derived again at `cd58377c`, by search and by running the non-UX suite with the directory removed. It is
  `docs/dev/blast-radius/synthetic-set-retirement.md`: 28 rows, each with a proposed decision.
- Item 194 has a dated update that points there.

## What run C should know first

1. **With the directory gone, a `--suite synthetic` run exits 0 having graded nothing.** A forgotten line in `ci.yml`
   would be a green `eval-smoke`. Make an empty selection an error before deleting anything.
2. **`corpus/role-summary-drafting/` has no other copy.** The three personas do: the anchor's nine files are the same bytes.
3. The old list missed the console's price table, four test files (one guards that table), and every doc, agent and command.
   It also named two files that read only the anchor.
4. Three choices are open, with recommendations, in the dossier's Deferred section.

## Evidence

The removal run, in a throwaway worktree: `105 failed, 6121 passed, 17 skipped, 1 xfailed in 1306.86s (0:21:46)`. The
gate on the same commit with the directory in place had 6226 passed, which is the sum of the two.

## Not seen

- The UX tier was not run with the directory removed.
- Consumers no test covers (CI, the smoke script, the avatar prompt line, docs) rest on the searches alone.
- Whether the two governance docs that name the set need the amendment ceremony.

## Stops and refusals

- The item-87 witness paused the first Write; re-run, it went through.
- The throwaway worktree was made and removed by this unit.
- Free memory at the fast gate's start and the gate's result are in the unit's card (the gate runs after this commit).
