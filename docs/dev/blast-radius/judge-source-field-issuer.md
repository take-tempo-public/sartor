# Blast radius — judge-source-field-issuer

> **Branch:** `fix/judge-source-field-issuer`
> **Status:** enumeration complete, written before the first production edit.

`db/build_context.py` is not on the hook's gated list: `scripts/enforcement/blast_radius.py:223`
lists it under `ACKNOWLEDGED_NOT_GATED` ("the shape is the contract, not the builder"). This
dossier exists because the run's plan (P1 brief) and charter C-10 still require the enumeration:
the rendered TEXT is read by the eval judge and deterministic metrics, and by product prompts
only in the fallbacks of rows 5, 5b and 5c (the main corpus-mode prompt sends `<career_corpus>`
instead; corrected in fix rounds 1 and 2).

---

## Surface

- `db/build_context.py`, function `_synthesize_resume_markdown` (`:417-492`): the `## Education`
  line (`:474-484`) and the `## Certifications` line (`:486-490`). Its `certifications`
  parameter changes from `list[str]` (names) to `list[Certification]` (rows).
- `db/build_context.py`, `build_context_set_from_db` (`:109-131`): the certification query keeps
  its rows; the name list for `context_set["candidate"]["certifications"]` is derived from the
  same rows (one query, as now). The `ContextSet` shape does not change.

New line formats (each part only when the row holds it; a whitespace-only value counts as absent):

- Education (final, fix round 2): `- <degree> — <field>, <institution> (<start> — <end>)`,
  where `<degree> — <field>` is `json_resume.education_position_text({"area": degree, "studyType": field})`
  called directly, with the mapping `corpus_to_json_resume._collect_education` uses (degree →
  `area`, field → `studyType`). So the text equals the product's rendering of the same row through
  `_collect_education` + `education_position_text` (pinned by
  `test_degree_and_field_text_equals_the_product_rendering`). That function strips each part and
  drops a blank one; it is not changed. Example: `- B.S. — Computer Science, Lakeshore University (2013)`;
  degree `B.S. in Computer Science` with field `Computer Science` gives
  `- B.S. in Computer Science — Computer Science, …` here and in the product (see the diagnosis,
  "Observations not acted on"). Before item 196: `- B.S., Lakeshore University (2013)`. History on
  this branch: `51464e5` used a plain space; round 1 (`e1b64c2`) used the shared joiner plus a
  "field already in the degree" dedupe; round 2 (`88cb5e8`) removed the dedupe because it made the
  text differ from the product's and dropped real fields (`B.A.`/`A`, a full stop not being a word
  character). Zero golden seeds were affected by the dedupe (reviewer's count: 0 fields dropped
  across 135 seeds), so no figure measured in these dossiers moves; not re-measured.
- Certification: `- <name> — <issuer>, <issued>`; for example
  `- Phlebotomy Certificate — Clinical Skills Council, 2013`. Before: `- Phlebotomy Certificate`.
  The style matches the golden résumés' own certification lines (`tests/test_golden_set.py:1168`).

---

## Enumeration

Run at HEAD `a517975`, over all tracked `*.py` files (`git grep -n -E '<pattern>' -- '*.py'`),
hit count then files:

| Pattern | Hits | Files |
|---|---|---|
| `_synthesize_resume_markdown` | 15 | `db/build_context.py`, `hardening.py` (comments only), `tests/test_build_context_db.py`, `tests/test_hardening.py` (docstring only) |
| `build_context_set_from_db` | 86 | `blueprints/analysis.py`, `blueprints/diagnostics.py`, `blueprints/users.py`, `db/build_context.py`, `evals/bootstrap.py`, `evals/corpus_drafting_probe.py`, `evals/runner.py`, `evals/seed_import.py`, `hardening.py`, `scripts/backfill_application_titles.py`, `scripts/export_corpus_seed.py`, `scripts/smoke_phase_b1.py`, 11 test files |
| `\["resume"\]\["text"\]` | 13 | `blueprints/diagnostics.py`, `evals/bootstrap.py`, `evals/runner.py`, `scripts/smoke_phase_b1.py`, 5 test files |
| `original_resume` | 5 | `evals/runner.py` (`:1261`, `:2332` payloads); `hardening.py:2107,2136` is `original_resume_path`, a different field |
| `"certifications"\]` | 14 | `evals/golden_author.py`, `evals/seed_import.py`, 4 test files: none reads the rendered text |
| `_CORPUS_ROLE_RE` | 2 | `hardening.py:1560,1640` |
| `assemble_source_union` | 29 | `analyzer.py`, `db/build_context.py`, `evals/corpus_drafting_probe.py`, `evals/runner.py`, `hardening.py`, 2 test files |
| `compute_claims_report` | 13 | `evals/golden_set.py` (comment), `evals/runner.py`, `hardening.py`, 3 test files |
| `education_summary` | 18 | separate field (`_summarize_educations`), not this rendering |

