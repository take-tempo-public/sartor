"""One commit pattern for every hook that acts on `git commit` (item 226's class).

Unit commit226 widened `ruff-changed`'s private pattern to `block-personal-detail`'s; a third
private copy, the wiki reminder's, stayed narrow and missed `git -C <dir> commit`
(`docs/dev/diagnosis/run-a2-guards/wiki245.md`). The pattern now lives once, in
`scripts/enforcement/gitutil.py`, and a hook that compiles its own fails here.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from scripts.enforcement import gitutil
from scripts.enforcement.adapters import wiki_reminder_hook
from scripts.enforcement.guards import block_personal_detail, ruff_changed

_REPO_ROOT = Path(__file__).resolve().parent.parent
_HOME = "scripts/enforcement/gitutil.py"
#: A compiled pattern that names both `git` and `commit` on one line.
_PRIVATE = re.compile(r"re[.]compile[(][^\n]*git[^\n]*commit")


@pytest.mark.parametrize(
    "command",
    [
        "git commit -m x",
        "git -C some/dir commit -m x",
        "git -c k=v commit",
        "git --no-pager commit",
    ],
)
def test_the_shared_pattern_matches_every_commit_form(command: str) -> None:
    assert gitutil.GIT_COMMIT_RE.search(command)


@pytest.mark.parametrize("command", ["git status", "echo commit", "git log; echo commit"])
def test_it_does_not_match_across_a_separator(command: str) -> None:
    assert not gitutil.GIT_COMMIT_RE.search(command)


def test_no_script_compiles_its_own_commit_pattern() -> None:
    found = []
    for path in sorted((_REPO_ROOT / "scripts").rglob("*.py")):
        rel = path.relative_to(_REPO_ROOT).as_posix()
        if rel == _HOME:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if _PRIVATE.search(line):
                found.append(f"{rel}:{number}")
    assert found == [], f"private commit pattern(s) {found}; use gitutil.GIT_COMMIT_RE"


def test_the_scan_sees_the_one_definition() -> None:
    """Or the scan above would pass on a matcher that finds nothing."""
    assert _PRIVATE.search((_REPO_ROOT / _HOME).read_text(encoding="utf-8"))


@pytest.mark.parametrize("module", [block_personal_detail, ruff_changed, wiki_reminder_hook])
def test_each_hook_uses_the_shared_pattern(module: object) -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")  # type: ignore[attr-defined]
    assert "_GIT_COMMIT_RE" not in source
    assert "GIT_COMMIT_RE.search(" in source


def test_the_reminder_reads_a_dash_c_commit_as_a_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    """**The RED**: `git -C <dir> commit` drew no nudge."""
    import scripts.wiki_freshness as wf

    monkeypatch.setattr(wf, "last_ingest_sha", lambda root: "a" * 40)
    monkeypatch.setattr(wf, "drift_count", lambda root, sha: 3)
    payload = {"cwd": str(_REPO_ROOT), "tool_input": {"command": "git -C some/dir commit -m x"}}
    assert "3 un-inspected" in wiki_reminder_hook.message(payload)
