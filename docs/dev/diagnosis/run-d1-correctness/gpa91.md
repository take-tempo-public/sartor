# Run d1-correctness, unit gpa91

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.
Item 91; the owner's pick `a1-91`, "Show it in all four". No paid call; no prompt template, schema, golden cell, rubric
or guard changed.

## The finding that leads: no user can see this yet

The templates now agree, but **nothing in the app fills `education[].score`**. `git grep -w score` over
`json_resume.py`, `corpus_to_json_resume.py`, `parser.py`, `generator.py`, `db/`, `web_infra/` and `blueprints/corpus/`
finds it on an education entry only where `generator.py:934` reads it. The `Education` table has no such column
(`db/models.py:612`), and `_collect_education` sets none.

Worse, a GPA written in the resume text is lost. `md_to_json_resume` puts the line under an education entry in that
entry's `summary`, which no education renderer reads. Observed with an entry followed by `GPA: 3.9 / 4.0`:

```text
docx False
md download False
classic False
modern False
spacious False
tech False
```

(`True` would mean "3.9" is in that output.) Not fixed: which text counts as a score, and whether the corpus gets a field
for it (a schema change, outside this run), are the owner's to decide. No item filed (the board is at its ceiling);
`closeout` carries it.

## The item's evidence, re-checked at `f712462c`

Still true, and wider than the item's title: `modern.html`, `spacious.html` and `tech.html` all omit the score; only
`classic.html` rendered it.

## The `.docx` path

`generator.py:934` already writes the score as its own line under the entry, so the download and the preview now agree for a
document that carries one. The `.md` path (`json_resume_to_markdown`) does not write it. Left, because a document with a
score does not exist today and the parser would have to read it back as one.

## What changed

One line in each of the three templates, the same `<p class="score">` Classic uses, only when there is a score:

- Modern: its own line under the field of study.
- Spacious: its own line under the heading row.
- Tech: below the cleared title and date row.

No CSS changed. `classic.html` is untouched, so generated companions keep their skeleton version. None of the files is a gated
surface. The renderers of an education entry are the four templates and the `.docx` writer, as listed in
`docs/dev/blast-radius/b1-education-render.md`.

## Red first, then the fix

`tests/test_pdf_render.py::TestEducationScoreRender`, without the change: 3 failed (spacious, modern, tech), 14 passed, each
failure with

```text
E   assert 0 == 1
```

(the count of the score in the page). Classic and the `.docx` writer passed already. The absent, empty and null cases passed
before too; they guard against an empty element. With the change, that file and five neighbours (render parity, companions,
packaging, bundled templates, ATS structure): 175 passed. The four pages were also rendered in Chromium with their own CSS and
looked at, one entry with a score and one without: the score sits under its entry in each and leaves no gap when absent.

## Stops and refusals

None.

## Not seen

- A PDF file with a score. The PDF prints the same HTML; only the screen rendering was looked at.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
