"""Item 227: one guard's error must not disable the rest, and must not leave the call allowed.

Both PreToolUse dispatchers (`bash_dispatcher.py`, `claude_dispatcher.py`) ran every guard in
one list comprehension with no ``try``: a guard that raised ended the list, skipped every guard
after it, and exited the process with status 1, which the harness treats as a non-blocking error,
so the call went ahead. The probe of 2026-12-21 found a malformed payload that makes each live
guard raise (`docs/dev/diagnosis/run-a2-guards/dispatch227.md`).

The owner's picks (`a1-227` "Isolate and block on error"; `a2-227` "Block on error, with the
message and the malformed-input tests"): each guard runs isolated, and an exception becomes a
**block** whose message names the guard and the exception class, never the exception's text
(it could carry a secret from the payload).

The malformed-input decision, per guard: a shape is a block exactly when the guard cannot decide
it (it raises). A shape the guard handles itself keeps the guard's own documented verdict, for
example `verify-binary-on-path`'s allow on a command it cannot parse. That is a rule, not a table,
because two guards (`block-doubled-backslash`, `block-long-bash-command`) return before reading
the command off Windows, so which shapes raise differs by platform. A payload that is not a JSON
object reaches no guard: the dispatcher refuses it once.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from scripts.enforcement.adapters import bash_dispatcher, claude_dispatcher, claude_hook
from scripts.enforcement.guards.result import GuardResult

REPO_ROOT = Path(__file__).resolve().parents[1]
HOOK_PY = REPO_ROOT / "scripts" / "enforcement" / "adapters" / "hook.py"

DISPATCHERS: tuple[ModuleType, ...] = (bash_dispatcher, claude_dispatcher)
_SECRETISH = "sk-ant-" + "q" * 30  # built here so no command text carries a key-shaped literal

SID = "00000000-0000-4000-8000-0000000000aa"

#: Malformed shapes inside a JSON-object payload (the outer object is well formed).
MALFORMED: dict[str, dict[str, Any]] = {
    "empty": {},
    "no-tool_input": {"session_id": SID, "tool_name": "Bash"},
    "tool_input=None": {"session_id": SID, "tool_input": None},
    "tool_input=str": {"session_id": SID, "tool_input": "x"},
    "tool_input=list": {"session_id": SID, "tool_input": []},
    "command=int": {"session_id": SID, "tool_name": "Bash", "tool_input": {"command": 123}},
    "command=None": {"session_id": SID, "tool_name": "Bash", "tool_input": {"command": None}},
    "command=list": {
        "session_id": SID,
        "tool_name": "Bash",
        "tool_input": {"command": ["git", "commit"]},
    },
    "file_path=int": {
        "session_id": SID,
        "tool_name": "Write",
        "tool_input": {"file_path": 5, "content": "x"},
    },
    "file_path=None": {
        "session_id": SID,
        "tool_name": "Edit",
        "tool_input": {"file_path": None, "new_string": "x"},
    },
    "content=int": {
        "session_id": SID,
        "tool_name": "Write",
        "tool_input": {"file_path": "a.md", "content": 7},
    },
    "new_string=list": {
        "session_id": SID,
        "tool_name": "Edit",
        "tool_input": {"file_path": "a.py", "old_string": "a", "new_string": ["b"]},
    },
    "session_id=int": {
        "session_id": 9,
        "tool_name": "Write",
        "tool_input": {"file_path": "a.md", "content": "x"},
    },
}


def _git(args: list[str], cwd: Path) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)  # noqa: S603 - fixed argv, local git


@pytest.fixture
def throwaway(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A throwaway repo on a feature branch, as cwd and project dir, with a temp home."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(["init", "-q", "-b", "main"], repo)
    _git(["config", "user.email", "test@example.com"], repo)
    _git(["config", "user.name", "Test"], repo)
    _git(["commit", "-q", "--allow-empty", "-m", "init"], repo)
    _git(["checkout", "-q", "-b", "chore/probe"], repo)
    home = tmp_path / "home"
    (home / ".claude" / "plans").mkdir(parents=True)
    monkeypatch.chdir(repo)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(repo))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SID)
    for hatch in ("CLAUDE_ALLOW_MAIN_EDITS", "CLAUDE_CONFIRM_MERGE"):
        monkeypatch.delenv(hatch, raising=False)
    return repo


def _raising_dispatch(fail: str, seen: list[str]) -> Any:
    def fake(name: str, payload: dict[str, Any]) -> GuardResult:
        seen.append(name)
        if name == fail:
            raise RuntimeError(f"boom {_SECRETISH}")
        return GuardResult.allow()

    return fake


@pytest.mark.parametrize("dispatcher", DISPATCHERS, ids=lambda d: d.__name__.rsplit(".", 1)[1])
class TestOneGuardsErrorIsIsolated:
    def test_a_raising_guard_does_not_skip_the_rest(
        self, dispatcher: ModuleType, monkeypatch: pytest.MonkeyPatch, throwaway: Path
    ) -> None:
        first = dispatcher._GUARD_ORDER[0]
        seen: list[str] = []
        monkeypatch.setattr(claude_hook, "dispatch", _raising_dispatch(first, seen))
        results = dispatcher.run_all({"tool_name": "Bash", "tool_input": {"command": "ls"}})
        assert seen == list(dispatcher._GUARD_ORDER)
        assert len(results) == len(dispatcher._GUARD_ORDER)

    def test_a_raising_guard_is_a_block_naming_it_and_its_class_not_its_text(
        self, dispatcher: ModuleType, monkeypatch: pytest.MonkeyPatch, throwaway: Path
    ) -> None:
        last = dispatcher._GUARD_ORDER[-1]
        monkeypatch.setattr(claude_hook, "dispatch", _raising_dispatch(last, []))
        results = dispatcher.run_all({"tool_name": "Bash", "tool_input": {"command": "ls"}})
        blocked = [r for r in results if r.blocked]
        assert len(blocked) == 1
        text = "\n".join(blocked[0].messages)
        assert last in text
        assert "RuntimeError" in text
        assert _SECRETISH not in text and "boom" not in text

    def test_main_exits_2_when_a_guard_raises(
        self,
        dispatcher: ModuleType,
        monkeypatch: pytest.MonkeyPatch,
        throwaway: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        name = dispatcher._GUARD_ORDER[1]
        monkeypatch.setattr(claude_hook, "dispatch", _raising_dispatch(name, []))
        payload = {"tool_name": "Bash", "tool_input": {"command": "ls"}}
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
        assert dispatcher.main(["x"]) == 2
        assert name in capsys.readouterr().err

    @pytest.mark.parametrize("payload", [[], "x", 3, None], ids=["list", "str", "int", "null"])
    def test_a_payload_that_is_not_an_object_is_one_block_before_any_guard(
        self,
        dispatcher: ModuleType,
        payload: Any,
        monkeypatch: pytest.MonkeyPatch,
        throwaway: Path,
    ) -> None:
        seen: list[str] = []
        monkeypatch.setattr(claude_hook, "dispatch", _raising_dispatch("", seen))
        results = dispatcher.run_all(payload)
        assert seen == []
        assert len(results) == 1 and results[0].blocked
        assert "not a JSON object" in "\n".join(results[0].messages)


@pytest.mark.parametrize("dispatcher", DISPATCHERS, ids=lambda d: d.__name__.rsplit(".", 1)[1])
@pytest.mark.parametrize("shape", list(MALFORMED))
def test_malformed_input_blocks_exactly_where_a_guard_cannot_decide(
    dispatcher: ModuleType, shape: str, throwaway: Path
) -> None:
    """Every guard, every malformed shape: the dispatcher never raises; a guard that raises on
    the shape becomes a block naming it; a guard that decides the shape keeps its own verdict."""
    payload = MALFORMED[shape]
    expected: dict[str, bool | None] = {}  # None = the guard raised
    for name in dispatcher._GUARD_ORDER:
        try:
            expected[name] = claude_hook.dispatch(name, payload).blocked
        except Exception:  # the probe: does this guard decide the shape?
            expected[name] = None
    results = dispatcher.run_all(payload)
    assert len(results) == len(dispatcher._GUARD_ORDER)
    for name, result in zip(dispatcher._GUARD_ORDER, results, strict=True):
        if expected[name] is None:
            assert result.blocked, (name, shape)
            assert name in "\n".join(result.messages), (name, shape)
        else:
            assert result.blocked is expected[name], (name, shape)


def test_the_probe_still_finds_a_shape_some_guard_cannot_decide(throwaway: Path) -> None:
    """Pinned cells that do not depend on the platform, so the matrix above keeps testing the
    error path: a string `tool_input` and an int `file_path` make `block-secrets` raise."""
    for shape in ("tool_input=str", "file_path=int"):
        with pytest.raises(AttributeError):
            claude_hook.dispatch("block-secrets", MALFORMED[shape])


@pytest.mark.parametrize("hook", ["bash-dispatcher", "edit-write-dispatcher"])
def test_a_raising_guard_blocks_through_the_real_hook(hook: str, tmp_path: Path) -> None:
    """End to end, as settings.json runs it, in a throwaway project: a string `tool_input`
    makes guards in both dispatchers raise; the hook must exit 2 and name a guard, and the
    project's tracked files must be untouched (no receipt written by the error path)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(["init", "-q", "-b", "main"], repo)
    _git(["config", "user.email", "test@example.com"], repo)
    _git(["config", "user.name", "Test"], repo)
    _git(["commit", "-q", "--allow-empty", "-m", "init"], repo)
    _git(["checkout", "-q", "-b", "chore/probe"], repo)
    home = tmp_path / "home"
    (home / ".claude" / "plans").mkdir(parents=True)
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("CLAUDE_ALLOW_MAIN_EDITS", "CLAUDE_CONFIRM_MERGE")
    }
    env.update(
        CLAUDE_PROJECT_DIR=str(repo),
        HOME=str(home),
        USERPROFILE=str(home),
        CLAUDE_CODE_SESSION_ID=SID,
    )
    payload = {"session_id": SID, "tool_name": "Write", "tool_input": "x"}
    proc = subprocess.run(  # noqa: S603 - fixed argv: this interpreter, hook.py, a hook name
        [sys.executable, str(HOOK_PY), hook],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=repo,
        env=env,
        timeout=60,
    )
    assert proc.returncode == 2, proc.stderr
    assert "raised AttributeError" in proc.stderr
    assert "Traceback" not in proc.stderr
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True, check=True
    )
    assert status.stdout == "", status.stdout
