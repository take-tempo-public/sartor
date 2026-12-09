```toml
schema = 1
id = 196
kind = "item"
title = "The judge's source résumé drops the study field and the certification issuer, so true details read as invented"
status = "open"
decision_owner = "user"
epic = 180
branches = ["fix/grounding-judge-date", "fix/judge-source-field-issuer"]
refs = ["db/build_context.py", "docs/dev/diagnosis/grounding-judge-date.md", "docs/dev/work/items/0189-eval-judge-calibration.md"]
summary = "The judge's source text omits study field and cert issuer; it flags true ones as invented."
```

Found while testing the judge on item 195's branch (2026-12-08).

- The judge's `original_resume` is the corpus rendering built by `_synthesize_resume_markdown` (`db/build_context.py:474-490`). It writes each education entry as degree, institution and dates (no field of study) and each certification as its name (no issuer or date).
- The golden candidate data holds both: for example `"field": "Computer Science"` in `web-backend-lead--freight-startup/seed.json` and `"issuer": "Medical Assisting Certification Board"` in `medical-assistant-lead--medical-group/seed.json`.
- The generated résumé carries them, so the judge marks them as invented. Seen in the probes of 2026-10-31, 2026-11-01 and 2026-12-08 (reasons quoted in `docs/dev/diagnosis/grounding-judge-date.md`).

Why it matters: it lowers grounding scores for claims that are true, on every case with an education field or a certification issuer, including a full calibration run. `_synthesize_resume_markdown` is also the product's corpus-mode résumé text (`context_set["resume"]["text"]`), so what the pipeline prompts see is affected too; whether that matters to the product was not checked.

Open question for the owner: fix before the full calibration run (it changes a shared rendering and the judge's input), or run with the known bias and state it. Not changed on item 195's branch.

Related, not the same: item 192 (an importer drops the discipline from a seed's `area` / `study_type` keys).

## Updates

### 2026-12-08 -- filed on fix/grounding-judge-date

### 2026-12-09 -- fixed on fix/judge-source-field-issuer (owner's decision: fix the shared rendering)

- `_synthesize_resume_markdown` now writes `- <degree> <field>, <institution> (<dates>)` and `- <name> — <issuer>, <issued>` (parts only when present). The renderer takes the `Certification` rows; `context_set["candidate"]["certifications"]` keeps its list of names.
- Red then green: `tests/test_build_context_db.py::TestStudyFieldAndIssuerRendered::test_field_and_issuer_reach_the_resume_text` failed on `62e84e4` and passes on `51464e5`. A second test pins that the claims report's role pattern reads no education or certification line.
- End to end with a stubbed client: the judge payload's `original_resume` equals the built text and carries `Certificate Medical Assisting, Lakeshore Career College` and `Phlebotomy Certificate — Clinical Skills Council, 2013` for the medical-assistant-lead seed.
- Product corpus-mode prompt input changes; no template changed, no `PROMPT_VERSION` bump; grounding scores before and after are not comparable (`evals/TUNING_LOG.md`, 2026-12-09).
- Not verified: the effect on judge scores (no model call). Not rendered: `Certification.expires`. Dossiers: `docs/dev/diagnosis/judge-source-field-issuer.md`, `docs/dev/blast-radius/judge-source-field-issuer.md`.
- Left open for the owner to close.
