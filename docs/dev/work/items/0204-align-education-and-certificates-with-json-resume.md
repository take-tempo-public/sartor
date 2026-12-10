```toml
schema = 1
id = 204
kind = "item"
title = "Optional: align education and certificates with the JSON Resume fields"
status = "deferred"
decision_owner = "user"
blocked_on = "owner chose on 2026-12-10 to write this up as an optional future item and not build it with item 202"
branches = ["fix/corpus-prompt-field-issuer"]
refs = [
  "corpus_to_json_resume.py",
  "json_resume.py",
  "db/build_context.py",
  "db/models.py",
  "static/app.js",
  "docs/dev/diagnosis/b1-education-render.md",
  "docs/dev/diagnosis/corpus-prompt-field-issuer.md",
  "docs/dev/work/items/0202-career-corpus-prompt-block-lacks-field-and-issuer.md",
]
summary = "Education and certificates map to JSON Resume loosely (swapped area/studyType, unstored fields); optional alignment."
```

Filed on 2026-12-10 from item 202's plan, on `fix/corpus-prompt-field-issuer`. Optional: nothing here is broken for a user today, and nothing is started. Line numbers checked at `5f20de8`.

- **The swapped `area` / `studyType` mapping.** `corpus_to_json_resume._collect_education` maps `Education.degree` to `area` and `Education.field` to `studyType` (`corpus_to_json_resume.py:947-950`), the reverse of the JSON Resume convention, where `studyType` is the degree and `area` the field. Every renderer shows both and never reorders the pair (`json_resume.education_position_text`, docstring). Flipping the mapping needs a data audit first: which column real users' rows actually hold which value in (`docs/dev/diagnosis/b1-education-render.md` F-2).
- **Standard fields the database does not store.** Education `url`, `score` and `courses`; certificate `url`. The Classic persona already renders `ed.score` when present (`personas/bundled/classic.html:136`), but nothing fills it.
- **`Certification.expires` has no standard slot.** The column exists (`db/models.py:643`) and the seed importer fills it, but JSON Resume's certificate has a single `date`, so `_collect_certificates` leaves it out (`corpus_to_json_resume.py:960-967`) and the résumé text never prints it.
- **The degree box invites the field.** The add-education form's Degree input has the placeholder `'e.g. B.S. Computer Science'` (`static/app.js:4853`) while a separate "Field of study (optional)" input sits on the next line (`static/app.js:4854`; the edit form's field input is at `:4889`). Item 202 made the shared joiner print a field the degree already names only once, which hides the symptom; the input design is unchanged.
- **Observed, not fixed: retired education and certification rows reach the context.** `Education.is_active` and `Certification.is_active` exist (`db/models.py:627`, `db/models.py:645`). `build_context_set_from_db` reads both tables with no `is_active` filter (`db/build_context.py:110-126`), so a retired row still reaches `resume["text"]`, `candidate["certifications"]`, `education_summary` and, since item 202, `education_lines` / `certification_lines`. The résumé renderer filters them (`corpus_to_json_resume.py:938` and `:972`, `is_active=1`). Not measured whether any user has a retired education or certification row. A fix is small but changes the prompt input and the judge's source for such a user.

## Updates

### 2026-12-10 -- filed on fix/corpus-prompt-field-issuer
