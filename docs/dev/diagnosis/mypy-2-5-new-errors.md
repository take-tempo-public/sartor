# Diagnosis — mypy 2.5.0 fails the gate with two errors no PR introduced

> **Status:** root cause PROVEN. It reproduces locally under mypy 2.5.0, and the error count changed with the version alone.
> **Branch:** `fix/mypy-2-5-new-errors`

---

## Symptom

On 2026-12-16, PR #284 (`fix/run-queue-export-plan-path`) failed all three `Lint, type-check, test` jobs
(py3.11, py3.12, py3.13) right after `gh pr update-branch`. Neither file named below is touched by the PR, or by PR #283
(`b9dda6f5`), which had merged minutes earlier with the same jobs green.

---

## Observed

- The failing log, CI job 153686519721 (run 49872586720), shows the installed `mypy-2.5.0` and:

  ```
  scripts/enforcement/adapters/claude_hook.py:84: error: Returning Any from function declared to return "GuardResult"  [no-any-return]
  tests/test_golden_set.py:1567: error: Need type annotation for "manifest"  [var-annotated]
  Found 2 errors in 2 files (checked 501 source files)
  gate: FAILED at `mypy .` (exit 1)
  ```

- PR #283's passing job 153255075549 installed `mypy-2.4.1`.
- `pyproject.toml:114` reads `"mypy>=1.10,<3.0"`, so CI installs whatever the newest release in that range is.
- Local reproduction on `origin/main` @ `b9dda6f5`: with mypy 2.5.0 installed into a scratch target and put on
  `PYTHONPATH`, `python -m mypy .` gives `Found 2 errors in 2 files (checked 501 source files)`. The machine's
  default mypy is `2.3.0`.

---

## Inferred

- mypy 2.5.0 infers less through two spots: the `|` of a `dict[str, Any]` with a dict literal
  (`tests/test_golden_set.py:1566`), and an annotation on a name assigned in one branch and reassigned in another
  (`claude_hook.py:81-84`, where `result: GuardResult` is declared inside the `if` and reassigned from a
  module attribute typed `Any`). The fix: annotate each one explicitly, which is valid under both versions.

---

## Falsified

- "A PR from the run broke mypy": falsified. Neither PR changes either file, and the same tree passes under 2.4.1.

---

## Fix

In `claude_hook.py`, bind `module.claude_check` to a name typed `Callable[..., GuardResult]` and return its
calls directly, and annotate `manifest: dict[str, Any]` in the test. A first try, declaring `result: GuardResult`
before the branch, still failed under 2.5.0 (`claude_hook.py:83` and `:85`, `no-any-return`): 2.5.0 narrows a declared
name back to `Any` when it is assigned `Any`. After the fix, `python -m mypy .` reads `Success: no issues found in 501
source files` under both 2.5.0 and 2.3.0. The owner chose "Fix the 2 errors (Recommended)" over capping the mypy range (session dialog, 2026-12-16).
Not done, on purpose: no cap on mypy, so a future release can do this again.
