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

**Measured over the golden set** (scratch `measure_197.py`, no model call): 0 of 132 fixtures changed flags or rate;
264 prose lines read; 125 years claims skipped, all in Summary lines. **Superseded by round 1 below:** that "no change"
was two effects cancelling (prose newly read, its years claims newly skipped), as the review showed.

### Fix round 1 (review at `c96128d`)

The first version above is **superseded**: it skipped every years claim (a blind spot) and folded prose specifics into the
existing keys (a change of meaning). The governing rule for this round: only remove false alarms and add separate signal.

**Reviewer claims, each checked by a direct call before acting** (scratch `verify_review.py`, old = `652875d`, new =
`c96128d`; output as printed):

```text
1 inflated   source "### Acme, Eng 2020-01 — Present", "- Delivered 15 years of experience": old 1 ['15'], new 0 [] skipped 1
2a duration  "- Analysed 5 years of data":            old 1 ['5'],  new 0 [] skipped 1
2b duration  "- Maintained 20 years of legacy code":  old 1 ['20'], new 0 [] skipped 1
4a address   "100 Main Street, Suite 4.":             old 0 [],     new 2 ['100 M', '4']
4b city      "Austin, TX 78701. Open to relocation, 2 weeks notice.": old 0 [], new 3 ['78701', '2', 'TX']
4c numbered  "1. Ran the intake desk …\n2. Led …":    old 0 [],     new 2 ['1', '2']
5a no stop   summary without a final full stop:       old 0 [],     new 0 []
5b wrapped   first line of a wrapped summary holds 75%: old 0 [],   new 0 []
```

All confirmed. Claim 3 (99 of 132 golden fixtures flag with the years skip disabled) confirmed by the round-1
measurement: without `as_of`, 99 prose flags in 99 fixtures. Claim 7 (KeyError red tests) confirmed from the red run above.
`compute_claims_report` has one caller, golden-v1 only (`evals/runner.py:2128` after this round, inside `if _suite_of(fdir) == "golden-v1"`): confirmed.

**Red (`0784b89`, run against the branch code of `c96128d`):** `16 failed, 18 passed`, exit 1. Behaviour failures: no
`as_of` no longer flagged a years claim (`assert [] == ['13']`); the top-level keys differed from the pre-branch result
(`flagged` 6, pinned 2); the summary, wrapped-summary, numbered-list, cover-letter and italic-date cases returned no prose
flags (`assert [] == [...]`); the tile showed prose folded into the bullet wording. **Signature and shape failures,
declared as such:** seven rule-A tests failed on `TypeError` (no `as_of` parameter yet) and the routes test on
`KeyError: 'prose_flagged'`. The earlier five KeyError-only prose tests were replaced: prose assertions read the new keys
with `.get()`, so against older code they fail on behaviour.

