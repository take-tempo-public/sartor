```toml
schema = 1
id = 250
kind = "item"
title = "The CI secrets scan passes with zero files scanned when git ls-files fails"
status = "watching"
decision_owner = "agent"
branches = ["chore/run-a3-commit-gate"]
refs = [
  "scripts/enforcement/ci_backstop.py",
  "scripts/enforcement/__init__.py",
  "docs/dev/diagnosis/run-a3-commit-gate/pr50.md",
]
summary = "ci_backstop lists no files when git ls-files fails, so the scan would say 0 files, clean, and pass. Read, not seen."
```

**Found** in unit `pr50` of run `a3-commit-gate` (2026-12-23), by reading the code. `ci_backstop.py:_tracked_files`
returns an empty list when `git ls-files` fails, so `main` would report a clean scan of 0 tracked files and exit 0.
**Not seen happening**: it needs git to fail inside a CI checkout.

**What would close it:** the scan refuses when the listing fails or is empty, with a test that fails without the change.

**Beside it, one stale sentence:** the docstring of `scripts/enforcement/__init__.py` calls `ci_backstop.py` inert until
the git remote activates. It runs in CI's `quality` job today (unit `govtext`).

## Updates

### 2026-12-23 -- filed at the close-out of run `a3-commit-gate`

`watching`: nothing is being built. The parked commit `12830462` (item 50) edits the same file, so do this after the
owner decides on it.
