```toml
schema = 1
id = 229
kind = "item"
title = "Merge guard: other ways to split a command across heredoc lines were left unprobed when item 211 closed"
status = "watching"
decision_owner = "agent"
branches = ["chore/a3-frozen-lines-migration"]
refs = [
  "scripts/enforcement/guards/block_merge_to_main.py",
  "docs/dev/work/items/0211-merge-guard-heredoc-line-continuation-hides-an-expansion.md",
]
summary = "Item 211 closed with three heredoc split forms unprobed and the `git -C $DIR` row untraced; carried here."
```

Filed 2026-12-15 by unit a3-2 of run `loop-2026-12-15`. Item 211 is closed, and its resolution says "Three other
ways to split a command across heredoc lines were not probed and are not covered by this close." A closed item is
not a home for an open concern, so it is carried here.

## Declared, not probed

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:561 (session `e265219a`): "a `$(` split across lines, a newline inside quotes, `<<-` with tabs, a heredoc the guard does not
  recognise. Why the `git -C $DIR` row blocks is still untraced."
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:603 (session `ab3743fb`): "Item 211's table has six rows and one finding. Why the `git -C $DIR` row blocks was not traced. Other
  ways to split a command across heredoc lines were not probed. The mechanism named in the item is read from the code,
  not confirmed by changing it."

## What it means

Watching. Each form is a possible way past the guard on `main`; none has been seen used. Probing them is a
throwaway-repo test per form against the guard, then a fix only for a form that gets through.

## Updates
