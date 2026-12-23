```toml
schema = 1
id = 226
kind = "item"
title = "Commit-time guards miss a renamed-and-edited file, and ruff-changed misses `git -C <dir> commit`"
status = "closed"
decision_owner = "agent"
branches = ["chore/a3-frozen-lines-migration"]
refs = [
  "scripts/enforcement/gitutil.py:68-80",
  "scripts/enforcement/guards/ruff_changed.py:21",
  "scripts/enforcement/guards/block_personal_detail.py:62",
]
summary = "staged_files drops a renamed+edited file (R status); ruff-changed's commit regex is narrower than the newer guard's."
resolution = "staged_files lists a renamed-and-edited file under its new name, and every commit-time hook reads one shared pattern (gitutil.GIT_COMMIT_RE) that matches git -C <dir> commit and git -c k=v commit."
verified_by = [
  "tests/test_commit_guards_item226.py",
  "tests/test_shared_commit_pattern.py",
  "docs/dev/diagnosis/run-a2-guards/commit226.md",
]
```

Filed 2026-12-15 by unit a3-1 of run `loop-2026-12-15`, from `docs/dev/handoffs/run-queue-loop.md@0b449e16`:326 (session `e14eb9d9`, branch 1 of
`feat/personal-detail-check`): "`ruff-changed` still matches the narrower `git commit` pattern the new guard widened
... `staged_files` with its `ACM` filter may drop a file that was renamed and edited (read from code, not
reproduced)."

## Seen

- **The rename gap, reproduced.** `gitutil.staged_files` runs `git diff --cached --name-only --diff-filter=ACM`
  with rename detection left on (`scripts/enforcement/gitutil.py:75`). In a throwaway repository, `git mv a.py b.py`
  plus one appended line, staged, gave `git diff --cached --name-status` -> `R063	a.py	b.py` and an **empty** ACM
  list. Its callers are `block_secrets.py:88`, `route_security_lint.py:89`, `ruff_changed.py:84,93` and
  `validate_context.py:75`: none of them sees such a file at commit time. The personal-detail reader does not have
  the gap; `gitutil.staged_blob_ids` passes `--no-renames` (`gitutil.py:92`, `:111`).
- **The pattern gap, read from code.** `ruff_changed.py:21` is `\bgit\s+commit\b`; `block_personal_detail.py:62`
  is `\bgit\b[^;&|\n]*\bcommit\b`, which also matches `git -C <dir> commit`. Not reproduced through the hook.

## What it means

The gate and CI still run ruff and the tracked-file checks on the whole tree, so this is a commit-time gap, not an
unguarded path to `main`. Watching until a commit is seen to pass a guard this way, or a guard change is in hand.

## Updates

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-guards` (round 1, "The owner's picks, 2026-12-18"): "Yes, all, test first" (rec.).
- **Run:** A2 ("Guards"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

**Mapping basis, stated:** the card's id does not carry this item's number, and its text was not read (the run brief forbids reading the page). The doc's 2026-12-17 run A row groups "Guards that false-block or go quiet (53, 226, 227, 229, 234)" with the cards it waits on, `a1-guards` among them. That this card covers this item is this unit's reading of that row, not a quoted fact.

### 2026-12-21 -- both gaps reproduced through the live hook and fixed red-first (run `a2-guards`, unit `commit226`)

Through `hook.py bash-dispatcher` on a throwaway repository: a file staged as `R089` (renamed plus an `import os`) passed `ruff-changed` with exit 0, and so did `git -C <dir> commit` and `git -c k=v commit` with a staged lint error that blocks `git commit`. The pattern gap, filed as "read from code", is now observed. Fixed: `gitutil.staged_files` passes `--no-renames` (a pure rename is now checked too, as a new file is), and `ruff-changed` uses `block-personal-detail`'s commit pattern. Red: `5 failed, 6 passed` (`tests/test_commit_guards_item226.py`); after: `11 passed`, and the reproduction blocks all four. Still open, stated: `git -C <dir> commit` is judged on the session's index, not `<dir>`'s, in both guards. Evidence: `docs/dev/diagnosis/run-a2-guards/commit226.md`, consumers `docs/dev/blast-radius/run-a2-guards.md`. Status unchanged here; the close-out makes the call with the owner.

### 2026-12-23 -- closed (run `a2-guards`, close-out)

Closed by the owner, question dialog, 2026-12-23: "Close all four (Recommended)". Units `commit226` and the shared-pattern follow-on. **Left, stated:** `git -C <dir> commit` is matched but judged on the session's index, not `<dir>`'s (`staged_files` takes no `cwd`); `block-personal-detail` states the same limit. Evidence: `docs/dev/diagnosis/run-a2-guards/commit226.md`.
