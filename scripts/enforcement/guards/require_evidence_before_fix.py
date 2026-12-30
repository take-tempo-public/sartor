"""require-evidence-before-fix guard — charter **C-7**, "evidence before mechanism".

On a `fix/*` branch, block edits to **production code** until
`docs/dev/diagnosis/<branch-slug>.md` exists with a filled-in `## Observed` section.

**Why this is a hook and not a paragraph.** The guidance already existed —
`docs/dev/AGENT_FAILURE_PATTERNS.md` §5a (diagnostics-as-fix), §5b (cascading fixes), §5e
(misplaced confidence) — and an agent read it, judged it inapplicable, and shipped two
confidently-wrong fixes for a bug it had never once observed. Both fixes were for *real*
defects, which is exactly what made them so convincing; neither was **the** defect. A day and
~30% of a weekly token budget, no solution. The failure mode *is* an agent deciding the rule
does not apply this time, so the rule cannot be advice. See
`docs/dev/diagnosis/compose-summary-draft-settle-hole.md`.

**There is no escape hatch, and none is needed** — unlike `CLAUDE_ALLOW_MAIN_EDITS=1` or
`CLAUDE_CONFIRM_MERGE=1`, this guard can never wedge you. Docs and tests stay writable
(exemptions below), so the way through is always open and is always the same: **write down
what you saw.** If you cannot fill in `## Observed`, you have not looked yet — and that is the
finding, not an obstacle to it.

**At `git commit` too (item 50).** `git_precommit_check` asks this same `decide` about every
path the commit changes, for any tool that commits in a clone with `core.hooksPath` set. It
judges a finished change: it proves the dossier is there, not that it was written first, and it
reads the dossier from the working tree, so one left unstaged passes. `ci_backstop.py` asks it
again about every file a pull request changes, where nobody can skip it.

Exemptions, each load-bearing:
- `docs/**` — **the dossier lives here.** Block it and the guard forbids its own remedy.
- `tests/**` — **the instrument and the reproduction are tests.** C-7's first clause is "the
  first commit is the instrument, never the fix"; blocking tests would forbid the very thing
  the clause demands.
- any `*.md` — CHANGELOG, ledger, notes. Nothing to gain by blocking prose.
- `.claude/plans` — plan files must always stay writable (same carve-out every guard makes).
- not a `fix/*` branch / not a git repo / detached HEAD — never wedge the caller on an edge
  case (mirrors `require_feature_branch.py`).
"""

from __future__ import annotations

import contextlib
import os
import posixpath
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from scripts.enforcement.evidence import (
    diagnosis_path,
    has_observed_citation,
    has_observed_evidence,
    template_text,
)
from scripts.enforcement.gitutil import git_branch, repo_root
from scripts.enforcement.guards.result import GuardResult
from scripts.enforcement.path_rules import judge_commit, not_utf8

#: Path prefixes that stay writable on a `fix/*` branch with no evidence yet. These are the
#: tools for *producing* the evidence — see the module docstring.
_EXEMPT_PREFIXES = ("docs/", "tests/", ".claude/plans")

_BRANCH_PREFIX = "fix/"


def _repo_root_for(norm_path: str, env: Mapping[str, str]) -> Path:
    """The checkout holding the edited file -- its worktree, not the session's (item 148)."""
    return repo_root(norm_path, env)


def _is_exempt(norm_path: str, repo_root: Path) -> bool:
    """True for paths that must stay writable so the evidence can be written at all."""
    if norm_path.endswith(".md"):
        return True
    rel = norm_path
    # Outside the repo, or unresolvable — fall back to the substring match below.
    with contextlib.suppress(ValueError, OSError):
        rel = Path(norm_path).resolve().relative_to(repo_root.resolve()).as_posix()
    return any(rel.startswith(p) or p in norm_path for p in _EXEMPT_PREFIXES)


