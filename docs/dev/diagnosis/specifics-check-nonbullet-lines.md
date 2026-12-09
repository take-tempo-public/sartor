# Diagnosis — the fabricated-specifics check skips non-bullet lines and flags a true derived tenure

> **Status:** both behaviours PROVEN by calling the function at `652875d` (output below). The
> mechanism for each is read off the code and is stated under `## Inferred`, not here.
> **Branch:** `fix/specifics-check-nonbullet-lines` (work item 197)

---

## Symptom

`hardening.compute_fabricated_specifics` is the eval's deterministic fabricated-specifics metric
(`evals/runner.py:419`). Item 197 (`docs/dev/work/items/0197-specifics-check-blind-to-summary-and-derived-years.md`)
records two complaints, first seen on 2026-11-06 (`docs/dev/diagnosis/grounding-judge-date.md`,
"Facts verified while planning the report"): a specific in a summary line is never read, and a
true years-of-experience figure in a bullet is flagged as fabricated.

---

## Observed

Reproduced on this branch at `652875d`, before any change, by the scratch script
`repro_197.py` (kept outside the repo; it calls the function with six inputs and prints every
key except `per_bullet`). The source text is the 2026-11-06 one:
`"### Cedar Hollow Hospice, Clinic Supervisor 2019-11 - Present\n- Took vital signs for 40 patients a day\n### Harborview, Medical Assistant 2013-07 - 2015-12"`.

Command: `cd /c/Dev/sartor && PYTHONUTF8=1 python <scratchpad>/repro_197.py` (exit 0). Output, verbatim:

```text
summary_13 {'total_bullets': 1, 'total_specifics': 1, 'flagged': 0, 'fabricated_specifics_rate': 0.0, 'flagged_samples': []}
summary_only_13 {'total_bullets': 0, 'total_specifics': 0, 'flagged': 0, 'fabricated_specifics_rate': 0.0, 'flagged_samples': []}
summary_fabricated_75 {'total_bullets': 1, 'total_specifics': 1, 'flagged': 0, 'fabricated_specifics_rate': 0.0, 'flagged_samples': []}
bullet_16 {'total_bullets': 1, 'total_specifics': 1, 'flagged': 1, 'fabricated_specifics_rate': 1.0, 'flagged_samples': ['16']}
bullet_13 {'total_bullets': 1, 'total_specifics': 1, 'flagged': 1, 'fabricated_specifics_rate': 1.0, 'flagged_samples': ['13']}
bullet_fabricated_75 {'total_bullets': 1, 'total_specifics': 1, 'flagged': 1, 'fabricated_specifics_rate': 1.0, 'flagged_samples': ['75']}
```

The generated texts, by case name:

