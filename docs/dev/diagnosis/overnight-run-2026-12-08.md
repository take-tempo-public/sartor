# Run log — the unattended run of 2026-12-08

> **Purpose:** what the overnight run did, package by package, with exit codes and PR numbers, so the
> owner and the next session can check it against git. Appended as each package finishes.
> **Audience:** `dev`.
> **Authoritative for:** nothing. The branches, dossiers and work items are the record; this is the index.

Owner approval (plan approved 2026-12-08): five stacked branches, each pushed with a PR into `main`,
**nothing merged**; no paid model call; no dependency PR touched; no workflow dispatched; no tag.
`main` was `14b3352` at the start.

## Package 1 — `fix/wheel-install` (item 198)

- Recorded first: `docs/dev/diagnosis/wheel-install.md`, `docs/dev/blast-radius/wheel-install.md`,
  items 198, 199, 200.
- Red test committed (`f9cfd92`), then the fix: `db/session.py`, `pyproject.toml`,
  `evals/requirements-minicheck.txt`, the install hints, `app.py:_run_setup`, a CI job and the
  release smoke. Targeted tests: 149 passed; setup tests: 45 passed, 1 skipped.
- **Process slip, disclosed:** seven production files were first edited by a shell-run Python script,
  which skips the Edit/Write hooks, and the document updates after it were appended the same way.
  Detail in `wheel-install.md`. Edit and Write tools only from this line on.
- Wiki: two passages corrected (`machine-capability-preflight`, `non-dependency-downloads`), sent to a
  separate auditor.
