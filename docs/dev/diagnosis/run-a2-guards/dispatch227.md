# Run a2-guards, unit dispatch227

Branch `chore/run-a2-guards`. The run's brief is `docs/dev/diagnosis/run-a2-guards.md`; its approved plan (session
`8ac950d2`) governs. The owner's picks: `a1-227` "Isolate and block on error"; `a2-227` "Block on error, with the
message and the malformed-input tests" (quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`).

## Facts observed (written as found, at `ecfe07b1`)

### The claim, re-checked on both dispatchers (code read)

`scripts/enforcement/adapters/bash_dispatcher.py:69-71` and `scripts/enforcement/adapters/claude_dispatcher.py:64-66`
are the same function:

```python
def run_all(payload: dict[str, Any]) -> list[GuardResult]:
    """Run every guard in `_GUARD_ORDER` against `payload`; never short-circuits."""
    return [claude_hook.dispatch(name, payload) for name in _GUARD_ORDER]
```

No `try` there, in `claude_hook.dispatch` (`claude_hook.py:74-86`) or in `hook.py:main` (`hook.py:51-59`). A guard
that raises ends the list comprehension, so every guard after it is skipped, and the uncaught exception exits the
process with status 1. The harness treats a PreToolUse hook's non-2 exit as a non-blocking error, so the call is
**allowed**. "Never short-circuits" holds only while no guard raises.

### Every guard raises on some malformed payload (probe, throwaway repo)

Probe: `claude_hook.dispatch(name, payload)` in-process for every name in both `_GUARD_ORDER`s, against 15 payload
shapes, with `cwd` and `CLAUDE_PROJECT_DIR` a throwaway repository on branch `chore/probe` and `HOME` a temp dir.
Raising shapes per guard, condensed from the printed output (every shape and count kept; the exception class is
written once, and only where it is not `AttributeError`):

```
## bash_dispatcher
block-secrets                  raises= 4  tool_input=str file_path=int payload=list payload=str
block-merge-to-main            raises= 4  tool_input=str command=int(TypeError) payload=list payload=str
ruff-changed                   raises= 5  tool_input=str command=int(TypeError) command=list(TypeError) payload=list payload=str
verify-binary-on-path          raises= 5  tool_input=str command=int command=list payload=list payload=str
block-subagent-git-stash       raises= 3  tool_input=str payload=list payload=str
block-doubled-backslash        raises= 5  tool_input=str command=int command=list payload=list payload=str
block-long-bash-command        raises= 4  tool_input=str command=int(TypeError) payload=list payload=str
block-personal-detail          raises= 5  tool_input=str command=int(TypeError) command=list(TypeError) payload=list payload=str
## claude_dispatcher
check-plan-approved            raises= 2  payload=list payload=str
require-feature-branch         raises= 4  tool_input=str file_path=int payload=list payload=str
require-evidence-before-fix    raises= 4  tool_input=str file_path=int payload=list payload=str
require-consumer-enumeration   raises= 4  tool_input=str file_path=int payload=list payload=str
block-secrets                  raises= 4  tool_input=str file_path=int payload=list payload=str
validate-context               raises= 4  tool_input=str file_path=int payload=list payload=str
route-security-lint            raises= 4  tool_input=str file_path=int payload=list payload=str
interrogative-witness          raises= 2  payload=list payload=str
```

Shapes that raised for no guard: `{}`, no `tool_input`, `tool_input` `None`
or a list, `command` `None`, `file_path` `None`, `content` an int, `new_string` a list, `session_id` an int. So
item 227 is not only a hypothetical bug in a future guard: every live guard has an input that turns the whole
dispatcher off today. The harness is not known to send any of these shapes. **Not verified:** what the harness
does with a payload that is not a JSON object.

### Not in this unit's scope, filed at close-out

The plan gate skips its branch stamp in a linked worktree (`plan_gate.py` `_reconcile`: "a linked worktree is
skipped"). This session's checkout is one (`.git` is a file; `git rev-parse --git-dir` gives
`C:/Dev/sartor/.git/worktrees/sartor-monitor`), so after `ExitPlanMode` no `.approved-branch-*` file was written,
and the approval does not retire when this branch merges. No item records it (`grep -rln "linked worktree"
docs/dev/work/items` finds only item 172, a different gap). The plan gate is not edited in this run.

