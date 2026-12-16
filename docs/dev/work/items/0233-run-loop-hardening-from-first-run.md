```toml
schema = 1
id = 233
kind = "item"
title = "The headless loop let a unit finish unchecked, a pushed unit skip CI, and one park end the run"
status = "closed"
decision_owner = "agent"
branches = ["feat/run-loop-hardening"]
refs = [
  "scripts/run_queue.py",
  "scripts/run_loop.py",
  "scripts/gate.py",
  "docs/dev/run-unit-orientation.md",
  "docs/dev/unattended-runs.md",
  "docs/dev/blast-radius/run-loop-hardening.md",
]
verified_by = [
  "tests/test_run_queue.py::TestDoneNeedsAFastGate",
  "tests/test_run_queue.py::TestGreenNeedsCi",
  "tests/test_run_queue.py::TestAfter",
  "tests/test_run_queue.py::TestPerUnitRunLog",
  "tests/test_run_loop.py::test_a_unit_that_ends_at_pushed_is_stopped",
  "tests/test_run_loop.py::test_a_park_skips_its_dependents_and_runs_later_independent_units",
  "tests/test_gate_result_and_hooks_path.py::TestFastScope",
]
summary = "Run loop-2026-12-15: done needed no repo-wide check, CI was never awaited, a park ended the run."
resolution = "done needs gate --fast; a pushed unit must reach green (ci_wait); after-dependencies; per-unit logs."
```

Filed 2026-12-15 from the record of run `loop-2026-12-15`, the first real run on
`scripts/run_loop.py`. The owner chose all four mechanisms, attended, before the next run
(plan of session `0c15a064`, question dialog of 2026-12-15).

## Seen

From `docs/dev/diagnosis/run-loop-2026-12-15.md` and the commits that landed the run:

1. **A `done` unit with no repo-wide check.** b1 ran only its own files' tests and ended `done`.
   b2's gate then failed at `test_relevant_overrides_equal_wiki_cited_mixed_files` (b1's cite),
   so b2 and h parked and the branch did not land overnight. Fixed in the morning by `532622e6`.
2. **A mypy run narrowed to two files.** b2's first gate failed `mypy .` on a test (`41a7c177`).
3. **No pushed unit waited on CI.** The required CodeQL check flagged a3-3's new test after the
   run (`3987aca2`, alert 497).
4. **One park could end the run.** `next_unit` returned None at the first pending unit not
   marked independent, even with independent units after it (`scripts/run_queue.py`, before
   this branch, the `parked_before` loop).
5. **One shared run log.** Three branches appended to it, and the morning merges needed two
   merge-from-main commits (`30fa69ee`, `49ae8de1`).

## Built

- `python -m scripts.gate --fast`: every step but the UX tier. Its record says `"scope": "fast"`.
  Plain `--result` refuses it; `--result --fast` accepts a fast run or a full one.
- `run_queue.py`:
  - `done` needs the fast gate;
  - a new status `green` needs the PR's head to be HEAD and `ci_wait` exit 0. `pushed` is no
    longer finished. One fix round after a red CI, then a park;
  - units name `after` (only earlier units). A park blocks its dependents, transitively, and
    nothing else. A queue made before `after` keeps its meaning;
  - one entry file per unit (`run_queue.py entry`), and only that file may follow the gate;
  - `wait-ci`.
- `run_loop.py` stops a unit that ends at `pushed` (exit 5).
- Prose, labelled unenforced, in `unattended-runs.md` and `run-unit-orientation.md`: each stop
  rule names its harm; behaviour the run cannot observe gets the narrowest setting; `python -m
  ruff` and whole-tree mypy; gated surfaces edited only with Edit or Write.

Tests went red first (`73 failed, 74 passed`), then green. A mutation check of 23 mutations of
the new code killed all 23.

## Seen while building: an idle session compacts and writes to the shared tree

During this branch, session `9d6a37fd` sat idle in the same checkout. It had finished its work
at 04:37Z (its transcript's `away_summary`). At 04:56:11Z its PreCompact hook appended a
`compacted` row to its own tracked ledger file, `docs/dev/ledger/9d6a37fd-….jsonl`. The row
carries `"branch": "feat/run-loop-hardening"`, the branch checked out at the time, not that
session's. Its transcript
(`~/.claude/projects/C--Dev-sartor/9d6a37fd-5612-4b36-b97c-e8b3afcfc7a6.jsonl`) at 04:56:33Z:

```
system compact_boundary  {"trigger": "auto", "preTokens": 302930, ...}
system informational  Compacted while idle, before the prompt cache expired -- turn off with "idleCompaction": false in settings.json
```

So the harness compacts an **idle** session, and the hook writes a tracked file into whatever
tree that session shares. On a run night, any idle session in the clone can dirty the tree a
unit is gating. `gate --result` then reads STALE, `mark gated` is refused, and the unit parks.
Not seen happen in a run; seen here, beside a branch about to gate. The owner's picks
(2026-12-15, question dialog):
- "idleCompaction off": set in the user settings;
- "Sitting rule: close other sessions": in `unattended-runs.md`, unenforced;
- "File an item for a hook fix": item 234;
- the row itself was committed on this branch, as a true record ("Commit it here, explained").

## Not done

- The board conflict when two branches add items: no mechanism (dossier, `## Deferred`).
- Stacked pushed units: CI runs only on PRs to `main` (item 224); the sitting plans every pushed
  unit's branch from `main`.
- Whether the stop-rule and narrow-setting rules hold is unenforced; nothing checks a plan for
  them.
