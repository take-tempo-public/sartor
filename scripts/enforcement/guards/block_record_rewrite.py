"""block-record-rewrite guard: an Edit or Write may not rewrite a frozen record (item 206).

The rule itself, what is frozen, the own-branch exemption and the owner's way through live in
`scripts/enforcement/record_rules.py`; this module is the two adapters over it. The gate's
branch check reads the same module, so a write this guard never sees (Bash, sed, a script, a
subagent in another tool) is still judged before a merge.

* **Claude PreToolUse (Edit|Write):** works out the text the call would leave in the file and
  judges it. An edit to any path outside the frozen classes returns after two string searches:
  no stat, no git call.
* **git pre-commit:** judges each staged frozen path, so the rule binds a commit by any tool.
  One `git diff --cached` per commit; nothing more unless a frozen path is staged.

Fail directions, stated: a payload with no usable path, an Edit whose `old_string` is not in
the file (the tool fails that call itself), and a repository with no `main` to compare against
are allowed. A guard error is a block (the dispatcher's rule, item 227), and that includes a
git read that fails (`record_rules.GitReadError`).

Letter case: a case-insensitive filesystem opens `docs/dev/HANDOFFS/x.md` as the frozen file,
so the path is judged under the casing git tracks it by.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import scripts.enforcement.record_rules as record_rules
from scripts.enforcement.gitutil import repo_root
from scripts.enforcement.guards.result import GuardResult

#: Windows. (macOS's default volume is case-insensitive too, and `normcase` does not say so:
#: there the guard judges the spelling it is given, and the pre-commit and gate checks, which
#: read git's own paths, are what catch a respelled rewrite. A stated limit.)
_CASE_INSENSITIVE = os.path.normcase("A") != "A"


def _read(path: Path) -> str | None:
    try:
        # newline="" keeps the file's own line endings, so an Edit's old_string is matched
        # against what the tool sees; `record_rules.judge` folds CRLF itself.
        with path.open(encoding="utf-8", errors="replace", newline="") as handle:
            return handle.read()
    except OSError:
        return None


def _blocked(rel_path: str, why: str) -> GuardResult:
    # ASCII only: hook stderr lands on a cp1252 console on Windows.
    return GuardResult.block(
        f"BLOCKED (block-record-rewrite): {rel_path} is a frozen record -- {why}.",
        record_rules.WAY_THROUGH,
        "Evidence: docs/dev/diagnosis/run-a2-guards/record206.md (item 206). There is no "
        "escape hatch: the errata file is the way to correct a record.",
    )


def _proposed(tool_input: Mapping[str, Any], path: Path) -> tuple[bool, str | None]:
    """`(known, text)`: the text the call would leave in `path`; `known` False when the call
    cannot be worked out here (then the tool's own failure, not this guard, decides it)."""
    content = tool_input.get("content")
    if isinstance(content, str):
        return True, content  # Write
    old, new = tool_input.get("old_string"), tool_input.get("new_string")
    if not isinstance(old, str) or not isinstance(new, str) or not old:
        return False, None
    current = _read(path)
    if current is None or old not in current:
        return False, None
    if tool_input.get("replace_all"):
        return True, current.replace(old, new)
    return True, current.replace(old, new, 1)


def decide(tool_input: Mapping[str, Any], env: Mapping[str, str]) -> GuardResult:
    """Pure-ish decision for one Edit or Write call (reads the file and git, writes nothing)."""
    raw = tool_input.get("file_path")
    if not isinstance(raw, str) or not raw:
        return GuardResult.allow()
    norm = raw.replace("\\", "/")
    if not record_rules.may_be_frozen(norm):
        return GuardResult.allow()
    root = repo_root(norm, env)
    try:
        rel_path = Path(norm).absolute().resolve().relative_to(root.resolve()).as_posix()
    except (ValueError, OSError):
        return GuardResult.allow()  # outside any repository this guard can name
    if not record_rules.frozen_ignoring_case(rel_path):
        return GuardResult.allow()
    if _CASE_INSENSITIVE:
        # The spelling may differ from git's in a folder or in the file name, and a lookup by
        # the wrong spelling reads as "not on main", which exempts the file. One git call, for
        # a path already known to be a candidate.
        rel_path = record_rules.tracked_spelling(root, rel_path)
    if record_rules.frozen_class(rel_path) is None:
        return GuardResult.allow()
    known, text = _proposed(tool_input, root / rel_path)
    if not known:
        return GuardResult.allow()
    errata = _read(root / record_rules.ERRATA_PATH)
    why = record_rules.judge_write(root, rel_path, text, errata)
    return GuardResult.allow() if why is None else _blocked(rel_path, why)


def claude_check(payload: dict[str, Any], env: Mapping[str, str] | None = None) -> GuardResult:
    """Claude PreToolUse adapter: judge `tool_input` of an Edit or Write call."""
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, Mapping):
        return GuardResult.allow()
    return decide(tool_input, os.environ if env is None else env)


def git_precommit_check() -> GuardResult:
    """git pre-commit adapter: judge every staged path in a frozen class (cwd = the repo)."""
    repo = Path.cwd()
    staged = record_rules._git(repo, "diff", "--cached", "--name-only", "--no-renames", "-z")
    if staged.returncode != 0:
        return GuardResult.allow()  # not a repository: nothing is being committed here
    paths = [p for p in staged.stdout.split("\0") if p and record_rules.frozen_class(p)]
    if not paths:
        return GuardResult.allow()
    errata = record_rules.text_at(repo, "", record_rules.ERRATA_PATH)
    for rel_path in paths:
        why = record_rules.judge_write(
            repo, rel_path, record_rules.text_at(repo, "", rel_path), errata
        )
        if why is not None:
            return _blocked(rel_path, why)
    return GuardResult.allow()
