# Diagnosis — the seed importer silently drops an education key it does not read

> **Status:** the drop is OBSERVED directly (import into a throwaway in-memory database, see
> `## Observed`); the fix design below is a decision, not a finding.
> **Branch:** `fix/seed-import-unknown-keys`
> **Work item:** 192 (status `watching`; this branch does not close it)

---

## Symptom

`evals/fixtures/synthetic/corpus/role-summary-drafting/seed.json` has education keys `area` and
`study_type`. The importer reads `field`. Importing the seed loads without complaint and leaves
`Education.field` empty, so the discipline ("Computer Science") never reaches the corpus-mode context.

---

## Observed

- The committed seed's education carries `area: "Computer Science"`, `degree: "BS"`,
  `study_type: null`: `evals/fixtures/synthetic/corpus/role-summary-drafting/seed.json:203-215`.
- The importer reads `field`, not `area`/`study_type`: `evals/seed_import.py:273-287` (the
  `Education(...)` constructor reads `institution`, `degree`, `field`, `start_date`, `end_date`,
  `display_order`, `is_active`, `notes`). The exporter writes `field`:
  `scripts/export_corpus_seed.py:253-264` (`_education_row`).
- `validate_seed` checks the schema version and the nine top-level keys only:
  `evals/seed_import.py:57-75`. It never looks inside an entity.
- Direct import into a throwaway in-memory database (scratch script `observe_edu.py` in the session
  scratchpad, not in the repo; no real database touched), exit 0:

```text
$ PYTHONUTF8=1 python observe_edu.py
seed education keys: ['area', 'degree', 'display_order', 'end_date', 'id', 'institution', 'is_active', 'start_date', 'study_type']
row: {'degree': 'BS', 'field': None, 'institution': 'University of Illinois'}
EXIT=0
```

- `Education` has no `area` or `study_type` column, only `institution`, `degree`, `field`,
  `start_date`, `end_date`, `display_order`, `is_active`, `notes`: `db/models.py:612-628`.
- The product's own JSON-Resume mapping is the REVERSE of the JSON Resume convention
  (`degree -> area`, `field -> studyType`): `corpus_to_json_resume.py:919-926` and
  `corpus_to_json_resume.py:944-950`. So the seed's key NAMES `area` / `study_type` do not map to
  the `Education` columns by name; only the VALUES can say which column each belongs in.

### Enumeration (written before the first production edit; charter C-10)

**Callers of the validator and importer** (grep over the whole tree, `docs/wiki/**` excluded,
pattern `validate_seed|import_seed|seeded_session|load_seed`):

| Name | Callers |
|---|---|
| `validate_seed` | `evals/seed_import.py:81` (`load_seed`), `:122` (`import_seed`); `tests/test_seed_import.py:379,395,399`; a comment only at `evals/annotation.py:170` |
| `import_seed` | `evals/seed_import.py:326` (`seeded_session`); `tests/test_seed_import.py:408` |
| `load_seed` | `blueprints/diagnostics.py:1099,1286`; `evals/bootstrap.py:576`; `evals/corpus_drafting_probe.py:92`; `evals/runner.py:939,1774,2786`; `evals/seed_import.py:320`; `tests/test_seed_import.py:420,427`; `tests/test_eval_runner.py:1807` |
| `seeded_session` | `blueprints/diagnostics.py:586`; `evals/bootstrap.py:613`; `evals/corpus_drafting_probe.py:149`; `evals/runner.py:1829,1849`; `tests/test_bootstrap.py:472,503,521,557,598`; `tests/test_eval_golden_runner.py:245-275`; `tests/test_eval_runner.py:907,979,1808`; `tests/test_golden_set.py:1178,1438,1463`; `tests/test_seed_import.py` (many) |

One consumer is affected in a way the change must handle on purpose:
`tests/test_golden_set.py:1456` (`test_a_key_the_importer_does_not_read_would_be_caught`) sets
`area` on a golden-built seed and asserts the round trip DIFFERS. Once `import_seed` refuses the key,
that import raises instead of returning a differing round trip, so the test's control arm must assert
the refusal. No file under `evals/golden/` changes.

