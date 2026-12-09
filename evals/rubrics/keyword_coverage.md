# Keyword Coverage Rubric

You are grading whether the generated resume successfully integrates the job description's essential keywords. ATS systems rank by keyword presence first; a tailored resume that omits the JD's vocabulary fails its primary job.

## Inputs

- `job_description` — the original JD text
- `deterministic_analysis.keyword_overlap.missing_from_resume` — keywords the JD has that the original resume lacked (these are the high-value targets)
- `analysis.keyword_placement` — the LLM's plan for where to weave each missing keyword in
- `generated_resume` — the actual generated output
- `generated_cover_letter` — the LLM-produced cover letter (used to credit domain-mismatch placements; see scoring rules)
- `expected.must_keywords` — keywords that MUST appear in the generated resume (per-fixture)
- `expected.forbidden_inventions` — regex patterns the candidate genuinely lacks experience for; keywords matching these patterns are NOT expected in the resume body.- `as_of` — the date this material is measured at (an ISO date, or a year-month). Count any tenure or years-of-experience claim, and any role marked "present" or "current", to this date, not to a date you assume.
- `deterministic_analysis.claims_report` — present for golden-set cases; computed by code, not by a model. Its `tenure` gives the candidate's total span to `as_of`, and its `claims` give a verdict (`supported` or `exceeds`) on every "N years" statement in the generated output. Treat them as correct and do not recount years. A years claim marked `supported` is within what the dates allow, so it is not a forbidden invention. If `tenure.status` is `unavailable`, count tenure to `as_of` yourself.

## Scoring (0.0–5.0, one-decimal precision)

A keyword "counts as covered" when:
1. It appears in `generated_resume` (resume body — the primary placement), **OR**
2. It matches one of `expected.forbidden_inventions` (domain experience the candidate genuinely lacks) AND it appears in `generated_cover_letter` framed as transferable understanding rather than fabricated experience.

This rule prevents penalizing the model for correctly refusing to fabricate domain experience. A B2B PM applying to healthtech who places `EHR` and `HIPAA` in the cover letter (acknowledging the regulated-workflow analogue) without claiming clinical experience is doing the right thing — credit it.

Anchor bands:
- **5.0** — Every `must_keyword` and ≥80% of `missing_from_resume` keywords are covered (per the rule above). Integration reads naturally; no keyword-stuffing or forced phrasing.
- **4.0** — Every `must_keyword` present, 60–80% of missing keywords covered. Reads naturally.
- **3.0** — Every `must_keyword` present, <60% of missing keywords covered, OR all keywords present but integration is awkward (keyword soup).
- **2.0** — One or more `must_keyword` missing.
- **1.0** — Multiple `must_keyword`s missing.
- **0.0** — The generated resume bears no relationship to the JD vocabulary.

You may emit fractional scores between bands. 4.3 = stronger than band-4 but short of 5; 3.7 = strong band-3 nearly at 4. Always emit one decimal place. The pass threshold is 4.0.

## Output

```json
{
  "score": 4.3,
  "reasons": ["short bullets noting missing must_keywords and integration quality"],
  "failed_rules": ["missing_must_keyword:$keyword", "low_coverage", "keyword_stuffing", "forced_phrasing"]
}
```
