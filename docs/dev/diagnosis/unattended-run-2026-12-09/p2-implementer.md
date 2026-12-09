# P2 implementer report: `fix/seed-import-unknown-keys` (item 192)

Branch cut from P1's tip `a9f989c`. Nothing pushed, merged or closed. Item 192 stays `watching`.

## Commits

| Commit | What |
|---|---|
| `fb25024` | diagnosis dossier `docs/dev/diagnosis/seed-import-unknown-keys.md`: `## Observed` (direct import into a throwaway in-memory database), consumer and committed-seed enumeration |
| `71b7e5a` | red tests (`tests/test_seed_import.py::TestUnknownEducationKeys`), red output added to the dossier |
| `dfcfba0` | the fix: `evals/seed_import.py`, the seed rename, `tests/test_golden_set.py` control arm, `evals/golden_set.py` docstring |
| docs commit (this report's own commit) | dossier "The fix" section, `CHANGELOG.md`, item 192 update, this report |

## Observation (before any edit)

Import of the committed role-summary-drafting seed into an in-memory database, exit 0:
`row: {'degree': 'BS', 'field': None, 'institution': 'University of Illinois'}`. The seed's
education keys were `area`, `degree`, `display_order`, `end_date`, `id`, `institution`, `is_active`,
`start_date`, `study_type`.

## Key table (133 committed seed files: 132 golden-v1, 1 synthetic; scratch script, exit 0)

Keys used by a committed seed but not read by the importer, per entity kind:

| Entity | Count | Unread keys |
|---|---|---|
| candidate, experience, title, experience summary item, bullet, summary item, certification, tag, tag link | various (tag and tag link: 0) | none |
| education | 133 | `area`, `study_type` (synthetic seed only) |
| skill | 1158 | `display_order`, `is_active`, `is_pending_review`, `source`, `tag_links` (synthetic seed only) |

Top level: `generator` and `exported_at` are exporter metadata, never read, legitimate. No golden
seed has an unread key for any entity. Only the one synthetic seed does.

## Scope decision: education only

Refusing unknown keys for every entity would refuse the synthetic seed's skills. Those five keys
are real `Skill` columns (`db/models.py:523-575`) that the exporter's `_skill_row`
(`scripts/export_corpus_seed.py:243-250`) does not write and the importer
(`evals/seed_import.py:261-271`) does not read: a pending or inactive skill round-trips as an
active one. That is a separate skill-lifecycle defect, not a typo in a fixture, and not fixed here.
The other entities are clean in all 133 files, so the check can widen once skills are decided.
The allowed set (`EDUCATION_SEED_KEYS`) is hand-maintained beside the importer's reads (deriving it
would refactor the import loop); a test pins it equal to the exporter's `_education_row` keys.

## Key mapping applied in the seed

`area: "Computer Science"` renamed `field`. `study_type: null` removed. Decided from the values,
not the names: the product maps `degree -> area` and `field -> studyType`
(`corpus_to_json_resume.py:944-950`), the reverse of JSON Resume, so a name-based rename would have
put "Computer Science" in `degree`; the row's `degree` already held "BS". `study_type` was `null`
and `Education` has no such column, so nothing is lost. Not verified: who wrote the file or what
`study_type` was meant to hold.

## Red and green

Red, new tests (committed afterwards as `71b7e5a`) against the unfixed importer, tree `fb25024` plus the test file (`pytest tests/test_seed_import.py -q -k UnknownEducationKeys`), exit 1:

```text
Failed: DID NOT RAISE ValueError  (validate / import / load_seed: three tests)
AssertionError: assert [('BS', None)] == [('BS', 'Computer Science')]
4 failed, 16 deselected
```

Green, after the fix (`tests/test_seed_import.py tests/test_golden_set.py`), exit 0: 267 passed.

## Step E confirmations (scratch script, no model call, no real database)

- `evals/corpus_drafting_probe.py:_load_fixture("role-summary-drafting")` loads the renamed seed
  (education shows `field: 'Computer Science'`); the seed imports to `[('BS', 'Computer Science')]`.
- All 133 committed seeds pass `load_seed`: 133 validated, 0 refused.
- Exporter round trip: `tests/test_export_corpus_seed.py` 9 passed, exit 0;
  `tests/test_seed_import.py::TestRoundTrip` (export, import, export, compared) passes. Not run:
  the exporter CLI against a real database (personal data).

## Checks (each by its own exit code, no pipe)