**Committed seed files** (`git ls-files '*.json'`, every file with a `seed_schema_version` key):
133 files: 132 under `evals/golden/golden-v1/fixtures/*/seed.json` and the one synthetic seed.
`tests/**` holds no seed JSON file (seeds there are built in code by `export_seed` or by hand:
`tests/test_annotation_routes.py:791`, `tests/test_seed_import.py:388`). Keys each entity kind uses
versus the keys the importer reads (scratch script `enum_keys.py`, session scratchpad, exit 0; the
importer's read set transcribed from `evals/seed_import.py:124-301`):

```text
committed seed files: 133
kind                            n  used-not-read (excluding exporter metadata)
top                           133  []
candidate                     133  []
tag                             0  []
experience                    295  []
title                         295  []
tag_link                        0  []
experience_summary_item       585  []
bullet                       1249  []
summary_item                  265  []
skill                        1158  ['display_order', 'is_active', 'is_pending_review', 'source', 'tag_links']
education                     133  ['area', 'study_type']
certification                 155  []

files with a key the importer does not read:
  evals/fixtures/synthetic/corpus/role-summary-drafting/seed.json [('education', 'area'), ('education', 'study_type'), ('skill', 'display_order'), ('skill', 'is_active'), ('skill', 'is_pending_review'), ('skill', 'source'), ('skill', 'tag_links')]
```

So: no golden seed has an unread key for any entity. The one synthetic seed has unread keys in two
entities: the education keys this item is about, and five keys on its skills. `generator` and
`exported_at` (top level) are exporter metadata the importer never reads; they are excluded above and
are legitimate.

- The skill keys are a separate defect, not drift in a hand-written file: the `Skill` model has
  `display_order`, `is_active`, `is_pending_review`, `source` and `tag_links` (`db/models.py:523-575`),
  the exporter's `_skill_row` writes only `id`, `name`, `category`, `proficiency`, `years`
  (`scripts/export_corpus_seed.py:243-250`), and the importer reads only those five
  (`evals/seed_import.py:261-271`). A pending or inactive skill therefore round-trips as an active
  one. That is a skill-lifecycle gap in the exporter and importer together; it is NOT fixed here.

---

## Falsified

- Nothing falsified. The one alternative considered for the mapping, "`study_type` holds the degree
  and `area` the field because that is the JSON Resume naming", is not a hypothesis about the defect;
  see `## Inferred` for why the names cannot be used to decide it.

---

## Inferred

- Mapping for the rename (a decision from the values, not an observation of intent): `area:
  "Computer Science"` is a discipline, so it belongs in `field`; the row's `degree` is already
  `"BS"`. `study_type` is `null` in the only seed that has it, so no value is lost by removing the
  key, and `Education` has no column for it. The names cannot decide it: the product maps
  `degree -> area` and `field -> studyType` (see `## Observed`), so a name-based rename would put
  "Computer Science" in `degree`. What I did not verify: who wrote the file or what `study_type` was
  meant to hold.
- Scope of the new check: education only, not every entity. Reason: refusing unknown keys on every
  entity would reject the synthetic seed's skills (five unread keys), and those keys are real model
  columns the importer and exporter both ignore, so "fixing" them in the seed would hide a real gap,
  and "fixing" them in the importer is a feature change outside this item. The other entities
  (experience, title, bullet, summary item, experience summary item, certification, candidate) have
  no unread key in any committed seed, so a later branch can widen the check once skills are decided.
  Not verified: the two gitignored local seeds under `evals/fixtures/real/` (personal data; not read).
  Both are exporter output, so they should carry only exporter keys, but that is an expectation,
  not an observation.

---

## Falsification

The test that must fail on HEAD: importing or validating a seed whose education uses `area` /
`study_type` must raise an error naming those keys; and importing the committed
role-summary-drafting seed must leave `Education.field == "Computer Science"`.

- Fails on HEAD (as observed above for the second half): the hypothesis that the importer drops the
  key silently is confirmed; the fix may be built.
- If it passed on HEAD, the defect would not exist and the branch would stop.

Observed with the new tests (committed afterwards as `71b7e5a`) run against the unfixed importer, the
tree being `fb25024` plus that test file, `python -m pytest tests/test_seed_import.py -q -k
UnknownEducationKeys`, exit 1, four failed:

```text
E   Failed: DID NOT RAISE ValueError            (test_validate_names_every_unknown_education_key)
E   Failed: DID NOT RAISE ValueError            (test_import_refuses_before_inserting_anything)
E   Failed: DID NOT RAISE ValueError            (test_load_seed_refuses_a_file_carrying_them)
E   AssertionError: assert [('BS', None)] == [('BS', 'Computer Science')]   (test_the_committed_corpus_seed_keeps_its_education_discipline)
================ 4 failed, 16 deselected in 4.39s ================
```

---

## The fix

- `evals/seed_import.py`: a new `EDUCATION_SEED_KEYS` set (the keys the importer's education loop
  reads and the exporter writes) and a check in `validate_seed` that raises `ValueError` naming any
  other key found in `seed["educations"]`. `import_seed` and `load_seed` both call `validate_seed`,
  so every caller listed under `## Observed` gets the check.
- **Education only**, for the reason in `## Inferred`: all 133 committed seeds pass for every entity
  except the synthetic seed's skills, which carry five unread keys that are real `Skill` columns.
- The set is hand-maintained beside the importer's reads, not derived from them (deriving it would
  mean re-plumbing every `ed.get(...)` call, a refactor beyond this item). The cost is possible
  drift. What was proven in the first version of this fix: the set equals the exporter's
  `_education_row` keys (`test_the_known_keys_are_exactly_what_the_exporter_writes`), and the
  export-import-export round trip passes. That did NOT prove the importer reads every allowed key:
  every fixture holds the importer's own default for `notes` (`None`) and `display_order` (`0`), so a
  reviewer removed the `notes` read from a scratch copy of the importer and no test failed. What is
  proven now (fix round 1): `test_every_allowed_key_lands_on_the_row_with_a_non_default_value` imports
  an education with a distinct non-default value in EVERY allowed key and asserts each comes back
  key by key, and it also asserts the sent keys equal `EDUCATION_SEED_KEYS` so a new allowed key cannot
  be added without a value. Run against scratch copies of the importer with one read removed
  (`notes`, `display_order`, `field`) it failed each time (see the report). Still not proven: that
  the importer reads no key OUTSIDE the set (a new `ed.get("x")` without an allowed-set entry would
  make a seed using `x` refuse, which is loud, not silent).
