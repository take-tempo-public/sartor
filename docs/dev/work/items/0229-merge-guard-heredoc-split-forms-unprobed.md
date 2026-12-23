```toml
schema = 1
id = 229
kind = "item"
title = "Merge guard: other ways to split a command across heredoc lines were left unprobed when item 211 closed"
status = "closed"
decision_owner = "agent"
branches = ["chore/a3-frozen-lines-migration"]
refs = [
  "scripts/enforcement/guards/block_merge_to_main.py",
  "docs/dev/work/items/0211-merge-guard-heredoc-line-continuation-hides-an-expansion.md",
]
summary = "Item 211 closed with three heredoc split forms unprobed and the `git -C $DIR` row untraced; carried here."
resolution = "The seventh over-block (a heredoc only cat or tee reads, whose text holds a git merge line) is accepted as a limit and listed in docs/dev/tooling.md with its way round; every true positive still blocks."
verified_by = [
  "tests/test_merge_guard_heredoc_forms.py",
  "docs/dev/diagnosis/run-a2-guards/heredoc229.md",
]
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

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-guards` (round 1, "The owner's picks, 2026-12-18"): "Yes, all, test first" (rec.).
- **Run:** A2 ("Guards"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

**Mapping basis, stated:** the card's id does not carry this item's number, and its text was not read (the run brief forbids reading the page). The doc's 2026-12-17 run A row groups "Guards that false-block or go quiet (53, 226, 227, 229, 234)" with the cards it waits on, `a1-guards` among them. That this card covers this item is this unit's reading of that row, not a quoted fact.

### 2026-12-20 -- an over-block in the same heredoc handling, found by unit `limits` (run `loop-2026-12-19`, unit `closeout`)

Unit `limits` (`docs/dev/diagnosis/run-loop-2026-12-19/limits.md`, "A different over-block, not the sixth and not
accepted") probed `targets_main` at `80730320` and found the guard judges a heredoc's body whatever command reads it:
text fed to `cat` (written to a file, never run) blocks when any line before a merge line holds the word `cd`, even
in prose. Its own heredoc append was refused that way, and it wrote the file with the Edit tool instead. This item's
forms are ways past the guard; that one is the reverse, a harmless command refused. Recorded here because both come
from how the guard reads a heredoc, and run A2 (guards) owns both. Whether to accept it as a limit or fix it is the
owner's, and is on the close-out handoff `docs/dev/handoffs/run-loop-2026-12-19.md`, part 1. No status change.

### 2026-12-21 -- the owner's decision: this item's probes inform the over-block (branch `docs/run-a2-brief`)

The owner's decision on the seventh over-block (handoff part 1, line 3): **let this item's probes inform it**, rather
than accept or fix it now. Run `a2-guards` unit `heredoc229` (brief `docs/dev/diagnosis/run-a2-guards.md`) probes this
item's forms and the over-block together, on a throwaway repository, then applies the rule written in the brief: **fix the
over-block only if every true positive still blocks and no split form newly passes; otherwise accept it as a limit** and
document it in `docs/dev/tooling.md`, "What `block-merge-to-main` refuses that is harmless", beside the sixth. Until then it
is neither accepted nor fixed; write such text with the Edit or Write tool. No status change.

### 2026-12-23 -- closed (run `a2-guards`, close-out)

Closed by the owner, question dialog, 2026-12-23: "Close all four (Recommended)". The outcome is a documented limit, not a narrower guard: the owner's "accept the over-block as a limit" of 2026-12-21, after three rounds of ways past. An eighth harmless refusal met in unit `record206` (a read-only loop over `git merge-base` with positional parameters and the word "merge" in an `echo`) is filed on its own item at this close-out. Evidence: `docs/dev/diagnosis/run-a2-guards/heredoc229.md`.
