# Blast radius — run-loop-hardening

> **Branch:** `feat/run-loop-hardening`
> **Status:** enumeration complete, written before the first code edit. The plan is
> `~/.claude/plans/handoff-docs-dev-handoffs-run-stateful-seahorse-of-0c15a064-6ff1-4517-86b5-e82cbf0003d4.md`.

---

## Surface

None of these files is on the gated-surface registry: `scripts/enforcement/blast_radius.py`
names none of `scripts/gate.py`, `scripts/run_queue.py`, `scripts/run_loop.py`,
`scripts/ci_wait.py` or the two run docs. They are shared contracts all the same, so C-10 binds.

- `scripts/gate.py`:
  - `main()` gains `--fast` (every step but `pytest -m ux`) and `--result --fast`;
  - the result record gains `"scope"` (`"full"` or `"fast"`; a record without it reads as full);
  - `check_result()` gains a scope argument. Plain `--result` refuses a fast record.
- `scripts/run_queue.py`:
  - **statuses:** `STATUSES` gains `green`; `TRANSITIONS` (`pushed` → `green`/`gated`/`parked`/`stopped`);
    `FINISHED` becomes `{done, gated, green}`;
  - **evidence:** `Checks` gains `fast_gate_passed`, `pr_head` and `ci_green`; `mark()` checks the
    fast gate for `done`, the PR head and CI for `green`, and allows one CI fix round;
  - **dependencies:** `new_queue()` takes `after`; `next_unit()` blocks only a parked unit's dependents;
  - **run log:** `run_log_paths(run, unit)`;
  - **CLI:** `render()` shows `after`; new `wait-ci` and `entry` commands; `mark --pr`.
- `scripts/run_loop.py`: `run_loop()` stops a unit that ends at `pushed` (exit 5).
- Docs: `docs/dev/run-unit-orientation.md` and `docs/dev/unattended-runs.md`.

---

## Enumeration

Run on `feat/run-loop-hardening` at `8b378a00`, excluding `docs/dev/handoffs`, `docs/dev/ledger`
and the closed run's own records:

```
for p in 'gate-result' 'gate --result' '_RESULT_NAME' 'check_result' 'gate_passed' \
  'run_log_paths' 'diagnosis/run-' 'FINISHED' 'TRANSITIONS' 'wait-gate' 'wait_gate' \
  'next_unit' '"independent"' 'real_checks' 'Checks(' ; do git grep -l -F -- "$p" ...; done
git grep -n -E "run_queue|rq\." -- 'scripts/**/*.py' '*.mjs'
git grep -n -E "scripts\.gate|scripts/gate" .github/workflows/*.yml
```

Results:

- **Code** importing `run_queue`:
  - `scripts/run_loop.py`;
  - `scripts/enforcement/adapters/claude_context_hook.py:454-460` (`runs_root`, `active_run`, `load`, `render`).