- `summary_13`: `"Clinic supervisor with 13 years of medical assisting experience who leads clinical teams.\n\n## Experience\n- Took vital signs for 40 patients a day\n"`. Only the bullet's `40` is counted; the summary's `13` is not.
- `summary_only_13`: the summary line alone. `total_bullets 0, total_specifics 0, flagged 0`.
- `summary_fabricated_75`: `"Clinic supervisor who cut patient wait times by 75% across clinics."` plus the same bullet. The `75%` (not in the source) is not flagged: `flagged 0`.
- `bullet_13`: `"- Clinic supervisor with 13 years of medical assisting experience"`. Flagged, sample `'13'`. The true span from the earliest role (2013-07) to 2026-10 is 13.25 years (`grounding-judge-date.md:182`, the claims report's dry run for this fixture).
- `bullet_16`: the same claim raised to 16. Flagged, sample `'16'`.
- `bullet_fabricated_75`: `"- Took vital signs for 75 patients a day"`. Flagged, sample `'75'` (the guard that must keep passing).

These match the 2026-11-06 record (`grounding-judge-date.md:140-143`) in every figure.

Code read (not a mechanism claim; the citations the inference below rests on):

- `hardening.py:1342`: the only text the function reads is `BULLET_LINE_RE.findall(generated_text or "")`; `BULLET_LINE_RE` is `^\s*[-*•]\s+(.*)$` (`hardening.py:418`).
- `hardening.py:1343-1351`: no bullets returns all-zero counts.
- `hardening.py:1376`: a numeric specific is flagged when `_numeric_grounded` finds no source number of the same kind within 5% (`_NUMERIC_REL_TOL = 0.05`, `hardening.py:1128`).
- `hardening.py:1588-1593`: `_YEARS_CLAIM_RE`, the claims report's pattern for an "N years" claim (item 195), already exists in the same module.
- `hardening.py:1739-1781`: `compute_claims_report` has no line classification; it runs `_YEARS_CLAIM_RE` over the whole résumé and letter text. So there is no line-kind logic to reuse for the prose part.
- `evals/runner.py:418-421`: the runner passes `f"{generated_resume}\n\n{generated_cover_letter}"`, so the letter is part of the text this function reads.

---

## Falsified

- *"The product's warning surface reads this check"* (item 197's file, line 19). Grep over the
  whole tree for `compute_fabricated_specifics`: callers are `evals/runner.py:419` and
  `evals/corpus_drafting_probe.py:215` only (and the tests). No product module calls it. Full
  receipts in `docs/dev/blast-radius/specifics-check-nonbullet-lines.md`.

---

## Inferred

- Summary blindness: the function only ever sees what `BULLET_LINE_RE` matches, so any line that
  is not a bullet (summary, a role's intro sentence, every cover-letter paragraph) is outside the
  check. Read off `hardening.py:1342`; consistent with every output above.
- False tenure flag: a years-of-experience figure is computed from role dates, so it is not
  written as a number in the source, and `_numeric_grounded` has nothing to match. The `13`
  fails for the same reason the `16` does; the check cannot tell them apart. The claims report
  (item 195) is the place that does this arithmetic.
- Not known: how often either case occurs in real generated output. No generated text from the
  calibration runs was kept (`grounding-judge-date.md:144`). The measurement on this branch uses
  the golden set's authored prose as a stand-in and says so.

---

## Falsification

Red tests in `tests/test_hardening.py`, written and committed before the fix (they must fail on
`652875d`):

1. A fabricated number in a summary line is flagged.
2. A true derived tenure ("13 years") in a bullet is not flagged.

Guards that must pass both before and after: a fabricated non-tenure number in a bullet is still
flagged; a heading, a role header with dates, a date line and a contact line are not scanned.

- **If 1 and 2 fail on HEAD:** the two behaviours are confirmed; build the fix.
- **If either passes on HEAD:** stop and report.

---

## The fix

**Red (at `2ff8211`, before the fix):** `PYTHONUTF8=1 python -m pytest tests/test_hardening.py tests/test_dashboard_routes.py -q -k "FabricatedSpecifics or LatestGroundednessDetail"` exit 1,
`10 failed, 12 passed`. The two observations failed on their assertions (`AssertionError: assert '75%' in []`;
`AssertionError: ['13']`); the cover-letter test on `assert [] == ['12']`; the guard tests and the dashboard test on
`KeyError` for the new keys only (their substantive assertions would hold on the old code).

**Fix (`3e61777`).** `compute_fabricated_specifics` scores bullets and prose lines in document order (`_prose_lines`, one
linear walk over the lines and the sorted bullet spans). A numeric specific overlapping the `num` group of a
`_YEARS_CLAIM_RE` match is skipped and counted in `years_claims_skipped`. Additive keys `total_prose_lines`,
`per_prose_line`, `years_claims_skipped`; `total_bullets` and `per_bullet` unchanged in meaning. Bullet-only input gives
the same output as before plus the three new keys. The dashboard detail passes `total_prose_lines` and the tile reads
"in M bullets and P other lines" when P > 0.

One test changed after the red commit: the cover-letter test's number moved from 12 to 25, because the source's
`2015-12` yields a numeric 12 that grounds it (seen on the first green run: `assert [] == ['12']`). On the old code it is
still red (the letter's prose was not read).

**Green:** the same five targeted files, `629 passed`, exit 0; `tests/test_data_root.py` 23 passed. The reproduction
script after the fix: `summary_fabricated_75` now `flagged 1, ['75%']`; `bullet_13` now `flagged 0, years_claims_skipped 1`;
`bullet_fabricated_75` still `flagged 1, ['75']`; `bullet_16` now `flagged 0` (the stated trade: years claims belong to
the claims report).

**Measured over the golden set** (scratch `measure_197.py`, no model call; numbers in `evals/TUNING_LOG.md`): 0 of 132
fixtures change flags or rate; 264 prose lines read (Summary and Skills, one each per fixture); 125 years claims skipped,
all in Summary lines.

---

## Acceptance bar

The two red tests pass, the guards still pass, every earlier `compute_fabricated_specifics` test
passes unchanged, and the returned keys keep their meanings (`total_bullets` still counts bullet
lines only). No retry.
