"""A UX test that reaches a real LLM client fails, and sends nothing (item 77).

Armed for every test under `tests/ux/` by the autouse fixture `_llm_tripwire` in
`conftest.py`. While it is armed, `anthropic.Anthropic(...)` builds a `_TripwireClient`: it
keeps no key, and any use of it (any attribute: `.messages`, `.api_key`, `.with_options`)
is recorded and raises. The fixture then fails the test at teardown, because a route may
catch the raise and carry on (the fail-open paths do).

A test that calls `install_llm_stubs` never builds one: the stubs replace each blueprint's
`_get_client`. Building a client and never touching it is not a trip, so a test that fakes
the analyzer function itself is left alone.

Why at the client class and not at each blueprint's `_get_client`: it is the one place every
in-process path to the API passes (`web_infra.clients`, `evals.runner`,
`onboarding.corpus_import`), so there is no list to keep. The limits are stated in
`tests/test_ux_llm_tripwire.py`, which also holds this module's behaviour in the default tier.
"""

from __future__ import annotations

import traceback

import pytest

#: Frames of the caller's stack named in a record: enough to reach the analyzer function
#: from the SDK-facing helper, short enough to read in a failure line.
_STACK_NAMES = 4


class UnstubbedLLMCall(AssertionError):
    """A UX test used a real LLM client: `install_llm_stubs` was not called before navigating."""


def install(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Arm the tripwire for one test; returns the list each use is recorded in."""
    import anthropic

    reached: list[str] = []

    class _TripwireClient:
        sartor_tripwire = True

        def __init__(self, *args: object, **kwargs: object) -> None:
            # Deliberately keeps nothing: the key the caller passed goes no further.
            pass

        def __getattr__(self, name: str) -> object:
            # Only reached for a name the class does not define, which is every real use.
            callers = [frame.name for frame in traceback.extract_stack(limit=_STACK_NAMES + 1)[:-1]]
            reached.append(f"`.{name}`, called from {' > '.join(callers)}")  # append is atomic
            raise UnstubbedLLMCall(
                f"a UX test used a real LLM client (`.{name}`); call "
                "install_llm_stubs(ux_app, monkeypatch) before navigating (item 77)"
            )

    monkeypatch.setattr(anthropic, "Anthropic", _TripwireClient)
    return reached


def check(reached: list[str]) -> None:
    """Fail the test when the tripwire recorded a use. Called at teardown."""
    if not reached:
        return
    uses = "\n".join(f"  - {use}" for use in reached)
    pytest.fail(
        "This UX test reached a real LLM client "
        f"{len(reached)} time(s); nothing was sent, and on a machine with a key it would have "
        "been a billed call (item 77):\n"
        f"{uses}\n"
        "Call install_llm_stubs(ux_app, monkeypatch) (tests/ux/stubs.py) before navigating. "
        "If a new analyzer call is not covered by the stubs, add its fake there.",
        pytrace=False,
    )
