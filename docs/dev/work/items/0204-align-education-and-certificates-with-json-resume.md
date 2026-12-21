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

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Pull in before the alpha".
- Scope (owner, chat, "The owner's go-ahead on the scope recommendations, 2026-12-18"): "Item 204: run E, with the other migration, after a consumer list."
- **Run:** E ("204's migration"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
