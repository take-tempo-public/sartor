#!/usr/bin/env python3
"""CI backstop for the enforcement core (`feat/portable-enforcement-core`).

Local guards are opt-in twice over: the Claude PreToolUse hooks only run
inside a Claude Code session, and the git-native hooks in `.githooks/`
require the one-time `git config core.hooksPath .githooks`
(`.githooks/README.md`) — nobody auto-activates either for a contributor.
This script is the server-side net, independent of what a contributor's local
hooks did or didn't catch. It makes two checks:

- a repo-wide secrets scan over every tracked file, on every run;
- on a pull request, C-7 and C-10 (`require-evidence-before-fix` and
  `require-consumer-enumeration`, item 50): each guard's own `decide` judges every
  file the pull request changes, against the dossier of its head branch. Nobody is
  exempt, by branch name or otherwise.

A push to `main` is not a pull request and has no head branch to judge by, so the
second check says it judged nothing. Any other run it cannot judge, one that names
no head branch or whose base git cannot find, is refused, never passed.

Wired into `.github/workflows/ci.yml`'s `quality` job, which runs on every
pull request (CI is live: `docs/governance/enforcement.md`, "CI gate").

Usage: python -m scripts.enforcement.ci_backstop
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.enforcement.guards import (  # noqa: E402
    block_secrets,
    require_consumer_enumeration,
    require_evidence_before_fix,
)
from scripts.enforcement.path_rules import judge_paths  # noqa: E402

#: The rules a pull request's files are judged by, asked through each guard's own `decide`.
_PULL_REQUEST_RULES = (require_evidence_before_fix.decide, require_consumer_enumeration.decide)


def _tracked_files() -> list[str]:
    """Every tracked path; empty, with git's own reason on stderr, when the listing fails.

    `-z` keeps a name outside ASCII as it is; git's quoted form of it opens no file.
    """
    result = subprocess.run(
        ["git", "ls-files", "-z"],  # noqa: S607 - `git` intentionally resolved from PATH
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        print(result.stderr.strip(), file=sys.stderr)
        return []
    return [name for name in result.stdout.split("\0") if name]


def _pull_request_files(base: str) -> list[str] | None:
    """Every path the pull request adds, changes or deletes; None when git cannot say.

    Three dots: the change since the checkout and `base` last met. GitHub checks out the head
    merged into the base, so that is the pull request's own change, and what `base` gained
    meanwhile is left out. A rename is its old name and its new one, as at commit time.
    """
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell, local git only
        [  # noqa: S607 - `git` intentionally resolved from PATH
            "git",
            "diff",
            "--name-only",
            "-z",
            "--no-renames",
            f"refs/remotes/origin/{base}...HEAD",
            "--",
        ],
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        return None
    return [name for name in result.stdout.split("\0") if name]


def check_pull_request(env: Mapping[str, str]) -> int:
    """Judge the pull request GitHub's variables describe by C-7 and C-10; exit 1 on a refusal.

    The working directory must be the repository's top level: the guards resolve paths from it.
    """
    event = env.get("GITHUB_EVENT_NAME", "")
    if event in ("", "push"):
        print("ci_backstop: no pull request here, so C-7 and C-10 judged no files.")
        return 0

    head = env.get("GITHUB_HEAD_REF", "")
    base = env.get("GITHUB_BASE_REF", "")
    # The guards read an empty or "HEAD" branch as "don't know, allow", so it may not reach them.
    known = bool(base) and head not in ("", "HEAD")
    paths = _pull_request_files(base) if known else None
    if paths is None:
        print(
            f"BLOCKED (ci_backstop): this '{event}' run's changed files could not be listed "
            f"(head '{head}', base '{base}'), so C-7 and C-10 were not checked.",
            file=sys.stderr,
        )
        return 1

    refusals = [
        result
        for rule in _PULL_REQUEST_RULES
        if (result := judge_paths(rule, paths, head, env)).blocked
    ]
    for result in refusals:
        print("\n".join(result.messages), file=sys.stderr)
        print("Commit the dossier on this branch, then push again.\n", file=sys.stderr)
    if refusals:
        return 1
    print(f"ci_backstop: {len(paths)} files changed by '{head}' pass C-7 and C-10.")
    return 0


def check_secrets() -> int:
    """Scan every tracked file for secret-shaped content; exit 1 if any is found.

    A listing that failed or came back empty is refused too: no scan happened (item 250). So is
    a listed file that could not be read (item 251): the count it prints is of files it read.
    """
    tracked = _tracked_files()
    if not tracked:
        print(
            "BLOCKED (ci_backstop): `git ls-files` listed no files, so no file was scanned "
            "for secrets.",
            file=sys.stderr,
        )
        return 1

    offenders: list[str] = []
    unread: list[str] = []
    for rel_path in tracked:
        path = _REPO_ROOT / rel_path
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError as exc:
            unread.append(f"{rel_path} ({type(exc).__name__})")
            continue
        result = block_secrets.decide("Write", {"content": text, "file_path": rel_path})
        if result.blocked:
            offenders.append(rel_path)

    if offenders:
        print("BLOCKED (ci_backstop): secret-shaped content committed in:", file=sys.stderr)
        for offender in offenders:
            print(f"  {offender}", file=sys.stderr)
    if unread:
        print(
            f"BLOCKED (ci_backstop): {len(unread)} tracked file(s) could not be read, so they "
            "were not scanned for secrets:",
            file=sys.stderr,
        )
        for entry in unread:
            print(f"  {entry}", file=sys.stderr)
    if offenders or unread:
        return 1

    print(f"ci_backstop: {len(tracked)} tracked files scanned, clean.")
    return 0


def main() -> int:
    """Run both checks, so one failure never hides the other; exit 1 if either refuses."""
    return max(check_secrets(), check_pull_request(os.environ))


if __name__ == "__main__":
    sys.exit(main())
