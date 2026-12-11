```toml
schema = 1
id = 210
kind = "item"
title = "block-merge-to-main judges the word main, not where a merge lands"
status = "open"
decision_owner = "agent"
branches = ["fix/merge-guard-direction"]
refs = [
  "scripts/enforcement/guards/block_merge_to_main.py",
  "docs/dev/diagnosis/merge-guard-direction.md",
  "docs/dev/diagnosis/unattended-run-2026-12-09.md",
]
summary = "Blocks merging main INTO a feature branch; allows checkout/cd to main then merge. Both observed; fix on the branch."
```

Filed on 2026-12-11 on `fix/merge-guard-direction`. Evidence, the probe table and the design:
`docs/dev/diagnosis/merge-guard-direction.md`.

- **False positive (known since 2026-12-09):** on a feature branch, any `git merge` that names `main` is refused,
  so a branch cannot be brought up to date locally. Sessions used `gh pr update-branch` instead.
- **Hole (found 2026-12-11):** from a feature branch, a command that gets onto `main` and merges in the same line is
  allowed: `git checkout main && git merge x`, `git switch main; git merge x`, `git -C <main worktree> merge x`,
  `cd <main worktree> && git merge x` and four more shapes (eight in all). The owner chose "Fix it on the same
  branch (Recommended)".
- **A second, older hole (found 2026-12-11 while writing the tests):** on `main`, a merge inside a `$(...)` in the
  arguments of `echo` or `printf` is allowed. The owner was not asked about this one; it is fixed on the same branch
  by one fail-closed check in the same function, and reported.

Related, closed: items 136 (merge text in arguments) and 149 (git global options).

## Updates

### 2026-12-11 -- filed on `fix/merge-guard-direction`, dossier first
