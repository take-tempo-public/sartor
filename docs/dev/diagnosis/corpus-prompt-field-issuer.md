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

## End-to-end, before and after (no model call)

The same script and seven seeds, run again on `5f20de8` (the fix commit), whole prefixes saved
to `i202/after/*.prefix.txt`; then `i202/diff202.py` (exit 0) diffs each pair line by line and
counts any changed line that is not a `Certifications:` / `Education:` line or a new `- ` line
under them. Output, exit 0 (each file's `--- before` / `+++ after` header pair left out here):

```diff
=== accounting-senior--distributor.prefix.txt: 59 -> 62 lines
@@ -55,4 +55,7 @@
 Skills: Accounts payable, Accounts receivable, Audit support, Financial statements, Fixed asset tracking, Microsoft Excel, Month-end close, QuickBooks
-Certifications: Bookkeeping Certificate, Certified Public Accountant Licence
-Education: State University
+Certifications:
+- Bookkeeping Certificate — Accounting Training Council, 2019
+- Certified Public Accountant Licence — State Board of Accountancy, 2024
+Education:
+- B.S. — Accounting, State University (2019)
 Notes: 
=== data-ml-mid--health-research.prefix.txt: 49 -> 50 lines
@@ -46,3 +46,4 @@
 Certifications: 
-Education: Ridgeway College
+Education:
+- B.S. — Statistics, Ridgeway College (2023)
 Notes: 
=== electrician-senior--industrial-contractor.prefix.txt: 58 -> 63 lines
@@ -54,4 +54,9 @@
 Skills: Blueprint reading, Circuit testing, Code compliance, Conduit bending, Grounding and bonding, Lighting installation, Load calculations, Troubleshooting
-Certifications: Apprentice Registration Card, Construction Safety Card, Journeyman Electrician Licence, Master Electrician Licence
-Education: Northern Plains Electrical Training Center
+Certifications:
+- Apprentice Registration Card — State Apprenticeship Council, 2017
+- Construction Safety Card — Safety Training Council, 2017
+- Journeyman Electrician Licence — State Licensing Board, 2017
+- Master Electrician Licence — State Licensing Board, 2019
+Education:
+- Apprenticeship Certificate — Electrical Construction, Northern Plains Electrical Training Center (2017)
 Notes: 
=== hr-mid--community-hospital.prefix.txt: 51 -> 53 lines
@@ -47,4 +47,6 @@
 Skills: ADP Workforce Now, Applicant tracking, Compliance reporting, Interview scheduling, Job postings, New hire onboarding, Payroll coordination, Workday
-Certifications: HR Practitioner Certificate
-Education: Lakeshore University
+Certifications:
+- HR Practitioner Certificate — Workforce Practice Society, 2024
+Education:
+- B.S. — Human Resource Management, Lakeshore University (2022)
 Notes: 
=== hvac-technician-mid--residential-hvac.prefix.txt: 51 -> 54 lines
@@ -47,4 +47,7 @@
 Skills: Brazing and soldering, Building automation, Electrical testing, Furnace repair, Leak testing, Load calculations, Preventive maintenance, Thermostat installation
-Certifications: Refrigerant Compliance Certificate, HVAC Technician Licence
-Education: Northern Plains Technical College
+Certifications:
+- Refrigerant Compliance Certificate — Environmental Compliance Board, 2022
+- HVAC Technician Licence — State Licensing Board, 2023
+Education:
+- Certificate — Heating and Cooling Technology, Northern Plains Technical College (2022)
 Notes: 
=== medical-assistant-lead--medical-group.prefix.txt: 59 -> 62 lines
@@ -55,4 +55,7 @@
 Skills: Blood draws, EKG testing, Epic Systems, Injections, Medical coding, Prior authorizations, Specimen handling, Vital signs
-Certifications: Certified Medical Assistant Credential, Phlebotomy Certificate
-Education: Lakeshore Career College
+Certifications:
+- Certified Medical Assistant Credential — Medical Assisting Certification Board, 2013
+- Phlebotomy Certificate — Clinical Skills Council, 2013
+Education:
+- Certificate — Medical Assisting, Lakeshore Career College (2013)
 Notes: 
=== web-backend-lead--freight-startup.prefix.txt: 59 -> 60 lines
@@ -56,3 +56,4 @@
 Certifications: 
-Education: Lakeshore University
+Education:
+- B.S. — Computer Science, Lakeshore University (2013)
 Notes: 
lines changed outside the two profile lines: 0
```

Nothing else in any of the seven prefixes changed: the `<job_description>`, `<career_corpus>`
and the rest of `<candidate_profile>` are byte-identical before and after. A seed with no
certifications keeps the old empty `Certifications: ` line (the empty-list rule). None of the
new lines shows doubled text, an empty part, a stray separator or `None`.

---

## Acceptance bar

The red tests pass after the change with no rerun; a legacy context's prefix is byte-identical;
a free end-to-end print of the example seed's prefix differs from the one above only in the
`Certifications:` and `Education:` lines.

---

## Review (2026-12-09, a fresh Sonnet reviewer told to refute the diff)

The reviewer's report is its own account; the orchestrator re-ran only what the "Fixed" rows
cite. No blocker was found in the code.

**Fixed on this branch** (red tests first: `3 failed, 16 passed`, then `293 passed` over
`tests/test_json_resume.py tests/test_corpus_mode_prompt.py tests/test_pdf_render.py
tests/test_build_context_db.py tests/test_render_parity.py tests/test_prompt_hash_gate.py`,
exit 0; `python -m mypy .` exit 0; `python -m scripts.prompt_lock --check` exit 0):

- **The same field in another Unicode form was printed twice.** The comparison casefolded
  and collapsed whitespace only, so a decomposed `é` or a full-width letter did not match.
  `json_resume._fold_collapsed` now applies NFKC before and after the casefold
  (`TestEducationFieldNotRepeated`, two new rows).
- **A row with no text reached the prompt as an empty `- ` line**, and a list holding only
  such a line displaced the old names-only line. `analyzer._stable_user_prefix` now skips
  blank lines (`test_blank_lines_are_not_printed`). `PROMPT_VERSION` stays `2026-12-10.1`:
  that version has not been sent to a model or merged.
- `docs/dev/eval-redesign-design.md` called `2026-10-17.2` "the current version".

**Read and left as built:**

- A trailing dot, a hyphen or a plural keeps the field (`Computer Science.` against
  `Computer Science`; `Computer-Science`; `Computer Sciences`). The old behaviour printed
  both, so nothing is lost.
- A short generic field inside a longer degree is dropped (`Science` in `Computer Science`,
  `Arts` in `Master of Arts`). The text is still in the degree.
- `hardening.py` (the `CandidateInfo` keys) and `pdf_render.py` (the Jinja global) were
  outside the plan's list and are both needed: the typed dict is assigned the new keys, and
  the templates cannot import the function. Every persona `Environment` registers the global;
  the cover-letter shell has no education section.
- `assemble_source_union` reads `resume["text"]`, which already carries the same lines from
  the same helpers, so the grounding metric sees the issuer and the field.
- Retired education and certification rows now reach the prompt with their issuer, field and
  dates (they reached it by name before). Recorded on item 204; not changed here.
- `evals/schemas/context_set.schema.json` does not list the two new keys; it allows extra
  candidate keys.

**Not verified by the review:** the red commit's `14 failed` figure (the reviewer did not
check it out); the full gate and the UX tier; the `render_pdf` path under Chromium (read, not
run); any effect on model output.
