# Blast radius — run-a2-guards

> **Branch:** `chore/run-a2-guards`
> **Status:** enumeration complete for unit commit226 (`gitutil.staged_files`), written before its edit; the edit
> made as decided below. Later units add their surfaces as they reach them.

---

## Surface

Unit commit226 (item 226): `scripts/enforcement/gitutil.py`, the function `staged_files`, its git argv only: add
`--no-renames` so a file renamed and edited in one commit is listed under its new name (as an addition) instead of
dropped by the `ACM` filter. The signature, the default `diff_filter="ACM"`, the `pathspec` argument and the return
shape do not change. No other symbol in `gitutil.py` changes.

---

## Enumeration

Run on `chore/run-a2-guards` at `c729ad86`, whole tree (the Grep tool):

- `staged_files` (glob excluding `docs/dev/{handoffs,ledger,diagnosis,work}`): 7 code hits. The definition
  `scripts/enforcement/gitutil.py:68`; five calls (below); one test name, `tests/test_enforcement_core.py:795`
  (`test_allow_no_staged_files`, not a call). Doc hits: two earlier dossiers
  (`hook-guard-false-blocks.md`, `personal-detail-commit-guard.md`, which named this gap and deferred it, line 134)
  and `epic-a-chain-design-corrections.md:90`; no change for any.
- `diff-filter` and `_GIT_COMMIT_RE` in `scripts`, `hooks`, `.githooks`, `tests`: `gitutil.py:75` (this function),
  `gitutil.py:113` (`staged_blob_ids`, already `--no-renames`), the two guards' patterns
  (`block_personal_detail.py:62,105`, `ruff_changed.py:21,82`). No other git call filters the index this way.
- Aliases or re-exports: none (every call is `gitutil.staged_files(...)`).
- `.githooks/`: the pre-commit adapters call the guards' `git_precommit_check`, which call the same function
  (`ruff_changed.py:93`); no separate copy.

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `scripts/enforcement/gitutil.py:68` (`staged_files`) | update | Add `--no-renames` to its argv. |
| 2 | `scripts/enforcement/guards/block_secrets.py:88` | no change | Scans each listed path's staged content; a renamed file is now scanned under its new name, as a new file is. |
| 3 | `scripts/enforcement/guards/route_security_lint.py:89` | no change | Reads each staged path's content; a renamed blueprint is now linted like a new one. |
| 4 | `scripts/enforcement/guards/ruff_changed.py:84` | no change (the call); update the pattern at `:21` | The call gains renamed files; the commit pattern widens to `block_personal_detail.py:62`'s (the unit's second defect). |
| 5 | `scripts/enforcement/guards/ruff_changed.py:93` | no change | The git pre-commit path; gains renamed files the same way. |
| 6 | `scripts/enforcement/guards/validate_context.py:75` | no change | Validates each staged `context_*.json`; a renamed one is now validated. |
| 7 | `scripts/enforcement/gitutil.py:113` (`staged_blob_ids`) | no change | Already `--no-renames`; the two now agree. |

**Behaviour change, stated:** a pure rename (`R100`, no edit) is now listed too, so every caller checks the file as
if it were added. A pure rename of a file that already holds something a guard refuses is now refused at commit
time. That is how a new file is treated, and how `block-personal-detail` already reads renames.

---

## Deferred

- **`git -C <dir> commit` is matched but judged on the session's index**, not `<dir>`'s: `staged_files` takes no
  `cwd`. `block-personal-detail` states the same limit (`block_personal_detail.py:36-38`). Not changed here; the
  unit's defect is the pattern's width, and the two guards stay level. Recorded on item 226.

---

## Verification

A test per behaviour, red first: `staged_files` on a throwaway repository with a renamed-and-edited file staged must
list its new name, and a deletion must still be left out; `ruff-changed` must act on `git -C <dir> commit` and
`git -c k=v commit`. Then the live-hook reproduction (`repro226.py`) re-run, and the enforcement suites, which
exercise all five callers.
