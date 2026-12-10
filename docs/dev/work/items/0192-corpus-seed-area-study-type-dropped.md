```toml
schema = 1
id = 192
kind = "item"
title = "The committed corpus seed uses area / study_type for educations; the importer reads field, so the discipline is dropped"
status = "closed"
decision_owner = "agent"
branches = ["feat/eval-dataset-format", "fix/seed-import-unknown-keys"]
refs = [
  "evals/fixtures/synthetic/corpus/role-summary-drafting/seed.json",
  "evals/seed_import.py",
  "scripts/export_corpus_seed.py",
  "docs/dev/blast-radius/eval-dataset-format.md",
]
summary = "Fixed (PR #224): the seed validator refuses an education key the importer does not read; the seed file uses field."
resolution = "Built and merged as PR #224 (9c02af9); closed on the owner's decision of 2026-12-10 (chat). Education only: the refusal is not widened to other entities, and the skills keys nothing reads are left as recorded in the updates below."
verified_by = [
  "tests/test_seed_import.py::TestUnknownEducationKeys (passed 2026-12-10 on chore/close-196-192 cut from main d54e548; red on fb25024 before the fix)",
  "tests/test_golden_set.py::TestSeed::test_the_round_trip_comparison_still_notices_a_dropped_key (passed 2026-12-10 on the same tree)",
  "PR #224 merge 9c02af9",
]
```

Found while designing the golden set's seed round trip (item 183, step 3a), and then checked directly on 2026-10-22:

- `evals/fixtures/synthetic/corpus/role-summary-drafting/seed.json` has education keys `area`, `degree`, `display_order`, `end_date`, `id`, `institution`, `is_active`, `start_date`, `study_type`.
- `evals/seed_import.py:280` reads `field`, and `scripts/export_corpus_seed.py:258` writes `field`. So importing this seed leaves `Education.field` empty: the discipline ("Computer Science" in this file) is silently dropped. `study_type` is read by nothing.
- The importer does not warn about a key it does not read.

Not fixed on that branch: the file is under `evals/fixtures/synthetic/`, which step 3b (item 191) retires, and it is the input of `evals/corpus_drafting_probe.py`. The golden renderer writes `field`, and `tests/test_golden_set.py::TestSeed` imports each rendered seed and exports it back, which would expose any key the importer does not read.

Candidate fixes: rename the two keys in the file; or make `validate_seed` / `import_seed` refuse or log an unknown education key (the same check would cover every entity). Decide when 3b touches the file or the importer. Watching, not open: nothing breaks today, because no eval reads the discipline.

## Updates

### 2026-10-22 -- filed during feat/eval-dataset-format

### 2026-12-09 -- fixed on fix/seed-import-unknown-keys (status left `watching`; not closed)

Observed first: importing the committed seed into an in-memory database gave `Education.field = None` for `degree = "BS"`. Dossier: `docs/dev/diagnosis/seed-import-unknown-keys.md`.

- `validate_seed` (so `import_seed`, `load_seed` and `seeded_session`) now refuses an education key the importer does not read and names it. **Education only, not every entity.** Across all 133 committed seeds no other entity has an unread key except this synthetic seed's skills: `display_order`, `is_active`, `is_pending_review`, `source` and `tag_links` are `Skill` columns that `scripts/export_corpus_seed.py:_skill_row` does not write and the importer does not read, so a pending or inactive skill round-trips as an active one. That skill-lifecycle gap is a separate decision and is not fixed here; the check can widen to the other entities once it is settled.
- Seed file: `area` ("Computer Science") renamed `field`; `study_type` (`null`) removed. The mapping was decided from the values, not the names: the product maps `degree -> area` and `field -> studyType` (`corpus_to_json_resume.py:944-950`), the reverse of JSON Resume, and `degree` already held "BS".
- Tests: `tests/test_seed_import.py::TestUnknownEducationKeys` (red on `fb25024`, green after); the golden round-trip control arm now asserts the refusal. No golden file changed. `evals/corpus_drafting_probe.py:_load_fixture` loads the renamed seed (no model call).
- Not verified: the two gitignored local seeds under `evals/fixtures/real/` (personal data, not read).
- Found, **not addressed and not filed as an item**, for the owner to decide: the synthetic seed's skills write `display_order`, `is_active`, `is_pending_review`, `source` and `tag_links`, and neither the exporter nor the importer reads them, though the `Skill` model has all five.
- Declared limit: the new check skips an `educations` value that is not a list and entries that are not dicts. `validate_seed` accepts those shapes; `import_seed` fails on them with a raw `TypeError` (nothing dropped silently). Not widened here; observed in the dossier.
- Decision: a hand-made seed carrying `candidate_id` on an education (a column the importer sets itself) is now refused; the error lists the allowed keys.

### 2026-12-10 -- closed on chore/close-196-192 (owner's decision, chat)

- PR #224 merged as `9c02af9`. The tests named in `verified_by` were run on `main`'s tree
  (`d54e548`) and passed. The questions recorded above (widening the refusal beyond education;
  the skills keys nothing reads; the `candidate_id` refusal) are not settled by this close.
