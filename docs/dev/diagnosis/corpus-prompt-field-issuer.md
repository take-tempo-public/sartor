# Diagnosis — the corpus-mode prompt shows no study field and no certification issuer

> **Status:** PROVEN by direct call (see `## Observed`); the change is the owner's decision of
> 2026-12-10 (plan: show the stored field and issuer in `<candidate_profile>`).
> **Branch:** `fix/corpus-prompt-field-issuer`
> **Work item:** 202

---

## Symptom

For a candidate whose data is in the corpus database, the product prompts read
`<career_corpus>` and `<candidate_profile>`, not the résumé text. Neither block carries an
education's field of study or a certification's issuer or issued date, though the database
stores all three and the corpus-mode résumé text has carried them since item 196.

---

## Observed

- The `<candidate_profile>` block is built inline in `analyzer._stable_user_prefix`
  (`analyzer.py:1628-1642`). The certification line is
  `f"Certifications: {', '.join(candidate.get('certifications', []))}"` (`analyzer.py:1637`)
  and the education line is `f"Education: {candidate.get('education_summary', '')}"`
  (`analyzer.py:1638`).
- The two candidate keys it reads: `certifications = [c.name for c in cert_rows]`
  (`db/build_context.py:119`, names only) and `education_summary` from
  `_summarize_educations`, which is `"; ".join(ed.institution for ed in educations)`
  (`db/build_context.py:525-532`, institutions only).
- The same builder already writes the field and the issuer into `resume["text"]` (item 196):
  education lines at `db/build_context.py:487-500`, certification lines at
  `db/build_context.py:502-509`. The corpus-mode prefix does not read `resume["text"]`
  (`analyzer.py:1616-1626`, the `else` branch only; recorded in
  `docs/dev/diagnosis/judge-source-field-issuer.md`).
- Direct call, no model call, at `a2edc24` on this branch before any edit. The script imports
  each golden seed with `evals.seed_import.seeded_session`, calls
  `db.build_context.build_context_set_from_db(..., run_id="i202-observe")` with the
  fixture's `jd.txt`, then `analyzer._stable_user_prefix(ctx)`, and prints the
  `<candidate_profile>` block (script `i202/prefix202.py` in the session scratchpad; whole
  prefixes saved to `i202/before/*.prefix.txt`). Command and output for the example seed:

```text
$ PYTHONUTF8=1 python prefix202.py <repo> <out> medical-assistant-lead--medical-group ...
=== medical-assistant-lead--medical-group  PROMPT_VERSION=2026-10-17.2
candidate keys: ['certifications', 'education_summary', 'email', 'linkedin_url', 'name', 'notes', 'online_profile_text', 'phone', 'profile_text', 'skills', 'website_url']
<candidate_profile>
Name: Jordan Mehta
Email: jordan.mehta@example.com
Phone: (555) 010-1718
LinkedIn: linkedin.com/in/example-jordan-medical-assistant-lead
Website: 
Skills: Blood draws, EKG testing, Epic Systems, Injections, Medical coding, Prior authorizations, Specimen handling, Vital signs
Certifications: Certified Medical Assistant Credential, Phlebotomy Certificate
Education: Lakeshore Career College
Notes: 
</candidate_profile>
EXIT=0
```

  The seed row holds `field: 'Medical Assisting'` and the issuers `Medical Assisting
  Certification Board` and `Clinical Skills Council`, issued `2013`
  (`docs/dev/diagnosis/judge-source-field-issuer.md`, seed dump). None of them is in the
  block above.
- Six more seeds, same run (exit 0): `web-backend-lead--freight-startup`,
  `electrician-senior--industrial-contractor`, `hvac-technician-mid--residential-hvac`,
  `accounting-senior--distributor`, `data-ml-mid--health-research`,
  `hr-mid--community-hospital`. Each prints `Education: <institution>` only and
  `Certifications: <names>` only (or an empty `Certifications: ` line where the seed has none).
- Seed scan (script `i202/scan_seeds.py`, exit 0) over all golden-v1 fixtures:
  `seeds=132 with_field=132 with_issuer=77 degree_names_field_rows=0`. So every golden seed
  has a field the prompt does not show, 77 have an issuer it does not show, and no golden seed
  has a degree that already names its field (the doubled-text case below is reachable from the
  UI, not from the golden set).
- `evals/schemas/context_set.schema.json:21-37`: the `candidate` object has
  `"additionalProperties": true`, so two new candidate keys need no schema edit. The schema
  file is therefore NOT touched and no blast-radius dossier is needed for it.
