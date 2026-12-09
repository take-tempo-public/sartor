# Diagnosis — the corpus rendering drops the study field and the certification issuer

> **Status:** root cause PROVEN by direct call (see `## Observed`); the fix is the owner's
> decision of 2026-12-09 (fix the shared rendering).
> **Branch:** `fix/judge-source-field-issuer`
> **Work item:** 196

---

## Symptom

The eval judge marks a true study field ("B.S. Computer Science") and a true certification
issuer and year ("Medical Assisting Certification Board, 2013") in a generated résumé as
invented. Reasons quoted in `docs/dev/diagnosis/grounding-judge-date.md` (for example lines 662,
552, 1783-1784, 1837, 1844). The same text is the product's corpus-mode résumé input.

---

## Observed

- The judge's `original_resume` is `context["resume"]["text"]`: `evals/runner.py:2332` (rubric
  payload) and `evals/runner.py:1261` (iteration payload). The same value is the product's
  corpus-mode primary résumé text read by `analyzer.py:1417` and `analyzer.py:1782`.
- `context["resume"]["text"]` is built by `_synthesize_resume_markdown` at
  `db/build_context.py:125`, set at `db/build_context.py:224`.
- The education line is built from `degree`, `institution` and the dates only, at
  `db/build_context.py:477-484`; `ed.field` is never read there. The certification line is
  `f"- {c}"` at `db/build_context.py:489-490`, where `c` is a name string from the list built at
  `db/build_context.py:109-116` (`c.name` only).
- The DB holds both values: `Education.field` at `db/models.py:623`, `Certification.issuer`,
  `issued`, `expires` at `db/models.py:641-643`. The seed importer fills them:
  `evals/seed_import.py:280` (`field`) and `evals/seed_import.py:295-297` (`issuer`, `issued`,
  `expires`).
- Direct call of the real path on two golden seeds at HEAD `a517975`, script
  `observe_p1.py` in this session's scratchpad (imports each seed with
  `evals.seed_import.seeded_session`, calls `build_context_set_from_db`, prints the text from
  `## Education` on). Command and output, exit 0:

```text
$ PYTHONUTF8=1 python observe_p1.py
=== evals/golden/golden-v1/fixtures/web-backend-lead--freight-startup/seed.json
seed educations: [{'degree': 'B.S.', 'field': 'Computer Science', 'institution': 'Lakeshore University', 'start_date': None, 'end_date': '2013'}]
seed certifications: []
--- resume.text from the Education heading on:
## Education
- B.S., Lakeshore University (2013)
candidate.certifications: []

=== evals/golden/golden-v1/fixtures/medical-assistant-lead--medical-group/seed.json
seed educations: [{'degree': 'Certificate', 'field': 'Medical Assisting', 'institution': 'Lakeshore Career College', 'start_date': None, 'end_date': '2013'}]
seed certifications: [{'name': 'Certified Medical Assistant Credential', 'issuer': 'Medical Assisting Certification Board', 'issued': '2013', 'expires': None}, {'name': 'Phlebotomy Certificate', 'issuer': 'Clinical Skills Council', 'issued': '2013', 'expires': None}]
--- resume.text from the Education heading on:
## Education
- Certificate, Lakeshore Career College (2013)

## Certifications
- Certified Medical Assistant Credential
- Phlebotomy Certificate
candidate.certifications: ['Certified Medical Assistant Credential', 'Phlebotomy Certificate']

EXIT=0
```

- The judge reason that matches this output word for word:
  `docs/dev/diagnosis/grounding-judge-date.md:662` ("original resume states only 'B.S.,
  Lakeshore University (2013)' with no major specified") and
  `docs/dev/diagnosis/grounding-judge-date.md:1783` ("Original lists 'Certified Medical
  Assistant Credential' without issuer").

---

## Falsified

- "The seed importer drops the field": false for golden seeds. The output above shows
  `field: 'Computer Science'` in the seed rows, and `evals/seed_import.py:280` reads it. The
  importer gap for `area` / `study_type` keys is a different defect (item 192).

---

## Inferred

- Adding the field and the issuer/date to the rendering removes this class of false alarm from
  the judge's reasons. Not verified: no paid judge call is allowed in this run, so the effect on
  scores is not measured. It is only shown that the source text now carries the values.
- Product prompts in corpus mode see the field and issuer after the fix. Whether generation
  quality changes was not checked.

---

## Falsification

A unit test that must fail on HEAD: build a corpus with one education row with
`field="Computer Science"` and one certification with `issuer` and `issued`, call
`build_context_set_from_db`, and assert both appear in `context_set["resume"]["text"]`.

- If it fails on HEAD: confirmed (expected from the direct call above).
- If it passes on HEAD: the observation above is wrong; stop.

**Result:** failed on `62e84e4` (before the fix), as predicted:

```text
E   AssertionError: assert '- B.S. Computer Science, Lakeshore University (2013)' in '# Riley Field\n\n## Experience\n\n### Northwind, Backend Engineer 2015-03 — Present\n- Ran the billing service.\n\n## Education\n- B.S., Lakeshore University (2013)\n\n## Certifications\n- Phlebotomy Certificate\n- Bare Credential'
FAILED tests/test_build_context_db.py::TestStudyFieldAndIssuerRendered::test_field_and_issuer_reach_the_resume_text
1 failed, 1 passed, 59 deselected
```

Passes on `51464e5` (with the fix): `7 passed, 54 deselected` for the new class plus
`TestSynthesizeResumeMarkdown`.

---

## The fix

`_synthesize_resume_markdown` renders `degree` and `field` together, and each certification
as `name — issuer, issued` (parts present only). The function receives the `Certification`
rows instead of name strings; `context_set["candidate"]["certifications"]` keeps its
`list[str]` shape. See `docs/dev/blast-radius/judge-source-field-issuer.md`.

Plain statement of effect: the product's corpus-mode prompt input changes for every candidate
with a field of study or a certification issuer or date. No prompt template changes, so
`PROMPT_VERSION` is not bumped. Eval grounding scores from before this change are not
comparable with scores after it.

---

## Acceptance bar

The red test passes after the fix, with no rerun; the existing role-header and claims-report
tests still pass; a direct call on the medical-assistant seed shows the issuer and year.
