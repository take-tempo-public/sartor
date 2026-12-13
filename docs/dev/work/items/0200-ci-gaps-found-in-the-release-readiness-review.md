```toml
schema = 1
id = 200
kind = "item"
title = "CI gaps found in the 2026-12-08 release-readiness review that no branch has taken"
status = "closed"
resolution = "Split on the owner's pick of 2026-12-13 into item 216 (CI runs on Linux only), item 217 (CodeQL findings never block; open alerts untracked) and item 218 (Docker base digest never updated). Points 4 and 5 were already recorded elsewhere."
closure_exception = "Owner, decisions page pick saved 2026-12-13 07:16 UTC: 'Split into three items'. No falsifiable artifact: the item was a list, and each part now has an item of its own."
decision_owner = "user"
refs = [
  ".github/workflows/ci.yml",
  ".github/workflows/codeql.yml",
  ".github/dependabot.yml",
  "Dockerfile:27-30",
  "docs/dev/work/items/0003-*.md",
  "docs/dev/work/items/0171-*.md",
]
summary = "Tests run on Linux only; CodeQL findings never block and 46 high alerts are untracked; Docker base digest never bumped."
```

Observed 2026-12-08 on `main` at `14b3352`. Each is a decision or a piece of work nobody holds yet.
The wheel and release-workflow gaps from the same review are items 198 and 3/99, not here.

1. **Every CI job runs on `ubuntu-latest`.** `.github/workflows/ci.yml` has no Windows or macOS job,
   though the launcher work (item 145) targets all three and the owner's first-run test was on macOS.
2. **CodeQL findings never block a merge, and existing ones are untracked.** The required checks are
   the two `Analyze` jobs, which pass when the scan completes. The separate `CodeQL` result check failed
   on PR #214 ("48 new alerts including 10 high") and is advisory. Compared against `main`, that PR
   added 4 alerts, all `py/import-and-import-from` notes in `tests/test_eval_runner.py`. `main` had 276
   open alerts, 48 of them high (46 after the PR); the high ones are mostly `py/path-injection` in
   `hardening.py` and `web_infra/security.py`, plus `py/bad-tag-filter` in two scripts. They were not
   reviewed. `codeql.yml` scans `tests/` too (no `paths-ignore`).
3. **The Docker base image digest is never updated.** `Dockerfile:27-29` says Dependabot will bump it,
   and `.github/dependabot.yml` has no `docker` ecosystem entry.
4. **`pip-audit` is advisory** (`continue-on-error: true`), by a recorded earlier decision. It reported
   "No known vulnerabilities found" on run `41273680650`. The 49 open Dependabot alerts are all in
   `docs-site/` (npm), none in the Python app.
5. **`enforce_admins` is `false`** on `main`'s branch protection (already in item 3).

**Owner decisions:** which of 1 to 3 are wanted before 1.1.0; whether the high CodeQL alerts get a
triage branch.

## Updates

### 2026-12-08 — filed during fix/wheel-install

### 2026-12-13 -- the owner's pick on the decisions page (`feat/first-run-account-name`)

Owner, decisions page, saved 2026-12-13 07:16 UTC: "Split into three items". Recorded only: owner, question dialog, 2026-12-12, on picks that ask for work outside this run's four branches, "Record only (Recommended)". Nothing was done on this item in this run. The split was not made.

### 2026-12-13 -- split into three items and closed, on the owner's pick (`chore/board-picks-sweep`)

- Point 1 (every CI job runs on Linux) is item 216.
- Point 2 (CodeQL findings never block; open alerts untracked) is item 217.
- Point 3 (the Docker base image digest is never updated) is item 218.
- Point 4 (`pip-audit` is advisory) rests on an earlier recorded decision and gets no item.
- Point 5 (`enforce_admins` is `false`) is item 3's.

Each new item carries this item's observation of 2026-12-08 as written; none was re-checked today. The owner's
decisions this item asked for (which of 1 to 3 are wanted before 1.1.0; whether the high alerts get a triage branch)
are now asked on the three items.
