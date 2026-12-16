```toml
schema = 1
id = 227
kind = "item"
title = "The Bash dispatcher does not isolate one guard's exception: a raise in any guard skips every Bash guard"
status = "watching"
decision_owner = "agent"
branches = ["chore/a3-frozen-lines-migration"]
refs = [
  "scripts/enforcement/adapters/bash_dispatcher.py:69-84",
  "scripts/enforcement/adapters/hook.py:51-59",
]
summary = "bash_dispatcher runs all guards in one list comprehension with no try; one exception ends the hook (exit 1)."
```

Filed 2026-12-15 by unit a3-1 of run `loop-2026-12-15`, from `docs/dev/handoffs/run-queue-loop.md@0b449e16`:326 (session `e14eb9d9`): "the Bash dispatcher
does not isolate one guard's exception from the others".

## Seen (read from code at `003aed45`, not reproduced)

- `run_all` is `[claude_hook.dispatch(name, payload) for name in _GUARD_ORDER]`
  (`scripts/enforcement/adapters/bash_dispatcher.py:71`), with no `try` around a guard; `main` (:74-84) and
  `hook.py:main` (:51-59) add none.
- An exception in any one guard therefore ends the process with a traceback and exit 1. A PreToolUse hook that
  exits with a code other than 2 does not block, so the other guards' refusals for that call are lost too.

## What it means

Whether this matters depends on how often a guard raises. Not measured. Watching; the first observed case (a
traceback in a hook's output) is the trigger to fix it and to check the Edit|Write dispatcher for the same shape.

## Updates
