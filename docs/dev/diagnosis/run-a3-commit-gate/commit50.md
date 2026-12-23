# Run a3-commit-gate, unit commit50

Branch `chore/run-a3-commit-gate`. The run's brief is `docs/dev/diagnosis/run-a3-commit-gate.md`.

The local half of item 50 and handoff line 45 is built. The owner's picks, quoted from
`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`: `a3-50-where` "Both: local hook and pull-request check";
`a3-50-who` "Required for everyone"; `a3-45` "Commit-time check, plan-gate gap stated as a limit".

## What was built

- **`scripts/enforcement/path_rules.py`**, new. `judge_paths` asks a guard's own `decide` about every path in a change;
  `judge_commit` does it for the commit being made and refuses when the staged files cannot be listed. No rule is
  restated. The message is the guard's own, once, then the list of refused files.
- **The two guards** gain `git_precommit_check`, routed by `git_hook.py`. Their `decide` takes an optional `branch`, so
  a commit of many files makes no git call per file. `pr50` needs it too: CI's checkout may be on a detached HEAD.
- **`gitutil.staged_changes`**, new (gated surface; dossier rows 26 to 34, written before the edit).
- **Docs.** The reach table, "The gap, named" and the limits in `enforcement.md`; `tooling.md`; `.githooks/README.md`;
  the `pre-commit` header; the coverage test; one paragraph in `CONTRIBUTING.md`, which no longer counts the guards.

Two choices the plan does not mention:

- **A merge concluded by `git commit`** (after a conflict) stages everything the other side changed. Judging that would
  have refused a merge of `main` for files the branch never touched. A path staged exactly as `MERGE_HEAD` has it is
  left out; a file changed on top of it is judged.
- **A deletion counts**, and so does a rename's old name: deleting a gated file changes the contract.

## Red first

Against the committed code, `tests/test_commit_time_dossier_rules.py` gave `12 failed, 6 passed`. The eight refusal tests
failed with `assert 0 == 1` / `where 0 = _pre_commit()`; the two unreadable-index tests with
`has no attribute 'staged_changes'`; the two cost tests with `has no attribute 'git_precommit_check'`. The six that
passed are the commits that must go through. With the change: 18 passed.

## Proof on a throwaway clone, before the live tree

A clone with `core.hooksPath .githooks`, holding this change, and real `git commit` calls:

| Commit | Exit |
|---|---|
| This run's own branch, dossier and change | 0 |
| `fix/thing`, `app.py` changed, no dossier | 1, `docs/dev/diagnosis/thing.md does not exist` |
| The same, with `## Observed` filled in | 0 |
| `feat/other`, `db/models.py` changed, no dossier | 1 |
| The same, with a dossier that names another file | 1 |
| The same, with a dossier that names it | 0 |

The first commit took 4.2 s in all with mypy running beside it. The new checks' own share was not timed; a test holds
the two together to at most six git calls whatever the commit's size.

## Refusals

- The interrogative witness's one pause; the same call was re-run.
- `block-doubled-backslash` refused a heredoc script. Its message names the ways: the Edit and Write tools were used.

## Limits, and what was not seen

- The limits are in `enforcement.md`, "The gap, named". Two are new there: the dossier is read from the working tree, so
  one left unstaged passes; and a detached HEAD is allowed.
- Item 50 stays `deferred`, on the pull-request half. It was not set to `open` in between; the plan's answer 11 says an
  item is, so this is a deviation.
- The charter still describes both guards as PreToolUse guards. True, and now incomplete; not edited, since a charter
  change has its own ceremony.
- `docs/wiki/pages/consistency-tracks-enforcement.md` and `governance-extraction.md` still list both guards as Claude
  Code only. That is now wrong, and is `closeout`'s wiki pass.
- Linux was not run here; CI has not seen this branch.
- Before the gate: the related suites passed (419 passed, 4 skipped, in two halves) and `mypy .` was clean.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
