# Blast radius — education-import-review

> **Branch:** `feat/education-import-review`
> **Status:** enumeration complete, written before the first edit to a gated surface (2026-12-13).

Item 105. The owner's picks (question dialog, 2026-12-12): "Extraction returns education
(Recommended)", "Add a review state (Recommended)". The rule this list serves: **an
education row waiting for review, or one the person rejected, reaches no résumé, no prompt
and no export.**

---

## Surface

1. `db/models.py`, class `Education`: two new columns, `is_pending_review` (Integer, NOT
   NULL, default 0) and `source` (String, NOT NULL, default `'manual'`).
2. `db/migrations/versions/0017_education_review_state.py` (new): adds both columns to the
   `education` table.
3. `onboarding/extract_experiences.py`: `EXTRACT_EXPERIENCES_SYSTEM_PROMPT` stops telling
   the model to ignore education and describes an `education` array; `ExtractResponse`
   gains an optional `education` field; a new entry point `extract_resume` returns roles,
   skills and education. `extract_experiences_and_skills` and `extract_experiences` keep
   their signatures and return shapes.
4. `analyzer.py`: `PROMPT_VERSION` only (the same commit as the prompt change).
5. `db/build_context.py`, `build_context_set_from_db`: the `Education` query.
6. `corpus_to_json_resume.py`, `_collect_education`: the `Education` query.
7. `blueprints/corpus/_shared.py`, `_education_to_dict`: two more keys.
8. `blueprints/corpus/career_assets.py`: the four education routes.
9. `onboarding/corpus_import.py`: `ingest_one_resume` and the config `education_summary` path.
10. `blueprints/corpus/curation.py`, `ingest_resume_to_corpus`: one more key in the answer.
11. `scripts/export_corpus_seed.py`: the `Education` query.
12. `static/app.js`: the education editor and the import result message.

---

## Enumeration

Run at `b92742c3` (the branch point), whole tree.

```
git grep -n -w "Education" -- '*.py' ':!tests'                      # 64 lines, 21 files
git grep -n "\"education\"\|'education'\|educations\b\|FROM education\|education_summary" -- '*.py' ':!tests'   # 62 lines
git grep -n -c "Education\b" -- tests                               # 21 test files
git grep -n "api/education\|}/education\|>/education" -- . ':!tests/test_education_certification_routes.py' ':!docs' ':!CHANGELOG*'   # 10 lines: 4 routes, 6 in static/app.js
git grep -n "extract_experiences" -- . ':!onboarding/extract_experiences.py' ':!tests/test_extract_experiences.py' ':!docs' ':!CHANGELOG.md'   # 33 lines
git grep -n "extract_experiences_and_skills\|extract_experiences(\|ExtractResponse\|EXTRACT_REQUIRED_KEYS\|EXTRACT_EXPERIENCES_SYSTEM_PROMPT" -- '*.py'   # 38 lines
git grep -n -i "education" -- web_infra                             # 2 lines, neither reads the table
git grep -n -i "education" -- tests/ux/stubs.py tests/ux/seeding.py scripts/capture_screenshots.py   # 1 line, a .docx heading
git grep -n "extract_experiences_and_skills\|ingest" -- tests/ux ui_pages   # 1 line, a panel id
git grep -l "\"educations\"" -- '*.json'                            # the committed seeds; a script counted inactive education rows in each: 0 in every file
```

Negative results: no raw SQL names the `education` table outside the migrations; no Jinja
template reads an education row (the editor is built in `static/app.js`); the UX stubs do
not stub the import call (no browser test uploads a résumé through the real route); the
dashboard does not read the table.

A first search with the pattern `/education` returned nothing: Git Bash rewrote the leading
slash into a path. It was re-run with the pattern above.

---

## Consumers

**Readers and writers of the `Education` table**