- `Education.is_active` and `Certification.is_active` exist (`db/models.py:627`,
  `db/models.py:645`). `build_context_set_from_db` reads both tables with no `is_active`
  filter (`db/build_context.py:110-126`), while `corpus_to_json_resume._collect_education`
  and `_collect_certificates` filter `is_active=1` (`corpus_to_json_resume.py:938`,
  `corpus_to_json_resume.py:972`). Not changed here (outside item 202's scope); recorded on
  the new deferred item.

---

## Consumers considered

Grep-complete over the repo, excluding `docs/**`, `output/**`, `configs/**`, `resumes/**`.

**`json_resume.education_position_text`** (searched: `education_position_text`,
`split_education_position`, `EDUCATION_FIELD_SEPARATOR`, `studyType`):

- `generator.py:24`, `generator.py:927-929` — the `.docx` writer. Gets the new rule by calling
  the helper. Decision: no edit.
- `json_resume.py:781-784` — `json_resume_to_markdown` writes the position with the helper.
  Gets the rule. Consequence: a doubled row now serializes as the degree alone, so
  `md_to_json_resume` (`json_resume.py:391-401`, via `split_education_position`) reads it back
  as `area` only, with no `studyType`. Decision: accepted; the dropped text is already inside
  `area`, so nothing shown is lost. Pinned by a test.
- `db/build_context.py:54`, `db/build_context.py:494` — the corpus résumé text. Calls the
  helper; gets the rule. Decision: no edit at that line beyond the line-helper refactor.
- `personas/bundled/classic.html:116-125`, `spacious.html:108-112`, `modern.html:141-148`,
  `tech.html:133` — inline Jinja join of `area` and `studyType`. Decision: mirror the rule by a
  Jinja global (`education_study_type`) registered next to `date_range` in
  `pdf_render._register_date_range_global` (`pdf_render.py:71-87`), the one registration both
  persona render paths use (`pdf_render.py:147`, `pdf_render.py:214`; no other `Environment(`
  in the repo renders a persona). One function, so the templates cannot drift from the helper.
- Generated persona companions (`docx_to_persona_html._build_html`,
  `docx_to_persona_html.py:450-457`) are copies of `classic.html`. `skeleton_version()` is a
  content hash of that file (`docx_to_persona_html.py:469-480`), so editing `classic.html`
  marks every generated companion stale and they regenerate on the next resolve
  (`companion_stamp_is_current`, `:492-518`). Decision: no edit; this is the designed path.
  A companion not yet regenerated does not call the new global, so it cannot fail on it; it
  keeps the old doubled rendering until regenerated.
- `corpus_to_json_resume.py:919-950` — the mapping degree→`area`, field→`studyType`.
  NOT touched (owner constraint).
- `static/**` — negative: no `studyType`, `area` join or `education_position_text` in
  `static/`.
- `evals/**` — negative except `evals/TUNING_LOG.md:241` (prose describing item 196's line).
  No eval code calls the helper.
- `scripts/**` — negative.
- Tests: `tests/test_json_resume.py:18-460`, `tests/test_build_context_db.py:615-653`,
  `tests/test_pdf_render.py:162-259`, `tests/test_render_parity.py:231-280`,
  `tests/test_ats_structure.py:67`, `tests/test_corpus_to_json_resume.py:949-950`. All use
  distinct degree and field values except
  `tests/test_build_context_db.py:630` (`"B.S. in Computer Science"`, `"Computer Science"`),
  whose comment says the field prints twice; it compares two calls of the same helper, so it
  stays green, and its comment is updated.

**`candidate["certifications"]` and `candidate["education_summary"]`** (searched:
`education_summary`, `certifications` as a key, `education_lines`, `certification_lines`,
`CandidateInfo`, `candidate_profile`, `Certifications:`, `Education:`):

- `analyzer.py:1637-1638` — the prompt lines. Changed: the new keys print in their place when
  present and non-empty.
- `db/build_context.py:119`, `:191`, `:215-216` — the producer. Shapes kept.
- `hardening.py:32-48` (`CandidateInfo`) — the TypedDict. Two `NotRequired[list[str]]` keys
  added.
- `hardening.py:2300-2301` — the legacy file-based builder. Does not set the new keys, so the
  legacy prefix is byte-identical. No edit.
- `blueprints/generation.py:519`, `:661` — replace `context_set["candidate"]` with a copy of
  the same dict plus `profile_text`; the new keys ride along. No edit.
- `hardening.assemble_source_union` (`hardening.py:2672-`) — reads `resume["text"]`, which
  already carries the same lines (the new keys are built by the same helpers), so the
  grounding source and the prompt agree. No edit.
- `blueprints/users.py:147`, `onboarding/corpus_import.py:219-253`, `static/app.js:681`,
  `static/app.js:756`, `web_infra/openapi.py:123` — the user config's `education_summary` /
  `certifications`, a different object from the context's candidate dict. No edit.
- `evals/golden_set.py:1659`, `:1885`, `evals/golden_author.py:186`, `evals/seed_import.py:323`
  — the golden facts/seed `certifications` key, a different object. No edit.
- `evals/schemas/context_set.schema.json:21-37` — `additionalProperties: true`; no edit.
- Tests pinning the shapes: `tests/test_build_context_db.py:574` (list of names; kept),
  `tests/test_corpus_mode_prompt.py:44`, `tests/test_hardening.py:1135`,
  `tests/test_profile_fetch_route.py:68`, `tests/test_testuser_fixture.py:40`,
  `tests/test_corpus_import.py:80-122`. None asserts the absence of other keys.

---

## Falsified

_(Nothing yet.)_

---

## Inferred

- Showing the field and the issuer in `<candidate_profile>` lets the analyze and generate
  calls use them (for example, matching a JD that asks for a degree in a named field). Not
  measured: no model call is allowed in this run; the orchestrator runs the paid A/B.
- Because the new lines are produced by the same helpers as the résumé text's lines, the
  prompt shows nothing the grounding source union lacks.

---

## Falsification

Tests that must fail on `a2edc24`: a seeded corpus context with a field and an issuer must
show both in the prefix's `<candidate_profile>`; `education_position_text` must drop a field the
degree already names; each persona must render that row's field once; the candidate dict must
carry `education_lines` / `certification_lines` equal to the résumé text's lines.

---

## The fix

See `docs/dev/diagnosis/corpus-prompt-field-issuer-implementer.md`.

---

## Acceptance bar

The red tests pass after the change with no rerun; a legacy context's prefix is byte-identical;
a free end-to-end print of the example seed's prefix differs from the one above only in the
`Certifications:` and `Education:` lines.
