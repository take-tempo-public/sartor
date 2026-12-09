# Diagnosis — a retired application cannot be found again

> **Status:** root cause PROVEN for the server half (a failing test); the page half is read from the markup
> **Branch:** `fix/retired-applications-findable`

---

## Symptom

Retiring an application shows "It is hidden unless you tick "Show retired"". Pipeline has no such
checkbox. Once the detail window is closed, no screen lists the application, so it cannot be restored.

---

## Observed

- The dialog text, at `static/app.js:6627` on this branch's base:
  `'It is hidden unless you tick "Show retired". Its iteration history is kept.'`
- The Pipeline panel's controls are one Refresh button and a count, `templates/index.html:1014-1017`.
  `git grep -n "Show retired" -- templates/index.html` returns one line, `templates/index.html:792`,
  which is the corpus checkbox (`id="corpusShowRetired"`).
- Pipeline loads from `fetch('/api/candidates/roster')` with no parameter, `static/app.js:301`.
- The roster query filters `Application.is_active == 1` unconditionally,
  `blueprints/users.py:343-348`, and the route reads no query parameter.
- `tests/test_users_routes.py::TestCandidateRoster::test_include_retired_returns_them_marked`, run as
  `PYTHONUTF8=1 python -m pytest tests/test_users_routes.py -q -p no:cacheprovider`:
  `1 failed, 12 passed in 4.90s`, failing with `KeyError: 'is_active'`. The rows carry no flag that
  would let the page mark a retired application, and `?include_retired=1` is ignored.
- Restore already exists for an application whose detail window is open:
  `static/app.js:6612-6622` renders a Restore button when `app.is_active === false` and refreshes
  Pipeline afterwards.

---

## Inferred

- The dialog sentence was copied from the corpus retire dialogs (`static/app.js:5492`,
  `static/app.js:5590`), where the checkbox exists. Not checked against git history.
- A retired application opened from Pipeline will show Restore, because the detail window fetches the
  application by id. Read from the code; to be shown by the browser test on this branch.

---

## What the fix did

- `blueprints/users.py:candidate_roster` reads `include_retired`, drops the `is_active` filter when it
  is set, and adds `is_active` to every application row. The per-candidate summary is computed from
  live rows only in both modes.
- `templates/index.html` gains `#pipelineShowRetired`; `static/app.js` gains `_pipelineShowRetired`
  and `togglePipelineRetired`, sends the parameter, marks retired rows and reports them in the count.
- After the change: `tests/test_users_routes.py` with `tests/test_route_containment_gate.py` reads
  `19 passed in 10.01s`; the new browser test with the existing Pipeline browser tests reads
  `4 passed in 12.95s`, no `RERUN` line.
- The inference above is now observed: the browser test opens a retired card and clicks Restore.
- The browser test was written with the fix, so it was never seen failing. The route test was.

---

## Falsified

- Nothing ruled out.
