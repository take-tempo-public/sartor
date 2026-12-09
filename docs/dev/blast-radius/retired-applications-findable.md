# Blast radius — retired-applications-findable

> **Branch:** `fix/retired-applications-findable`
> **Status:** enumeration complete, written before the edit to the gated file

---

## Surface

- `ui_pages/selectors.py`, class `Pipeline`: **two attributes added** (`SHOW_RETIRED`,
  `ROW_RETIRED`). No existing attribute is renamed, removed or changed.
- Not gated, listed for completeness: the JSON shape of `GET /api/candidates/roster`
  (`blueprints/users.py:candidate_roster`) gains one key per application row, `is_active`, and one
  optional query parameter, `include_retired`.

---

## Enumeration

```
git grep -n "Pipeline\.\(PANEL\|BOARD\|COLUMN\|ROW\|COUNT\|ROW_COMPANY\)" -- '*.py'     -> 9 lines, 3 files
git grep -n "import.*\bPipeline\b" -- '*.py'                                            -> 3 lines, 3 files
git grep -ln "candidates/roster" -- '*.py' '*.js' '*.html'                               -> blueprints/users.py, static/app.js, templates/index.html (comments), tests
git grep -n "candidates/roster" -- static/app.js                                         -> lines 196 (comment), 207, 301
```

---

## Consumers

| Site | Uses | Decision |
|---|---|---|
| `ui_pages/selectors.py` class `Pipeline` | the surface itself | add two attributes |
| `ui_pages/pipeline.py:6-25` | `PANEL`, `BOARD`, `ROW` | unchanged; no edit |
| `tests/ux/regression/test_20260707_recruiter_roster_pipeline.py:24-157` | `ROW`, `BOARD`, `COUNT` | unchanged. Its count assertion is `"2" in count_text`; the new count text is still "2 applications" when nothing is retired |
| `tests/ux/regression/test_20260707_first_run_flow.py:38,219-220` | `ROW_COMPANY` | unchanged |
| `static/app.js:207` (roster picker) | `candidates[]` of the roster response | unchanged: it sends no parameter, and the per-candidate summary stays live-only even when the parameter is sent |
| `static/app.js:301` (`refreshPipeline`) | `applications[]` | edited: sends `include_retired=1` when the box is ticked, reads `is_active` |
| `tests/test_users_routes.py::TestCandidateRoster` | the response shape | existing assertions compare selected keys, not whole rows; three tests added |

---

## Deferred

- `docs/wiki/pages/recruiter-pipeline-tab.md` describes this route; handled in the branch's wiki
  close-out step, not here.