Also: `analyzer.py` reads the text through `.get("text")`, not `["text"]`:
`git grep -n -E '\["resume"\]\.get\("text"' -- analyzer.py` gives `analyzer.py:1417,1425,1782`.

Negative results (findings):

- `git grep -l -E '^- [^,]+, [^()]+\([0-9]{4}' -- evals/golden evals/fixtures evals/anchors`: **0 files**.
  No committed fixture stores text in this rendering's education-line format. The golden
  `resume.md` files are written by `evals/golden_set.py` in their own format
  (`**B.S. Computer Science** — Lakeshore University, 2013`), not by this function.
- `md_to_json_resume(` callers (`blueprints/generation.py:398,732`, `blueprints/templates.py:1360`,
  `generator.py:145`, `hardening.py:2694`) all parse GENERATED or edited text, never
  `resume.text`.
- `docs/wiki/`: 0 hits for `_synthesize_resume_markdown`; the pages that mention the
  synthesized text (`generation-and-grounding.md:162-163`, `context-set-contract.md:75`) say it
  emits "education and certifications", which stays true.

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `db/build_context.py:417-492` `_synthesize_resume_markdown` | **update** | Add `field` to the education line; render each certification from its row with issuer and issued date. |
| 2 | `db/build_context.py:109-116` certification query, `:125-131` the call | **update** | Keep the rows (`cert_rows`), derive `certifications = [c.name ...]` from them, pass the rows to the renderer. Same single query; no N+1, no extra pass beyond one list comprehension. |
| 3 | `db/build_context.py:212` `context_set["candidate"]["certifications"]` | **no change** | Stays `list[str]` of names (ContextSet contract, `hardening.py` TypedDict and `evals/schemas/context_set.schema.json`). Only the renderer's argument changes shape. |
| 4 | `db/build_context.py:134-139` `extract_keywords(resume_text)` / keyword overlap | **no change (behavior shifts)** | Field and issuer words now enter `resume_keywords`, so `keyword_overlap` can rise for a JD that names the field. True data; recorded in TUNING_LOG and CHANGELOG. |
| 5 | `analyzer.py:1417,1425` `_current_draft_text`, `analyzer.py:1782` primary text | **no change; reader only in fallbacks (corrected in fix round 1)** | The first version of this row said product corpus-mode prompts read the new text. **Wrong.** `analyzer._stable_user_prefix` (`analyzer.py:1468-1615`) emits `<career_corpus>` and NOT `<resume>` / `<supplemental_resumes>` whenever `career_corpus` is non-empty; `_current_draft_text` is reached from the prefix only in the `else` branch (`:1616-1626`), and `_supplemental_block` (`:1782`) likewise. Observed: for the medical-assistant-lead seed the built prefix contains `<career_corpus` and not `<resume `, does not contain `resume.text`, and contains neither "Clinical Skills Council" nor "Medical Assisting Certification Board" (fix-round-1 script, report section "Fix round 1"). So in corpus mode the product prompt sees resume.text only where `_current_draft_text` falls back to it: (a) the legacy prefix branch when `career_corpus` is empty (a candidate with no active experience); (b) `analyzer.py:3311-3312`, the corpus-mode refine block `<current_resume_draft>`, at iteration > 0 with no edited or last-generated draft (`primary_fallback`, a degenerate case). Template unchanged, so no `PROMPT_VERSION` bump. |
| 5a | `analyzer.py:1637-1638` `<candidate_profile>` `Certifications:` / `Education:` lines | **no change (observation for the owner)** | What corpus-mode prompts DO read: certification NAMES only (`candidate.certifications`) and `education_summary` = institution names only (`db/build_context.py:_summarize_educations`). The `<career_corpus>` block (`analyzer.py:1671-1727`) carries experiences, titles and bullets only: no education, no certification, no field, no issuer. Observed in the same prefix: `Certifications: Certified Medical Assistant Credential, Phlebotomy Certificate` and `Education: Lakeshore Career College`. So the product's generate prompt in corpus mode never sees the field of study or the issuer, before or after this branch. Not changed here (a prompt-input change for the owner to decide; see Deferred). |
| 5b | `blueprints/generation.py:1906-1912` cover-letter route `resume_content` fallback | **no change** | Added in fix round 1. Uses `resume.text` only when there is neither an edited nor a last-generated résumé; the cover letter is then based on the corpus rendering, which now carries the field and issuer (true data). The route refuses with 409 only when all three are empty, unchanged. |
| 5c | `blueprints/analysis.py:763-766` `/api/iterate-clarify` → `_current_draft_text` → `hardening.compute_iteration_signals` | **no change (metric shifts in the fallback case)** | Added in fix round 1. At iteration ≥ 1 with no draft (`primary_fallback`) the signals are computed on `resume.text`. `specificity_density` counts `- ` lines with a metric, and dated certification lines now carry a year: observed 0.556 → 0.667 (10 → 12 of 18 lines) on the medical-assistant-lead seed. The reviewer also named `quantification_rate`; **not this path**: `compute_iteration_signals` returns only `verb_diversity`, `specificity_density`, `grounding_overlap`, `keyword_coverage` (`hardening.py:2593-2602`), and `compute_quantification_rate` is called only at `evals/runner.py:427` on the generated résumé. Same fallback reached by `evals/runner.py:1372`? No: that passes `edited_resume`, not `resume.text`. |
| 6 | `hardening.py:1557-1563` `_CORPUS_ROLE_RE`, used at `:1640` | **no change, proven by test** | Pattern is anchored `^###`; the new lines start with `- `. Test added: a rendering with education and dated certifications yields exactly the experiences' role count in `compute_claims_report`'s tenure. |
| 7 | `hardening.py:1588` `_YEARS_CLAIM_RE` / `compute_claims_report` (`:1739`) | **no change** | Year claims are searched in the generated résumé and cover letter only (`:1775-1776`), never in `source_resume`; a certification year carries no "years" word anyway. |
| 8 | `hardening.py:2496` `assemble_source_union` | **no change (widens)** | Takes `resume.text` whole; the union gains the true field/issuer/date, which lowers false "fabricated specifics" on them. |
| 9 | `hardening.py:298`, `:2515` comments | **no change** | They say the text emits "education + certifications"; still true. |
| 10 | `hardening.py:905,949` verb diversity / specificity density over `BULLET_LINE_RE` | **no change (corrected in fix round 1)** | First version said these are applied only to generated or draft text. **Incomplete:** they run on `resume.text` in the `primary_fallback` case of row 5c, where `specificity_density` moves (a dated certification line now holds a year). The functions themselves are unchanged; the line count is unchanged. |
| 10a | `json_resume.py:670-692` `EDUCATION_FIELD_SEPARATOR` / `education_position_text` | **no change; new importer** | `db/build_context.py` now calls this helper directly (fix round 2) with the `_collect_education` mapping, so its degree-and-field text equals `corpus_to_json_resume` + `education_position_text`'s for the same row. The helper itself is unchanged. `json_resume.py` is deterministic and imports nothing from `db.build_context`, so no cycle. |
| 11 | `evals/runner.py:2332` rubric payload `original_resume`, `:1261` iteration payload | **no change (input changes)** | Read-through of `context["resume"]["text"]`; the judge now sees field and issuer. Shown end to end with the stubbed client. |
| 12 | `evals/runner.py:2045` `sources`, `:2052` `source_union`, `:2110` `source_resume=` | **no change** | Read-through; grounding-overlap and specifics metrics gain the new words. Scores before/after are not comparable (TUNING_LOG). |
| 13 | `evals/bootstrap.py:424` `corpus_source`, `blueprints/diagnostics.py:593`, `scripts/smoke_phase_b1.py:133` | **no change** | Read-through for grounding or printing; benefits from the same true text. |
| 14 | `blueprints/analysis.py`, `blueprints/users.py`, `evals/corpus_drafting_probe.py`, `evals/seed_import.py`, `scripts/export_corpus_seed.py`, `scripts/backfill_application_titles.py` (callers of `build_context_set_from_db`) | **no change** | Call the public builder; signature unchanged. |
| 15 | `tests/test_build_context_db.py:411,423,439,460` (pass `certifications=[]`) | **no change** | An empty list is valid for `list[Certification]`. |
| 16 | `tests/test_build_context_db.py:480-505` `test_sections_emitted_when_present` | **update** | Passes `certifications=["NN/g UX Master"]` (strings) and a duck-typed education object without `field`; both break under the new shape. Update to a `Certification` row and add `field` to the fake. |
| 17 | `tests/test_build_context_db.py` new tests | **add** | Red test (field + issuer + date render through `build_context_set_from_db`); claims-report role-count test (row 6). |
| 18 | `tests/test_hardening.py:666` docstring | **no change** | Prose statement still true. |
| 19 | `tests/test_seed_import.py:370` text equality between imported and source contexts | **no change** | Both sides use the same function. |
| 20 | `tests/test_eval_runner.py:1818` claims report over `context["resume"]["text"]` | **no change** | Re-run in the targeted checks. |
| 21 | `tests/test_golden_set.py:1465` golden seeds through `build_context_set_from_db` | **no change** | Asserts name, role count, skills; re-run in the targeted checks. |
| 22 | `evals/golden/**`, `evals/fixtures/**`, `evals/anchors/**` committed files and manifest hashes | **no change** | Not derived from this rendering (negative grep above). If any would need to change: hard stop. |

