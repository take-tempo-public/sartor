# Run a4-leftovers, unit gaps3

Branch `chore/run-a4-leftovers`. The run's brief is `docs/dev/diagnosis/run-a4-leftovers.md`.

## What was done

Three gaps in the commit-time checks, each with a red test first. One commit.

1. **A clean merge skipped the backlog check.** `git_hook.py:_pre_merge_commit` now also runs
   `block-failing-work-items`, after `block-merge-to-main`.
2. **A failed listing read as an empty commit.** `gitutil.staged_blob_ids` raises `StagedReadError` when git cannot be
   run or fails, so `block-stale-handoff-stamp` refuses. `block-personal-detail` had the same gap and now refuses too.
   It still allows a folder in no repository, which it now looks up itself, after a failure only. `gitutil.py` is
   gated: the callers are in `docs/dev/blast-radius/run-a4-leftovers.md`, written before the edit.
3. **A dossier that is not UTF-8 raised a traceback.** Both dossier guards return a refusal that names the file, the
   encoding and the first bad byte (`path_rules.not_utf8`). It comes from `decide`, so the Edit/Write hook, the commit
   hook and CI's pull-request check all give it.

`.githooks/README.md`, the hook's own comment and `docs/dev/tooling.md` say what now runs.

## Red first

The five new tests before the change gave `5 failed, 80 passed, 2 skipped`:

```text
E    +  where False = GuardResult(blocked=False, messages=()).blocked      (stamp guard, damaged index)
E    +  where False = GuardResult(blocked=False, messages=()).blocked      (personal-detail guard, damaged index)
E   UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte   (both dossier guards)
E    +  where 0 = CompletedProcess(args=['git', 'merge', '--no-ff', ...], returncode=0, stdout="Merge made by the 'o...
```

A sixth new test, a clean merge that leaves a valid backlog, passed before and after, as it should. The merge tests run
a real merge in a throwaway repository, with the adapter as its hook.

After the change, those four files with the enforcement core, evidence, consumer, coverage and classification tests:
`418 passed, 4 skipped`. `ruff check`, `ruff format --check` and `mypy .` passed.

## Refusals

One command, refused before it ran, by two guards. It was a heredoc script that would have added the tests.

- `block-doubled-backslash`: its message names the Edit or Write tool, and Edit was used.
- `block-merge-to-main`: a false match. It read the words for a merge inside the test's text; no merge was being asked
  for. The Edit tool carries no command, so nothing was left for it to match. No escape hatch was used.

## Read, not acted on

- `gitutil.staged_files` and `staged_content` also answer a git failure with an empty value. `block-secrets`,
  `route-security-lint`, `ruff-changed` and `validate-context` use them. At `pre-commit`, `block-personal-detail` now
  refuses a failed listing for the whole commit, but the Bash-hook half of `ruff-changed` and a failed single read are
  still open. Outside this unit's section; the card passes it to `closeout`.
- A `TEMPLATE.md` that is not UTF-8 would still raise in both dossier guards. It is a gated file in this repository.
- A clean merge still skips the other `pre-commit` checks. The plan names the backlog check only.

## Not seen

- The new behaviour on Linux or in GitHub's CI.
- The installed `.githooks/pre-merge-commit` wrapper itself in a merge: the tests' hook calls the same adapter with the
  same argument, by its full path.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