| # | Site | Decision | Rationale |
|---|---|---|---|
| 1 | `db/models.py:612` `Education` | update | The two columns. No CHECK on `source`: see Deferred 1. |
| 2 | `db/migrations/versions/0001_initial_schema.py` | no change | Builds from the live models, so a new database gets the columns there; 0017 guards on `PRAGMA table_info` like 0016. |
| 3 | `db/build_context.py:120` (`build_context_set_from_db`) | update | Today it selects every row, retired ones included. It feeds `resume_text`, `education_summary` and `education_lines`, all of which reach prompts. Filter to `is_active == 1` and `is_pending_review == 0`. **This also changes what happens to a row retired by hand: it no longer reaches the prompt text.** Needed because a rejected import row is a retired row; and the Retire button already says "Future résumés will skip it." |
| 4 | `db/build_context.py:430,505,548` (`_synthesize_resume_markdown`, `_education_line`, `_summarize_educations`) | no change | They take the list site 3 built. |
| 5 | `analyzer.py:1821-1823` | no change | Reads `education_lines` / `education_summary` from the context site 3 built. |
| 6 | `corpus_to_json_resume.py:934` (`_collect_education`) | update | Already active-only; add `is_pending_review=0`. This is the list every rendered résumé and download uses. Its docstring says the model has no review state; corrected. |
| 7 | `blueprints/corpus/career_assets.py:51` (`list_education`) | update | Pending rows are left out unless `?include_pending=1`, as `list_skills` does. The editor asks for them. |
| 8 | `blueprints/corpus/career_assets.py:90` (`create_education`) | update | Writes `source="manual"`, `is_pending_review=0` explicitly. |
| 9 | `blueprints/corpus/career_assets.py:142` (`update_education`) | update | Accepts `is_pending_review`; false is "accept". `source` is not accepted from a client. |
| 10 | `blueprints/corpus/career_assets.py:201` (`delete_education`) | update | Also clears `is_pending_review`, so a rejected row is retired and not pending, as `delete_skill` does. The row is kept, so a second import does not offer it again. |
| 11 | `blueprints/corpus/_shared.py:266` (`_education_to_dict`) | update | Adds `is_pending_review` and `source`. Readers of this dict: `static/app.js` and `tests/test_education_certification_routes.py`; no test pins the exact key set. |
| 12 | `onboarding/corpus_import.py:234-256` (config `education_summary`) | update | Writes `source="imported"`, `is_pending_review=0`: the person typed this text in Settings, so it stays live as it is today. |
| 13 | `onboarding/corpus_import.py:484` (`ingest_one_resume`) | update | Calls `extract_resume`; stores education through a new `_insert_pending_education` (pending, active, `source="imported"`, deduplicated against every existing row of the candidate in any state). Counts go in the existing `education_created` / `education_skipped`. |
| 14 | `onboarding/corpus_import.py:999` (CLI report line) | no change | Prints the same two counters. |
| 15 | `blueprints/corpus/curation.py:533` (ingest answer) | update | Adds `education_created`. |
| 16 | `scripts/export_corpus_seed.py:98` | update | Leaves pending rows out. The seed's education keys are pinned equal to the importer's (`EDUCATION_SEED_KEYS`), and an unreviewed row is not corpus content. Rejected rows export as retired rows do today. |
| 17 | `evals/seed_import.py:309` | no change | Creates rows without the two columns, so they get the defaults (accepted, `manual`). No committed seed changes. |
| 18 | `evals/golden_set.py`, `evals/golden_author.py` | no change | They read seed and profile dicts, not the table. No committed seed has a retired education row (counted: 0 in every file), so site 3's filter changes no golden text. |
| 19 | `blueprints/users.py:495` (`get_config`) | no change | Reads `Candidate` only; the docstring names education in prose. |
| 20 | `web_infra/provisioning.py:51` | no change | Calls the config import (site 12). |
| 21 | `db/ats_roundtrip.py:53`, `json_resume.py`, `generator.py:920`, `hardening.py`, `blueprints/templates.py:309`, `pdf_render.py` | no change | They read the JSON Resume `education` list or a heading string, downstream of site 6. |
| 22 | Profile delete (`blueprints/users.py`, item 133) | no change | Removes rows by candidate; the new columns do not matter. |
| 23 | `static/app.js:4950` (`refreshEducationEditor`, `_renderEducationRow`) | update | Asks with `include_pending=1`; a pending row shows where it came from, with Accept and Reject in place of reorder, Edit and Retire. |
| 24 | `static/app.js:955` (import result message) | update | Says how many education entries wait for review. |
| 25 | `static/app.js:4998-5090` (reorder, add, edit, retire calls) | no change | They act on accepted rows. |
| 26 | `ui_pages/selectors.py:252` | update | Selectors for the pending row's two buttons. |

**Consumers of the extraction call**

