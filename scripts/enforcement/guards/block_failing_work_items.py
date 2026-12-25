"""block-failing-work-items guard: a backlog change is committed only while the check passes.

Commit `d6f52542` (run A2) held work items and went in while `work_items check` was failing: the
commit was chained after the check with `;`. The gate would have said so about 20 minutes
later. This guard refuses the commit instead.

**The rule.** When a file under `docs/dev/work/` is staged (added, changed or deleted), the
repository must pass `scripts/work_items.py`'s own `check`: the items' rules, the closure bar,
the board's freshness and the board deferral. Nothing is restated here, so this guard and the
gate cannot disagree about what a valid backlog is.

**The git hooks only.** It binds any tool that commits, in a clone with `core.hooksPath` set
to `.githooks`: at `pre-commit`, and at `pre-merge-commit`, which is what git runs instead for a
merge without conflicts. The gate runs the same check for everyone.

**Cost.** One git call for a commit with no work file in it. With one, every item is parsed,
because a rule about parents and dependencies needs them all.

**It refuses when it cannot read** the index or an item file, and says so.

**Known limits (C-0).**
- It judges the working tree, not the index. A regenerated board left unstaged passes here and
  fails in the gate, once the tree is clean; an unstaged broken item refuses a commit of a
  different, sound one.
- `git commit --no-verify`, and a clone without the hooks, skip it.
"""

from __future__ import annotations

from pathlib import Path

from scripts.enforcement import gitutil
from scripts.enforcement.guards.result import GuardResult

_WORK_DIR = "docs/dev/work"


def _work_file_staged() -> bool:
    """Whether the commit touches the backlog; `StagedReadError` when git cannot say."""
    done = gitutil._run(["diff", "--cached", "--quiet", "--", f":(top){_WORK_DIR}"])
    if done.returncode not in (0, 1):  # 1 is "there are differences"
        raise gitutil.StagedReadError(done.stderr.strip()[:200] or "git diff failed")
    return done.returncode == 1


def git_precommit_check() -> GuardResult:
    """git pre-commit adapter (cwd = the root of the repository being committed to)."""
    try:
        if not _work_file_staged():
            return GuardResult.allow()
        # Imported here: only a commit that holds a work file needs the backlog's rules.
        from scripts import work_items

        work = Path.cwd() / _WORK_DIR
        errors = work_items.check(work / "items", work / "BOARD.md", work / "BOARD_DEFERRAL.md")
    except (gitutil.StagedReadError, OSError, ValueError) as exc:
        return GuardResult.block(
            "BLOCKED (block-failing-work-items): the backlog could not be checked "
            f"({type(exc).__name__}: {exc}).",
            "Run `python -m scripts.work_items check` and `git status` to see why.",
        )
    if not errors:
        return GuardResult.allow()
    return GuardResult.block(
        f"BLOCKED (block-failing-work-items): a file under {_WORK_DIR}/ is staged and "
        "`work_items check` fails.",
        *(f"  {error}" for error in errors),
        "Fix the items, run `python -m scripts.work_items board --write`, stage "
        f"{_WORK_DIR}/, and commit again.",
    )
