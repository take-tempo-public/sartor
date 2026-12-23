"""Fail-closed: a UX test that reaches a real LLM client fails, and sends nothing (item 77).

**The class.** `pytest -m ux` is documented LLM-free. Four times a browser test has reached a
real analyzer call anyway (items 21, 22, 34, and item 77's
`test_resumed_application_with_a_frozen_composition_can_reach_step5`, seven billed rows before
it was found). `tests/test_ux_stub_coverage.py` checks that every blueprint's client is
*stubbable*; nothing checked that a given test *stubbed* it.

**The mechanism.** `tests/ux/llm_tripwire.py`, armed for every test under `tests/ux/` by an
autouse fixture in `tests/ux/conftest.py`: for the length of the test, `anthropic.Anthropic`
builds an object that holds no key and can send nothing. Using it (any attribute) raises and
is recorded, and the fixture fails the test at teardown, whatever the route did with the
error. A test that calls `install_llm_stubs` never builds one.

It judges what a test does, not what its source says, so there is nothing to classify and no
keyword list to rot: item 77's own 13-file candidate list came from a scan it called an
over-approximation.

This file runs in the default tier (no browser): the tripwire's behaviour, and the wiring that
arms it, are held even where Chromium is absent.

**Stated limits (C-0).** It covers a client built through `anthropic.Anthropic` looked up at
call time. `test_no_module_binds_the_client_class_by_name` holds first-party code to that
form. A client built before the test, another client class (`AnthropicBedrock`), or a raw HTTP
request is not covered. A test that reaches an LLM path only on some runs fails only on those
runs: never a silent billed call, but not a static guarantee.
"""

from __future__ import annotations

import ast
import contextlib
import importlib
import re
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

from tests.ux import llm_tripwire
from tests.ux.stubs import _GET_CLIENT_BLUEPRINT_MODULES, install_llm_stubs

REPO_ROOT = Path(__file__).resolve().parent.parent
UX_DIR = REPO_ROOT / "tests" / "ux"