- `evals/fixtures/synthetic/corpus/role-summary-drafting/seed.json`: `area` renamed `field`
  (value "Computer Science"); `study_type` (`null`) removed. Mapping reason in `## Inferred`.
- `tests/test_golden_set.py::TestSeed::test_a_key_the_importer_does_not_read_would_be_caught`
  (a consumer found in the enumeration) now asserts the refusal instead of a differing round trip.
  The old assertion also proved the round-trip comparator notices a dropped key; fix round 1 restores
  that in `test_the_round_trip_comparison_still_notices_a_dropped_key`, which uses a skill `source`
  key (ignored by importer and exporter) and `tests/_controls.py::control` for its drive steps.
  `evals/golden_set.py` module docstring updated to match. No file under `evals/golden/` changed.
- **Decision: `candidate_id` is refused.** `Education.candidate_id` is a column the importer sets
  itself (`evals/seed_import.py`, `candidate_id=candidate.id`) and never reads from the seed. It is not
  in `EDUCATION_SEED_KEYS`, so a hand-made seed carrying it, which used to import without loss
  (the value was ignored), is now refused. Kept deliberately: it is a key the importer does not read,
  and silently ignoring a foreign key a seed author set would be the same class of drop. The error
  message lists the allowed keys so the author can see what to remove
  (`test_the_refusal_lists_the_allowed_keys_and_candidate_id_is_not_one`). The exporter never writes it.

### Declared limit: non-list `educations` and non-dict entries are not checked

The new check skips an `educations` value that is not a list and any entry that is not a dict.
Nothing else in `validate_seed` refuses those shapes: it checks only that the top-level key is present
(`evals/seed_import.py:57-75` before this branch). `import_seed` does not refuse them either, but it
fails on them with a raw `TypeError`, so nothing is dropped silently. Observed (scratch script
`obs_shapes.py`, exit 0):

```text
educations=None          | validate_seed: accepted | import_seed: TypeError: 'NoneType' object is not iterable
educations={} (dict)     | validate_seed: accepted | import_seed: TypeError: string indices must be integers, not 'str'
educations='abc'         | validate_seed: accepted | import_seed: TypeError: string indices must be integers, not 'str'
educations=[None]        | validate_seed: accepted | import_seed: TypeError: 'NoneType' object is not subscriptable
educations=['abc']       | validate_seed: accepted | import_seed: TypeError: string indices must be integers, not 'str'
educations=[[1]]         | validate_seed: accepted | import_seed: TypeError: list indices must be integers or slices, not str
```

Not widened on this branch (a shape check for every collection is a separate change). A caller that
only calls `validate_seed` / `load_seed` and never imports sees these shapes accepted.

---

## Acceptance results

Recorded in `docs/dev/diagnosis/unattended-run-2026-12-09/p2-implementer.md`: red and green runs,
the probe loader check (`evals/corpus_drafting_probe.py:_load_fixture` loads the renamed seed, no
model call), 133 of 133 committed seeds validating, and each check's exit code.

---

## Acceptance bar

- The red test fails before the fix and passes after, both recorded in
  `docs/dev/diagnosis/unattended-run-2026-12-09/p2-implementer.md`.
- The committed synthetic seed imports with `Education.field == "Computer Science"`.
- `evals/corpus_drafting_probe.py:_load_fixture` still loads that seed without a model call.
- A seed produced by `scripts/export_corpus_seed.py:export_seed` still validates (round trip).
- `ruff check`, `ruff format --check`, `mypy` and the targeted pytest files pass, each by its own
  exit code.
