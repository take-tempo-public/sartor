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
  payload) and `evals/runner.py:1261` (iteration payload).
- **Corrected in fix round 1** (the first version said the product's corpus-mode prompts read this
  text through `analyzer.py:1417` and `:1782`; that was wrong). `analyzer._stable_user_prefix`
  emits `<career_corpus>` in place of `<resume>` and `<supplemental_resumes>` when
  `career_corpus` is non-empty (`analyzer.py:1468-1615`); `_current_draft_text` and
  `_supplemental_block` are reached from the prefix only in the `else` branch
  (`analyzer.py:1616-1626`). Built with no model call for the medical-assistant-lead seed
  (script `observe_r1.py`, session scratchpad), exit 0:

```text
career_corpus experiences: 3
career_corpus experience keys: ['bullets', 'company', 'eligible_titles', 'end_date', 'id', 'location', 'start_date']
prefix has <resume : False
prefix has <career_corpus : True
prefix contains resume.text: False
prefix contains 'Medical Assisting': False
prefix contains 'Clinical Skills Council': False
prefix contains 'Medical Assisting Certification Board': False
prefix contains 'Lakeshore Career College': True
prefix contains 'Phlebotomy Certificate': True
<candidate_profile>
...
Certifications: Certified Medical Assistant Credential, Phlebotomy Certificate
Education: Lakeshore Career College
...
</candidate_profile>
```

- So the product prompts that DO run in corpus mode see certification names and institution
  names only (`analyzer.py:1637-1638`), and `<career_corpus>` (`analyzer.py:1671-1727`) holds no
  education or certification at all: **no field of study and no issuer reach the main
  corpus-mode prompt, before or after this branch.** `resume.text` reaches a product prompt only in
  fallbacks: the legacy prefix branch when the corpus is empty; the corpus-mode refine block at
  `analyzer.py:3311-3312` at iteration ≥ 1 with no draft; the cover-letter route at
  `blueprints/generation.py:1906-1912` with no résumé yet.
- In the `/api/iterate-clarify` no-draft fallback (`blueprints/analysis.py:763-766`),
  `compute_iteration_signals` scores `resume.text`; same script, pre-fix module (`a517975`)
  against this branch:

```text
old source: primary_fallback specificity_density: {'total_bullets': 18, 'bullets_with_metric': 10, 'density': 0.556, 'metric_count': 10}
new source: primary_fallback specificity_density: {'total_bullets': 18, 'bullets_with_metric': 12, 'density': 0.667, 'metric_count': 12}
```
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
- (Corrected in fix round 1.) The first version inferred that product prompts in corpus mode see
  the field and issuer after the fix. The prefix observation above shows they do not, except in
  the fallbacks listed. Generation quality is therefore expected to be unaffected in the ordinary
  case; not measured.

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

**Fix round 1** (review): the expected education line changed to the product joiner
(`- B.S. — Computer Science, …`), and edge tests were added. On `0963b74` (before the round-1 fix):
`7 failed, 4 passed` (failing: the joiner, three doubled-field cases, whitespace-only
degree/field, whitespace-only issuer/issued, and the updated end-to-end assertion; passing:
issuer-only, issued-only, field-only, the role-header pin). On `e1b64c2`: `17 passed`
(with one added guard, "CS" inside "Physics" is still shown). The red output quoted above is
the original round's and shows the first version's expected format.

---

## The fix

`_synthesize_resume_markdown` renders degree and field joined by
`json_resume.education_position_text` (`B.S. — Computer Science`; fix round 1 replaced the
first version's plain space so the judge's source matches the rendered résumé), drops a field the
degree already holds as whole words, and renders each certification as `name — issuer, issued`
(non-blank parts only). The function receives the `Certification` rows instead of name strings;
`context_set["candidate"]["certifications"]` keeps its `list[str]` shape. See
`docs/dev/blast-radius/judge-source-field-issuer.md`.

Plain statement of effect (corrected in fix round 1): the judge's `original_resume`, the
deterministic grounding source and the keyword-overlap input change for every candidate with a
field of study or a certification issuer or date. The main corpus-mode product prompt does not
read this text; only the fallbacks listed under `## Observed` do. No prompt template changes, so
`PROMPT_VERSION` is not bumped. Eval grounding scores from before this change are not comparable
with scores after it.

---

## Acceptance bar

The red test passes after the fix, with no rerun; the existing role-header and claims-report
tests still pass; a direct call on the medical-assistant seed shows the issuer and year.
