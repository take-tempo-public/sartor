```toml
schema = 1
id = 91
kind = "item"
title = "spacious.html does not render education[].score while classic.html does"
status = "closed"
decision_owner = "user"
branches = ["fix/b1-education-render", "chore/run-d1-correctness"]
refs = [
  "personas/bundled/spacious.html",
  "personas/bundled/classic.html",
  "docs/dev/blast-radius/b1-education-render.md",
]
summary = "All four bundled personas now render education[].score; nothing in the app fills that field yet."
resolution = "Modern, Spacious and Tech render education[].score as Classic and the .docx writer do. Not covered: no code fills the field, so no user sees a score yet."
verified_by = [
  "tests/test_pdf_render.py::TestEducationScoreRender",
]
```

**Origin.** Observed by B1b's implementer while enumerating the education
render surfaces (blast-radius dossier `## Deferred`, first bullet), handed
to the closer for filing, filed by the invoking session at the sprint gate
(closer's `itemsFiled` was empty — recorded in item 84's run evidence).

**The gap.** `classic.html` renders `education[].score` (GPA);
`spacious.html` omits it. A different field with a different judgment behind
it than B1b's `studyType` work — Spacious may omit GPA deliberately (its
design is airier) or by the same drift that dropped `studyType` from two
personas. Nothing in the repo says which, so `decision_owner = "user"`:
decide intent first, then either render it or record the omission as a
design choice in the persona's own comments.

## Updates

### 2026-08-13 — filed during `fix/b1-education-render` (B1b) by the invoking session

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-91` (round 1, "The owner's picks, 2026-12-18"): "Show it in all four" (rec.).
- **Run:** D1, per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-28 -- closed on `chore/run-d1-correctness` (run `d1-correctness`, unit `gpa91`)

Still true when re-checked, and Modern and Tech omitted the score too. All three now render it when present. **Not covered:**
nothing in the app fills `education[].score`, and a GPA line typed in the resume text reaches no output. The evidence:
`docs/dev/diagnosis/run-d1-correctness/gpa91.md`.
