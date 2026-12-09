# Blast radius — judge-source-field-issuer

> **Branch:** `fix/judge-source-field-issuer`
> **Status:** enumeration complete, written before the first production edit.

`db/build_context.py` is not on the hook's gated list: `scripts/enforcement/blast_radius.py:223`
lists it under `ACKNOWLEDGED_NOT_GATED` ("the shape is the contract, not the builder"). This
dossier exists because the run's plan (P1 brief) and charter C-10 still require the enumeration:
the rendered TEXT is read by the product prompts, the eval judge and deterministic metrics.

---

## Surface

- `db/build_context.py`, function `_synthesize_resume_markdown` (`:417-492`): the `## Education`
  line (`:474-484`) and the `## Certifications` line (`:486-490`). Its `certifications`
  parameter changes from `list[str]` (names) to `list[Certification]` (rows).
- `db/build_context.py`, `build_context_set_from_db` (`:109-131`): the certification query keeps
  its rows; the name list for `context_set["candidate"]["certifications"]` is derived from the
  same rows (one query, as now). The `ContextSet` shape does not change.

New line formats (each part only when the row holds it):

- Education: `- <degree> <field>, <institution> (<start> — <end>)`; for example
  `- B.S. Computer Science, Lakeshore University (2013)`. Before: `- B.S., Lakeshore University (2013)`.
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
| 5 | `analyzer.py:1417,1425` `_current_draft_text`, `analyzer.py:1782` primary text | **no change (input changes)** | Product corpus-mode prompt input now carries field and issuer/date. Template unchanged, so no `PROMPT_VERSION` bump: the rule (AGENTS.md "LLM prompts") binds prompt and template changes, not input data. |
| 6 | `hardening.py:1557-1563` `_CORPUS_ROLE_RE`, used at `:1640` | **no change, proven by test** | Pattern is anchored `^###`; the new lines start with `- `. Test added: a rendering with education and dated certifications yields exactly the experiences' role count in `compute_claims_report`'s tenure. |
| 7 | `hardening.py:1588` `_YEARS_CLAIM_RE` / `compute_claims_report` (`:1739`) | **no change** | Year claims are searched in the generated résumé and cover letter only (`:1775-1776`), never in `source_resume`; a certification year carries no "years" word anyway. |
| 8 | `hardening.py:2496` `assemble_source_union` | **no change (widens)** | Takes `resume.text` whole; the union gains the true field/issuer/date, which lowers false "fabricated specifics" on them. |
| 9 | `hardening.py:298`, `:2515` comments | **no change** | They say the text emits "education + certifications"; still true. |
| 10 | `hardening.py:905,949` verb diversity / specificity density over `BULLET_LINE_RE` | **no change** | Applied to generated/current draft text; education and certification lines were already `- ` lines, and no line is added. |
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
