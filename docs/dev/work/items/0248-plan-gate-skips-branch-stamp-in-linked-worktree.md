```toml
schema = 1
id = 248
kind = "item"
title = "The plan gate writes no branch stamp in a linked worktree, so an approval there does not retire when its branch merges"
status = "watching"
decision_owner = "user"
branches = ["chore/run-a2-guards"]
refs = [
  "scripts/enforcement/plan_gate.py",
  "docs/dev/diagnosis/run-a2-guards/dispatch227.md:59-65",
]
summary = "In a linked worktree the plan gate writes no branch stamp, so an approval outlives its branch's merge."
```

**Found** in unit `dispatch227` of run `a2-guards` (2026-12-21), by reading `plan_gate.py`'s reconcile step ("a
linked worktree is skipped") and observing this session's own checkout: its `.git` is a file, and after
`ExitPlanMode` no `.approved-branch-*` file was written. So the approval is not tied to the branch, and it is not
retired when the branch merges or is deleted.

**Why it matters.** The retirement of an approval once its branch has merged is what stops one plan's approval
covering the next branch's edits. In a linked worktree that stop is missing.

**Not fixed, and why.** The run's plan forbids an edit to the plan gate. Whether the gate should stamp in a linked
worktree, or refuse to approve there, is the owner's design call.

**Not checked:** how many sessions run in linked worktrees; whether an approval made in one has in fact been used by
a later branch.

## Updates

### 2026-12-23 -- filed at the close-out of run `a2-guards`

Filed from the unit entry's "Not in this unit's scope, filed at close-out" note. `watching`: nothing is being built.

### 2026-12-23 -- a second instance, from the sitting for run `a3-commit-gate`

The sitting's first approval was made in the linked worktree `sartor-monitor`, so by this item's finding it does not
retire. The owner moved the run to the main checkout, where the plan was approved again
(`docs/dev/diagnosis/run-a3-commit-gate.md`, "Where the run runs"). No status change.