| # | Site | Decision | Rationale |
|---|---|---|---|
| 27 | `onboarding/extract_experiences.py:135` `extract_experiences_and_skills` | no change to signature | Becomes a wrapper over `extract_resume` and still returns `(experiences, skills)`. |
| 28 | `onboarding/extract_experiences.py:110` `extract_experiences` | no change | Wrapper over 27. |
| 29 | `onboarding/extract_experiences.py` `ExtractResponse`, `EXTRACT_REQUIRED_KEYS` | update / no change | `education: Any = None` added. The required key stays `experiences` alone, so an answer without education (an older replay) still parses. |
| 30 | `onboarding/corpus_import.py:506,523` | update | Site 13. The only production caller. |
| 31 | `tests/test_corpus_ingest_route.py:85` | update | It patches `extract_experiences_and_skills`, which the import will no longer call; the patch moves to `extract_resume`. A fake left on the old name would stop applying, so the helper is changed in the same commit. |
| 32 | `tests/test_education_import_trace.py` | update | The two gap tests are turned around. It patches `_parse_or_retry`, below the new entry point, so its fakes still apply. |
| 33 | `tests/test_extract_experiences.py` | add tests | Existing tests drive the two wrappers through the real parse path and stay as they are. |
| 34 | `scripts/prompt_lock.py:44`, `evals/prompt_hashes.json` | update the lock | The prompt's hash changes; `python -m scripts.prompt_lock --write` after the version bump. Not hand-edited. |
| 35 | `analyzer.py:834` `PROMPT_VERSION` | update | Same commit as the prompt. |
| 36 | `evals/catalog/extract_experiences.toml`, `evals/catalog/costs.json` | no change | The catalog entry is `status = "pending"` ("reached by nothing today", waits on item 184). The cost row is a measurement of 2026-12-10 and is not edited by hand. |
| 37 | `evals/golden_set.py:2133` (`"extract_experiences": (STATIC, "bullets")`) | no change | Names the call kind, which does not change. |
| 38 | `tests/test_call_kind_telemetry.py:96`, `tests/test_egress_allowlist.py:141`, `tests/test_handle_guard.py:320`, `tests/test_llm_credential_gate.py:148`, `tests/test_model_overrides.py:135`, `tests/test_eval_catalog.py:375`, `tests/test_docstring_coverage_gate.py:9`, `tests/conftest.py:21` | no change | They name the module, the call kind or `ExtractResponse` by name; none reads the return shape. Checked again by the full suite. |
| 39 | `analyzer.py:131,956,1512,2068`, `AGENTS.md:52`, `onboarding/__init__.py:5`, `scripts/capture_screenshots.py:9` | no change | Prose that names the module or the call. |

---

## Deferred

1. **No database CHECK on `education.source`.** `Skill` has one. Adding a CHECK to an
   existing SQLite table means rebuilding the table, and a model that declares a
   constraint the migrated table lacks makes new and upgraded databases differ. The three
   writers (sites 8, 12, 13) each pass a literal, and site 9 does not accept the field.
2. **Retired skills and pending skills still reach the prompt** through
   `db/build_context.py:104` (it selects every `Skill` row). Seen while reading site 3; not
   this item, not changed. To be filed in the handoff's ledger.
3. **No per-application layer.** Bullets have an "accepted for this application" path
   (`corpus_to_json_resume.py:253`); education has no per-application pin, so there is
   nothing to mirror.
4. **The "N to review" counts** on experience cards and the applications list count
   bullets and proposals. Pending education is shown in its own editor section and is not
   added to those counts.
5. **Docs that describe `Education` as having no review state**
   (`static/app.js:4911-4917` comment, `blueprints/corpus/_shared.py:269`,
   `corpus_to_json_resume.py:915`, `blueprints/corpus/career_assets.py:1`) are corrected
   with their sites; wiki pages are handled by the close-out wiki pass.

6. **Found by the read-only review of the diff, not changed** (each is stated in the PR):
   - A profile whose education was seeded from the Settings text has one row holding the
     whole summary as its institution (site 12). An import's structured entry never
     matches it, so that school is offered for review, and accepting it gives two rows.
     The same holds for a row edited after it was accepted.
   - `update_education` (site 9) lets an API client set `is_active` on a rejected row or
     `is_pending_review` on a typed row. The page offers neither. A string such as
     `"false"` is read as true, as it already was for `is_active`.
   - The import report's `education_created` (site 14) counts the config import's
     accepted rows and a résumé import's pending rows in one number.
   - An institution name has no length cap.

---

## Verification

- A test per reader (sites 3, 6, 7, 16) seeds one accepted, one pending and one rejected
  row and asserts which appear; each is run red against the unfiltered query first.
- `tests/test_corpus_ingest_route.py`'s fake returns the old two-part shape under the old
  name; if the import still called the old name the new route assertions on
  `education_created` would fail.
- The migration test drops the two columns from a database at 0016, inserts a row, and
  upgrades, so `op.add_column` runs (item 61: stopping the chain at 0016 does not remove
  them).
- The full gate, which includes the prompt-hash lock and the seed-key pin.
