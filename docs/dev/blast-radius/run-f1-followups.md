# Blast radius — run-f1-followups

> **Branch:** `chore/run-f1-followups`
> **Status:** complete for unit `pipeline72`. A later unit that edits a gated surface adds its own rows.

## Unit pipeline72 (item 72)

---

## Surface

- **`ui_pages/selectors.py`** (gated): one new constant, `Pipeline.ROW_PENDING = ".pipeline-row-pending"`. No existing
  constant is renamed, removed or given another value.
- Not gated, listed because it is a shared response: `GET /api/candidates/roster` (`blueprints/users.py`,
  `candidate_roster`). Each row of `applications[]` gains one key, `pending_proposals`. `candidates[]` is unchanged.
- Not gated: the row built by `_renderPipelineRow` (`static/app.js`) gains one badge, and only when the count is above 0.

---

## Enumeration

Run over the whole tree with `git grep` at `0f7dc092`, before the first product edit:

```text
git grep -lE 'ui_pages(\.selectors)?( |\.)?.*import|import ui_pages' -- '*.py'
    -> 3 scripts, 1 unit test, the browser tier (conftest, a11y, flows, regression), 12 files in ui_pages/ besides selectors.py
git grep -nE '\bPipeline\.[A-Z_]+|import .*\bPipeline\b' -- '*.py'
    -> 3 browser test files and ui_pages/pipeline.py; nothing in scripts/
git grep -nE 'pipeline-row' -- '*.py' '*.js' '*.css' '*.html'
    -> static/app.js (_renderPipelineRow only), static/style.css, ui_pages/selectors.py
git grep -n 'candidates/roster\|candidate_roster' -- '*.py' '*.js' '*.html' '*.mjs' '*.ts*' '*.json' '*.yml'
    -> blueprints/users.py, static/app.js (2 fetches), templates/index.html (2 comments), 5 test files
git grep -n 'pipeline-row-pending\|ROW_PENDING'
    -> item 72's own text only; the names are free
git grep -n 'pending_proposals' -- static
    -> 0 hits
```

The last line contradicts item 72, which says the count is "still visible once a candidate opens the detail modal". The
API returns it there (`blueprints/applications.py`, `get_application`), but nothing in the page has read it since
`3cfb98da`.

---

## Consumers

| # | Site | Decision | Rationale |
|---|---|---|---|
| 1 | `ui_pages/selectors.py` `Pipeline` | update | gains `ROW_PENDING` |
| 2 | `ui_pages/pipeline.py` | no change | reads `PANEL`, `BOARD`, `ROW`; finds a row by its title text, which the badge does not alter |
| 3 | `tests/ux/regression/test_20260707_first_run_flow.py` | no change | reads `ROW_COMPANY`; the badge is a separate element |
| 4 | `tests/ux/regression/test_20260707_recruiter_roster_pipeline.py` | no change | reads `ROW`, `BOARD`, `COUNT`; seeds no proposal, so no badge |
| 5 | `tests/ux/regression/test_20261208_pipeline_show_retired.py` | no change | reads `ROW`, `ROW_RETIRED`, `COUNT`, `SHOW_RETIRED`; seeds no proposal |
| 6 | `tests/ux/regression/test_20261228_pipeline_one_reload_per_action.py` | no change | pins one roster request for each action; the badge adds no request |
| 7 | Every other importer of `ui_pages` (the 3 scripts, `tests/test_wizard_compose_wait_cards.py`, the rest of the browser tier) | no change | none names the `Pipeline` class; an added constant can't reach them |
| 8 | `static/app.js` `refreshPipeline` | update (its row renderer) | reads `applications[]` |
| 9 | `static/app.js` `loadCandidateRoster` | no change | reads `candidates[]` only |
| 10 | `tests/test_users_routes.py` `TestCandidateRoster` | update | asserts selected keys, never a whole row; gains the count's tests; its ceiling of 6 queries still holds |
| 11 | `tests/test_profile_delete.py` | no change | compares the whole body with no profile left, which returns before any query |
| 12 | `web_infra/openapi.py` | no change | the roster route has no response model there |
| 13 | `static/style.css` | update | one rule for the badge |
| 14 | Text that says the route costs two queries: `blueprints/users.py` (module and function docstrings), `static/app.js`, the route test's docstring | update | it becomes three |
| 15 | `docs/user/iterating.md` ("Each card shows ...") | update | names what a card shows |
| 16 | `docs/wiki/pages/recruiter-pipeline-tab.md` | deferred | the close-out's wiki pass |

---

## Deferred

- Row 16, to `closeout`, which owns the run's one wiki pass.
- The detail window still shows no count. Item 72 asks for the row; the wrong sentence in the item is corrected there.

---

## Verification

- A missed reader of the row or the response would fail in rows 3 to 6, 10 or 11; all are run with the change in place.
- `test_avoids_n_plus_1_query_growth` compares the query count for 2 and for 6 candidates, so a count per row fails it.
