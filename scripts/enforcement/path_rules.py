"""Run a guard's own per-file decision over a finished change's files (item 50).

`require-evidence-before-fix` (C-7) and `require-consumer-enumeration` (C-10) each judge one
file path against the branch's dossier. Claude Code asks that question at each edit. Here the same
`decide` is asked about every path in a commit, so the rule holds for any tool that commits, and
for a shell write that no edit hook saw. No rule is restated here.

`judge_paths` takes the branch name from its caller, because a caller judging a pull request has a
detached checkout and must say which branch it is about. It is also what keeps the cost flat: with
the branch given, a decision starts no process, so a commit of a thousand files costs a thousand
small file reads and no more git calls than a commit of one.
"""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Protocol

from scripts.enforcement import gitutil
from scripts.enforcement.guards.result import GuardResult

#: How many refused paths a message lists by name.
_SHOWN = 20


class PathRule(Protocol):
    """A guard's `decide`: may `file_path` change on `branch`?"""

    def __call__(
        self, file_path: str, env: Mapping[str, str], branch: str | None = None
    ) -> GuardResult: ...


def judge_paths(
    rule: PathRule, paths: Iterable[str], branch: str, env: Mapping[str, str] | None = None
) -> GuardResult:
    """`rule`'s verdict on all of `paths`: the first refusal's message, then every refused path."""
    if env is None:
        env = os.environ
    refused: list[str] = []
    messages: tuple[str, ...] = ()
    for path in paths:
        result = rule(path, env, branch)
        if result.blocked:
            messages = messages or result.messages
            refused.append(path)
    if not refused:
        return GuardResult.allow()
    more = f" and {len(refused) - _SHOWN} more" if len(refused) > _SHOWN else ""
    return GuardResult.block(
        *messages, "", f"Files this refuses ({len(refused)}): {', '.join(refused[:_SHOWN])}{more}"
    )


def unread_index(name: str, exc: Exception) -> GuardResult:
    """Guard `name`'s refusal of a commit whose staged files it could not read (item 251).

    It claims only that nothing was checked, not that anything is wrong with the files.
    """
    return GuardResult.block(
        f"BLOCKED ({name}): the staged files could not be read ({exc}), so {name} did not check "
        "this commit.",
        "Run `git status` and `git fsck` to see what is wrong with the index, then commit again.",
    )


def not_utf8(name: str, dossier: Path, root: Path, exc: UnicodeDecodeError) -> GuardResult:
    """Guard `name`'s refusal of a dossier, or its template, that it cannot decode."""
    shown = dossier.relative_to(root).as_posix()
    return GuardResult.block(
        f"BLOCKED ({name}): {shown} is not valid UTF-8 (byte 0x{exc.object[exc.start]:02x} at "
        f"offset {exc.start}), so it could not be read.",
        "Save it again as UTF-8. A file that starts with 0xff or 0xfe is usually UTF-16, which "
        "Windows PowerShell's `>` writes.",
    )


def judge_commit(name: str, rule: PathRule, branch: str) -> GuardResult:
    """`rule` over what the commit being made changes (cwd = the repository's top level).

    An unreadable index is a refusal that says so, never a pass.
    """
    try:
        paths = gitutil.staged_changes()
    except gitutil.StagedReadError as exc:
        return GuardResult.block(
            f"BLOCKED ({name}): the staged files could not be listed ({exc}), so they were not "
            "checked. Run `git status`, then commit again."
        )
    result = judge_paths(rule, paths, branch)
    if not result.blocked:
        return result
    return GuardResult.block(
        *result.messages, "Stage the dossier with the change, then commit again."
    )
