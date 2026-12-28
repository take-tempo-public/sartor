# Blast radius — run-d1-correctness

> **Branch:** `chore/run-d1-correctness`
> **Status:** complete for unit `profiles`, the first unit of this run to edit a gated surface

---

## Surface

`ui_pages/selectors.py`, class `UserPicker`: one new constant, `RESERVED_NOTE = "#reservedProfileNote"`. No existing
constant changes.

---

## Enumeration

Run on 2026-12-28 at `c6ca3d66`:

- `git grep -n 'RESERVED_NOTE\|reservedProfileNote'`: 0 hits outside this unit's new test file, so the name is free.
- `git grep -l 'UserPicker\b' -- '*.py'`: 18 files: `ui_pages/base.py`, `ui_pages/selectors.py`,
  `ui_pages/user_picker.py`, `scripts/bench_corpus_scale.py`, `scripts/capture_screenshots.py`,
  `tests/ux/a11y/test_axe_smoke.py` and 12 files under `tests/ux/regression/`.

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `ui_pages/selectors.py`, `UserPicker` | update | the new constant |
| 2 | `tests/ux/regression/test_20261228_reserved_profile_flag.py` | new | the only reader of the new constant |
| 3 | the other 17 files that name `UserPicker` | no change | each reads constants that keep their value; an added one can't reach them |
| 4 | readers of the option elements that `UserPicker.SELECT` finds | no change | all read `value`, which stays the stored name; only the text of a marked option changes |

---

## Deferred

Nothing deferred.

---

## Verification

`python -m mypy .` in the gate checks every attribute read on the class. The browser files that use the picker are run
with this change; the entry names them.