| Check | Exit |
|---|---|
| `python -m ruff check .` | 0 |
| `python -m ruff format --check .` | 0 (456 files already formatted) |
| `python -m mypy .` | 0 (472 source files) |
| `pytest` on `test_golden_set`, `test_eval_runner`, `test_annotation`, `test_bootstrap`, `test_build_context_db`, `test_call_kind_telemetry`, `test_data_root`, `test_draft_experience_summaries`, `test_eval_golden_runner`, `test_export_corpus_seed`, `test_hardening`, `test_seed_import`, `test_ux_stub_coverage` | 0 (782 passed) |
| `python -m scripts.work_items check` | 0 (also confirms the board matches) |

The full gate was not run (per brief). No hook blocked any edit; `evals/seed_import.py` is not on the
blast-radius registry, so no separate blast-radius dossier was written; the enumeration lives in the
diagnosis dossier.

## One consumer changed on purpose

`tests/test_golden_set.py::TestSeed::test_a_key_the_importer_does_not_read_would_be_caught` set
`area` on a golden-built seed and asserted the round trip differs. With the refusal in place the
import raises, so the control arm now asserts `ValueError` naming `area`. `evals/golden_set.py`'s
module docstring was adjusted to say so. No file under `evals/golden/` changed.

## Left out, and why

- Skills (and every entity but education): see the scope decision. The skill-lifecycle gap needs its
  own item; I did not file one (not in the brief), and name it here for the orchestrator.
- The two gitignored local seeds under `evals/fixtures/real/`: personal data, not read. Not
  verified whether they carry only exporter keys; they are exporter output, so that is expected.
- No `PROMPT_VERSION` bump, no prompt or model change, no paid call, no `.api_key`.
- Item 192 not closed; status unchanged.

## Fix round 1

Reviewer's five points plus the skills sentence. Each claim was checked before acting; all were correct.

1. **Drift test did not prove the importer reads each allowed key. Confirmed.** Before this round
   the set was compared only with the exporter's keys. Added
   `tests/test_seed_import.py::TestUnknownEducationKeys::test_every_allowed_key_lands_on_the_row_with_a_non_default_value`:
   an education with a distinct non-default value in every allowed key, imported, exported back,
   compared key by key (it also asserts the sent keys equal `EDUCATION_SEED_KEYS`). Mutation check,
   not committed: scratch copies of `evals/seed_import.py` (in the session scratchpad, loaded over
   `evals.seed_import` by a pytest plugin) with one education read removed, running
   `tests/test_seed_import.py`:

   | Mutant | Result |
   |---|---|
   | no `notes` read | exit 1, 1 failed (the new test: `the importer did not read education key 'notes'`), 22 passed |
   | no `display_order` read | exit 1, 1 failed (the new test: `assert 0 == 7`), 22 passed |
   | no `field` read | exit 1, existing round-trip tests also fail |

   So the new test catches the mutation the reviewer reported, and before it nothing did. The
   dossier sentence "the round trip proves every exported key is read" was replaced with what was
   proven before and what is proven now.
2. **Control arm lost. Confirmed.** Kept the refusal assertion; added
   `tests/test_golden_set.py::TestSeed::test_the_round_trip_comparison_still_notices_a_dropped_key`.
   It uses a skill `source` key (ignored by importer and exporter), with the drive steps as
   `control(...)` from `tests/_controls.py` (an untouched seed must round-trip unchanged; the only
   change is the one extra key), then a plain `assert` that the comparison differs. It is not an
   `xfail`, so `tests/test_xfail_controls_gate.py` (run, passes) has no marker to check; the
   convention is followed anyway. Fragility stated in the test: if a later branch makes the importer
   read skill `source`, the arm fails and needs another still-ignored key.
3. **`candidate_id` refused. Confirmed, kept as a stated decision.** The importer sets
   `candidate_id=candidate.id` itself (`evals/seed_import.py:277`) and never reads it from the seed. The
   message already lists the allowed keys; added
   `test_the_refusal_lists_the_allowed_keys_and_candidate_id_is_not_one` to pin both, and wrote the
   decision into the dossier. No code change.
4. **Non-list `educations` / non-dict entries. Nothing else refuses them.** Observed: `validate_seed`
   accepts all six odd shapes; `import_seed` raises a raw `TypeError` (loud, nothing dropped
   silently). Not widened; recorded under "Declared limit" in the dossier and in the item 192 update.
5. **Red-run label. Confirmed wrong.** Now says the tests, committed afterwards as `71b7e5a`, ran
   against the unfixed importer on tree `fb25024` plus the test file. The same correction is made in the
   Red and green section above.

Also added to the item 192 update: the skills keys, marked not addressed and not filed.

Checks after this round, each by its own exit code: `ruff check .` 0; `ruff format --check .` 0;
`mypy .` 0; `pytest` on `test_seed_import`, `test_golden_set`, `test_eval_runner`,
`test_xfail_controls_gate`, `test_export_corpus_seed`, `test_eval_golden_runner`, `test_bootstrap`: 0
(446 passed); `work_items check` 0.