@pytest.fixture
def real_client_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """The production client path, with a key that is not one, outside demo mode."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-key")
    monkeypatch.delenv("SARTOR_DEMO", raising=False)


def test_using_an_unstubbed_client_raises_and_is_recorded(
    monkeypatch: pytest.MonkeyPatch, real_client_path: None
) -> None:
    from web_infra.clients import _get_client

    reached = llm_tripwire.install(monkeypatch)
    client = _get_client()
    with pytest.raises(llm_tripwire.UnstubbedLLMCall):
        client.messages  # noqa: B018 - the attribute access is the act under test
    assert len(reached) == 1
    assert "messages" in reached[0]


def test_the_tripwire_client_holds_no_key(
    monkeypatch: pytest.MonkeyPatch, real_client_path: None
) -> None:
    """Whatever the route passes, the object cannot carry a key to anything."""
    from web_infra.clients import _get_client

    llm_tripwire.install(monkeypatch)
    assert "not-a-key" not in repr(vars(_get_client()))


def test_building_a_client_without_using_it_is_not_a_trip(
    monkeypatch: pytest.MonkeyPatch, real_client_path: None
) -> None:
    """A test that stubs the analyzer function itself still builds a client the fake ignores."""
    from web_infra.clients import _get_client

    reached = llm_tripwire.install(monkeypatch)
    _get_client()
    assert reached == []
    llm_tripwire.check(reached)


def test_a_recorded_use_fails_the_test_at_teardown() -> None:
    with pytest.raises(pytest.fail.Exception) as caught:
        llm_tripwire.check(["messages, from draft_positioning_summary"])
    message = str(caught.value)
    assert "install_llm_stubs" in message
    assert "draft_positioning_summary" in message


def test_a_route_that_swallows_the_error_still_fails_the_test(
    monkeypatch: pytest.MonkeyPatch, real_client_path: None
) -> None:
    """The fail-open routes catch `Exception`; the record, not the raise, is what fails."""
    from web_infra.clients import _get_client

    reached = llm_tripwire.install(monkeypatch)
    with contextlib.suppress(Exception):  # standing in for a route's broad handler
        _get_client().messages  # noqa: B018
    with pytest.raises(pytest.fail.Exception):
        llm_tripwire.check(reached)


def test_the_stubs_keep_the_tripwire_quiet(monkeypatch: pytest.MonkeyPatch) -> None:
    reached = llm_tripwire.install(monkeypatch)
    install_llm_stubs(ModuleType("app"), monkeypatch)
    for name in _GET_CLIENT_BLUEPRINT_MODULES:
        assert importlib.import_module(name)._get_client() is None
    assert reached == []


def test_the_tripwire_is_gone_after_the_test() -> None:
    """`install` goes through monkeypatch, so the real class is back for every other test."""
    import anthropic

    assert not getattr(anthropic.Anthropic, "sartor_tripwire", False)


# --------------------------------------------------------------------------- #
# The wiring, held without a browser
# --------------------------------------------------------------------------- #


def _autouse_fixtures(tree: ast.AST) -> list[ast.FunctionDef]:
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Call) and any(
                kw.arg == "autouse" and isinstance(kw.value, ast.Constant) and kw.value.value
                for kw in decorator.keywords
            ):
                found.append(node)
    return found


def _calls(node: ast.AST) -> set[str]:
    return {
        f"{call.func.value.id}.{call.func.attr}"
        for call in ast.walk(node)
        if isinstance(call, ast.Call)
        and isinstance(call.func, ast.Attribute)
        and isinstance(call.func.value, ast.Name)
    }


def test_every_ux_test_runs_under_the_tripwire() -> None:
    tree = ast.parse((UX_DIR / "conftest.py").read_text(encoding="utf-8"))
    armed = [
        fixture
        for fixture in _autouse_fixtures(tree)
        if {"llm_tripwire.install", "llm_tripwire.check"} <= _calls(fixture)
    ]
    assert len(armed) == 1, (
        "tests/ux/conftest.py must hold exactly one autouse fixture that calls "
        "llm_tripwire.install and llm_tripwire.check (item 77): without it a UX test that "
        "omits install_llm_stubs makes a real, billed call on a machine with a key."
    )
    # A fixture that needs the browser would not run for a test that never opens a page.
    assert {arg.arg for arg in armed[0].args.args} <= {"monkeypatch", "request"}


def test_no_other_conftest_under_ux_can_shadow_it() -> None:
    assert [p.relative_to(UX_DIR).as_posix() for p in UX_DIR.rglob("conftest.py")] == [
        "conftest.py"
    ], "a nested conftest.py could redefine the tripwire fixture for its directory"


_BINDS_BY_NAME_RE = re.compile(r"^\s*from\s+anthropic\s+import\s+.*\bAnthropic\b", re.MULTILINE)


def _binds_client_class_at_runtime(source: str) -> bool:
    """True when `from anthropic import Anthropic` runs outside an `if TYPE_CHECKING:` block."""
    tree = ast.parse(source)
    type_only: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and "TYPE_CHECKING" in ast.dump(node.test):
            type_only.update(id(child) for child in ast.walk(node))
    return any(
        isinstance(node, ast.ImportFrom)
        and node.module == "anthropic"
        and any(alias.name == "Anthropic" for alias in node.names)
        and id(node) not in type_only
        for node in ast.walk(tree)
    )


def test_no_module_binds_the_client_class_by_name() -> None:
    """`from anthropic import Anthropic` would keep the real class past the tripwire.

    One `git ls-files` and a text search; a file is parsed only when the search hits.
    """
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    offenders = []
    for rel in filter(None, listed.split("\0")):
        if rel.startswith("tests/"):
            continue
        source = (REPO_ROOT / rel).read_text(encoding="utf-8", errors="replace")
        if _BINDS_BY_NAME_RE.search(source) and _binds_client_class_at_runtime(source):
            offenders.append(rel)
    assert offenders == [], (
        f"{offenders} bind the client class by name at import time. Use `import anthropic` and "
        "`anthropic.Anthropic(...)`, so the UX tripwire (tests/ux/llm_tripwire.py) sees it."
    )


def test_the_by_name_check_tells_a_type_only_import_from_a_real_one() -> None:
    assert _binds_client_class_at_runtime("from anthropic import Anthropic\n")
    assert not _binds_client_class_at_runtime(
        "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from anthropic import Anthropic\n"
    )