---

## Deferred

- **`Certification.expires`** (`db/models.py:643`): not rendered. The brief asks for the date if
  the data holds one; `issued` is that date. An expiry is rarely written in a generated résumé
  and no judge reason quoted in `docs/dev/diagnosis/grounding-judge-date.md` names one.
  Adding it is a one-line follow-up if a false alarm on it is seen.
- **`is_active` on `Education` / `Certification`**: `build_context_set_from_db` does not filter on
  it today (`:109-123`). Observed while enumerating; out of scope for item 196, not changed.
- **`_summarize_educations`** (`:506-513`, `candidate.education_summary`): institution names only.
  A separate field with its own legacy shape; not part of the judge's `original_resume`.
- **Notes on education** (`Education.notes`): not rendered before or after; no reason quoted names it.
- **For the owner (fix round 1): corpus-mode prompts never see the field of study or the issuer.**
  `<career_corpus>` carries no education or certification, and `<candidate_profile>` carries
  certification names and institution names only (row 5a). If generation should know them, the
  change would be to `education_summary` / the `Certifications:` line or a new block in
  `_stable_user_prefix`: a prompt-input change on the cached prefix (every corpus-mode cache key
  changes once) and arguably a template change needing a `PROMPT_VERSION` bump. Not done here.
- **`specificity_density` in the iterate-clarify fallback (row 5c)**: certification and education
  lines are counted as "bullets" when `resume.text` is the fallback draft. Could be filtered to the
  `## Experience` section, but that changes a shared metric; left for the owner. The fallback
  itself is a degenerate case (iteration ≥ 1 with no draft).

---

## Verification

- Red test before the fix, green after, in `tests/test_build_context_db.py`.
- Role-header regex: a test renders education and dated certifications next to dated roles and
  asserts `compute_claims_report` finds exactly the roles (row 6).
- `python -m mypy .` catches any caller still passing name strings (the parameter is typed
  `list[Certification]`; grep shows the only non-test caller is `db/build_context.py:125`).
- Targeted pytest: `tests/test_build_context_db.py tests/test_hardening.py tests/test_eval_runner.py
  tests/test_golden_set.py tests/test_seed_import.py tests/test_bootstrap.py
  tests/test_experience_soft_retire.py tests/test_profile_edits_reach_context.py`.
