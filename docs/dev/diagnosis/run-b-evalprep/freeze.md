# Run b-evalprep, unit freeze

Branch `chore/run-b-evalprep`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`. The work is item 194 scope 6:
the code that freezes `golden-v1`, and a check against git history so a frozen cell cannot be rewritten in place. **The
manifest stays `draft`.** No paid call, no cell, facts, prompt or `PROMPT_VERSION` change, so no cell went stale here.

## What was done (`evals/golden_set.py`)

- **`freeze`**, a function and a command. It runs `check_suite` and the history check first and writes nothing if either
  finds a problem, a waiver is left, or the suite has no cells. Run on the committed set today it refuses, as it should:
  the 96 stale cells.
- **Writers refuse a frozen suite:** `write_cell`, `write_pairs`, `write_manifest`, and `evals/golden_author.py`, which
  refuses before it builds a client, so no cell is paid for that could not be written.
- **`check_history`** finds the first commit reachable from HEAD whose manifest is `frozen` and holds the disk to it:
  every file by hash, and every manifest key. It finds a file rewritten together with its hash (which `check_suite`
  passes), a file added or removed, a set put back to `draft`, a second freeze, a deleted manifest, and a freeze that a
  merge dropped. It is part of `check`.
- **In the gate and CI:** `test_the_committed_suite_matches_its_frozen_version` has no skip and does not read
  `KNOWN_STALE`, so a stale line listed there cannot excuse a change to a frozen file.

Cost: three git reads over the 25 commits that touched the manifest, about 1 second in all on this machine.

## Red first

`11 failed, 14 errors` in `tests/test_golden_freeze.py` before the code existed. Failure lines:

```
AttributeError: module 'evals.golden_set' has no attribute 'freeze'
AttributeError: module 'evals.golden_set' has no attribute 'check_history'
```

These fail because the functions were missing, which proves little, so two things were checked after. The rewrite test
asserts that `check_suite` alone does not see the rewrite. And with `--full-history` removed from the code,
`test_a_merge_that_drops_the_freeze_is_found` fails. After: 25 passed; the other golden test files, the data-root and
the egress tests passed; `mypy .` clean.

## Consumers (C-10)

`evals/golden_set.py` is not on the gated-surface list (`scripts/enforcement/blast_radius.py`, read first). Searched
`check_suite`, `write_manifest`, `write_cell`, `write_pairs` in `*.py`, and pytest and gate calls in the workflows.

| Site | Decision |
|---|---|
| `evals/golden_author.py` main | changed: refuses a frozen suite before any request |
| `tests/test_golden_set.py`, `test_golden_author.py`, `test_golden_reachability.py` | unchanged: they write drafts, or freeze in one write, and still pass |
| `evals/runner.py` | unchanged: reads fixtures, never the status |
| `.github/workflows/ci.yml` `quality` | unchanged: it already fetches the full history |
| `evals/README.md` | changed |
| `docs/wiki/pages/eval-harness.md` | **deferred to `closeout`'s wiki pass**: it does not mention `freeze` or `check_history` |

## Limits, and what to know before run C freezes

- **A builder change after the freeze.** `check` rebuilds every cell with today's builder and facts, so a later fix that
  alters a cell turns the gate red, and the frozen files cannot be changed to match. The fix then has to apply to a new
  version only. How `golden-v2` keeps its own builder is not decided here.
- **Nothing reopens a frozen version**, by design (item 194, design doc 6.4). A freeze made by mistake can only be undone
  by dropping its commit before it reaches `main`.
- The check goes by path, so a suite moved to another directory starts again. It reads HEAD's history, so a rebase or an
  amend that removes the freeze commit removes the freeze. Protection of `main` covers the second.
- **A shallow clone now fails one gate test**, with `git fetch --unshallow` in the message. Passing there would mean not
  looking.
- Outside a git checkout a draft passes and a frozen suite is reported as not checkable.

## Not done

- The dashboard question in scope 6, how a slash-bearing `case_id` is shown. Neither the brief nor the plan gives it to
  this unit.

## Not seen

- The check has not run against a real frozen `golden-v1`, only throwaway repositories. Run C's freeze commit is the first.
- CI has not run on this; the pull request is `closeout`'s.

## Stops and refusals

- `block-long-bash-command` refused one long heredoc; the Write tool was used, as its message says.
- The item-87 witness paused the first Write; re-run unchanged, it went through.
- Free memory at the fast gate's start and the gate's result are in the unit's card (the gate runs after this commit).
