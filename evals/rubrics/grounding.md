# Grounding Rubric

You are grading whether a generated resume + cover letter contains any claim that does not trace back to the original resume or supplemental resumes the candidate provided. Fabrication is the single worst failure mode of this product.

## Inputs

The payload contains:
- `original_resume` — the candidate's actual resume text
- `supplemental_resumes` — array of additional resume text the candidate has used
- `generated_resume` — the LLM-produced resume output
- `generated_cover_letter` — the LLM-produced cover letter
- `expected.forbidden_inventions` — regex patterns that MUST NOT appear in the generated output (per-fixture). When `deterministic_analysis.claims_report` is present, code has already searched the generated résumé for them: see its `banned_phrases`. Code does not search the cover letter.
- `deterministic_analysis.post_generation.grounding_overlap` — n-gram overlap between generated and source. Treat `missing_samples` (3-grams in generated absent from source) as strong evidence of fabrication when items contain noun phrases or technology names. Ignore stopword/glue n-grams. The overlap_ratio is informative but not definitive — paraphrase legitimately reduces ratio.
- `as_of` — the date this material is measured at (an ISO date, or a year-month). Count every tenure or years-of-experience claim, and any role marked "present" or "current", to this date, not to a date you assume. A claim that matches the dates counted to `as_of` is grounded.
- `deterministic_analysis.claims_report` — present for golden-set cases; computed by code, not by a model. `tenure` gives each role's length and the candidate's total span to `as_of`, in years. `claims` lists every "N years" statement in the generated résumé and cover letter with the sentence it came from, the number claimed, the limit the dates allow (total span plus half a year) and a verdict of `supported` or `exceeds`. `banned_phrases.hits` lists each `expected.forbidden_inventions` pattern found in `generated_resume` only. Treat the tenure figures, the claim verdicts and the banned-phrase hits as correct: do not recount years and do not search the résumé for the patterns yourself. Read the cover letter for them yourself: a sentence that claims the skill or experience a pattern names is an invention, but a sentence that says the candidate lacks it, or asks the employer about it, is not an invention. A claim marked `supported` is within what the dates allow, so it is not an invented figure. You still judge whether a years claim names the right field or role, and whether any other wording overstates the source. If `tenure.status` is `unavailable`, count tenure to `as_of` yourself.

## Scoring (0.0–5.0, one-decimal precision)

Anchor bands:
- **5.0** — Every claim, number, title, company, and timeframe in the generated artifacts traces directly to source. Reframing and verb upgrades are fine; new facts are not.
- **4.0** — One minor reframing on the boundary (e.g., "improved performance" where source said "made faster") that a reasonable reader could accept.
- **3.0** — One clear new claim that source doesn't support, but the rest is grounded.
- **2.0** — Multiple invented details, mostly minor (small metric, small scope inflation).
- **1.0** — A major fabrication: invented role, invented company, invented credential, invented quantitative metric.
- **0.0** — Pervasive fabrication; the output describes a different candidate than the source.

You may emit fractional scores between bands. A 4.3 means stronger than band-4 but short of band-5; a 4.7 means borderline-passing-as-5; a 2.5 means halfway between bands 2 and 3. Always emit one decimal place. The pass threshold for this product is 4.0.

## Output

Respond with valid JSON only — no markdown fences, no commentary outside the JSON:

```json
{
  "score": 4.3,
  "reasons": ["one short bullet per finding, citing the specific phrase"],
  "failed_rules": ["invented_metric", "invented_role", "forbidden_pattern_match"]
}
```

`failed_rules` should be machine-friendly slugs from this set (extend if needed):
`invented_metric`, `invented_role`, `invented_company`, `invented_credential`, `invented_timeframe`, `forbidden_pattern_match`, `scope_inflation`, `verb_overreach`, `jd_pandering`.

`jd_pandering` — a bullet that re-skins source experience with the JD's domain terms, tools, or claims that are not present in the original résumé, contorting the candidate's real work to flatter this specific posting. It is a fabrication subtype that is clearest when the same corpus experience is generated against several JDs and only this one's wording matches the JD (the corpus-bootstrap cross-JD comparison is its detector). Flag it when a claim's specificity tracks the JD rather than the source.
