# Diagnosis — a résumé import brings in roles and skills and no education (item 105)

> **Status:** the stage where education is lost is PROVEN by a stage-by-stage trace. No fix is
> on this branch: every fix is either a prompt change or a new import step with product
> decisions in it, and the owner's instruction for this run was to stop and report in that case.
> **Branch:** `fix/education-import`

---

## Symptom

The owner imported a résumé on a first-run install (2026-09-02). Roles, bullets and skills
arrived. Education did not. The item asks which of two things happened: the education section
was never parsed, or it was parsed and never stored.

---

## Observed

Material for every run below: the committed synthetic résumé
`evals/fixtures/synthetic/pm-senior/resume.md`, whose Education section is one line naming a
B.A. in Economics. No real résumé was used and no model was called. The call under
`extract_experiences_and_skills` was replaced by a fake that answers with roles, skills **and**
an `education` key, the most generous answer a model could give.

- **O-1. The trace, as printed by the instrument** (a scratch test, run on `cb99d1da`, where
  `onboarding/`, `parser.py` and `blueprints/corpus/` are as on `main` at `0e3c2db1`):

  ```
  STAGE 1 parse: section headings=['Header', 'Summary', 'Experience', 'Education', 'Skills'] education line in text=True
  STAGE 2 response model fields: ['experiences', 'skills']
  STAGE 2 education line in the text sent to the model=True; handed on: 2 values, experiences=1 skills=['SQL', 'Figma']
  STAGE 3 route: status=201 keys=['alternate_titles_created', 'bullets_created', 'dropped_experiences', 'errors', 'experiences_created', 'experiences_dropped', 'experiences_merged', 'experiences_needing_month', 'filename', 'month_needed_experiences', 'skills_created']
  STAGE 3 rows before={'experience': 0, 'skill': 0, 'education': 0} after={'experience': 1, 'skill': 2, 'education': 0}
  CONFIG PATH rows after provisioning with education_summary set: {'experience': 0, 'skill': 0, 'education': 1}
  ```

- **O-2. The extraction call is told to ignore education.** The instrument printed the one
  line of `EXTRACT_EXPERIENCES_SYSTEM_PROMPT` that names it, at
  `onboarding/extract_experiences.py:100`: "If a section is non-experience and not a skills
  list (Education, Projects, Publications) — IGNORE IT. This call returns experiences + a
  flat skills list only. Other extractors handle the rest."

- **O-3. Four places in the product construct an `Education` row, and none is the résumé
  import.** `git grep -n "Education(" -- '*.py' ':!tests' ':!db/migrations'` printed:
  `blueprints/corpus/career_assets.py:120` (the manual add route), `db/models.py:612` (the
  class itself), `evals/seed_import.py:309` (eval seeding) and
  `onboarding/corpus_import.py:250` (the config's `education_summary`).

- **O-4. A new profile's config starts with an empty `education_summary`.**
  `blueprints/users.py:181` reads `"education_summary": "",` inside `create_user`.

- **O-5. The committed trace passes.**
  `python -m pytest tests/test_education_import_trace.py -p no:cacheprovider -o addopts= -q`
  printed `4 passed in 2.70s`. It asserts O-1 to O-2 stage by stage, so the finding can be
  re-checked.

- **O-6. All three synthetic résumés parse with an Education section.** A one-off
  `parse_resume` over `evals/fixtures/synthetic/*/resume.md` printed an `Education` heading for
  `data-scientist-junior` (7 lines), `pm-senior` (1) and `sre-mid-level` (1).

---

## Falsified

- **"The education section was never parsed."** It is parsed (O-1 stage 1, O-6), for a
  Markdown résumé. A `.docx` or `.pdf` résumé was not run: no committed one carries an
  education section this trace could use.
- **The item's own candidate mechanism: "education reaches proposal-and-review and is dropped
  there because it has no review lifecycle."** It never gets that far. The extraction call
  returns two things, roles and skills (O-1 stage 2), and nothing after it handles education.

---

## Inferred

- **What happened on the owner's machine on 2026-09-02 is this same path.** The trace shows
  that no upload can write an education row, whatever the résumé and whatever the model
  answers, so the owner's import could not have. The owner's actual run was not inspected.
- **"Other extractors handle the rest" names an extractor that was planned and not built.**
  Read from the prompt line and from O-3; the history of that line was not traced.
- **The model reads the education every time and is told to drop it**, so the tokens are
  already paid for on each import.

---

## Falsification

The trace is the experiment. Its two "gap" tests
(`test_stage_2_the_extraction_is_sent_the_education_and_hands_none_of_it_on` and
`test_stage_3_an_upload_writes_roles_and_skills_and_no_education_row`) pass today because the
gap is there. A fix turns them around: after it, an upload of the fixture must leave an
education row that holds the fixture's line.

---

## The fix

**None on this branch.** Three ways to close the gap, each with a decision in it that is the
owner's:

1. **The extraction call also returns education, and the import stores it.** The model already
   reads the section, so this adds output and no second call. It changes
   `EXTRACT_EXPERIENCES_SYSTEM_PROMPT`, which means a `PROMPT_VERSION` bump and an eval run.
   Prompt changes and paid runs were outside this run's authority.
2. **A deterministic step stores the parsed Education section's text as one row**, the way the
   config's `education_summary` is stored today. No model call and no prompt change. Decisions
   it needs: `Education` has no pending-review state, so the row would be live without the
   review every other imported thing gets; a section with several entries becomes one block of
   text for the person to split; a second résumé worded differently adds a second row.
3. **The import stays as it is and says so.** The upload answer and the page tell the person
   that education is not imported and is added by hand in the Career corpus tab.

Not a recommendation the trace can make by itself, but stated as a judgment: 1 gives structured
rows and fits how roles and skills already arrive; 2 is the cheapest to build and to run; 3 is
honest and leaves the gap.

---

## Acceptance bar

For whichever fix is chosen: an upload of `evals/fixtures/synthetic/pm-senior/resume.md`
leaves an education row holding that résumé's education line; the upload's answer counts it;
a second upload of the same file adds no second row; and the two "gap" tests in
`tests/test_education_import_trace.py` are turned around in the same commit.
