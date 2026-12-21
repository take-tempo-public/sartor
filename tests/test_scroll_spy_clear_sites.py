"""Every place a test clears the scroll-spy timeline was audited (item 47).

Item 44's flake was a clear that ran before a pending `_restoreScrollY-fired` record landed.
Its fix gates the clear in one helper, `_settle_and_clear_spy_timeline`. Item 47 audited every
other clear and every count of that record (run loop-2026-12-19, unit tools3; the table is in
`docs/dev/diagnosis/run-loop-2026-12-19/tools3.md`). This test pins the audited set: a new clear
fails here, so whoever adds it answers item 47's question for it ("is the event the clear waits
on provably later than every record it needs drained?") and adds it below with the answer.
"""

from __future__ import annotations

import re
from pathlib import Path

from tests._repo_files import repo_files

_TESTS = Path(__file__).resolve().parent
_CLEAR = re.compile(r"__scrollSpy\s*=\s*\[\]")

#: (file, enclosing function) -> the audit's answer. `None` for the spy's own install.
_AUDITED = {
    ("ux/regression/test_20260708_busy_states_and_chip.py", None): (
        "the spy's install in _SCROLL_SPY_JS, before any record exists"
    ),
    ("ux/regression/test_20260708_busy_states_and_chip.py", "_settle_and_clear_spy_timeline"): (
        "item 44's fix: waits for refreshCorpus-exit and _restoreScrollY-fired"
    ),
    (
        "ux/regression/test_20260708_busy_states_and_chip.py",
        "test_scroll_spy_hooks_fire_for_known_perturbers",
    ): (
        "clears on -exit only, but reads only fired[-1]; a leaked record was requested first "
        "and rAF callbacks run in request order, so it cannot be the last"
    ),
}

_DEF = re.compile(r"^(?:async\s+)?def\s+(\w+)")


def _clear_sites() -> set[tuple[str, str | None]]:
    """Each clear, keyed by its file and the top-level function it sits in."""
    sites: set[tuple[str, str | None]] = set()
    # git-listed files (tracked and untracked, not ignored), so a linked worktree under
    # .claude/worktrees is never read (tests/test_tree_walk_gate.py).
    for path in sorted(repo_files(".py")):
        if not path.is_relative_to(_TESTS) or path == Path(__file__).resolve():
            continue
        enclosing: str | None = None
        for line in path.read_text(encoding="utf-8").splitlines():
            match = _DEF.match(line)
            if match:
                enclosing = match.group(1)
            elif line and not line[0].isspace() and not line.startswith(("#", "@", ")")):
                enclosing = None
            if _CLEAR.search(line):
                sites.add((path.relative_to(_TESTS).as_posix(), enclosing))
    return sites


def test_every_scroll_spy_clear_was_audited() -> None:
    found = _clear_sites()
    new = found - set(_AUDITED)
    assert not new, (
        f"a scroll-spy clear nobody audited: {sorted(new, key=str)}. Answer item 47's question "
        "for it (does its gate open after every record it needs drained?), then add it to "
        "_AUDITED with the answer; or use _settle_and_clear_spy_timeline."
    )


def test_the_audited_list_has_no_stale_entry() -> None:
    gone = set(_AUDITED) - _clear_sites()
    assert not gone, f"audited clear sites that no longer exist: {sorted(gone, key=str)}"
