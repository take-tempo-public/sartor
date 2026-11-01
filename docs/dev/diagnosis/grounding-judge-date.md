# Diagnosis — the eval judge marks correct years-of-experience claims as inventions

> **Status:** hypothesis only. The cause (the judge payload carries no current date) is inferred; the probe below has not run.
> **Branch:** `fix/grounding-judge-date`

---

## Symptom

In item 194's 28-fixture calibration subset, the judge scored four generated résumés as claiming more years of experience than the candidate has, though the year counts are right for October 2026. Grounding scored 1.0 to 1.5 on three cells. The deterministic `fabricated_specifics` check flagged none of them.

---

## Observed

All records are under `evals/results/calibration-2026-10/<fixture>/<timestamp>.jsonl` (gitignored; local to the machine that ran the sweep). Quotes are from the `reasons` field of each record, read by `show_years.py` (scratch).

- **Judge records, `status=ok`, `fabricated_specifics_rate=0.0` on every one:**
  - `admin-assistant-mid--freight-company/20261101_025344Z.jsonl`, grounding **1.0**: "Generated summary claims '5 years of experience' but source shows only ~2.8 years (10/2021–05/2024 at Neighborhood Table, 05/2024–Present at Elmstead)".
  - `medical-assistant-lead--medical-group/20261101_031451Z.jsonl`, grounding **1.5**: "claims '13 years of experience' but employment history spans only ~11 years (2013-07 to present)". `keyword_coverage` 3.2 says the same.
  - `registered-nurse-lead--childrens-hospital/20261101_032302Z.jsonl`, grounding **1.0**: "'12 years in clinical care' when source dates (2014–present) total approximately 10 years". Its `keyword_coverage` record on the same payload says "~9 years".
  - `web-backend-lead--freight-startup/20261101_001009Z.jsonl`: grounding **4.8** ("13 years in software ... original resume dates span 2013-12 to present (~11 years)"); `keyword_coverage` 3.8, failed rule `years_claim_ungrounded:13_years_vs_calculated_11_years`.
- **Start dates and the counts they give to 2026-10-31** (earliest role start in each `evals/golden/golden-v1/fixtures/<fixture>/resume.md` experience headers): admin-assistant Oct 2021 = 5.0 years (output "5"); medical-assistant Jul 2013 = 13.3 ("13"); registered-nurse Aug 2014 = 12.2 ("12"); web-backend Dec 2013 = 12.9 ("13"). The outputs' counts are right for the run date.
- **The judge's counts are what the same dates give to 2023 or 2024, not to 2026:** 2.8 years from Oct 2021 is about Aug 2024; 11 from Jul 2013 and from Dec 2013 is 2024 to 2025; 10 and 9 from Aug 2014 are 2024 and 2023. The two counts the judge gave for the nurse payload (10 in one call, 9 in another) differ by a year between rubrics on identical input.
- **What the judge is given as `original_resume`:** the cell's corpus rendered by `db/build_context.py:417-487` (`_synthesize_resume_markdown`), not `resume.md`. It has no Summary section and writes each role as `### <company>, <title> <start> — <end or Present>`. The judge's quotes ("2013-07 to present", "10/2021–05/2024") match that format. The payload has no date field (`evals/runner.py:2276-2288`).
- **Where the output's year count comes from:** golden-v1 summaries are authored text with the count baked in (`evals/golden_set.py:1864`, "about {years} years of experience"), against a fixed clock `ASOF = "2026-10"` (`evals/golden_set.py:60`). The judge sees the claim in `generated_resume` and only dates in `original_resume`, so it has to subtract.
- **The judge also cited forbidden patterns that the claim does not match.** The medical-assistant `expected.json` has `forbidden_inventions` `"managed [0-9]+"` and `"10\\+ years"`; the judge's reasons say the "13 years" claim violates both. "13 years" matches neither (the second needs a literal "10+ years").

