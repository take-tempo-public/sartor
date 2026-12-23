# Run a2-guards, unit stub77

Branch `chore/run-a2-guards`. The run's brief is `docs/dev/diagnosis/run-a2-guards.md` (unit 9). Item 77.

**State: done.** A browser test that reaches a real LLM client now fails, and sends nothing.

## The mechanism, and where it differs from the brief's words

The brief asked for a check that fails "when a UX test which can reach an LLM route does not call
`install_llm_stubs`", fail-closed on a test it cannot classify. Item 77 (read in full) leaves the shape to the agent
(`decision_owner = "agent"`) and says why the static form is hard: it has to reason about what a test's browser
actions can reach, and its own 13-file candidate list came from a keyword scan it calls an over-approximation.

Built instead: a **runtime tripwire**, so nothing is classified.

- `tests/ux/llm_tripwire.py`. While armed, `anthropic.Anthropic(...)` builds an object that keeps no key. Any use of
  it (any attribute) is recorded and raises.
- `tests/ux/conftest.py`: an autouse fixture, `_llm_tripwire`, arms it for every test under `tests/ux/` and fails the
  test at teardown if anything was recorded. The teardown check is the mechanism: a route can catch the raise and
  answer 200 (observed below).
- A test that calls `install_llm_stubs` never builds a client. Building one and never touching it is not a trip, so
  a test that fakes the analyzer function itself is left alone.
- `tests/test_ux_llm_tripwire.py`, default tier (no browser): the tripwire's behaviour; that the conftest holds
  exactly one such autouse fixture and that it takes no browser fixture; that no nested `conftest.py` can shadow it;
  and that no first-party module binds the client class by `from anthropic import Anthropic` outside a
  type-checking block, which would keep the real class past the tripwire.

Why this and not the static check: it judges what the test did, which is the thing that costs money; it also stops
the billed call, which a static check cannot; and it has no list to go stale. The cost is the limit below.

## Evidence

- **Red, tests:** before the module existed, `ImportError: cannot import name 'llm_tripwire' from 'tests.ux'`.
- **After:** `tests/test_ux_llm_tripwire.py` 11 passed; with `tests/test_ux_stub_coverage.py`, 13 passed. `ruff` and
  `mypy` clean on the three files.
- **Live, a test that omits the stubs** (a temporary file under `tests/ux/regression/`, run once and deleted: it
  posts a question to `/api/assistant/ask` with no `install_llm_stubs`):

  ```
  probe77 status 200 event: error
  data: {"error": "a UX test used a real LLM client (`.api_key`); call install_llm_stubs(ux_app, monkeypatch) before navigating (item 77)", "http_status": 500}
  This UX test reached a real LLM client 1 time(s); nothing was sent, and on a machine with a key it would have been a billed call (item 77):
    - `.api_key`, called from stream > avatar_answer_streaming > _call_llm_streaming > _assert_client_has_credential
  ========================= 1 passed, 1 error in 9.78s ==========================
  ```

  This is item 77's failure shape: the route answered 200, the test body passed, and only the teardown check failed
  it. No key was read into the object and no request was made.
- **The whole suite under the tripwire:** every test under `tests/ux/`, in four foreground parts: 12, 71, 64 and 74
  passed, **221 passed, no tripwire hit**. `pytest -m ux` collects 222; the other one is
  `tests/test_preflight.py::test_probe_agrees_with_a_real_chromium_launch`, which is outside `tests/ux/`, opens no
  route and was not run here. So **none of item 77's 13 candidate files reaches a real client today**: the scan
  over-approximated, as it said it might.
- **Cost:** one `monkeypatch.setattr` per UX test.

## The memory stop

The first whole-suite run, in the background, was stopped by the harness at 31% for low system memory (no failure,
no tripwire hit so far). Per the plan: no orphaned process of the session's was found, 10 minutes were waited
(2.7 GB free before, 2.85 GB after), and the one retry was run in the foreground in four parts, which is what the
figures above are.

## Limits (C-0)

- It covers a client built through `anthropic.Anthropic` looked up at call time. A client built before the test
  starts, another client class, or a raw HTTP request is not covered.
- A test that reaches an LLM path only on some runs fails only on those runs. It never makes a silent billed call,
  but this is not a static guarantee about what a test can reach.
- A `ux`-marked test outside `tests/ux/` is not under the fixture (one exists, the Chromium launch probe).
- Not mutation-tested. The behaviour tests and the live probe are the evidence.

## Item 77

Closed on this branch, by the agent as its decision owner: `verified_by` names the test file and this entry.