def _message(
    branch: str, dossier: Path, repo_root: Path, exists: bool, uncited: bool = False
) -> tuple[str, ...]:
    try:
        shown = dossier.resolve().relative_to(repo_root.resolve()).as_posix()
    except (ValueError, OSError):
        shown = dossier.as_posix()
    if uncited:
        # Charter C-12: the section is filled in, but nothing in it points at an artifact.
        return (
            f"BLOCKED (require-evidence-before-fix): on '{branch}', {shown} has a",
            "'## Observed' section that cites NOTHING.",
            "",
            "Charter C-12 -- declare the gap, never fill it. A section of plausible",
            "narrative with no artifact behind it is how a reconstruction becomes a",
            "premise and then gets cited as fact. In this repo that pattern cost items",
            "13, 15 and 31: each filed mechanism was plausible, each was wrong.",
            "",
            "Add at least one of these to '## Observed':",
            "  - a CI run or job id, or a link to one",
            "  - a file:line anchor (path/to/file.py:123)",
            "  - a pytest nodeid (tests/test_x.py::test_y)",
            "  - a fenced block holding the actual output you saw",
            "",
            "If you have none of those, you have not observed anything yet -- say so",
            "plainly and put the mechanism under '## Inferred', where it belongs.",
            "This check is a FLOOR, not a density check: it cannot tell whether every",
            "claim is sourced, and it cannot detect a fabricated citation.",
        )
    why = "has no filled-in '## Observed' section" if exists else "does not exist"
    # ASCII only. Hook stderr lands on a cp1252 console on Windows, where a stray em-dash
    # comes back as a replacement char -- every other guard's message here is ASCII too.
    return (
        f"BLOCKED (require-evidence-before-fix): on '{branch}', but {shown} {why}.",
        "",
        "Charter C-7 -- evidence before mechanism. For a defect you cannot reproduce on",
        "demand, the FIRST commit on the branch is the instrument or the reproduction,",
        "never the fix. A plausible mechanism you found by reading code is a HYPOTHESIS.",
        "",
        "To proceed, write what you SAW (not what you think is happening):",
        f"  cp docs/dev/diagnosis/TEMPLATE.md {shown}",
        "  # Fill in '## Observed' -- log lines, response bodies, a CI run id, a failing",
        "  # test. Keep '## Inferred' strictly separate: that is the part you have NOT",
        "  # proven, and it is the part that costs days when you forget which is which.",
        "",
        "docs/**, tests/** and *.md stay writable -- instrument and reproduce freely.",
        "There is no escape hatch, and none is needed: if you cannot fill in '## Observed',",
        "you have not looked yet, and that is the finding.",
    )


def decide(file_path: str, env: Mapping[str, str], branch: str | None = None) -> GuardResult:
    """Pure decision: may we edit `file_path` given the current branch and its dossier?

    `branch` is for a caller that already knows it (`path_rules`); without it, the branch of the
    checkout holding the file is looked up.
    """
    norm_path = (file_path or "").replace("\\", "/")
    if not norm_path:
        return GuardResult.allow()

    repo_root = _repo_root_for(norm_path, env)
    if _is_exempt(norm_path, repo_root):
        return GuardResult.allow()

    if branch is None:
        directory = posixpath.dirname(norm_path) or "."
        while directory not in ("/", ".") and not Path(directory).is_dir():
            directory = posixpath.dirname(directory) or "."
        branch = git_branch(directory)
    if not branch.startswith(_BRANCH_PREFIX):
        return GuardResult.allow()

    dossier = diagnosis_path(repo_root, branch)
    try:
        text = dossier.read_text(encoding="utf-8")
    except OSError:
        return GuardResult.block(*_message(branch, dossier, repo_root, exists=False))
    except UnicodeDecodeError as exc:
        return not_utf8("require-evidence-before-fix", dossier, repo_root, exc)
    try:
        template = template_text(repo_root)
    except UnicodeDecodeError as exc:
        path = dossier.with_name("TEMPLATE.md")
        return not_utf8("require-evidence-before-fix", path, repo_root, exc)
    if not has_observed_evidence(text, template):
        return GuardResult.block(*_message(branch, dossier, repo_root, exists=True))
    if not has_observed_citation(text):
        return GuardResult.block(*_message(branch, dossier, repo_root, exists=True, uncited=True))
    return GuardResult.allow()


def claude_check(payload: dict[str, Any], env: Mapping[str, str] | None = None) -> GuardResult:
    """Claude PreToolUse adapter: extract `tool_input.file_path`."""
    if env is None:
        env = os.environ
    file_path = (payload.get("tool_input") or {}).get("file_path", "") or ""
    return decide(file_path, env)


def git_precommit_check() -> GuardResult:
    """git pre-commit adapter (cwd = the repository being committed to)."""
    branch = git_branch(".")
    if not branch.startswith(_BRANCH_PREFIX):  # the rule's own test, before listing files
        return GuardResult.allow()
    return judge_commit("require-evidence-before-fix", decide, branch)
