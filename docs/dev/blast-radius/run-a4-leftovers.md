# Blast radius — run-a4-leftovers

> **Branch:** `chore/run-a4-leftovers`
> **Status:** one dossier for the whole run. Each unit adds its own gated surface below before editing it. Unit
> `gaps3`: enumeration complete.

---

## Surface

- **`scripts/enforcement/gitutil.py`** (unit `gaps3`), `staged_blob_ids` only. Today it returns `[]` when git cannot be
  run or fails, which its callers read as "nothing staged". It will raise `StagedReadError` instead, as
  `staged_changes` and `staged_blobs` already do. The signature, the entries and every other function stay.

---

## Enumeration

Run at `3029f8c6`, over the whole tree:

- `git grep -nE "staged_blob_ids|staged_blobs|StagedReadError"`: every name the function and its error go by. Two
  production callers of `staged_blob_ids` (rows 2 and 3) and one test that replaces it (row 5). It is not re-exported
  or aliased.
- `git grep -nE "gitutil" -- '*.py'`: every importer of the module. The importers not in the table use
  `git_branch`, `repo_root`, `staged_files`, `staged_content`, `GIT_COMMIT_RE` or `_run`, none of which changes.

---

## Consumers

| # | Site | Decision | Rationale |
|---|---|---|---|
| 1 | `scripts/enforcement/gitutil.py` `staged_blob_ids` | update | Raises on both failure paths: git not started, and a nonzero exit. |
| 2 | `scripts/enforcement/guards/block_stale_handoff_stamp.py` `_drifted` | no change | `git_precommit_check` already turns `StagedReadError` into a refusal that says so. This is the gap being closed. |
| 3 | `scripts/enforcement/guards/block_personal_detail.py` `check_staged` | update | It already refuses on `StagedReadError`, but it also runs before a Bash command, where the folder may be no repository. That case is allowed on purpose and pinned by `test_outside_a_repository_is_allowed`, and it relied on the `[]`. The guard now asks that question itself, after a failure only, by a file lookup and not a third git process. Inside a repository a failed listing becomes a refusal: the same gap as row 2. |
| 4 | `scripts/enforcement/gitutil.py` `staged_files` docstring | no change | Names the function for its rename rule only. |
| 5 | `tests/test_personal_detail_commit_guard.py` | update | Its replaced function keeps the signature. Gains a failed-listing test; the two-process cost test must still pass. |
| 6 | `tests/test_handoff_stamp_guard.py` | update | Gains the failed-listing test. |
| 7 | `scripts/enforcement/path_rules.py`, `guards/block_failing_work_items.py` | no change | They use `StagedReadError` with other functions. |

---

## Deferred

- `staged_files` and `staged_content` also answer a git failure with an empty value, for `block-secrets`,
  `route-security-lint`, `ruff-changed` and `validate-context`. The unit's section names `staged_blob_ids` only, and a
  change there reaches four more guards. It is recorded in the unit's entry and card for `closeout` to settle.

---

## Verification

- A damaged index in a throwaway repository, through each of the two callers: both must refuse.
- `test_outside_a_repository_is_allowed` and `test_two_git_processes_whatever_the_file_count` must pass unchanged.
