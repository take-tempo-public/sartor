# Blast radius — run-d1-correctness

> **Branch:** `chore/run-d1-correctness`
> **Status:** complete for units `profiles` and `tests`, the two that edited a gated surface so far

---

## Surface

`ui_pages/selectors.py`, class `UserPicker`: one new constant, `RESERVED_NOTE = "#reservedProfileNote"`. No existing
constant changes.

`scripts/wiki_relevance.py` (unit `tests`): one new entry in `IRRELEVANT_FILES`, `docs/dev/real-fixtures.md`. No function and
no existing entry changes.

---

## Enumeration

Run on 2026-12-28 at `c6ca3d66`:

- `git grep -n 'RESERVED_NOTE\|reservedProfileNote'`: 0 hits outside this unit's new test file, so the name is free.
- `git grep -l 'UserPicker\b' -- '*.py'`: 18 files: `ui_pages/base.py`, `ui_pages/selectors.py`,
  `ui_pages/user_picker.py`, `scripts/bench_corpus_scale.py`, `scripts/capture_screenshots.py`,
  `tests/ux/a11y/test_axe_smoke.py` and 12 files under `tests/ux/regression/`.

Unit `tests`, at `f01149e4`:

- `git grep -nE "wiki_relevance|is_wiki_relevant|IRRELEVANT_FILES"`, records left out: imported by
  `scripts/wiki_freshness.py` and two test files; the rest is prose.
- `git grep -ln "real-fixtures.md"`: 8 files, none under `docs/wiki/`, so no wiki page cites the guide.

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `ui_pages/selectors.py`, `UserPicker` | update | the new constant |
| 2 | `tests/ux/regression/test_20261228_reserved_profile_flag.py` | new | the only reader of the new constant |
| 3 | the other 17 files that name `UserPicker` | no change | each reads constants that keep their value; an added one can't reach them |
| 4 | readers of the option elements that `UserPicker.SELECT` finds | no change | all read `value`, which stays the stored name; only the text of a marked option changes |
| 5 | `scripts/wiki_relevance.py`, `IRRELEVANT_FILES` | update | the new guide is a runbook, like the four beside it; the audit test refuses an unclassified file |
| 6 | `scripts/wiki_freshness.py:177`, `:507` | no change | a later edit to the guide no longer counts toward drift, which is the point; the harness (`evals/`) still counts |
| 7 | `tests/test_wiki_relevance_classification.py` | no change | it derives the list, and fails without the entry |
| 8 | `tests/test_hook_witnesses.py:66` | no change | asserts on `analyzer.py` only |
| 9 | `scripts/enforcement/blast_radius.py`, the prose in `docs/` and `.claude/workflows/n1-baseline.mjs` | no change | they name the file, not its entries |

---

## Deferred

Nothing deferred.

---

## Verification

`python -m mypy .` in the gate checks every attribute read on the class. The browser files that use the picker are run
with this change; the entry names them.
