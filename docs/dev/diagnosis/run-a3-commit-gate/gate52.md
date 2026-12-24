# Run a3-commit-gate, unit gate52

Branch `chore/run-a3-commit-gate`. The run's brief is `docs/dev/diagnosis/run-a3-commit-gate.md`.

**Parked at the measurement. Nothing was built:** `scripts/gate.py` is unchanged. The plan's rule for this unit: "If
the run's own machinery leaves a file there, the unit parks with the list." It does.

## The measurement

`git ls-files --others --exclude-standard`, at `03861a73`:

| Tree | Untracked, not ignored |
|---|---|
| Fresh clone of the branch | none |
| This checkout, after `govtext`'s fast gate (`gate --result --fast`: PASSED on this tree) and this session's hooks | none |
| Throwaway clone on `chore/run-a3-commit-gate`, after the PreCompact hook ran once (`hook.py capture-before-compact`, made-up session id) | `docs/dev/ledger/gate52-probe.jsonl` |

On a feature branch, `record_compaction` appends its row to the session's tracked shard (`hook_shard`,
`scripts/enforcement/ledger_spool.py`). A headless unit starts with no shard, so its first compaction creates a new,
untracked file. On `main` the row goes to an ignored spool instead. No unit was seen compacting in this run; the clone
shows what the hook does when one is.

## What the refusal would do with that file

Reasoned from the code, not run:

- A unit compacted before its gate would be refused until it commits the shard. `mark done` already demands a clean
  tree, so it has to commit that file anyway. The refusal would come before the gate instead of after it.
- A compaction during a gate is not affected: the check would run at the start, and `--result` already reads STALE then.

So the file looks harmless to the design, but the plan makes it a park, and whether to accept it is the owner's call.

## For the owner

1. **Build the refusal as planned (recommended).** Its message says `git add` or ignore, which is the right action for a
   ledger shard too. No exemption, so the check stays simple. Cost: a compacted unit makes one extra small commit.
2. Exempt `docs/dev/ledger/`. No extra commit, but a hole in the check, and `mark done` refuses the file later anyway.
3. Spool the row on every branch. That changes where compactions are recorded, a larger change than item 52's fix.

## The Linux mypy pass

The measurement does not touch this half. It was left unbuilt because the plan parks the unit, not a part of it.
Timed on this machine, 519 files, each run `Success: no issues found`:

| Run | Seconds |
|---|---|
| `mypy .` (host, warm cache) | 10.2 |
| `mypy --platform linux .`, own cache directory, cold | 256.0 |
| the same, warm | 9.1 |
| `mypy .` again | 7.1 |

Give the Linux pass its own `--cache-dir` when it is built: with that, the host's cache stayed warm. One shared cache
was not timed.

## Not seen

- No red test was written, because no code changed.
- No gate was run for this commit; a parked unit needs none. The next unit's fast gate is the first full check of it.
- Item 52 stays `watching`; it was never moved to `open`, since the unit stopped before any work on it.
