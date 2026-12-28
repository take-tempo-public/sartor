# Run d1-correctness, unit lock68

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.
Item 68; the owner's pick `a1-68`, "Reason code from the server". No paid call; no prompt template, schema, golden
cell, rubric or guard changed.

## The item's evidence, re-checked at `f580da13`

Still true. `static/app.js` `_wizardLockReason(5)` has one text for an unapproved composition, "Save your composition
in Compose (step 3) first", and `hardening.frozen_composition_doc` answers `None` for an empty `career_corpus`
whatever Compose saved. Such a run can be reached: neither analyze route in `blueprints/analysis.py` refuses a profile
with no active role.

## Consumers, listed before the edit

By `git grep` over the whole tree for `frozen_composition_doc`, `has_frozen_composition`, `_read_freeze_state`,
`_compositionFrozen`, `_compositionStale`, `composition_stale`, `resume_state`, `_postComposition`,
`_applyCompositionState`, `_wizardLockReason`, the literal key `"frozen"`, `/composition`, `/api/analyze` and
`finalData`. None of the files edited is on the gated-surface list, so there is no dossier.

What is added: a new key, `composition_lock_reason`, beside the existing booleans. Nothing is renamed or removed, and
`frozen_composition_doc` keeps its return for every caller.

| Site | Decision |
|---|---|
| `hardening.frozen_composition_doc` | no edit; a new function beside it calls it first, so the two cannot disagree |
| `blueprints/applications.py` `_pre_generate_hydration` (the detail answer's `resume_state`) | add the key |
| `blueprints/applications.py` `POST …/composition` | add the key, on every save, computed inside the lock like `stale` |
| `blueprints/applications.py` `GET …/composition` (`_read_freeze_state`) | add the key. A widening of the brief: it carries the same booleans, and Compose reads it on every open |
| `blueprints/analysis.py`, `/api/analyze` and `/api/analyze/stream` | add the key. A widening of the brief: these are the answers the page holds between the analysis and the first Compose visit, and without the key the lock is wrong in exactly the item's case until then |
| `POST …/composition/touch`, and the 409 `composition_stale` of the generate routes | no edit; both arise only when a frozen document exists, so there is no reason to give |
| `blueprints/generation.py` `_frozen_composition`, `evals/runner.py` | no edit; they use the document, not the reason |
| `static/app.js` `_applyCompositionState` (GET, POST, touch, the 409) | takes the key when it is present; an answer without it leaves the last reason |
| `static/app.js` `_resetRunState`, the analyze handler, the resume path | set or reset it where `_compositionFrozen` is set |
| `static/app.js` `_wizardLockReason` | the text per cause; `_wizardReachable` is not touched, so what is locked does not change |
| `static/app.js`, the summary-pin POST | no edit; it ignores the body and reloads Compose |
| `scripts/capture_stall_probe.py` | no edit; it records `_wizardLockReason(5)` as text |
| `ui_pages/` | no reader (no hit) |
| `web_infra/openapi.py` `ApplicationDetail.resume_state` | no edit; a permissive `dict`. The other three answers are not modelled there |
| Tests that read these answers | `test_application_routes.py`, `test_composition_summary.py`, `test_composition_staleness.py`, `test_composition_single_context_read.py`, `test_frozen_composition_staleness.py` (keeps booleans only, so a string key does not reach its projection), `test_confirm_overwrite_edits.py`, `test_regenerate_*.py`, `test_run_row_letter_edit.py`, `test_app_corpus_backed.py`, and in `tests/ux/regression/` the rail, compose-edit-after-freeze and profile-switch files. None pins an exact key set. The profile-switch file lists the state a switch must clear, so the new flag joins it |
| `docs/user/walkthrough.md` | no edit; it describes the stale lock only |
| `docs/wiki/pages/frontend-wizard.md`, `context-set-contract.md`, `route-surface.md` | for `closeout`'s wiki pass |

## What it does now

`hardening.composition_lock_reason` returns `None` when `frozen_composition_doc` has a document, `"empty_corpus"` when the
analysis ran with no active role, and `"not_approved"` otherwise. When both causes hold, `empty_corpus` wins, because no
save in Compose helps until it is fixed. For `empty_corpus` the page says:

> This analysis found no active roles in your career corpus. Add or restore a role in the Career corpus tab, then run
> ANALYZE again (step 1).

The other two texts (not approved, changed since the approval) are as they were. A context file that cannot be read gives
no reason, since nothing is known about the corpus then, and the page falls back to the Compose text. What is locked did
not change; only the text did.

## Red first, then the fix

`tests/test_composition_lock_reason.py`, without the change: 16 failed, each with

```text
E   KeyError: 'composition_lock_reason'
```

The browser test `test_step5_lock_names_the_career_corpus_when_the_analysis_found_no_role`, without the change:

```text
E   AssertionError: ('after the analysis', {'reachable': False, 'disabled': True, 'title': 'Save your composition in Compose (step 3) first
```

The two profile-switch tests failed with `assert ['_compositionLockReason'] == []`. With the change all pass. The browser
test reads the lock after the analysis, after Save and continue, and on a resumed application. The rail file's existing
test now also checks that a profile with roles is not sent to the Career corpus tab.

The neighbouring files in the consumer table: 241 passed, the 16 new ones included. `ruff` and `mypy .` are clean.
The whole rail file then ran 20 times with reruns off, as two lanes of 10 side by side: 20 of 20 passed, 5 tests each. Five
more browser files that read these answers, and the profile-switch file, passed: 13 tests.

## Stops and refusals

- `block-long-bash-command` refused one Bash command that wrote the tests from a heredoc. The way through its message
  names was used: the Write tool.
- The item-87 witness pause on the first write, re-run as its message says.
- The first fast gate, on `66c775ee`, failed at `tests/test_ux_toast_wait_gate.py::test_toast_sites_equal_the_allowlist`
  (6371 passed): the new browser test waited on the shared toast, which any save can overwrite (item 155). The wait was
  removed, not allowlisted. The toast and the button's title come from one function, `_wizardLockReason`, and the title is
  what the test checks. The 20 runs above were repeated on the changed file.
- The first green run of the new browser test timed out in the test's own wait: with no role to show, Compose ends on
  "No corpus experiences to rank" and never sets the marker `WizardComposePage.open()` waits for. The test now waits for
  that text. No product code was changed for it.

## Not seen

- A legacy application saved before the corpus existed. Its context has no `career_corpus` either, so it gets the
  `empty_corpus` text; adding a role and analyzing again is right for it too, but "found no active roles" is loose there.
- A blank approval on a profile whose roles were all retired after the analysis. It gets `not_approved` and the Compose
  text, as the item asks (its cause 1).
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
