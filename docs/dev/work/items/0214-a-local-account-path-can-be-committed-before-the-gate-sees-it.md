```toml
schema = 1
id = 214
kind = "item"
title = "A local account path can be committed and pushed before the gate sees it"
status = "closed"
resolution = "A commit-time guard, block-personal-detail, refuses a git commit whose staged files hold a finding of the item 213 check (feat/personal-detail-commit-guard, 2026-12-12). It runs in the Claude Code Bash dispatcher and in the opt-in .githooks pre-commit hook, on the staged version of each staged file. Not covered by this close: a commit that stages and commits in one command is seen only by the git hook; --no-verify skips the git hook; there is no edit-time guard."
verified_by = [
  "tests/test_personal_detail_commit_guard.py::TestStagedContentDecides::test_a_staged_finding_blocks",
  "tests/test_personal_detail_commit_guard.py::TestStagedContentDecides::test_the_staged_version_is_judged_not_the_working_file",
  "tests/test_personal_detail_commit_guard.py::TestWiring::test_it_runs_in_the_git_pre_commit_hook",
]
decision_owner = "agent"
branches = ["feat/personal-detail-commit-guard"]
refs = [
  "scripts/enforcement/guards/block_personal_detail.py",
  "scripts/enforcement/personal_detail.py",
  "scripts/enforcement/gitutil.py",
  "docs/dev/blast-radius/personal-detail-commit-guard.md",
]
summary = "A commit-time guard refuses a commit whose staged files hold a local account path; limits on the item."
```

Item 213's check runs in the gate and in CI. That stops a finding before a merge and not before
a commit: a captured log holding this machine's account path could be committed locally and
pushed to a branch of a public repository, where it is public by the time CI fails. Item 213's
resolution names the gap ("there is no commit-time or edit-time guard").

**Why a new item and not a reopened 213.** The owner was asked on the decisions page whether
item 213 should stay closed. The pick, saved 2026-12-13T04:13Z: "Leave closed". The card's
recommendation said the commit-time guard is its own branch.

## Updates

### 2026-12-12 -- filed and closed on `feat/personal-detail-commit-guard`

Owner, question dialog, 2026-12-12, choosing the run's scope: "Commit-time guard, Item 133
uncovered points, Item 105 education import, Item 107 account naming". On whether to build a
commit-time guard at all, earlier the same day: "yes".

**Built.** `scripts/enforcement/guards/block_personal_detail.py`, guard name
`block-personal-detail`. It lists the staged paths and reads the staged version of each with
one `git cat-file --batch` (two git processes whatever the file count), then runs item 213's
own search over them. The report gives file, line and kind, never the value.

**Seen** (2026-12-12, local Windows):

- `python -m pytest tests/test_personal_detail_commit_guard.py`: `20 passed`.
- A mutation run over that file (scratch script, not committed), each mutation followed by the
  tests it made fail:
  - reading the working file in place of the staged blob: 3 failed;
  - one git process per file: 1 failed (the process count);
  - reading the whole tree in place of the staged change: 1 failed;
  - no exempt paths: 1 failed;
  - a report that prints the value: 4 failed.
- The first run of the test file, before the guard existed, failed at import
  (`ImportError: cannot import name 'block_personal_detail'`). That shows only that the module
  was missing; the mutation run is what shows the assertions bind.

**Not covered** (also in the guard's docstring):

- The Claude Code check runs before the command, on the index as it is then. `git commit -a`,
  `git commit <path>` and `git add ... && git commit` in one command are judged on what was
  staged beforehand. The git hook sees them; it is opt-in.
- `git commit --no-verify` skips the git hook.
- A commit made in another directory than the session's is checked against the wrong index.
- A staged path that holds a newline is not read.
- Nothing runs at edit time. The gate test and CI still read every tracked file.
