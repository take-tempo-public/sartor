# Blast radius — profile-delete

> **Branch:** `feat/profile-delete`
> **Status:** enumeration complete, written before the first edit to either surface (2026-12-11).

---

## Surface

Two shared things change for the profile-delete UI (item 133). Both changes are additions.

1. `ui_pages/selectors.py` (gated): four new constants. `Settings.DELETE_PROFILE_SECTION`,
   `Settings.DELETE_PROFILE_BTN`, `ConfirmModal.REQUIRE_INPUT` and `ConfirmModal.REQUIRE_LABEL`.
   No existing constant is renamed, removed or given a new value.
2. `static/app.js`, the function `cbConfirm(message, options)` (not on the registry: JavaScript is
   outside the computed audit, so this is listed by hand). One new optional option,
   `requireText`, with `requireLabel`. With it, the dialog shows a text field and keeps the confirm
   button disabled until the field holds exactly that text. Without it, the dialog must behave as
   it does on `main`.

The new route and the new Settings section are not shared surfaces; they have no consumer yet.

---

## Enumeration

Run on `feat/profile-delete` at `2091d776`, from the repo root.

- `git grep -n "DELETE_PROFILE\|REQUIRE_INPUT\|cbConfirmRequire\|btnDeleteProfile\|deleteProfileSection"`:
  0 hits. The new names collide with nothing.
- `git grep -l "from ui_pages" -- '*.py'` and the other import forms: 93 files import the package.
  None can be affected by a constant that did not exist before; they are not listed one by one.
- `git grep -c "ConfirmModal\." -- '*.py'`: 3 files use the confirm-dialog selectors
  (`tests/ux/a11y/test_axe_smoke.py` 2, `tests/ux/regression/test_20261014_confirm_overwrite_edits.py` 8,
  `tests/ux/regression/test_20261015_quit_and_unsaved_guard.py` 7).
- `git grep -n "cbConfirmOk\|cbConfirmBody\|cbConfirm(" -- '*.py' '*.html' '*.js'`, leaving out
  `static/app.js`: the dialog's markup in `templates/index.html:1066-1077`, the raw `#cbConfirmOk`
  selector in `tests/ux/regression/test_20260612_corpus_affordance_polish.py:132` and
  `tests/ux/regression/test_20260707_ux_w4_aesthetic.py:93,118`, and the registry itself
  (`ui_pages/selectors.py:175-186`).
- `git grep -c "cbConfirm(" static/app.js`: 15 lines (the definition, a comment and the call sites).
- `scripts/capture_screenshots.py` was searched for `ConfirmModal` and `cbConfirm`: 0 hits.

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `ui_pages/selectors.py:174-187` (`ConfirmModal`) | update | Add `REQUIRE_INPUT` and `REQUIRE_LABEL`. Existing six constants untouched. |
| 2 | `ui_pages/selectors.py:406` (`Settings`) | update | Add `DELETE_PROFILE_SECTION` and `DELETE_PROFILE_BTN`. |
| 3 | The 93 importers of `ui_pages` | no change | They read existing constants, none of which changes. |
| 4 | `static/app.js`, every existing `cbConfirm(` call site | no change | None passes `requireText`, so each takes the unchanged path. The confirm button's `disabled` state is reset every time the dialog opens, so a typed-name dialog cannot leave the next dialog's button disabled. |
| 5 | `templates/index.html:1070-1081` (`#cbConfirmModal`) | no change | The text field is built inside `#cbConfirmBody` by the function, like the paragraphs are, so the markup and its `aria-describedby` stay as they are. |
| 6 | `tests/ux/regression/test_20261014_confirm_overwrite_edits.py`, `test_20261015_quit_and_unsaved_guard.py`, `test_20260612_corpus_affordance_polish.py`, `test_20260707_ux_w4_aesthetic.py` | no change | They drive the dialog without `requireText`. They are the check that the unchanged path is unchanged: all four are run on this branch. |
| 7 | `tests/ux/a11y/test_axe_smoke.py` | no change | It scans the open dialog without a text field. The new field gets a `<label>`, and the new UX test runs the same scan on the dialog with the field. |
| 8 | `scripts/capture_screenshots.py` | no change | It never opens the confirm dialog (0 hits). |

---

## Deferred

Nothing deferred.

---

## Verification

A consumer broken by the `cbConfirm` change would show as a confirm button that stays disabled or
a focus trap that skips a control. The four test files in row 6 click that button after other
dialogs have opened, and the new test opens a typed-name dialog, cancels it, then confirms an
ordinary dialog in the same page, which is the case that fails if the reset in row 4 is missing.
