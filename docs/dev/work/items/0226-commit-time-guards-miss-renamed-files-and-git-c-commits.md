```toml
schema = 1
id = 226
kind = "item"
title = "Commit-time guards miss a renamed-and-edited file, and ruff-changed misses `git -C <dir> commit`"
status = "watching"
decision_owner = "agent"
branches = ["chore/a3-frozen-lines-migration"]
refs = [
  "scripts/enforcement/gitutil.py:68-80",
  "scripts/enforcement/guards/ruff_changed.py:21",
  "scripts/enforcement/guards/block_personal_detail.py:62",
]
summary = "staged_files drops a renamed+edited file (R status); ruff-changed's commit regex is narrower than the newer guard's."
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
