# Education degree and field rendering

> **Audience:** `dev`
> **Concept:** how an education entry's degree and field of study travel from
> the corpus to a rendered résumé line, and why both fields are shown together
> (unless the degree already names the field) with a single canonical separator
> in every format except the Modern persona.
> **Sources:** [`corpus_to_json_resume.py`](../../../corpus_to_json_resume.py),
> [`json_resume.py`](../../../json_resume.py),
> [`generator.py`](../../../generator.py),
> [`docs/dev/diagnosis/b1-education-render.md`](../../dev/diagnosis/b1-education-render.md).
> **Grounding:** per [`SCHEMA.md`](../SCHEMA.md); conclusions tagged `[synthesis]`.

---

## The field mapping: corpus → JSON Resume

The corpus stores three discrete education fields: `institution`, `degree`, and
`field` of study. When building a JSON Resume document,
[`corpus_to_json_resume.py:_collect_education`](../../../corpus_to_json_resume.py)
maps them as follows:

- `Education.degree` → JSON Resume `area`
- `Education.field` → JSON Resume `studyType`
- `Education.institution` → JSON Resume `institution`

**This mapping reverses the JSON Resume convention**, where `studyType` is
defined as the degree and `area` as the field of study
(the `_collect_education` docstring in
[`corpus_to_json_resume.py:_collect_education`](../../../corpus_to_json_resume.py)). The
reversal is deliberate and **not flipped**: the canonical comment explains that
answering which column *really* holds which would require a data audit of stored
`Education` rows (owner constraint, per
[`corpus_to_json_resume.py:_collect_education`](../../../corpus_to_json_resume.py)).
Instead, every renderer shows **both** fields, except that a field of study the
degree already names is printed once (item 202, below); all but the Modern
persona join them with a single canonical separator `[synthesis]`.

## The canonical joiner: `education_position_text`

The single presentation-boundary helper for joining the two fields is
[`json_resume.py:education_position_text`](../../../json_resume.py). It takes a JSON Resume education entry and returns a position string
combining `area` and `studyType`:

```python
area = str(entry.get("area") or "").strip()
parts = [area, education_study_type(entry)]
return EDUCATION_FIELD_SEPARATOR.join(p for p in parts if p)
```

The `studyType` it joins comes from
[`json_resume.py:education_study_type`](../../../json_resume.py), which returns
the stripped `studyType`, or `""` when the NFKC-normalized, casefolded,
whitespace-collapsed text of `studyType` appears in `area` (folded the same
way) as a whole run, the characters on each side being neither a word
character nor a dot. So `"B.S. in Computer Science"` with `studyType`
`"computer  science"` omits the field, while `"B.S. Physics"` with `"CS"`
keeps it. An empty `area` drops nothing, and `area` itself is never changed
(item 202: a field the degree already names is printed once) `[synthesis]`.

The separator is [`json_resume.py:EDUCATION_FIELD_SEPARATOR`](../../../json_resume.py),
defined as `" — "` (em dash, U+2014, deliberately not the en dash
U+2013 used by `format_date_range` for dates). The two dashes stay
distinguishable so that when an institution is present, the em dash never
collides with the institution/position boundary split
(the comment above [`json_resume.py:EDUCATION_FIELD_SEPARATOR`](../../../json_resume.py))
`[synthesis]`.

This is the same "one canonical helper at the presentation boundary" arrangement
that `format_date_range` already follows — and for the same historical reason:
before `fix/b1-education-render` (2026-08-13), Classic, Spacious, the `.docx`
writer, and the markdown round-trip had each silently dropped `studyType`
entirely; Modern and Tech had not (`corpus_to_json_resume.py:_collect_education`)
`[synthesis]`.

The inverse helper [`json_resume.py:split_education_position`](../../../json_resume.py)
parses the joined line back into `(area, studyType)` for
round-trip fidelity `[synthesis]`.

## Rendering: `.docx` and all other formats

**`.docx` generation.** [`generator.py:_write_docx_from_json_resume`](../../../generator.py)
renders education entries by calling
[`education_position_text`](../../../generator.py) directly when building the
entry header. This ensures the `.docx` education line is the same string the
preview and `.md` render (the comment above that call) `[synthesis]`.

**Corpus résumé text and the prompt.**
[`db/build_context.py:_education_line`](../../../db/build_context.py) also calls
`education_position_text`. Its line goes into the corpus-mode résumé text and
into the `education_lines` the prompt's `<candidate_profile>` prints, so both
follow the same rule `[synthesis]`.

**Markdown round-trip.** [`json_resume.py:json_resume_to_markdown`](../../../json_resume.py)
emits education entries as `"Institution, Area — StudyType"` with the em-dash
join (it calls [`education_position_text`](../../../json_resume.py) for the part
after the institution; per diagnosis F1
[`docs/dev/diagnosis/b1-education-render.md`](../../dev/diagnosis/b1-education-render.md)).
The parser [`json_resume.py:_entry_from_chunk`](../../../json_resume.py) (its
`education` branch calls `split_education_position`) splits the h3 header back
apart, so a `studyType` that was printed survives the round-trip; one left out
because the degree already names it reads back as `area` alone `[synthesis]`.

**Bundled personas (HTML/PDF).** The persona Jinja2 templates (`classic.html`,
`spacious.html`, `modern.html`, `tech.html`) render `area` and `studyType`.
Each reads the field through [`json_resume.py:education_study_type`](../../../json_resume.py),
registered as a Jinja global by
[`pdf_render.py:_register_date_range_global`](../../../pdf_render.py), so the
templates apply the same rule `education_position_text` does. `classic.html`,
`spacious.html` and `tech.html` put the two inline with an em-dash separator
written in the template; `modern.html` puts `studyType` in its own paragraph
under the header, with no separator. Neither field is reordered
([`docs/dev/diagnosis/b1-education-render.md`, "The fix"](../../dev/diagnosis/b1-education-render.md#the-fix))
`[synthesis]`.

All four templates also print an entry's `score` on its own line when it has one (item 91),
as the `.docx` writer does. Nothing in the app fills that field: the corpus has no column for
it, and a GPA line typed under an education entry in the résumé text does not appear in any
output ([`docs/dev/diagnosis/run-d1-correctness/gpa91.md`](../../dev/diagnosis/run-d1-correctness/gpa91.md)).

## Known edge cases

**Institution-less entries.** When `institution` is absent, the emitted markdown
is just `"Area — StudyType"` (no leading comma). The markdown parser's fallback
([`json_resume.py:_split_h3_header`](../../../json_resume.py)) then treats the whole string as the
name/position boundary and re-parses it, moving `studyType`'s value into the
`area` key. This is **not a regression** — pre-fix the field was dropped
entirely; post-fix it survives, re-keyed (`docs/dev/diagnosis/b1-education-render.md:F1`,
under "Known limits (C-0)") `[synthesis]`. The shape is not reachable from the product's own
forms today (the corpus rejects empty `institution` at create/edit per
[`create_education`](../../../blueprints/corpus/career_assets.py) and
[`update_education`](../../../blueprints/corpus/career_assets.py)), and fixing it would require
changing `_split_h3_header`'s shared fallback, which serves `work`/`project`
entries too — deliberately left for a separate work item, per the same
section of the diagnosis `[synthesis]`.

## Related

- [[document-rendering]] — the full render pipeline this education line feeds into.
- [[career-corpus]] — where education data originates and is curated by the user.
- [[deterministic-llm-boundary]] — why this path is deterministic (no LLM call).
