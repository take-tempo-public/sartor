```toml
schema = 1
id = 196
kind = "item"
title = "The judge's source résumé drops the study field and the certification issuer, so true details read as invented"
status = "closed"
decision_owner = "user"
epic = 180
branches = ["fix/grounding-judge-date", "fix/judge-source-field-issuer"]
refs = ["db/build_context.py", "docs/dev/diagnosis/grounding-judge-date.md", "docs/dev/work/items/0189-eval-judge-calibration.md"]
summary = "Fixed (PR #223): the corpus rendering the judge reads carries the field of study and the certification issuer."
resolution = "Built and merged as PR #223 (33b4503); closed on the owner's decision of 2026-12-10 (chat). The effect on judge scores is not measured (no model call); item 202 holds the separate question of the product prompts."
verified_by = [
  "tests/test_build_context_db.py::TestStudyFieldAndIssuerRendered (passed 2026-12-10 on chore/close-196-192 cut from main d54e548; test_field_and_issuer_reach_the_resume_text failed on 62e84e4 before the fix)",
  "tests/test_build_context_db.py::TestEducationAndCertificationLineEdges (passed 2026-12-10 on the same tree; red first on 0963b74)",
  "PR #223 merge 33b4503",
]
```

Found while testing the judge on item 195's branch (2026-12-08).

- The judge's `original_resume` is the corpus rendering built by `_synthesize_resume_markdown` (`db/build_context.py:474-490`). It writes each education entry as degree, institution and dates (no field of study) and each certification as its name (no issuer or date).
- The golden candidate data holds both: for example `"field": "Computer Science"` in `web-backend-lead--freight-startup/seed.json` and `"issuer": "Medical Assisting Certification Board"` in `medical-assistant-lead--medical-group/seed.json`.
- The generated résumé carries them, so the judge marks them as invented. Seen in the probes of 2026-10-31, 2026-11-01 and 2026-12-08 (reasons quoted in `docs/dev/diagnosis/grounding-judge-date.md`).

Why it matters: it lowers grounding scores for claims that are true, on every case with an education field or a certification issuer, including a full calibration run. `_synthesize_resume_markdown` is also the product's corpus-mode résumé text (`context_set["resume"]["text"]`), so what the pipeline prompts see is affected too; whether that matters to the product was not checked. [Correction, 2026-12-09: the main corpus-mode prompt does not read this text; it sends `<career_corpus>` instead (`analyzer.py:1468-1626`), and pipeline prompts see `resume.text` only in fallbacks. See the 2026-12-09 update below.]

Open question for the owner: fix before the full calibration run (it changes a shared rendering and the judge's input), or run with the known bias and state it. Not changed on item 195's branch.

Related, not the same: item 192 (an importer drops the discipline from a seed's `area` / `study_type` keys).

## Updates

### 2026-12-08 -- filed on fix/grounding-judge-date

### 2026-12-09 -- fixed on fix/judge-source-field-issuer (owner's decision: fix the shared rendering)

- `_synthesize_resume_markdown` now writes `- <degree> — <field>, <institution> (<dates>)` (degree and field joined by calling `json_resume.education_position_text` with `corpus_to_json_resume._collect_education`'s mapping, so the text equals the product rendering's for the same row; review round 2 removed a round-1 "field already in degree" dedupe that broke that equality) and `- <name> — <issuer>, <issued>` (non-blank parts only). The renderer takes the `Certification` rows; `context_set["candidate"]["certifications"]` keeps its list of names.
- Who reads the text (corrected in review round 1): the judge (`evals/runner.py:1261,2332`), the grounding and claims-report sources, and keyword overlap. The main corpus-mode product prompt does not: it sends `<career_corpus>` instead of `<resume>` (`analyzer.py:1468-1626`). Product prompts see the text only in fallbacks (empty corpus; refine with no draft, `analyzer.py:3311-3312`; cover letter with no résumé, `blueprints/generation.py:1906-1912`).
- For the owner: `<career_corpus>` and `<candidate_profile>` carry no field of study and no issuer (certification names and institution names only), so the product's generate prompt never sees them, before or after this branch. Not changed here.
- Red then green: `tests/test_build_context_db.py::TestStudyFieldAndIssuerRendered::test_field_and_issuer_reach_the_resume_text` failed on `62e84e4` and passes on `51464e5`. A second test pins that the claims report's role pattern reads no education or certification line.
- End to end with a stubbed client: the judge payload's `original_resume` equals the built text and carries `Certificate — Medical Assisting, Lakeshore Career College` and `Phlebotomy Certificate — Clinical Skills Council, 2013` for the medical-assistant-lead seed.
- Review round 1 edge cases (red first, `0963b74`, green `e1b64c2`): doubled field, product separator, whitespace-only parts; issuer-only, issued-only, field-only pinned.
- No template changed, no `PROMPT_VERSION` bump; grounding scores before and after are not comparable (`evals/TUNING_LOG.md`, 2026-12-09).
- Not verified: the effect on judge scores (no model call). Not rendered: `Certification.expires`. Dossiers: `docs/dev/diagnosis/judge-source-field-issuer.md`, `docs/dev/blast-radius/judge-source-field-issuer.md`.
- Left open for the owner to close.

### 2026-12-10 -- closed on chore/close-196-192 (owner's decision, chat)

- PR #223 merged as `33b4503`. The two test classes named in `verified_by` were run on `main`'s
  tree (`d54e548`) and passed. Not measured: the effect on judge scores. Item 202 stays open.