## Red first

`tests/test_dispatcher_guard_errors.py`, before the fix: `22 failed, 21 passed in 42.46s`. The end-to-end case,
`test_a_raising_guard_blocks_through_the_real_hook[bash-dispatcher]`, ran the real `hook.py bash-dispatcher` in a
throwaway project with a string `tool_input` and failed with:

```
E     AttributeError: 'str' object has no attribute 'get'
E   assert 1 == 2
```

That is the hook exiting 1 on a traceback, which the harness reads as a non-blocking error: the call was allowed.

## The fix

- `scripts/enforcement/adapters/claude_hook.py`: a new `run_guards(order, payload)`, the one runner both dispatchers
  call. Each guard runs in its own `try`; an `Exception` becomes that guard's block, naming the guard, its module and
  the exception class, and naming the repair (`! git checkout -- <module>` from the owner's prompt, which no hook
  sees). The exception's text is never printed (it can quote the payload; the test checks a key-shaped string does
  not appear). A payload that is not a JSON object is one block, before any guard runs. `SystemExit` from
  `dispatch()` (an unknown guard name, a static configuration error the guard-order tests cover) is not caught.
- `bash_dispatcher.run_all` and `claude_dispatcher.run_all` call it. `hook.py`'s exit 1 for a misconfigured hook
  (`hook.py:55`) is unchanged.
- **The malformed-input decision, per guard:** a shape is a block exactly when the guard cannot decide it (it
  raises); a shape a guard decides keeps its own documented verdict (for example `verify-binary-on-path`'s allow on
  a command it cannot parse, its docstring `:27-28`). The test states it as a rule over every guard and shape, not a
  table, because `block-doubled-backslash` and `block-long-bash-command` return before reading the command off
  Windows, so which shapes raise differs between this machine and CI. Two platform-independent cells are pinned
  (`block-secrets` raises on a string `tool_input` and on an int `file_path`) so the matrix keeps reaching the error
  path. No guard's own code was changed.
- **The cost of the pick** (the brief's risk, stated): a guard with a bug now refuses every call its matcher sees
  until it is fixed, where before it silently allowed them. The check-plan-approved guard is in the Edit|Write list,
  so a plan-gate exception now refuses plan-file writes too. The plan gate itself is not edited.

## Results

- After the fix: `43 passed in 85.14s`.
- Regressions: `tests/test_enforcement_core.py`, `test_interrogative_witness.py`, `test_governance_hooks_gate.py`,
  `test_enforcement_coverage.py`, `test_personal_detail_commit_guard.py`, `test_evidence_gate.py`,
  `test_consumer_enumeration_gate.py` and the new file: `469 passed, 4 skipped in 115.74s`.
- `python -m ruff check` and `ruff format` on the touched files: clean. `python -m mypy scripts/enforcement/adapters/
  tests/test_dispatcher_guard_errors.py`: `Success: no issues found in 10 source files`.
- Receipts: the end-to-end test asserts `git status --porcelain` is empty in the throwaway project after a blocked
  call, so the error path writes no file there.
- The live hooks run from this tree, so this session's own Bash and edit calls passed through the new runner from
  the moment it was written; none was refused.
- Mutation check (a detached worktree of `65b148b2` in the scratch folder, removed after; one mutant at a time in
  `run_guards`, the new test file run with `-x`): an error made an allow, the not-an-object check removed, the
  exception's text put in the message, the guard's name dropped from it, and a `break` after the first error. **All
  five killed.**
- **Fast gate** at `49fe9663`: `python -m scripts.gate --fast`, free memory 2.93 GB at start (preflight floor
  1.00 GB): `gate: all steps passed.`, pytest `5405 passed, 12 skipped, 1 xfailed in 529.35s`, zero `RERUN` lines.
  `python -m scripts.gate --result` reads it as `--fast (exit 0, failed step None, ... HEAD 49fe966)`. A first
  attempt was killed at 94% by the session's own `timeout 590` wrapper (exit 124, no failure before the kill); the
  fast gate needs about nine minutes on this machine, so later units run it with no wrapper cap.

**Status:** done. Item 227 gets its Updates entry and status call at close-out, with the owner.
