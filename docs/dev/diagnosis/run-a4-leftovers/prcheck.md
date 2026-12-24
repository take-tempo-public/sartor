# Run a4-leftovers, unit prcheck

Branch `chore/run-a4-leftovers`. The run's brief is `docs/dev/diagnosis/run-a4-leftovers.md`.

## What was done

Commit `12830462` (local branch `chore/run-a3-pr50-parked`, kept) was applied here with a three-way `git apply` and
committed as this unit's own commit. On a pull request, CI's `ci_backstop` step now asks the C-7 and C-10 guards about
every changed file, against the head branch's dossier. Item 50 is closed and `BOARD.md` regenerated.

Three files conflicted, each with something that landed after the commit was written:

- `scripts/enforcement/ci_backstop.py`: unit `ci250`'s refusal of an empty listing now sits in `check_secrets()`.
- `scripts/enforcement/__init__.py`: the parked commit's wording, which says both checks.
- `docs/governance/enforcement.md`: today's list of commit-time guards, the parked commit's CI row.

Two changes are not in `12830462`:

- `tests/test_ci_backstop_secrets_scan.py` calls `check_secrets()`, not `main()`. In CI, `main()` would also judge a
  pull request, which the test's temporary directory is not.
- The comment and name of the `ci.yml` step say what it now checks. The command and the job are the same.

## Checked

- **Dependabot, re-derived after a fetch:** 24 `origin/dependabot/*` branches (23 pull requests are open). Both guards'
  `decide`, given each branch's name and files, refused none, and no file is a gated surface. The files are eight
  workflows, `Dockerfile`, `pyproject.toml`, `docs-site/package.json` and its lock file.
- **Gated surfaces:** `classify` returns nothing for all ten files of the commit, so the branch still has no dossier.
- **Red first:** the new tests against the tree without the change gave `11 failed, 3 passed`, for example:

  ```text
  E   assert 0 == 1
  ci_backstop: 4 tracked files scanned, clean.
  ```

  The three that passed are pull requests that must pass. With the change, all 14 pass, and so do the secrets-scan,
  coverage and commit-time tests (28).
- **This branch judged as its own pull request**, at `fb0364d7`: `16 files changed by 'chore/run-a4-leftovers' pass C-7
  and C-10.`
- `ruff check`, `ruff format --check` and `mypy .` passed.

## Read, not acted on

From `ci250`: the secrets scan skips a listed file it cannot read and still counts it as scanned. It is outside this
unit's section. No item is filed; the card passes it to `closeout`.

## Refusals

None.

## Not seen

- The check running in GitHub's CI, or on Linux.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
