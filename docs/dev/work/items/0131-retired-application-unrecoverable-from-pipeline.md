```toml
schema = 1
id = 131
kind = "item"
title = "A retired application cannot be found again: the Retire dialog points at a \"Show retired\" toggle Pipeline doesn't have"
status = "closed"
decision_owner = "agent"
branches = ["feat/user-docs", "fix/retired-applications-findable"]
refs = [
  "static/app.js:6300-6330",
  "templates/index.html:950-975",
  "blueprints/users.py:308-318",
  "docs/dev/diagnosis/retired-applications-findable.md",
]
summary = "Fixed (PR #218): Pipeline has the Show retired toggle the Retire dialog names; retired apps can be restored."
resolution = "Built and merged as PR #218 (b7e74ad, with 9decfdf); closed on the owner's decision of 2026-12-09 (chat). Evidence: the three roster route tests in tests/test_users_routes.py::TestCandidateRoster (one failed before the change with KeyError: 'is_active') and the browser test tests/ux/regression/test_20261208_pipeline_show_retired.py, all passing on main's tree (re-run 2026-12-09; the UX test ran, it did not skip). Not covered: the retire/restore flow beyond the Pipeline board and the detail window was not exercised."
verified_by = [
  "tests/test_users_routes.py::TestCandidateRoster (test_include_retired_returns_them_marked, test_include_retired_leaves_the_candidate_summary_live_only, test_include_retired_costs_no_extra_query; red first at 9e86e2d)",
  "tests/ux/regression/test_20261208_pipeline_show_retired.py::test_show_retired_reveals_a_retired_application_and_it_can_be_restored",
  "PR #218 merge b7e74ad",
]
```

**Observed in code (2026-09-29):**
- **The dialog.** The Retire confirmation in the application detail modal reads "It is hidden
  unless you tick "Show retired". Its iteration history is kept." (`static/app.js:6318`)
- **No checkbox.** The Pipeline panel markup has only a **Refresh** button and a count
  (`templates/index.html:957-973`).
- **Retired rows excluded.** The roster query behind Pipeline returns only
  `Application.is_active == 1` (`blueprints/users.py:314`).
- **Restore is reachable once.** After retiring, the modal re-renders with **Restore**
  (`static/app.js:6306-6312`), but only until the modal is closed. After that, no surface
  lists the application.

The corpus "Show retired" toggle (`static/app.js:5375-5384`) is for experiences, not
applications. The dialog copy was probably carried over from it (inference).

**Docs on `feat/user-docs`** state today's behavior: "retiring hides the application, and you
can only undo it before closing that window". The docs link here.

## Updates

### 2026-12-09 — closed on the owner's decision (chat), on `chore/board-closes`

The toggle merged as PR #218 (`b7e74ad`, with the test fix `9decfdf`). On this tree `python -m pytest tests/test_users_routes.py::TestCandidateRoster -q` gave 8 passed (exit 0), and `python -m pytest tests/ux/regression/test_20261208_pipeline_show_retired.py -q -m ux -rs` gave 1 passed (exit 0; Chromium was present, nothing skipped). **Not covered, stated:** only the Pipeline board and the detail window's existing Restore were exercised; no other surface that lists applications was checked for retired rows.

### 2026-12-08 — the toggle built on `fix/retired-applications-findable` (not merged)

Pipeline now has the "Show retired" checkbox the dialog names. `GET /api/candidates/roster` takes
`?include_retired=1` and marks every row with `is_active`; the board marks retired rows and the
existing Restore button in the detail window does the rest. Evidence: three route tests in
`tests/test_users_routes.py::TestCandidateRoster` (one failed before the change with
`KeyError: 'is_active'`; the query-count one shows no extra query) and a browser test,
`tests/ux/regression/test_20261208_pipeline_show_retired.py`, which retires, reveals and restores.
Dossier: `docs/dev/diagnosis/retired-applications-findable.md`. The user docs are updated.

**Not closed here:** the branch is committed locally and not merged; the full gate had not run on
it when this was written (see `docs/dev/diagnosis/overnight-run-2026-12-08.md`).

### 2026-09-29 — filed on `feat/user-docs` (Epic D D3), found while writing the Pipeline docs
