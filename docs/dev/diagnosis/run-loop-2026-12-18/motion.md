# Run loop-2026-12-18, unit motion

Branch `chore/run-loop-2026-12-18`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-18.md`.

## Red first (observed before any production edit, HEAD `ee31cb80`)

`python -m pytest tests/test_reduced_motion_scroll_sites.py tests/ux/regression/test_20261217_reduced_motion_scrolls.py -m "ux or not ux" -p no:randomly -q`: 3 failed.

```
E   AssertionError: under prefers-reduced-motion: reduce the wizard's scrollIntoView passed behavior='smooth': {'panel_top': 400, 'y_same_task': 0, 'behavior': 'smooth'}
E     static/app.js:709: window.scrollTo({ top: 0, behavior: 'smooth' });
E     static/app.js:3470: if (iterArea) iterArea.scrollIntoView({ behavior: 'smooth', block: 'start' });
E     static/app.js:6755: if (card) card.scrollIntoView({ behavior: 'smooth', block: 'start' });
E     static/app.js:6762: card.scrollIntoView({ behavior: 'smooth', block: 'start' });
E     static/app.js:7876: active.scrollIntoView({ behavior: 'smooth', block: 'start' });
```

The UX test's control arm (`reduced_motion="no-preference"`) passed in that run: `'smooth'` passed and the page
not yet at the panel's top in the same task, so the browser does animate and the reduced arm can tell.

**A fifth site the brief did not list:** `static/app.js:709`, `goHome()`'s `window.scrollTo({ top: 0, behavior:
'smooth' })`. The brief's four came from a `scrollIntoView` grep; the source check reads every `behavior: 'smooth'`.
Same defect, same helper: fixed with the other four (the brief's step 3 asks for one helper at all sites).

## Done

- **Item 237** filed and closed (`decision_owner = "agent"`), `verified_by` the three tests below.
- **Fix:** `_scrollBehavior()` in `static/app.js` (beside the item-62 scroll wrappers, which are untouched) returns
  `'auto'` when `matchMedia('(prefers-reduced-motion: reduce)')` matches, else `'smooth'`, read per call; used at all
  five sites (`goHome`, iteration interview, two in `scrollToFirstPending`, `_wizardRender`).
- **Tests:** `tests/ux/regression/test_20261217_reduced_motion_scrolls.py` (wizard site in a browser: the `behavior`
  passed and the position in the same task, with a `no-preference` control arm on the same page) and
  `tests/test_reduced_motion_scroll_sites.py` (no literal smooth behavior left in `static/app.js`; the helper used
  five times). The source check runs in the fast gate; the UX test does not.

## After the fix

- The UX test alone, 5 runs: `1 passed` each (6.4 s, 40.7 s, 7.6 s, 7.7 s, 9.0 s). The 40.7 s run's summary line
  names no rerun; why it took longer was not looked into.
- Both new files together: `3 passed in 8.06s`.
- The new file with its scroll neighbours, once (`test_20260708_busy_states_and_chip.py`,
  `test_20260611_wizard_flow_polish.py`, the new file; `-m ux -rR`): `23 passed in 71.98s`, no rerun.
- `python -m ruff check` / `format` on the new tests clean; `python -m mypy .`: "Success: no issues found in 505
  source files"; `python -m scripts.work_items check`: OK (237 files). `board --write`: **Open 20 / 10 ceiling --
  OVER** (237 was filed and closed in this unit, so it does not change Open).

## Not seen

- The iteration-interview, Corpus and `goHome` sites in a browser under reduced motion (the source check covers them).
- The full UX tier; any CI run. The fast gate's lines are in this unit's card, not here (orientation §4 step 1).
