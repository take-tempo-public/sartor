# Run a3-commit-gate, unit items6

Branch `chore/run-a3-commit-gate`. The run's brief is `docs/dev/diagnosis/run-a3-commit-gate.md`.

Handoff line 6 is built. The owner's pick, quoted from the plan: "Line 6: work_items check at commit (Recommended)".
It has no board item, so no item's status changed.

## What was built

`scripts/enforcement/guards/block_failing_work_items.py`, run by `git_hook.py`'s `_pre_commit` after
`block_stale_handoff_stamp`. When a file under `docs/dev/work/` is staged (added, changed or deleted) and
`work_items check` fails, the commit is refused with the check's own messages and the command that regenerates the board.

- **Nothing restated.** It calls `scripts/work_items.py`'s `check`, unchanged, with the board deferral marker the
  command-line check also reads.
- **It refuses when it cannot read** the index or an item file.
- **Docs.** The reach table in `enforcement.md`, the guard table in `tooling.md`, `.githooks/README.md`, the
  `pre-commit` header and the coverage test. No gated surface was edited, so the dossier has no new row.

The class it closes is commit `d6f52542`, which staged items and `BOARD.md` while the check was failing.

## Red first

Against the committed code, `tests/test_work_items_commit_guard.py` gave `7 failed, 4 passed`. The five refusal tests
that go through the hook failed with `assert 0 == 1` / `where 0 = _pre_commit()`; the unreadable-index and cost tests
failed because the module did not exist. The four that passed are the commits that must go through. With the guard, the
new file and six related test files gave `154 passed, 2 skipped`.

## Proof on a throwaway clone, before the live tree

A clone with `core.hooksPath .githooks`, holding this change, and real `git commit` calls:

| Commit | Exit |
|---|---|
| This unit's own files, no work file staged | 0 |
| An item's title changed, the board not regenerated | 1, "BOARD.md is stale" |
| The same, with the board regenerated and staged | 0 |

## What one run costs

Three runs in that clone, 249 items: 71 to 82 ms when no work file is staged (one git call), 209 to 231 ms when one is,
the import of `work_items` included each time. A whole commit with every hook took 2.3 s.

## Refusals

None.

## Limits, and what was not seen

- It judges the working tree, not the index. A regenerated board left unstaged passes here; a test pins that. An
  unstaged broken item refuses the commit of a different, sound one.
- It binds a clone with the hooks on. `--no-verify` skips it; the gate still runs the same check.
- No Claude Code adapter: such a check runs before the command stages anything.
- Linux was not run here; CI has not seen this branch.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
