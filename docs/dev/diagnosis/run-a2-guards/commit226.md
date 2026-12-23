# Run a2-guards, unit commit226

Branch `chore/run-a2-guards`. The run's brief is `docs/dev/diagnosis/run-a2-guards.md` (unit 4); its approved plan
(session `8ac950d2`) governs: re-run the rename reproduction first; tests first, red, each; re-derive
`staged_files`'s callers. Item 226: two commit-time gaps.

## Facts observed (written as found, at `c729ad86`)

### Both gaps reproduce through the live hook

Scratch `repro226.py`: the payload into `hook.py bash-dispatcher`, a throwaway repository on `feat/t` as cwd,
`ruff-changed` as the guard observed (a staged `import os` is ruff's F401):

```
A control, new bad.py, git commit        : exit=2 BLOCKED (ruff-changed): ruff reported issues on staged Python files.
C git -C <dir> commit, same staged bad.py : exit=0
C git -c k=v commit, same staged bad.py   : exit=0
B staged as: R089	a.py	b.py
B ACM list : ''
B renamed+edited b.py, git commit         : exit=0
B ruff on b.py directly: ['[*] 1 fixable with the `--fix` option.']
```

- **The rename gap (B):** `git mv a.py b.py` plus an appended `import os`, staged, is `R089`; `staged_files`'s
  `git diff --cached --name-only --diff-filter=ACM` (`scripts/enforcement/gitutil.py:75`) lists nothing, so the
  commit passes `ruff-changed` while ruff on the file reports the issue.
- **The pattern gap (C):** with the same staged file that blocks `git commit` (A), `git -C <dir> commit` and
  `git -c k=v commit` pass: `ruff_changed.py:21` is `\bgit\s+commit\b`; `block_personal_detail.py:62` is
  `\bgit\b[^;&|\n]*\bcommit\b`.

### `staged_files`'s callers, re-derived

`Grep` for `staged_files` over the tree (docs records excluded): the definition `gitutil.py:68` and five calls,
`block_secrets.py:88`, `route_security_lint.py:89`, `ruff_changed.py:84`, `ruff_changed.py:93`,
`validate_context.py:75`. The brief's list holds. None passes `diff_filter`; no test patches the function (the one
test hit is the name `test_allow_no_staged_files`, `tests/test_enforcement_core.py:795`). The full enumeration and
each site's decision: `docs/dev/blast-radius/run-a2-guards.md`.

## Red first

`tests/test_commit_guards_item226.py` against `c729ad86`: `5 failed, 6 passed`. The failures:
`test_a_renamed_and_edited_file_is_listed`, `test_a_pure_rename_is_listed_under_its_new_name`, and
`test_ruff_changed_acts_on_every_commit_form` for `git -C some/dir commit -m x`, `git -c core.quotepath=off commit -m x`
and `git --no-pager commit -m x`. Passing before (and after): a deletion is left out; `git commit` and
`cd somewhere && git commit` are acted on; `git status`, `git log --oneline -3` and `ruff check .` are not.

## The fix

- `gitutil.staged_files` passes `--no-renames` (as `staged_blob_ids` already does): a renamed file is listed under its
  new name as an addition. **Behaviour change, stated:** a pure rename is now checked by all five callers, as a new
  file is.
- `ruff_changed._GIT_COMMIT_RE` is `block_personal_detail.py:62`'s pattern, `\bgit\b[^;&|\n]*\bcommit\b`. **Known limit,
  as there:** `git -C <dir> commit` is judged on the session's index, not `<dir>`'s (`staged_files` takes no `cwd`);
  deferred in the dossier, recorded on item 226. A command that only mentions `commit` after `git` costs one ruff run.

Each change has its own red tests, so reverting either one is the red state above (the mutation check here is the red
run itself).

## Results

- The test file: `11 passed`.
- `repro226.py` again, live hook: A, both C forms and B all `exit=2 BLOCKED (ruff-changed): ruff reported issues on
  staged Python files.`
- Enforcement suites (`test_enforcement_core`, `test_enforcement_coverage`, this unit's and units 1 to 3's files,
  the hooks-gate tests), which cover all five callers: `414 passed, 2 skipped`. `ruff` and `mypy` clean.
- No doc restates the old pattern (`docs/dev/tooling.md:73`, `CLAUDE.md:136` describe the guard, not its regex).
- No fast gate, by the owner's answer of unit 3 ("1"): the close-out's full gate. Item 226's status call is the
  close-out's, with the owner.
