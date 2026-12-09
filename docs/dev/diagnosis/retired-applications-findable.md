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

## Falsified

- Nothing ruled out.