- **Free check before any spend (`probe_date.py --dry`, scratch; builds each fixture's real context from `seed.json` with `seeded_session` + `_build_context_from_seed`, no model call):** for all four fixtures the `original_resume` the judge receives has no `## Summary` heading and the word "years" does not occur in it. Role headers read, for example, `### Elmstead Partners, Administrative Assistant 2024-05 — Present` and `### Neighborhood Table Services, Office Assistant 2021-10 — 2024-05`; the earliest roles are `2013-07` (medical-assistant), `2014-08` (nurse) and `2013-12` (web-backend). So the judge is given dates only, and the claim only in the output.
- **Owner decision (chat, 2026-10-31): golden cells are given the golden set's own `ASOF` (`evals/golden_set.py:60`, `"2026-10"`, "the dataset's own 'now'. A fixed month, never the clock") as the judge's date.** Every other suite gets the run date. The field is named `as_of`, not `as_of_date`, because for golden cells it is a month.

---

## Falsified

- **"The judge counted only the current role."** Medical-assistant's current role starts Nov 2019 (`resume.md`, experience header): about 7 years to October 2026, about 5 to 2024. The judge said ~11.
- **"The source résumé states the years, so the judge saw the claim and called it invented."** This was in the plan I wrote first, and it was wrong: `resume.md` states them (line 7 of each), but the judge is not given `resume.md` (see Observed). Caught before any spend by reading `db/build_context.py` after noticing the judge's missing n-gram `'5 years of'`.

---

## Inferred

- The judge counts "present" to its own idea of now, which is around 2023 to 2024, because nothing in the payload tells it the date. **Unproven.** Consistent with the count spread above (2.8, 9, 10, 11).
- The forbidden-pattern misreadings are a separate contributor. If they are, a date line would not remove them, and the probe's arm B would still flag some claims.

---

## Probe (design written before it runs; the run is capped at $0.60, approved by the owner on 2026-10-31)

A scratch script calls the real `runner._grade` with the real rubric text on the four fixtures above. Free setup first: build each fixture's real context with `seeded_session` and `_build_context_from_seed` (no model call) and take `context["resume"]["text"]` as `original_resume`, so the judge sees what it saw in the sweep.

Payload shape is that of `runner.py:2276`. Declared simplifications: `analysis`, `deterministic_analysis` and the clarify fields are empty (the real run's `grounding_overlap.missing_samples` is absent), and `generated_resume` is the cell's `resume.md` (the reference rendering, which carries the summary's year claim), not the text the sweep produced (not kept).

| Arm | `as_of` (placed right after `fixture`) | rubric text | `generated_resume` |
|---|---|---|---|
| A | none | current `grounding.md` | `resume.md` as is |
| B | `2026-10` (what the fix sends for a golden cell) | scratch copy of `grounding.md` plus the one bullet the fix will land | `resume.md` as is |
| C (control) | `2026-10` | as B | the summary's year count raised by 3 |

The bullet, as probed: "`as_of` — the date this material is measured at (an ISO date, or a year-month). Count every tenure or years-of-experience claim, and any role marked "present" or "current", to this date, not to a date you assume. A claim that matches the dates counted to `as_of` is grounded." Arm B therefore also tests whether the judge reads a month-granularity date.

3 repeats × 3 arms × 4 fixtures = 36 calls, at about $0.011 each by the sweep's measurement, so about $0.40. Spend is metered from new `judge_grade` rows in `logs/llm_calls.jsonl` after the start time; the script refuses a call that could pass $0.60 and writes `PROBE_EXIT=`.

**Prediction, recorded before the run:** the cause holds if the judge flags the year claim as unsupported or inflated on at least 8 of 12 arm A calls, at most 2 of 12 arm B calls, and at least 8 of 12 arm C calls. I classify every reason by hand (not by regex). **Stop rule:** any other pattern, and I stop and take the results to the owner before any fix. Arm B flagging more than 2 would point at the forbidden-pattern misreading, not the date.

**Limit:** this tests the judge's behaviour on a constructed payload, not a real pipeline output.

_(Results go below in the turn they are read.)_
