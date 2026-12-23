```toml
schema = 1
id = 227
kind = "item"
title = "The Bash dispatcher does not isolate one guard's exception: a raise in any guard skips every Bash guard"
status = "closed"
decision_owner = "agent"
branches = ["chore/a3-frozen-lines-migration"]
refs = [
  "scripts/enforcement/adapters/bash_dispatcher.py:69-84",
  "scripts/enforcement/adapters/hook.py:51-59",
]
summary = "bash_dispatcher runs all guards in one list comprehension with no try; one exception ends the hook (exit 1)."
resolution = "Both dispatchers isolate each guard: a guard that raises becomes a block naming the guard and the exception class, and the other guards still run."
verified_by = [
  "tests/test_dispatcher_guard_errors.py",
  "docs/dev/diagnosis/run-a2-guards/dispatch227.md",
]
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

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-227` (round 1, "The owner's picks, 2026-12-18"): "Isolate and block on error" (differs from the recommendation). Note: "this one we need to discuss pros/cons to decide".
- `a2-227` (round 2, "Round 2 picks, 2026-12-18"): "Block on error, with the message and the malformed-input tests".
- `a1-guards` (round 1, "The owner's picks, 2026-12-18"): "Yes, all, test first" (rec.). The doc's 2026-12-17 run A row also groups this item with the guards that card waits on.
- **Run:** A2 ("227 as isolate and block on error, with a named message and a malformed-input test for every guard"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-23 -- closed (run `a2-guards`, close-out)

Closed by the owner, question dialog, 2026-12-23: "Close all four (Recommended)". Unit `dispatch227`; the full gate passed at `378f4031`. Evidence: `docs/dev/diagnosis/run-a2-guards/dispatch227.md`.
