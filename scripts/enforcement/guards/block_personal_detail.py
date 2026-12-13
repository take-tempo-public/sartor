"""block-personal-detail guard (owner-directed 2026-12-12; the commit-time half of item 213).

Refuses a `git commit` whose staged files hold a finding of the personal-detail check: a
local account path, a `pytest-of-<name>` temp folder, or an address that is on no allow-list.

**Why (C-11: a recurrence gets a gate, not a note).** The gate test
(`tests/test_personal_detail_check.py`) stops a finding before a merge. Before this guard
nothing stopped it before the commit, so a captured log could be committed locally and pushed
to a branch of a public repository, where it is public by the time CI fails. That happened
with captured UX logs on 2026-12-12 (caught before the push, by hand).

**One set of patterns.** The search, the allow-lists, the exempt paths and the report are
`scripts/enforcement/personal_detail.py`'s (`scan_blobs`, `is_exempt`, `format_report`).
This module only decides *what to read*: the staged version of each staged file.

**Cost.** Two git processes whatever the number of staged files: one listing
(`gitutil.staged_paths`) and one batched read (`gitutil.staged_blobs`). No scan of the whole
tree; the gate test does that. A hook that outruns its timeout does not block, so the cost is
part of the guard, and `tests/test_personal_detail_commit_guard.py` pins the process count.

**The report never holds the value.** File, line and kind only, as `format_report` writes
them: the hook's output lands in transcripts and terminals.

**Known limits (C-0).**
- The Claude Code check runs before the command does, on the index as it is then. So
  `git commit -a`, `git commit <path>`, and `git add … && git commit` in one command are
  judged on what was staged *before* the command, which may be nothing. The `.githooks`
  pre-commit hook runs inside git, after the staging, and sees all three; it is opt-in
  (`git config core.hooksPath .githooks`).
- `git commit --no-verify` skips the git hook. The gate test and CI remain.
- It reads the repository at the payload's `cwd`. A command that commits somewhere else
  (`git -C <dir> commit`, `cd <dir> && git commit`) is checked against the wrong index.
- Outside a repository, or when git cannot be run, it allows: there is nothing to read.
- A staged path holding a newline is not read.
- Every limit of the patterns themselves carries over; see `personal_detail.py`.
"""

from __future__ import annotations

import os
import re
from typing import Any

from scripts.enforcement import gitutil, personal_detail
from scripts.enforcement.guards.result import GuardResult

_GIT_COMMIT_RE = re.compile(r"\bgit\s+commit\b")


def check_staged(cwd: str | None = None) -> GuardResult:
    """Decide over the staged files of the repository at `cwd` (default: the process's)."""
    paths = [path for path in gitutil.staged_paths(cwd) if not personal_detail.is_exempt(path)]
    if not paths:
        return GuardResult.allow()
    found = personal_detail.scan_blobs(gitutil.staged_blobs(paths, cwd))
    if not found:
        return GuardResult.allow()
    return GuardResult.block(
        "BLOCKED (block-personal-detail): a staged file holds a local account path, a "
        "pytest temp folder name or an address that is on no allow-list.",
        *personal_detail.format_report(found).splitlines(),
        "Fix the file, re-stage it (git add), then commit again. The staged version is what "
        "is read, not the working file.",
    )


def claude_check(payload: dict[str, Any]) -> GuardResult:
    """Claude PreToolUse adapter: only act on `git commit` Bash invocations."""
    tool_input = payload.get("tool_input") or {}
    command = tool_input.get("command", "") or ""
    if not _GIT_COMMIT_RE.search(command):
        return GuardResult.allow()
    cwd = payload.get("cwd") or ""
    return check_staged(cwd if cwd and os.path.isdir(cwd) else None)


def git_precommit_check() -> GuardResult:
    """Native git pre-commit adapter: the hook fires only for a commit, in the repository."""
    return check_staged()
