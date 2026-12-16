# Diagnosis — `run_queue.py export` writes the plan's absolute path, account name included

> **Status:** root cause PROVEN (the export copies the live queue's `plan` field verbatim).
> **Branch:** `fix/run-queue-export-plan-path` (run `loop-2026-12-16`, unit `xpath`).

---

## Symptom

`python scripts/run_queue.py export` writes the plan's absolute path into
`docs/dev/diagnosis/run-<run>.queue.json`. A plan under `~/.claude/plans/` carries the account
name, so `block-personal-detail` refuses the run's close-out commit.

---

## Observed

- `docs/dev/work/items/0225-long-runs-fresh-context-per-unit.md:112-114`: "`run_queue.py export`
  wrote the plan's absolute path, account name included, and `block-personal-detail` refused the
  commit. The name was replaced with `<acct>` by hand."
- `docs/dev/diagnosis/run-loop-2026-12-15.queue.json:4` still shows the hand edit:
  `"plan": "C:/Users/<acct>/.claude/plans/handoff-docs-dev-handoffs-hand-idempotent-dahl-of-…md"`.
- `scripts/run_queue.py:759-764` (at `cf74a5fe`): the `export` branch writes
  `json.dumps(queue, indent=2)` with no change to any field.
- The red test, before the fix: `python -m pytest tests/test_run_queue.py -q -k Export` gave
  `3 failed, 2 passed`. The two CLI tests failed on the absolute plan path, the helper test on
  `AttributeError: module 'scripts.run_queue' has no attribute 'portable_path'`.

---

## Falsified

_(Nothing: the mechanism is a single verbatim copy.)_

---

## Inferred

- Other free-text fields (notes, cards) could carry a home path too. None in the committed
  exports does; the fix covers the `plan` field only, which the brief names.

---

## Fix

`portable_path()` rewrites the exported `plan` to repo-relative when the plan sits under the
repo, to `~/...` when it sits under the home directory, and leaves it as given otherwise. The
live queue under the git dir keeps the absolute path: it is untracked, and `show` reads it.
