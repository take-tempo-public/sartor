```toml
schema = 1
id = 200
kind = "item"
title = "CI gaps found in the 2026-12-08 release-readiness review that no branch has taken"
status = "open"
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
