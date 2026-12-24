# Run a3-commit-gate, unit commit58

Branch `chore/run-a3-commit-gate`. The run's brief is `docs/dev/diagnosis/run-a3-commit-gate.md`.

Item 58 is built and closed. The owner's answer: "Refuse the commit (Recommended)".

## What was built

`scripts/enforcement/guards/block_stale_handoff_stamp.py`, run by `git_hook.py`'s `_pre_commit` after
`block_record_rewrite`. A staged `docs/dev/handoffs/` `.md` (not a `README.md`) is refused when its fingerprint is not
the one in its newest `generated` row in the staged ledger, or when it has no such row. The message names the one
command, `verify_doc_template.py <doc> <template> --event generated`, and says to stage the handoff and ledger together.

- **Nothing restated.** `latest_generated_fingerprint` is reused as it is. `fingerprint` takes a path, so its body moved
  to a new `fingerprint_bytes`, which it now calls; the guard passes that the staged bytes.
- **Where it meets `block-record-rewrite`.** That guard runs first and refuses an edit to a handoff on `main`. This one
  leaves alone any handoff `main` or `origin/main` holds. That is needed: at `348b2eab`, of the 222 handoffs, 206 match
  their last row, 14 have none and 2 differ (`epic-b-render-ats.md`, `fix-handoff-pointer-verification.md`). Without
  it, a merge of `main` concluded by `git commit` could be refused for an old handoff.
- **Docs.** The reach table in `enforcement.md`, the guard table in `tooling.md`, the coverage test, `.githooks/README.md`
  and the `pre-commit` header. The last two had also missed `block-record-rewrite`; it is added.

## Red first

Against the committed code, `tests/test_handoff_stamp_guard.py` gave `12 failed, 10 passed`. The ten refusal tests failed
with `assert 0 == 1` / `where 0 = _pre_commit()`; the two cost tests failed because the module did not exist. The ten
that passed are the honest commits and the two about `main`. With the guard: 22 passed.

## Proof on a throwaway clone, before the live tree

A clone with `core.hooksPath .githooks`, real `git commit` calls, and a copy of the A2 handoff under a new name:

| Commit | Exit |
|---|---|
| No handoff staged | 0 |
| The handoff, never stamped | 1, "has no `generated` row in the staged ledger" |
| Stamped with `--event generated`, handoff and ledger staged | 0 |
| One line added after the stamp | 1, "is cf375201d7ed, but its last `generated` row in the staged ledger says eee09708756e" |

## Refusals

- The interrogative witness's one pause; the same call was re-run.
- `block-doubled-backslash` refused a heredoc script. Its message names the way: the script was written with the Write tool.

## Limits, and what was not seen

- It proves the text is the stamped text, not that the stamp was honest: a row written by hand passes.
- It binds a clone with the hooks on. `--no-verify` skips it, and the next consume still refuses the drift.
- No Claude Code adapter: such a check sees the index before the command stages anything.
- An edit to a handoff on `main` that the owner approved in the errata file is not checked here.
- Linux was not run here; CI has not seen this branch.
- Running the new tests, the related suites and mypy together took the new tests from 33 s to 191 s on this machine. All
  passed. The fixture now builds its repository once per module.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