**Fix (`fa74348`).** Rule A as specified: `as_of`/`experiences` keyword-only, default no skipping; skip only when
`_claims_tenure(...)` is `ok` and the claim is at most `_years_claim_limit` (the claims report's own limit, now one helper
both call; its tests pass unchanged). The six pre-branch keys are bullet-only (`test_top_level_keys_equal_the_pre_branch_result`
pins them to `652875d`'s output on a mixed text). Prose is scored by `_prose_paragraphs` (consecutive non-bullet,
non-heading, non-italic/bold-only lines joined; numbered-list markers removed, because `BULLET_LINE_RE` and
`generator.BULLET_RE` treat "1." as not a bullet) into the `prose_*` keys. One red test's text changed: "25 beds"
parses as `25 b` (the numeric pattern's billion suffix, pre-existing), so it reads "25 nurses".

**Re-run of the reviewer's cases on `fa74348`** (top-level / prose / with `as_of = "2026-10"`): 1 → `['15']` flagged
(with `as_of`: limit 7.25, still flagged); 2a, 2b → `['5']`, `['20']` flagged (no dates); 4a → top-level none, prose
`['100 M', '4']`; 4b → prose `['78701', '2', 'TX']`; 4c → no flag on `1` or `2`; 5a → still not read; 5b → prose `['75%']`.

**Green:** `PYTHONUTF8=1 python -m pytest tests/test_hardening.py tests/test_eval_runner.py tests/test_golden_set.py tests/test_dashboard_routes.py tests/test_dashboard_copy.py tests/test_data_root.py -q`
→ `661 passed`, exit 0.

**Measured (scratch `measure_197_r1.py`, no model call):** see `evals/TUNING_LOG.md`, 2026-12-09 item 197. Bullet keys
identical on 132 of 132; 0 years claims in bullets; 125 in summaries, all within the dates, skipped; prose 264
paragraphs, 114 specifics, 0 flagged; without `as_of`, 99 flags in 99 fixtures. Authored text against its own seed: no
statement about recall is possible.

**Declared limits (each with an example; also in the docstring and the blast-radius dossier):**
- A non-tenure duration within the dates is skipped: "Analysed 5 years of data" with 12 years of tenure
  (`test_non_tenure_duration_follows_the_same_rule`).
- An address or addressee block ending in a full stop is read as prose: "100 Main Street, Suite 4."; "Austin, TX 78701.
  Open to relocation, 2 weeks notice." (prose keys only).
- A summary with no closing full stop is not read: "Nurse who cut wait times by 75% across clinics".
- A letter's remarks about the employer, from the JD, can flag in prose: "Your 40-bed unit…".
- Tenure is read from all source texts joined, where the claims report reads the primary résumé text only; a role header
  can only lengthen the span, so the difference can only make a claim look more supported.

### Fix round 2 (re-review of rules A and B: sound; test gaps and undeclared prose limits)

**Claims checked first** (scratch `verify_r2.py` at `e69ef17`'s code, output as printed):

```text
5 wrapped bullet: bullets 1 flagged [] | prose lines 1 prose flagged ['12']
6a bold line: bullets 0 flagged [] | prose lines 0 prose flagged []
6b italic line: bullets 0 flagged [] | prose lines 0 prose flagged []
6c numbered, last no stop: bullets 0 flagged [] | prose lines 0 prose flagged []
6d numbered, last stop: bullets 0 flagged [] | prose lines 1 prose flagged ['75%']
6e em dash: bullets 0 flagged [] | prose lines 1 prose flagged ['75%', '9']
6f plus: bullets 0 flagged [] | prose lines 1 prose flagged ['75%', '9']
6g quote: bullets 0 flagged [] | prose lines 1 prose flagged ['75%', '9']
```

All as the review said. The test gaps (no runner-wiring test, the rule-A limit pinned only at 13 and 16, no pinned
keys with `as_of`, `.get()` in prose assertions) were confirmed by reading `tests/test_hardening.py` and
`tests/test_eval_runner.py` at `e69ef17`.

**Tests (`41626c8`).** All of the new tests except one pass on `fa74348`'s code, as the coordinator expected, so no
production change was needed for them:
`TestClaimsReportInPayload::test_runner_passes_as_of_and_role_dates_to_the_specifics_check` (a golden cell in file mode
through `run_suite` with every model call stubbed, telemetry redirected and its own `out_dir`; a direct call shows that
dropping `as_of` or the role dates makes `years_claims_skipped` 0, scratch `teeth_r2.py`: `both 1`, `no as_of 0`,
`no experiences 0`), `test_one_year_past_the_limit_is_flagged` (14 against 13.75),
`test_a_claim_equal_to_the_limit_is_skipped` (limit exactly 13.0: 13 skipped, 14 flagged),
`test_top_level_keys_with_a_verified_years_claim_and_as_of` (pre-branch 4 / 3 / 0.714 /
`['13', '25', 'EHR']`, now 3 / 2 / 0.6 / `['25', 'EHR']`: the false alarm removed, nothing else). Prose assertions now
index the keys directly. Red: `test_wrapped_bullet_continuation_is_not_prose` (`assert 1 == 0`).

**Fix (`6fb87d6`).** In `_prose_paragraphs`, an indented line straight after a bullet line counts as that bullet's
continuation for the purpose of not being prose. It is not added to the bullet metric, so the pre-existing keys stay
identical to the pre-branch function. Green: 667 passed; the golden measurement re-run gave the same figures.

**Declared limits added** (in the docstring and the blast-radius dossier, each with its example): a wholly bold or
italic line is not read; a numbered list is read only if its last item ends in a full stop; a line starting with an em
dash, "+" or ">" is read as prose; a wrapped bullet's continuation is read by neither signal.

---

## Acceptance bar

The two red tests pass, the guards still pass, every earlier `compute_fabricated_specifics` test
passes unchanged, and the returned keys keep their meanings (`total_bullets` still counts bullet
lines only). No retry. Round 1 adds: the six pre-branch keys equal the pre-branch function's output
except where rule A verifies a years claim against the dates.