- **`gate --result`:**
  - code: `scripts/run_queue.py:419-432`;
  - tests: `tests/test_run_queue.py`, `tests/test_close_out_copies_in_step.py:99-105` (the step's words only);
  - docs: `maintainer-lane.md`, `run-unit-orientation.md`, `unattended-runs.md`, about 25 records.
- **The result file** (`gate-result`, `_RESULT_NAME`): `tests/conftest.py:59` (redirects
  `_result_path`), `tests/test_run_queue.py`, `tests/test_gate_result_and_hooks_path.py`,
  `docs/wiki/pages/code-module-map.md` (cites `check_result`).
- **CI:** `.github/workflows/ci.yml:58` runs `python -m scripts.gate`, no flag.
- **`FINISHED`:** `scripts/run_loop.py:190`. `tests/test_hardening.py` is a different symbol,
  in `hardening.py` (negative).
- **`next_unit`, `real_checks`, `Checks(`, `"independent"`:** `run_loop.py`, `test_run_queue.py`,
  `test_run_loop.py`. Three exported queue snapshots of the 2026-12-14 rehearsals hold
  `"independent"` (records, frozen). `evals/golden_set.py` is an unrelated key (negative).
  `tests/ux/a11y/vendor/axe.min.js` matched `Checks(` by accident (negative).
- **`run_log_paths`:** `scripts/run_queue.py` only.
- **`diagnosis/run-`:**
  - `plan_gate.py:418` and `test_plan_approval_scoping.py:381` (comments citing a record);
  - `test_a3_migration_verdicts.py` (reads the old run's single-file log);
  - `test_run_row_letter_edit.py` and items 163/170 (an unrelated product "run row");
  - CHANGELOG, `blast-radius/run-queue-loop.md`, item 225.
- **`wait-gate` / `wait_gate`:** `run_queue.py`, `run-unit-orientation.md`, two rehearsal
  records. Every other `wait_gate` hit is the UX toast helper, a different symbol (negative).

---

## Consumers

| # | Site | Decision |
|---|---|---|
| 1 | `scripts/run_queue.py` `gate_passed` (runs `gate --result`) | update: unchanged call; it must still refuse a fast record, which the new full-scope default ensures |
| 2 | `scripts/run_queue.py` new `fast_gate_passed` | update: runs `gate --result --fast` |
| 3 | `.github/workflows/ci.yml:58` | no change: no flag, so a full run and a full record |
| 4 | `docs/dev/maintainer-lane.md` step 1, `AGENTS.md`, `CONTRIBUTING.md` | no change: `--result` keeps its meaning and refuses a fast run, so a fast pass can never be cited as the gate |
| 5 | `tests/conftest.py:59` | no change: it redirects the path only |
| 6 | `tests/test_gate_result_and_hooks_path.py:112` (`--fast` asserted as a usage error) | **update**: `--fast` is now a real flag; the unknown-flag test uses another flag |
| 7 | `tests/test_close_out_copies_in_step.py` | no change: it checks a template's wording |
| 8 | `docs/wiki/pages/code-module-map.md` (`check_result`) | check at the wiki-relevance step: `scripts/gate.py` is wiki-relevant |
| 9 | `scripts/enforcement/adapters/claude_context_hook.py:454-460` | no change in code: it prints `render()`, which gains the `after` column and the `green` status. The output stays inside the hook's 10,000-character cap: one line per unit, no new line |
| 10 | `scripts/run_loop.py` (`FINISHED`, `next_unit`, `real_checks`, mark `stopped`) | update: a unit ending at `pushed` is stopped (exit 5). `_end` reads the new `FINISHED` |
| 11 | `tests/test_run_queue.py`, `tests/test_run_loop.py` | update: new tests. Existing tests that build `Checks(...)` positionally get the three new fields, given as keyword defaults so older callers keep working |
| 12 | Old queues (rehearsal snapshots; any queue file with no `after`) | no change: a missing `after` keeps today's meaning, (independent → none; else every earlier unit) |
| 13 | `tests/test_a3_migration_verdicts.py` | no change: it reads the closed run's own record, not `run_log_paths` |
| 14 | `docs/dev/run-unit-orientation.md`, `docs/dev/unattended-runs.md` | update: the new steps and statuses (plan section 3) |
| 15 | `plan_gate.py:418`, `test_plan_approval_scoping.py:381` | no change: comments citing a record |
| 16 | CHANGELOG, item 225, `blast-radius/run-queue-loop.md` | CHANGELOG entry added; item 225 gets an update; the old dossier is a record, not edited |

---

## Deferred

- The board conflict between branches that both add items: not mechanised. A union merge driver
  would corrupt a generated file, and a custom driver does not run on a GitHub merge. The brief
  names `python -m scripts.work_items board --write` after the last merge.
- Stacked pushed units: CI runs only on PRs to `main` (item 224). Not changed here; the sitting
  plans every pushed unit's branch from `main`.

---

## Measurements

**The fast gate's cost, measured.** `python -u -m scripts.gate --fast` on `91ed428a`, 4.18 GB free at
the start, nothing else running from this session:
- started 05:12:17Z, `gate: all steps passed.` at 05:21:00Z, so **8 min 43 s**;
- the non-UX tier: `5289 passed, 11 skipped in 515.82s (0:08:35)`;
- `=== gate: pytest -m ux === skipped (--fast: not the gate)`.

So a `done` unit pays about 9 minutes. a3-1 (10.9 min) would have run about 20.

**Live scope check, same tree:**
- `python -m scripts.gate --result --fast` → `PASSED on this tree -- exit 0, ... HEAD 91ed428`;
- `python -m scripts.gate --result` → `NOT THE GATE -- the last run was --fast (...), which skips
  the UX tier. Run the full gate.` (exit 1).

**Mutation check:** 23 mutations of the new code in `gate.py`, `run_queue.py` and `run_loop.py`,
each run against the three target test files. All 23 were killed; the script was in the session
scratchpad.
