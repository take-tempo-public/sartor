# Run a3-commit-gate, unit stamp44

Branch `chore/run-a3-commit-gate`. The run's brief is `docs/dev/diagnosis/run-a3-commit-gate.md`.

Handoff line 44, "Should `--event generated` also check the stamp's commit?" Built. The line has no board item.

## What the SPEC says

`docs/dev/prov/SPEC.md` section 1: `commit` is "the short commit sha the doc was written against (usually `HEAD` at
generation time, before this doc's own commit exists)". It is not silent, and "usually" leaves room for an ancestor,
which is what a handoff validated again after a later commit names. So the check is the plan's: the commit must resolve
and be `HEAD` or an ancestor of it.

## What was done

- `scripts/verify_doc_template.py`: `check_stamp_commit`, called by `main` for `--event generated` only. One git call,
  `git merge-base --is-ancestor <commit> HEAD`. A stamp that fails gives a `failed` event and exit 1. `--event consumed`
  and the no-event mode are unchanged.
- **A doc with no usable `commit=` fails too** (no stamp, or a value that is not a hex sha). This reverses a pinned test,
  `test_generated_does_not_need_a_stamp`. Reason: `consumed` always blocks such a doc, and otherwise leaving the stamp
  out would pass where a wrong one fails.
- `docs/dev/prov/SPEC.md` sections 3 and 4 (gated; dossier first): both described what `generated` checks, and that
  changed.

## What was measured

- Every committed handoff's stamp against `HEAD` at `64d538d1`: the only stamped one that fails is
  `scroll-flake-ci-data-rerun-policy.md`, stamped `commit=PENDING`. It has a `generated` row, so the old check let it
  through.
- 209 docs have a `generated` row. Two have no usable commit: that handoff, and
  `docs/dev/diagnosis/eval-judge-parse-failure.md`, which has no stamp and is not a handoff. Neither is generated again.
- Live, with a scratch ledger: `run-a2-guards.md` gives `generated`; the `PENDING` handoff gives `FAILED` with the new
  message among others.

## Red first

Against the committed code, 4 failed and 5 passed of the selected tests. Each failure was
`AssertionError: assert 0 == 1` on `generate()`: a commit that does not exist, a commit on another line of history, no
stamp, and a placeholder. The two that must pass (`HEAD`, and an ancestor of it) passed before and after.

## Refusals

- The interrogative witness's one pause. The identical call was re-run.

## Limits, and what was not seen

- An older ancestor than the commit really written against passes: nothing records which one was meant.
- The template at the stamp's commit is still not read at `generated`. A branch that stamps its handoff before committing
  its own template edit passes `generated` and blocks on `consumed`, as the SPEC's stated limits say.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
