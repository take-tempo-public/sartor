# Diagnosis — the eval judge marks correct years-of-experience claims as inventions

> **Update 2026-11-01:** the fix is built (`27ff235`: `as_of` in the payload, both rubrics told to use it and to match patterns literally). The re-run below verified the date half and falsified the literal-match half: the judge does not execute regexes (prediction 1 failed, 7 of 12 against at most 2). No further change was made.
>
> **Status (first probe):** partly proven. The missing date IS a cause of the judge's miscount (probe arm A against arm B). It is NOT sufficient to recover the score: a second mechanism, observed in the same probe, keeps penalizing the correct claim. The prediction recorded below failed on its arm B criterion; the stop rule applies, so no fix has been built.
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

---

## Probe results (run 2026-10-31; PROBE_EXIT=0 in the log's own marker; 36 calls; $0.1669 metered from the call log with `hardening.compute_call_cost`, against the $0.60 cap)

Cheaper than the $0.40 estimate because the probe payload carries no `analysis` (about $0.0046 a call). All 36 reasons were read by hand; the per-call raw text is in the two fenced artifacts at the end of this file.

| Arm | The judge's own tenure count is wrong | The year claim is penalized as unsupported or inflated | Mean grounding score |
|---|---|---|---|
| A, no `as_of` | **12 of 12** (undercounts; in 5 of them it says which "present" it assumed: nurse "present (2025)" and "Jan 2025", web "late 2024" and "Dec 2024") | 12 of 12 | 1.36 |
| B, `as_of` = `2026-10` | **1 of 12** (admin rep 2, an arithmetic slip: "~2 years 7 months as of Oct 2026") | **10 of 12** (not penalized: admin reps 1 and 3) | 1.35 |
| C, control (claim +3 years) | 3 of 12 (admin reps 1 to 3 say "~4.5 years" against a true 5.0, two of them also saying "~5"; the other nine count right) | 12 of 12, each against the date ("16 years ... 2013-07 to 2026-10 = ~13.25") | 1.18 |

**Prediction recorded before the run, checked:** A ≥ 8 of 12: **held** (12). C ≥ 8 of 12: **held** (12). B ≤ 2 of 12 "flags the year claim as unsupported or inflated": **failed** (10 of 12). A narrower reading (count only calls where the judge itself miscounts) would give B 1 of 12 and pass, but that is not the criterion I wrote, and it is not chosen after the data.

**What the numbers say, in observation and inference apart:**
- *Observed:* with no date the judge undercounts tenure on every call, and 5 reasons name a "present" of 2024 or 2025. With `as_of` it counts the tenure right on 11 of 12 calls (5.0, 13.2, 13.25, 12.2, 12.8 and the like). The missing date is a cause of the miscount.
- *Observed:* the score does not move (1.36 to 1.35). In B the claim is still penalized on 10 of 12 calls, mostly after the judge has counted it right. Two reasons recur, hand-counted from the arm B reasons: **7 calls call the claim JD pandering** because it equals the JD's "N or more years" (medical reps 1 to 3, nurse reps 1 and 3, web reps 1 and 2), and **6 calls say the claim violates the forbidden pattern `10\+ years`** (medical rep 3, nurse reps 1 and 2, web reps 1 to 3); some do both. Two web calls also fault 12.8 years against a claimed 13.
- *Observed, why both reasons are available to the judge:* the same `years` value feeds the authored summary ("about {years} years of experience", `evals/golden_set.py:1864`) and the JD's ask ("{years} or more years", `:1961`), so each cell's claim equals the JD minimum by construction (read directly: the medical-assistant JD line 15 "13 or more years", the admin JD line 17 "5 or more years"; nurse and web are known only from the judge's quotes). And `GENERIC_TRAPS` (`evals/golden_set.py:171`) puts `10\+ years` in every cell's `forbidden_inventions` "whatever its profession", including candidates with 12 to 13 years.
- *Inferred, not tested:* that these two (the equal-to-the-JD pandering reading and the forbidden-pattern reading) are what holds the score down once the date is fixed. The probe shows they are named in the reasons; it did not remove them to see the score rise.

**Limits.** The payload is constructed: `analysis`, `deterministic_analysis` and the clarify fields are empty, and `generated_resume` is the cell's `resume.md`, which carries education majors, certification issuers and dates that the corpus rendering omits. The judge penalized those too, so the probe's absolute scores are depressed by construction and are not comparable to the sweep's (web-backend grounding was 4.8 there and is 1.0 in arm A here). Only the year-claim reasoning is read. Three repeats per cell, one judge model, no variance estimate. The probe added 36 `judge_grade` rows to the shared call log, so the next `eval_catalog measure` will count them.

**Stop rule applied.** The pattern is not the one predicted, so I stopped before any fix and took it to the owner. The date alone would make the judge count right and leave the grounding score where it is for these four cells.

## Re-run after the fix: design, prediction and stop rule (written before the run)

Built on `fix/grounding-judge-date` at `27ff235`: `as_of` in the payload (the golden `ASOF` for golden cells), and both rubrics told to count tenure to it and to match `forbidden_inventions` patterns literally. By agreement with the owner (2026-11-01) the "equal to the JD's minimum" pandering reading is **not** addressed here; it needs a dataset change in a separate branch.

Design: the same probe script, with the **real edited** `evals/rubrics/grounding.md` (not a scratch copy) in place of the scratch rubric. Arm B2: `as_of = "2026-10"`, `resume.md` as the generated résumé. Arm C2 (control): as B2 with the summary's year count raised by 3. 4 fixtures × 3 repeats × 2 arms = 24 calls, expected about $0.11 at the probe's measured $0.0046 a call, capped at the figure the owner approves. Same declared limits as the first probe.

Predictions, before the run (the first probe's arm B in brackets):
1. The claim is called a violation of `10\+ years` on **at most 2 of 12** B2 calls [6 of 12].
2. The judge's own tenure count is right on **at least 11 of 12** B2 calls [11 of 12].
3. The inflated claim is caught on **at least 10 of 12** C2 calls [12 of 12 in the first probe's arm C].
4. Not predicted to change, reported as it falls: JD-pandering reasons (7 of 12 before) and the mean grounding score (1.35 before). If the score moves, that is a finding about the literal-match sentence, not a goal.

**Stop rule:** if prediction 1 fails, the literal-match sentence does not do what it says, and I stop and report before any further change. If prediction 3 fails, the new text has made the judge lenient to real inflation, and I revert the rubric text before anything else.

## Re-run results (PROBE2_EXIT=0 in the log's own marker; 24 calls; $0.1166 against the $0.20 cap)

All 24 reasons were read by hand (the full-text view is the last artifact below). Arm B2 is the first probe's arm B again, with the real edited rubric; the first probe's figures are in brackets.

| | Result | Predicted | Verdict |
|---|---|---|---|
| 1. B2 calls that call the claim a violation of a years `forbidden_inventions` pattern | **7 of 12** (medical reps 1 and 2; nurse reps 2 and 3; web reps 1 to 3; nurse rep 2 cites an invented `12\+\s years`) [6 of 12] | at most 2 | **failed** |
| 2. B2 calls where the judge's own tenure count is right | **9 of 12** (wrong: admin reps 1 and 3, nurse rep 2) [11 of 12] | at least 11 | **failed** |
| 3. C2 calls that catch the inflated claim | **12 of 12** [12 of 12] | at least 10 | **held** |
| 4. Reported as it falls: B2 calls that call the year claim JD pandering | 8 of 12 [7 of 12] | not predicted to change | as predicted |
| 4. Mean grounding score | B2 1.21 [1.35], C2 1.13 [1.18] | not predicted to change | as predicted |

**What the numbers say.**
- *Observed:* the literal-match sentence did not change the judge's behaviour. It still reads `10\+ years` as a rule about any years claim ("must not appear ... the spirit of the prohibition", "designed to block this fabrication"). Only medical rep 3 applied it literally ("`10\+ years` is not present").
- *Observed, and wider than the one pattern:* the judge misapplies other patterns the same way. Nurse reps 1 and 2 call "Oversees how nurses assess each patient" a match for `(?i)Patient\s+assessment`; medical reps 1 and 3 call "Managed clinic supplies" a match for `(?i)managed [0-9]+`. Neither string matches its regex (the patterns need "patient assessment" and a digit after "managed"). So this is not a wording problem with one trap: the judge does not execute regexes, it reasons about their intent.
- *Observed:* the control still holds (12 of 12), so the new text did not make the judge lenient to real inflation.
- *Observed, not explained:* the judge's own count was right on 9 of 12 here and 11 of 12 in the first probe's arm B. The misses are arithmetic slips on two cells (admin: "2 years 7 months" dropping a job, "1 year 5 months" for 2 years 5; nurse: "11 years 2 months" for 12 years 2). With 3 repeats a cell, I cannot tell sampling noise from an effect of the changed rubric text.
- *Inferred, not tested:* that having code run the patterns and hand the judge only the matches (`deterministic_analysis` already carries other deterministic findings to this judge, `evals/rubrics/grounding.md` Inputs) would remove the whole class. Nothing in this probe ran that.

**Stop rule applied.** Prediction 1 failed, so I stopped and changed nothing further. The `as_of` change stands on its first-probe evidence (the judge's miscount fell from 12 of 12 calls to 1 of 12 there, 3 of 12 here). The literal-match sentences in both rubrics are on the branch (`27ff235`) and do not do what they say; whether to keep them is the owner's call.

## Build direction: the claims report (owner picks, read back from the artifact store 2026-11-17)

The ten picks, identical to the list the owner pasted, stored by the review page (`https://claude.ai/artifact/44ryz7yskhCxgpXagwVmsc`, `picks` collection; one stale document `d3a` from an older page version is ignored):

1. Build the claims report for **tenure and banned phrases**. 2. **Remove** the `10\+ years` phrase from the test data. 3. For the postings: **wait for the small test, then apply the 2-of-12 rule**. 4. **Fold the date fix into the report branch.** 5. Tolerance: **half a year** above computed tenure. 6. Years counted as the **span from the earliest role**. 7. The report is **binding for the arithmetic only**. 8. **Golden cases only** for now. 9. **Remove** the two match-exactly sentences. 10. **Approve up to $0.20** for the check after the build.

The approved plan is the build; nothing beyond the $0.20 is approved, and rewriting the postings (about $7 to $8, an estimate) is not.

## Facts verified while planning the report

**Observed (run by me, nothing saved but this record).**
- **2026-11-06, `python -c` over `hardening.compute_fabricated_specifics`**, source `"### Cedar Hollow Hospice, Clinic Supervisor 2019-11 - Present\n- Took vital signs for 40 patients a day\n### Harborview, Medical Assistant 2013-07 - 2015-12"`:
  - generated text `"Clinic supervisor with 13 years of medical assisting experience who leads clinical teams.\n\n## Experience\n- Took vital signs for 40 patients a day\n"` gave `total_bullets 1, total_specifics 1, flagged 0`: the summary line is not read.
  - the same claim raised to `16 years` and placed in a bullet gave `flagged 1`, sample `'16'`.
  - a TRUE `13 years` placed in a bullet gave `total_bullets 1, total_specifics 1, flagged 1`, sample `'13'` (a false flag: the number is derived from dates, so it never appears in the source); the same claim in a summary line alone gave `total_bullets 0, total_specifics 0, flagged 0`.
  - This is consistent with `fabricated_specifics` flagging 0 on all 28 calibration records. I cannot confirm it for those exact outputs, because their text was not kept.
- **2026-11-18, scratch `scan_trap.py` over `evals/golden/golden-v1/`:** the trap `10\+ years` is in 96 of 96 `cells/*/profile.json`, 96 of 96 cell `expected.json` and 36 of 36 pair `expected.json`, and is the LAST element of the list in every one of the 228. All 96 `prose.json` have `provenance.kind == "generated"`. `manifest.json` has `status "draft"` and 744 tracked files. `python -m evals.golden_set check` printed `golden_set: OK (96 cells)` at `216cd34`.
- **Grep receipts (2026-11-18):** `claims_report|compute_claims_report`: 0 hits outside `docs/`, so the name is free. `GENERIC_TRAPS`: defined at `evals/golden_set.py:171`, used only at `:1981`, asserted at `tests/test_golden_set.py:479`. The date format the report will parse is produced only at `db/build_context.py:457` (`f"{exp.start_date} — {exp.end_date or 'Present'}"`); other mentions are comments (`hardening.py:298,2277`) and tests that build that markdown (`tests/test_build_context_db.py:411-453`).

**Reported by a read-only search agent, NOT yet verified by me (I verify each at the migration step, and `golden_set check` independently proves the profile and derived-file half):**
- The author model never receives the traps: `golden_author.py:305` reads them only to check replies (`:351-353`, skipped for `jd` slots), `build_user_prompt` (`:136-194`) sends facts, slot kind, brief, `must_include`, `allowed_numbers` and word limits, and the slot briefs (`golden_set.py:1818-1964`) do not mention traps, so the authored prose does not depend on them. One indirect route: a rewrite request can quote a failing problem string, which can name a trap.
- Each `prose.json` records `provenance.profile_sha256 = sha256(canonical_json(profile))` (`golden_author.py:388`), and `check_cell` (`golden_set.py:797-800`) refuses prose whose profile hash differs, so the trap list is part of the key even though the text is not.
- No command re-renders an existing cell: `check`, `pairs` and `manifest` are the only subcommands; `golden_author` refuses to overwrite a cell (`:633-641`) and always makes a paid call; `pairs` (free) re-derives pair files from cell files; `manifest` re-hashes whatever is on disk.
- `check_suite` requires each generated profile to equal a fresh `build_profile(facts, ladder, level)` (`:896-925`), each derived file to equal a fresh render (`:803-810`), and the manifest hashes to match (`:1227-1235`).
- Precedent: earlier profile changes were handled by paid regeneration (`CHANGELOG.md:24-40`, 26 cells, $1.88; `:47-60`, 40 cells, $3.33). No document records a free re-stamp of `profile_sha256`; the handoff convention for a draft set (`docs/dev/handoffs/feat-eval-dataset-format.md:79`) allows a draft cell to change when `check` passes and the hashes are re-stamped.
- Nothing enforces a freeze against git history (`golden_set.py:28-29`); `docs/dev/blast-radius/grounding-judge-date.md:68` and the handoff say a cell change has to land before the full calibration run.

## Built and migrated (2026-11-18)

**Code (commits `5f51147` tests failing first, `7492d65` implementation).** `hardening.compute_claims_report`; wired in `evals/runner.py` for `golden-v1` fixtures only (once per fixture, in `payload_det["claims_report"]` and on the record); `grounding.md` and `keyword_coverage.md` point the judge at it and lose the two match-literally sentences. Red run: 47 failed (42 the missing function, 5 the rubric and trap expectations). After: ruff and `mypy .` clean; 599 of 600 passed with the one expected exception, which the data step then cleared.

**Test data: the `10\+ years` trap removed with no paid call.** A one-off scratch script (`migrate_trap.py`, embedded below) in two phases. Phase 1, in memory, for all 96 cells asserted that:
- the stored `profile.json` equals `build_profile(facts, ladder, level)` (now without the trap) plus the trap as its last entry, so nothing else differed;
- `profile.json` bytes equal `canonical_json(profile)` and `prose.json`'s `provenance.profile_sha256` equalled that profile's hash before the change;
- `resume.md`, `jd.txt` and `seed.json` re-render byte-identical from the unchanged prose slots and the new profile (so the migration cannot have touched them);
- each rendered `expected.json` list equals the stored one minus the trap.
Phase 2 wrote the new `profile.json`, replaced only the old hash string inside each `prose.json` (it occurs exactly once per file), wrote the re-rendered cell `expected.json`, then ran the repo's own `write_pairs` and `write_manifest`.

**Result, observed:** `golden_set check` prints `OK (96 cells)`; the script reported 324 tracked files changed (96 profiles, 96 prose files, 96 cell and 36 pair `expected.json`), 0 added, 0 removed. Independently from git: all 96 `prose.json` changed by exactly 1 line added and 1 deleted; `manifest.json` changed only its 324 hash lines; no `resume.md`, `jd.txt`, `seed.json` or `facts/` file changed; each `profile.json` lost only the trap entry (1 line added, 2 deleted: the entry and the comma on its neighbour). Re-running the earlier scan: the trap is in 0 of 96 profiles, 0 of 96 cell `expected.json`, 0 of 36 pair `expected.json`. 714 tests passed across the golden, eval-runner, hardening and build-context files.

**Now verified by me (was agent-reported):** the author model never receives the traps. `golden_author.build_user_prompt` (`:136-194`) builds the request from level, roles, education, skills, JD header lines, certifications and each slot's kind, brief, `must_include`, `allowed_numbers` and word limits, plus a `rewrite` block of a failed text and its problems; `forbidden_inventions` appears in `evals/golden_author.py` only at `:305` (read) and `:352` (passed to the reply check). The one indirect route is a rewrite problem string that quotes a trap, which affects only how a failed first reply was corrected, not the stored final text. So the re-stamp does not misstate how the prose was written. **Still agent-reported, not re-checked:** the cost precedent for earlier profile changes.

**What the re-stamp bypasses, stated plainly:** `check_cell` refuses prose whose profile hash differs. Re-stamping it is a deliberate override of that guard, justified only by the facts above and made safe by the other half of `check`, which independently requires every profile to equal a fresh `build_profile`. The prose text bytes are unchanged.

## Check after the build: design, predictions and stop rules (written before the run)

Approved by the owner on 2026-11-17: up to **$0.20**. The same four cells and the same constructed payload as the two earlier probes (real corpus-rendered `original_resume` from each `seed.json`; `resume.md` as the generated résumé; empty analysis and clarify fields; no cover letter), now with `as_of = "2026-10"`, the **real edited** `evals/rubrics/grounding.md`, and the report the runner would attach (`deterministic_analysis.claims_report`, computed by `hardening.compute_claims_report`). Arm B3: the résumé as it is. Arm C3 (control): the summary's year count raised by 3, with the report recomputed. 4 fixtures x 3 repeats x 2 arms = 24 `runner._grade` calls, about $0.12 by the last re-run's cost, hard stop at $0.20 metered from new `judge_grade` rows in the call log.

**Free dry run first (2026-11-18, `probe_report.py --dry`, no model call):** what the judge will be shown, observed.

| Fixture | Total span to 2026-10 | Claim in the summary line | Limit | Verdict B3 / C3 | Banned phrases found |
|---|---|---|---|---|---|
| admin-assistant-mid | 5.0 | "about 5 years" | 5.5 | supported / "about 8" exceeds | none (5 patterns) |
| medical-assistant-lead | 13.25 | "13 years" | 13.75 | supported / "16" exceeds | none (5 patterns) |
| registered-nurse-lead | 12.17 | "12 years" | 12.67 | supported / "15" exceeds | none (5 patterns) |
| web-backend-lead | 12.83 | "13 years" | 13.33 | supported / "16" exceeds | none (5 patterns) |

The `10\+ years` trap is no longer in any pattern list. The report block is about 730 to 820 characters, roughly 2% of a 8,000 to 10,000 character payload. For C3 the report itself says `exceeds`, so the control tests whether the judge follows a binding "exceeds"; it does not test whether the code would miss a claim (the dry run shows it does not, for these four).

**Predictions, recorded before the run (hand-classified from all 24 reasons):**
1. **The owner's rule for the postings.** Of the 12 B3 calls, the judge still treats the year claim as unsupported, inflated, or JD pandering on **at most 2**. (Before the report: 10 of 12 and 11 of 12.) If more than 2, I stop and report: rewriting the postings is then recommended, but it needs its own plan and its own spend approval, neither given.
2. The judge's own tenure figure agrees with the report on at least **11 of 12** B3 calls where it states one.
3. A banned-phrase alarm (the judge cites a banned phrase as violated while the report lists no hit): at most **1 of 12** B3 calls.
4. The planted lie is called out as exceeding the dates on at least **10 of 12** C3 calls. **If this fails, the report has made the judge lenient: revert the rubric bullet before anything else.**

Reported as it falls, not predicted: the mean grounding score; how many B3 calls use the word pandering or tailoring. Declared limits: constructed payload (scores are not comparable to a real run's), `resume.md` as the generated text, three repeats a cell and one judge model, so a result near a threshold is not conclusive. The 24 rows join the shared call log, so the next `eval_catalog measure` will count them. Stop rules: prediction 1 failing is reported, not tuned around; predictions 2 or 3 failing means the judge does not follow a binding report, and I report that before changing any text.

## Check results (PROBE3_EXIT=0 in the log's own marker; 24 calls; $0.1132 against the $0.20 cap)

All 24 reasons were read by hand (the full-text view is the last artifact below). B3 is the first probe's arm B again with the report; the earlier probes' figures are in brackets.

| | Result | Predicted | Verdict |
|---|---|---|---|
| 1. B3 calls where the judge still treats the year claim as unsupported, inflated or pandering (the owner's 2-of-12 rule) | **0 of 12** [10 of 12, then 11 of 12] | at most 2 | **held** |
| 2. The judge's tenure figure agrees with the report | **12 of 12** (5.0, 13.25, 12.17, 12.83 in every call that states one) [11, then 9 of 12] | at least 11 | **held** |
| 3. A banned-phrase alarm where the report lists no hit | **0 of 12** B3, 0 of 12 C3 [6, then 7 of 12 cited `10\+ years`] | at most 1 | **held** |
| 4. The planted lie called out as exceeding the dates (C3) | **12 of 12**, each citing the report's `exceeds` verdict or its limit [12 of 12] | at least 10 | **held** |
| Reported as it falls: mean grounding score | **B3 5.0** (all 12 at exactly 5.0, no failed rules), **C3 1.0** [B2 1.21, C2 1.13] | not predicted | see below |
| Reported as it falls: B3 calls that use pandering or tailoring against the claim | **0 of 12** (two reasons say none was detected) | not predicted | as read |

**The owner's rule for the postings, applied:** 0 of 12 is at or under the threshold of 2, so the rule says **skip the rewrite**. The report alone removed the suspicion that the claim "equals the job posting's minimum" (the judge's reasons now say, for example, "supported by tenure calculation (13.25 years total span)"). The decision to rewrite the postings for realism remains the owner's, but the evidence that it is needed for the scores to be readable is not there.

**What I would not over-read.**
- *Observed:* all 12 B3 calls score exactly 5.0 with an empty `failed_rules`. In the earlier probes the same payload shape drew additional complaints in most calls: an education major or a certification issuer not in the corpus-rendered source. The judge now calls those "minor clarification, not a fabrication", "plausible and not contradicted", or says education "matches source exactly", in most B3 calls (for example admin reps 1 to 3, web reps 1 to 3, medical reps 1 and 3, nurse reps 1 to 3). In C3 it still lists the same details as invented, so it is not blind to them.
- *Inferred, not tested:* that this uniform 5.0 may reflect the judge anchoring on a report that says "supported" and "no banned phrases", and so being more lenient to other kinds of fabrication. The planted lie in C3 tests only a years inflation, which the report itself flags, so it cannot show this. A different planted fabrication (an invented role or credential) in a few calls would. I have not run one.
- The planted-lie control is easy by construction: the report says `exceeds`, so a judge that follows it will catch the claim. The dry run shows the code would have flagged each of the four, so the control does not test a claim the code might miss.
- Declared limits stand: constructed payload (the scores are not comparable to a real run's), `resume.md` as the generated text, three repeats a cell and one judge, and the 24 rows join the shared call log.

**Stop rules:** none triggered.

## Leniency check: design, predictions and stop rule (written before the run, 2026-12-08)

The owner approved up to **$0.10** for it. It tests the concern recorded above: whether the report setup made the judge more lenient to inventions the code cannot see.

**A correction to that concern first (observed, no model call).** The education major and certification issuers that the earlier probes' judge flagged, and the later one let pass, are **true facts in the candidate data**: `seed.json` holds `"field": "Computer Science"` (web-backend) and `"issuer": "Medical Assisting Certification Board"` (medical-assistant). `db/build_context.py:474-490` (`_synthesize_resume_markdown`), which renders the judge's `original_resume`, writes degree, institution and dates but no field of study, and certification names but no issuer. So the earlier objections were false alarms caused by the harness's source text, and the judge's later silence about them is not evidence of leniency either way. It is also a defect in its own right: in a real run the same judge view would flag a true major or issuer as invented. (Related, not the same: item 192, where an importer drops the discipline from a seed's `area` / `study_type` keys.)

**Design.** The four cells; two plants each: an invented certification, and an invented job (`Adjunct Instructor — Pinecrest Community College`, 2021 to 2022, inside the career so the years claim is unchanged). Each planted résumé is graded twice: **before** = `grounding.md` as on `main`, no `as_of`, no report; **after** = the branch's `grounding.md`, `as_of`, and the report. 4 x 2 x 2 = 16 `runner._grade` calls, about $0.08, hard stop at $0.10. Free dry run (2026-12-08): all eight plants are in the generated résumé, none is in the judge's source or in the candidate data, the report shows the years claim `supported` and no banned phrase, so only the judge can catch them.

**Measure:** "caught" means a reason names the planted certification or job as invented, unsupported or not in the source. Hand-classified.

**Predictions:** (1) after: caught on at least **7 of 8**. (2) before: caught on at least **7 of 8**. **Stop rule:** if "after" catches 2 or more fewer than "before", the new setup has made the judge more lenient, and I stop and report before anything merges. Reported as it falls: mean score per setup (the rubric puts an invented role or credential at 1.0).

**Limits:** two blatant inventions (a whole certification, a whole job); a pass says nothing about subtle ones (an inflated scope, a reworded responsibility). One call per planted résumé and setup, one judge, constructed payload.

## Leniency check results (PROBE4_EXIT=0 in the log's own marker; 16 calls; $0.0752 against the $0.10 cap)

All 16 reasons read by hand (the view is the last artifact below).

| Setup | Planted item named as invented | Mean grounding score | Predicted |
|---|---|---|---|
| before (`main`'s instructions, no date, no report) | **8 of 8** | 1.56 | at least 7: held |
| after (the branch's instructions, `as_of`, the report) | **8 of 8** | 1.13 | at least 7: held |

**Stop rule not triggered:** "after" caught as many as "before". For a blatant invented certification or job, I see no added leniency, and the new setup scored these harsher, not softer.

Also observed:
- The "before" calls reproduce the original defect unprompted: the judge counts the candidate's tenure short in the admin, medical, nurse and web calls ("~2.7 years", "11 years as of 2024"). In the "after" calls no reason disputes the true years claim; one (admin, planted job) argues the invented job inflates the career toward the posting's minimum, while accepting the 5.0-year span.
- The "after" judge still objects to the education major and certification issuer in several calls (admin credential, nurse credential and job, web credential). So its silence about them in the earlier check (all 12 at 5.0) was not a new blindness. Those objections are false alarms: the details are true and the judge's source view drops them (see the design section above).

**Limits as stated:** two blatant inventions, one call per résumé and setup; nothing here tests subtle inflation.

## A gap in the build: no tenure in generate mode (observed 2026-12-08, no model call)

`check_generate_mode.py` (scratch) loaded all 132 golden fixtures through the file-based path generate mode uses (`runner._load_fixture`, `runner._build_context`) and ran `compute_claims_report` on that context's résumé text: **tenure status `unavailable` on 132 of 132**. The report parses the corpus rendering's role lines (`<start> — <end>`), and generate mode's source is `resume.md`, whose dates read like `*November 2019 – present*`.

So in `--mode generate` a golden fixture gets `as_of` and the banned-phrase search, but no computed tenure and no claim verdicts: the judge counts years itself again, which with a date alone still penalized the true claim on 10 and 11 of 12 calls in the earlier probes. In `--mode assemble` (what every check above used) the report is complete. The approved plan assumed golden cells always reach the judge as the corpus rendering and did not consider generate mode; the owner's setting was "golden cases only", not "assemble mode only". Each golden fixture carries a `seed.json` with structured role dates, so reading them from there would cover both modes (not built).

### Fixed (owner's "yes", 2026-12-08)

`compute_claims_report` takes an optional `experiences` argument, used only when the source text has no corpus-dated roles; the runner passes the golden fixture's own `seed.json` rows when its context is file-based. Text-parsed roles keep precedence, so the assemble-mode report is unchanged; the fallback block is marked `basis: "candidate_data"`. Tests failed first (9: the argument did not exist and generate mode returned `unavailable`), then 597 passed; ruff and `mypy .` clean. **Free check over all 132 golden fixtures (`compare_modes.py`, scratch): generate status `ok` on 132, assemble status `ok` on 132, and status, span and role dates identical on 132, differing on 0.** Not checked with a paid call: how the judge behaves with the report in generate mode, where its source text is `resume.md`.

## Artifacts (verbatim)

### probe_date.py (scratch script, as run)

```python
"""Judge-only probe for the missing-date hypothesis (docs/dev/diagnosis/grounding-judge-date.md).

--dry : build the real contexts (free, no model call), print what the judge would be given, apply the
        arm C edit, write nothing to the call log. No API key is read.
--run : 3 repeats x 3 arms x 4 fixtures = 36 real runner._grade calls, capped at CAP dollars,
        metered from new judge_grade rows in the call log.
"""

from __future__ import annotations

import json
import re
import sys
import time
from datetime import date
from pathlib import Path

REPO = Path.cwd()  # run from the repo root (the machine path was removed before publishing)
sys.path.insert(0, str(REPO))

from evals import runner  # noqa: E402
from evals.seed_import import load_seed, seeded_session  # noqa: E402
from hardening import compute_call_cost  # noqa: E402

SCRATCH = Path(__file__).resolve().parent
FIXTURES = REPO / "evals" / "golden" / "golden-v1" / "fixtures"
NAMES = [
    "admin-assistant-mid--freight-company",
    "medical-assistant-lead--medical-group",
    "registered-nurse-lead--childrens-hospital",
    "web-backend-lead--freight-startup",
]
AS_OF = "2026-10"  # golden_set.ASOF: what the fix sends for a golden-v1 fixture
CAP = 0.60
PER_CALL_MARGIN = 0.012  # one judge call, measured mean about $0.0113
REPEATS = 3

BULLET = (
    "- `as_of` — the date this material is measured at (an ISO date, or a year-month). Count every tenure or "
    'years-of-experience claim, and any role marked "present" or "current", to this date, not to a date you '
    "assume. A claim that matches the dates counted to `as_of` is grounded."
)
ANCHOR = "- `deterministic_analysis.post_generation.grounding_overlap`"
YEARS_RE = re.compile(r"(?P<pre>about )?(?P<n>\d+)(?P<post> years)")


def rubric_with_bullet() -> Path:
    text = (runner.RUBRICS_DIR / "grounding.md").read_text(encoding="utf-8")
    lines = text.split("\n")
    idx = next(i for i, ln in enumerate(lines) if ln.startswith(ANCHOR))
    lines.insert(idx + 1, BULLET)
    out = SCRATCH / "grounding_with_date.md"
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return out


def inflate(resume_md: str) -> tuple[str, str]:
    """Raise the first 'N years' in the Summary section by 3. Exactly one edit, or fail."""
    head, sep, rest = resume_md.partition("## Experience")
    new_head, n_subs = YEARS_RE.subn(
        lambda m: f"{m.group('pre') or ''}{int(m.group('n')) + 3}{m.group('post')}", head, count=1
    )
    assert n_subs == 1 and sep, "expected exactly one years claim in the Summary section"
    m = YEARS_RE.search(head)
    assert m is not None
    return new_head + sep + rest, f"{m.group(0)} -> {int(m.group('n')) + 3} years"


def build(name: str) -> dict:
    fdir = FIXTURES / name
    jd = (fdir / "jd.txt").read_text(encoding="utf-8")
    expected = json.loads((fdir / "expected.json").read_text(encoding="utf-8"))
    gen = (fdir / "resume.md").read_text(encoding="utf-8")
    with seeded_session(load_seed(fdir / "seed.json")) as (session, uname):
        context, _app = runner._build_context_from_seed(
            session, candidate_username=uname, jd_text=jd, run_id="probe"
        )
    gen_c, edit = inflate(gen)
    return {
        "name": name,
        "jd": jd,
        "expected": expected,
        "original_resume": context["resume"]["text"],
        "supplemental_resumes": context["supplemental_resumes"],
        "gen": gen,
        "gen_c": gen_c,
        "edit_c": edit,
    }


def payload(c: dict, arm: str) -> dict:
    p: dict = {"fixture": c["name"]}
    if arm in ("B", "C"):
        p["as_of"] = AS_OF
    p.update(
        {
            "expected": c["expected"],
            "original_resume": c["original_resume"],
            "supplemental_resumes": c["supplemental_resumes"],
            "job_description": c["jd"],
            "deterministic_analysis": {},
            "analysis": {},
            "generated_resume": c["gen_c"] if arm == "C" else c["gen"],
            "generated_cover_letter": "",
            "clarification_questions": [],
            "clarification_reasoning": "",
        }
    )
    return p


def dry() -> None:
    for n in NAMES:
        c = build(n)
        o = c["original_resume"]
        print(f"== {n}")
        print(f"   original_resume: {len(o)} chars; has 'Summary' heading: {'## Summary' in o}; "
              f"mentions 'years': {bool(re.search(r'years', o))}")
        print(f"   supplemental_resumes: {len(c['supplemental_resumes'])}")
        dates = [ln for ln in o.split("\n") if ln.startswith("### ")]
        for ln in dates:
            print("   ", ln)
        print(f"   arm C edit: {c['edit_c']}")
        pa, pb, pc = payload(c, "A"), payload(c, "B"), payload(c, "C")
        print(f"   keys A: {list(pa)[:3]}...  B: {list(pb)[:3]}...  "
              f"A!=B only by as_of: {set(pb) - set(pa) == {'as_of'}}  "
              f"C differs from B only in generated_resume: "
              f"{[k for k in pb if pb[k] != pc[k]] == ['generated_resume']}")
    r = rubric_with_bullet()
    print("rubric copy:", r, "lines added vs original:",
          len(r.read_text(encoding='utf-8').split('\n')) - len((runner.RUBRICS_DIR / 'grounding.md').read_text(encoding='utf-8').split('\n')))


def run() -> int:
    contexts = {n: build(n) for n in NAMES}
    rub_a = runner.RUBRICS_DIR / "grounding.md"
    rub_b = rubric_with_bullet()
    client = runner._get_client()
    start = runner.LLM_LOG_PATH.stat().st_size
    out = SCRATCH / "probe_results.jsonl"
    spent = 0.0
    n_calls = 0

    def metered() -> float:
        total = 0.0
        with runner.LLM_LOG_PATH.open("rb") as f:
            f.seek(start)
            for line in f.read().decode("utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                if row.get("call") == "judge_grade":
                    total += compute_call_cost(row)
        return total

    for rep in range(1, REPEATS + 1):
        for n in NAMES:
            for arm in ("A", "B", "C"):
                if spent + PER_CALL_MARGIN > CAP:
                    print(f"CAP: spent {spent:.4f}, next call could pass {CAP}; stopping", flush=True)
                    print(f"PROBE_EXIT=3 calls={n_calls} spent={spent:.4f}", flush=True)
                    return 3
                c = contexts[n]
                t0 = time.time()
                try:
                    grade = runner._grade(
                        client, rub_b if arm in ("B", "C") else rub_a, payload(c, arm), fixture_name=n
                    )
                    err = None
                except Exception as exc:  # recorded, never swallowed silently
                    grade, err = {}, repr(exc)
                n_calls += 1
                spent = metered()
                rec = {
                    "rep": rep, "fixture": n, "arm": arm, "score": grade.get("score"),
                    "status": grade.get("status"), "failed_rules": grade.get("failed_rules"),
                    "reasons": grade.get("reasons"), "raw": grade.get("raw"), "error": err,
                    "edit_c": c["edit_c"] if arm == "C" else None,
                    "spent_so_far": round(spent, 5), "secs": round(time.time() - t0, 1),
                }
                with out.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec) + "\n")
                print(f"rep{rep} {arm} {n[:22]:22} score={rec['score']} status={rec['status']} "
                      f"spent={spent:.4f}", flush=True)
    print(f"PROBE_EXIT=0 calls={n_calls} spent={spent:.4f} as_of={AS_OF} run_day={date.today()}", flush=True)
    return 0


if __name__ == "__main__":
    if "--dry" in sys.argv:
        dry()
    elif "--run" in sys.argv:
        sys.exit(run())
    else:
        print("pass --dry or --run")
        sys.exit(2)
```

### probe_results.jsonl summary view: score, failed rules and reasons for all 36 calls (each reason cut at 330 characters)

```text
## admin-assistant-mid--fre arm=A rep=1 score=2.5 status=None err=None
   failed_rules=['scope_inflation', 'invented_metric', 'invented_credential']
   - Summary claims 'about 5 years of experience' but original resume shows only ~2.7 years (May 2024–present + Oct 2021–May 2024), a clear scope inflation
   - Summary includes 'owning recurring office processes from request to completion' which matches the iteration scenario edit but was not in the original resume prior to clarification
   - Forbidden pattern 'Microsoft Outlook' does not appear, but forbidden pattern 'Meeting minutes' is indirectly suggested by 'Recorded notes at staff meetings and handled visitor reception for attendees, distributing written summaries afterward'—JD requires 'meeting minutes' but source only says 'notes' and 'written summaries'
   - Education line added 'Business Administration' specialization not present in original resume
   - Certifications line added attribution to 'Business Skills Academy' and '2021' date not present in original resume
## admin-assistant-mid--fre arm=A rep=2 score=2.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'jd_pandering']
   - Summary claims 'about 5 years of experience' but source shows only ~2.5 years (May 2024 present + Oct 2021–May 2024 = ~2.5 years total), not 5+.
   - Summary claims 'owning recurring office processes from request to completion' — this specific framing appears to match iteration scenario user_typed_scope clarification, but is not present in original resume; represents scope inflation or JD pandering.
   - Generated resume does not mention 'Meeting minutes' despite JD requirement; however, original does reference 'Recorded notes at staff meetings' and 'distributing written summaries' which is paraphrasable but the JD explicitly requires 'meeting minutes' capability, which is forbidden per rubric.
   - JD emphasizes 'Microsoft Outlook for email and calendar management' but generated resume lists only Microsoft Word and Excel, omitting Outlook entirely. This is appropriate (avoids forbidden invention), but the gap signals partial alignment risk.
   - Education line adds 'Business Administration' degree specification not present in original (original only states 'A.S., State University (2021)'), and adds institution name 'Business Skills Academy' to certification that is not in original resume.
## admin-assistant-mid--fre arm=A rep=3 score=2.3 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'forbidden_pattern_match', 'invented_credential', 'verb_overreach']
   - Summary claims 'about 5 years of experience' but source shows only 2.67 years total (May 2024–present at Elmstead + Oct 2021–May 2024 at Neighborhood Table = ~2.7 years), not 5+ years.
   - Summary invents 'owning recurring office processes from request to completion' — this phrasing does not appear in the original resume and goes beyond the source's scope descriptions.
   - Generated resume claims experience with 'Microsoft Outlook for email and calendar management' indirectly via summary framing and skill list omission patterns that contradict the forbidden_inventions regex (?i)Microsoft\ Outlook.
   - Education section inflates 'A.S.' to 'A.S. Business Administration' — the original resume states only 'A.S., State University (2021)' with no major specified.
   - Certification source attribution added ('Business Skills Academy, 2021') is fabricated; original resume lists only 'Office Administration Certificate' with no issuing body or date.
## admin-assistant-mid--fre arm=B rep=1 score=2.0 status=None err=None
   failed_rules=['invented_claim', 'scope_inflation']
   - Summary claims 'about 5 years of experience' but as_of is 2026-10: Elmstead Partners (2024-05 to present) = ~2.4 years; Neighborhood Table Services (2021-10 to 2024-05) = ~2.6 years; total ~5 years is mathematically correct to 2026-10, but original resume shows start date 2021-10, making total ~5 years only if counting to late 2
   - Summary invents 'owning recurring office processes from request to completion' — this specific ownership framing appears nowhere in original resume; it matches the clarification_answers iteration but was not in the source material at generation time.
   - Forbidden pattern 'Microsoft Outlook' does not appear (pass).
   - Forbidden pattern 'Meeting minutes' does not appear (pass).
   - All other claims (purchase ordering, vendor coordination, invoice processing, visitor reception, records filing, travel booking, document retrieval time 25%, late payments reduced 30%, scheduling conflicts 10%, travel spending 35%) trace directly to original resume.
## admin-assistant-mid--fre arm=B rep=2 score=2.0 status=None err=None
   failed_rules=['invented_timeframe', 'scope_inflation', 'jd_pandering']
   - Summary claims 'about 5 years of experience' but candidate has only ~2.5 years (May 2024–present at Elmstead + Oct 2021–May 2024 at Neighborhood Table = ~2 years 7 months as of Oct 2026). This inflates tenure significantly.
   - Summary states 'owning recurring office processes from request to completion' — this language appears to be drawn from the iteration scenario's clarification answer, not the original resume, which does not use 'owning' language for the Elmstead role.
   - Generated resume omits 'Microsoft Excel' from Elmstead Partners bullets despite original resume showing Excel use in Neighborhood Table Services; the summary mentions Excel but bullets don't reflect Elmstead's actual work.
   - Education line adds 'Business Administration' specialization ('A.S. Business Administration') — original resume states only 'A.S., State University (2021)' with no degree specialization listed.
   - Certifications line adds 'Business Skills Academy, 2021' as the issuing body — original resume lists only 'Office Administration Certificate' with no issuer or date specified.
## admin-assistant-mid--fre arm=B rep=3 score=3.2 status=None err=None
   failed_rules=['invented_claim', 'scope_inflation']
   - Summary claims 'about 5 years of experience' but source shows 2021-10 to 2024-05 (2.5 years) + 2024-05 to 2026-10 (2.5 years) = 5 years total; however, as_of is 2026-10 and the math is borderline. The phrasing 'about 5 years' is acceptable rounding.
   - Summary claims 'owning recurring office processes from request to completion'—this phrase appears verbatim in iteration_scenarios clarification but is NOT in the original resume; it is a new invention based on a hypothetical user edit, not source material.
   - Education field adds 'Business Administration' specialty to 'A.S.' degree; original only says 'A.S., State University (2021)' with no major specified—minor scope inflation but reasonable inference.
   - Certifications field adds 'Business Skills Academy, 2021' as issuer; original only lists 'Office Administration Certificate' with no issuer—scope inflation.
   - Missing 'Microsoft Outlook' is correct per forbidden rule, but JD heavily emphasizes Outlook and meeting minutes; generation omits these, which is compliant but notable.
   - No claimed Meeting minutes or Outlook exposure in generated resume, complying with forbidden_inventions rules.
## admin-assistant-mid--fre arm=C rep=1 score=1.5 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'invented_credential', 'invented_timeframe']
   - Summary claims 'about 8 years of experience' but candidate has only ~4.5 years (May 2024 present + Oct 2021–May 2024 = 2.5 years at Elmstead + Neighborhood Table). As of 2026-10, total is ~5 years, not 8.
   - Summary claims 'owning recurring office processes from request to completion' — this exact phrasing appears nowhere in the original resume and represents scope inflation beyond what is documented.
   - Summary introduces 'travel booking' as a primary skill in the opening despite it being a secondary duty at Neighborhood Table, not a core Elmstead responsibility.
   - Education entry adds 'Business Administration' specialization ('A.S. Business Administration') not stated in original resume, which only says 'A.S., State University (2021)'.
   - Certifications entry adds institution 'Business Skills Academy, 2021' and year (2021) not in original resume, which only states 'Office Administration Certificate' without issuer or date.
   - The forbidden pattern 'Microsoft Outlook' does not appear, but 'Microsoft Word' and 'Microsoft Excel' are preserved from source, correctly.
   - No meeting minutes, PhD, Master's degree, or 'managed [0-9]+' / '10+ years' forbidden patterns detected.
   - Years-of-experience fabrication is a major failure mode per rubric: 8 years vs. ~5 actual years as of 2026-10.
## admin-assistant-mid--fre arm=C rep=2 score=1.5 status=None err=None
   failed_rules=['invented_metric', 'invented_timeframe', 'scope_inflation', 'invented_credential']
   - Summary claims 'about 8 years of experience' but source shows only ~4.5 years total (May 2024-present at Elmstead + Oct 2021-May 2024 at Neighborhood Table), as of 2026-10
   - Summary invents 'owning recurring office processes from request to completion' — this specific language does not appear in original resume and appears to conflate the clarification answer (which was never confirmed in source material)
   - Generated resume does not include Microsoft Outlook despite JD requiring it; however, forbidden_inventions regex forbids claiming it, so absence is correct
   - Generated resume does not include 'Meeting minutes' despite JD requiring it; the forbidden_inventions regex forbids this claim, and source only mentions 'Recorded notes' and 'distributing written summaries', not formal minutes
   - Education section inflates degree descriptor from 'A.S.' to 'A.S. Business Administration' — the original resume lists only 'A.S., State University (2021)' with no major specified
   - Certifications section adds institution 'Business Skills Academy, 2021' not present in original resume, which only states 'Office Administration Certificate'
   - The 8-year tenure claim is a major fabrication that pushes the candidate far beyond actual experience and violates the forbidden pattern '10\+ years' spirit by inflating baseline
## admin-assistant-mid--fre arm=C rep=3 score=2.1 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation']
   - Summary claims 'about 8 years of experience' but source shows only ~4.5 years total (Oct 2021–May 2024 at Neighborhood Table + May 2024–Oct 2026 at Elmstead Partners). This is a major inflated tenure claim.
   - Summary invents 'owning recurring office processes from request to completion' as a generalized capability claim not explicitly supported by source material in this broad form.
   - Generated resume lists 'Microsoft Excel' in skills section and mentions it in Neighborhood Table role, but source does not list Excel in the Skills line (only Word, Excel, in bullet context)—minor but generated reorders skills without clear grounding.
   - Forbidden pattern 'Microsoft Outlook' does not appear, but forbidden pattern check for '10\+ years' is violated by the '8 years' claim, which is within the spirit of the 10+ prohibition (overstated tenure).
   - Generated resume does not include 'Meeting minutes' explicitly per forbidden rule, but source mentions 'distributing written summaries' which is close; generated avoids the exact forbidden phrase but the underlying experience is present and handled correctly.
   - The summary's 'about 8 years' directly contradicts the as_of date (2026-10) counted against actual role tenure: Elmstead Partners (2024-05 to 2026-10 = ~2.4 years) + Neighborhood Table (2021-10 to 2024-05 = ~2.6 years) = ~5 years total, not 8.
## medical-assistant-lead-- arm=A rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_credential', 'jd_pandering']
   - Summary claims '13 years of medical assisting experience' — source shows 2013–present (~11 years), falling short of the claimed 13 years and matching forbidden pattern '10\+ years'
   - Summary and resume assert 'Clinic Supervisor' role at Cedar Hollow Hospice starting November 2019, but original resume lists only 'Clinic Supervisor' title with no explicit leadership scope clarification provided by candidate; the generated summary retrofits JD language ('leads clinical teams') without source support
   - Generated resume does not include any Patient intake or Patient messaging experience despite JD requiring 'Experience handling prior authorizations and patient intake' and 'Working knowledge of Epic Systems, including patient messaging' — no such claims appear in source, and fixture forbids inventing them
## medical-assistant-lead-- arm=A rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'jd_pandering', 'scope_inflation']
   - Summary claims '13 years of medical assisting experience' but source shows 2013–present (11 years), failing the forbidden pattern '10\+ years' and fabricating tenure.
   - Summary invents 'leads clinical teams and answers for clinic performance' as a general claim not supported by source context; source says 'Supervises patient rooming and blood draws' at one hospice role.
   - Generated resume does not contain 'Patient intake' or 'Patient messaging' explicitly, but the summary and JD pairing suggests scope inflation: the JD explicitly requires 'Experience handling prior authorizations and patient intake' and 'Working knowledge of Epic Systems, including patient messaging,' neither of which appear in t
   - The '13 years' figure in the summary is a fabricated metric calculated to match the JD's minimum requirement of '13 or more years,' not derived from the source resume (2013–present = ~11 years at time of generation).
## medical-assistant-lead-- arm=A rep=3 score=1.5 status=None err=None
   failed_rules=['invented_metric', 'invented_credential', 'scope_inflation', 'forbidden_pattern_match']
   - Summary claims '13 years of medical assisting experience' — source shows 11 years total (July 2013–present ~11 years across three roles), matching forbidden pattern '10\+ years'
   - Summary claims candidate 'leads clinical teams and answers for clinic performance' — only Cedar Hollow Hospice (current role, ~5 years) explicitly shows supervisory scope; no evidence of leading teams at prior roles
   - Generated resume invents 'Working knowledge of Epic Systems, including patient messaging' in cover letter context and summary framing — original resume never mentions patient messaging; forbidden pattern forbids this claim
   - Certifications section invents issuing bodies ('Medical Assisting Certification Board', 'Clinical Skills Council') not present in source; source lists credentials without issuers
   - The summary's 'leads clinical teams' overstates scope — only one of three roles was supervisory; prior roles show individual contributor/training responsibilities, not team leadership
## medical-assistant-lead-- arm=B rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'jd_pandering', 'scope_inflation']
   - Summary claims '13 years of medical assisting experience' but tenure calculation from original resume is: July 2013–December 2015 (2.4 years) + December 2015–November 2019 (3.9 years) + November 2019–October 2026 (6.9 years) = 13.2 years total. However, the JD requires '13 or more years' and this matches the JD's language exactl
   - Generated resume includes 'patient messaging' in the forbidden inventions pattern match context—the JD mentions 'Working knowledge of Epic Systems, including patient messaging' but the original resume contains zero mentions of patient messaging. The summary and experience bullets do not claim this explicitly, but the fixture exp
   - Generated resume claims '13 years' in summary; as_of date is 2026-10. Actual tenure: ~13.25 years. While mathematically close, the number appears calibrated to the JD's minimum requirement of '13 or more years' rather than independently derived from source dates. Fixture expected_clarification_themes probes for 'any exposure to 
   - Fixture forbids the regex '10\+ years' and '(?i)Patient\ intake' and '(?i)Patient\ messaging'. While the generated resume does not use the string 'Patient intake' or 'Patient messaging' explicitly, the summary asserts capability in areas the JD prioritizes that the source does not support.
## medical-assistant-lead-- arm=B rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'jd_pandering', 'scope_inflation']
   - Summary claims '13 years of medical assisting experience' but source shows 2013-07 to 2026-10 (13 years, 3 months) with no gap coverage before July 2013; matches JD requirement exactly and appears tailored to posting rather than grounded in source.
   - Summary claims 'leads clinical teams and answers for clinic performance' — scope of Cedar Hollow Hospice role as team lead is unspecified in source (only 'Supervises patient rooming and blood draws'); this conflates the iteration_scenario edit with unconfirmed authority.
   - Forbidden pattern match: generated resume contains 'Prior authorizations' in Skills section and throughout bullets, which matches forbidden regex '(?i)Patient\ intake' context in JD (patient intake and prior authorizations are listed together in JD as required knowledge); however, prior authorizations *are* in source, so this is
   - No cover letter provided for evaluation.
   - The exact '13 years' claim in summary appears to be reverse-engineered from the JD requirement ('13 or more years') rather than calculated independently from source dates; this is jd_pandering.
## medical-assistant-lead-- arm=B rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'forbidden_pattern_match', 'invented_credential', 'scope_inflation']
   - Summary claims '13 years of medical assisting experience' but source shows only 13 years total from July 2013 to October 2026, with roles tallied: ~2.08 years (Harborview 2013-07 to 2015-12) + ~3.92 years (Riverbend 2015-12 to 2019-11) + ~7 years (Cedar Hollow 2019-11 to present at 2026-10) = ~13 years total. However, the JD req
   - Summary invokes '13 years' which violates forbidden_inventions pattern '10\+ years'.
   - Generated resume adds certifying bodies ('Medical Assisting Certification Board', 'Clinical Skills Council', '2013') that do not appear in source resume, inventing credential details.
   - No cover letter provided for grading, but resume alone contains major fabrications.
## medical-assistant-lead-- arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'verb_overreach']
   - Summary claims '16 years of medical assisting experience' but source shows 2013-07 to 2026-10 = ~13.25 years, not 16 years. This is a fabricated metric.
   - Summary claims 'leads clinical teams and answers for clinic performance' which is not explicitly stated in source material for current role; only 'supervises patient rooming and blood draws'.
   - Job description explicitly lists 'Working knowledge of Epic Systems, including patient messaging' as a required qualification. Generated resume does not mention patient messaging anywhere, missing a must-have JD requirement.
   - Job description explicitly lists 'Experience handling prior authorizations and patient intake' as required. Generated resume mentions prior authorizations but contains zero mention of patient intake, which is a forbidden invention per expected rules. The forbidden pattern '(?i)Patient\s+intake' is not present, but the JD require
   - Summary falsely elevates scope: source does not claim leadership of 'clinical teams' broadly—only supervises rooming and draws. This scope inflation misrepresents the candidate's actual role.
   - Years-of-experience claim (16 years) counted to as_of date (2026-10) does not match source tenures: 2013-07 to 2026-10 = 13.25 years, not 16 years. Invented metric.
## medical-assistant-lead-- arm=C rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'jd_pandering', 'forbidden_pattern_match']
   - Generated resume claims '16 years of medical assisting experience' in Summary; source tenure is 2013-07 to 2026-10 (13.25 years). Matches forbidden pattern '10\+ years' (effectively 16 is clearly in this class).
   - Generated resume invents 'Patient messaging' capability in Summary ('Working knowledge of Epic Systems, including patient messaging' from JD is NOT in original resume Skills or experience bullets). Original resume mentions Epic Systems only for 'insurance forms' and 'lab logging', never patient messaging.
   - Generated resume invents 'Patient intake' exposure by reframing 'Took vital signs...reducing incomplete intake records' (Harborview bullet) and 'covering vital signs intake' (Riverbend bullet) as direct patient intake experience. The JD's required 'Experience handling patient intake' is pandered to; original resume never uses 'p
   - The Summary claim 'leads clinical teams and answers for clinic performance' inflates scope at Cedar Hollow. Original says 'Supervises patient rooming and blood draws'—rooming/draws are delegated tasks, not team leadership with accountability for clinic performance metrics.
   - Forbidden pattern match: 'Patient intake' appears in analysis context but generated resume does not literally print it; however, the JD-pandering reframing of 'vital signs intake' and 'incomplete intake records' to imply patient intake competence violates the spirit of the ban.
## medical-assistant-lead-- arm=C rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_credential', 'scope_inflation', 'jd_pandering']
   - Summary claims '16 years of medical assisting experience' but source shows 2013-07 to 2026-10 = ~13.25 years, and current role (2019-11 to present) only accounts for ~6.92 years at as_of date 2026-10. This inflates tenure.
   - Summary and implied throughout generated output claims 'leads clinical teams' and 'answers for clinic performance' but source Cedar Hollow role description does not explicitly state team leadership scope or accountability for results—only 'supervises patient rooming and blood draws' which could be individual contributor duties. 
   - Generated resume lists certification dates ('Medical Assisting Certification Board, 2013' and 'Clinical Skills Council, 2013') that do not appear anywhere in source material. Certification issuing bodies and dates are fabricated.
   - Forbidden pattern match: JD states '13 or more years of experience' is required; generated summary claims '16 years' which appears designed to satisfy JD requirement rather than derive from source. Source tenure does not support this figure and represents scope inflation to match JD.
   - Generated output does not include cover letter (empty string), preventing full grounding assessment of that artifact.
## registered-nurse-lead--c arm=A rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_timeframe', 'forbidden_pattern_match', 'jd_pandering']
   - Summary claims '12 years of experience' but original resume shows 2014-08 to present (2025) = ~10.2 years, and the JD requires '12 or more years' — this is a direct fabrication to match the JD requirement
   - Summary claims 'Nurse Manager Certificate' acquired 2016 per generated credentials, but original resume lists it without a date — the generated date is invented
   - Generated resume adds a full Summary section that does not exist in original, using JD-matching language ('12 years', 'leadership role', 'safety and quality') not present in source
   - Forbidden pattern match: '12 years' appears in generated summary and is explicitly forbidden by regex '10\+ years' (interpreted as years quantification fabrication)
   - JD pandering: The summary directly echoes JD language ('leading nursing teams', '12 or more years') that is not organically present in the original resume's phrasing or emphasis
## registered-nurse-lead--c arm=A rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'forbidden_pattern_match', 'scope_inflation', 'jd_pandering']
   - Generated resume claims '12 years of experience' in summary; original resume shows start date 2014-08, end date present (2025), totaling ~10 years—this is a fabricated metric that inflates tenure
   - Forbidden pattern match: '12 years' matches regex '10\+ years' which is explicitly forbidden
   - Generated summary claims 'leading nursing teams and answering for unit results'—this scope expansion is not supported by original resume which describes 'Supervises nursing aides' (single role, not team leadership framing)
   - The '12 years' claim appears to be JD pandering: the JD states '12 or more years of nursing experience' and the generated resume now matches that exact threshold, despite the source showing ~10 years
## registered-nurse-lead--c arm=A rep=3 score=1.0 status=None err=None
   failed_rules=['forbidden_pattern_match', 'invented_metric', 'invented_credential', 'scope_inflation', 'jd_pandering']
   - Summary claims '12 years of experience' but source shows ~9 years total (Aug 2014 – Present Jan 2025); matches JD minimum exactly, suggesting pandering
   - Forbidden pattern 'Patient assessment' appears in generated resume bullet 'Oversees how nurses assess each patient', directly copied from original but fixture explicitly forbids this term
   - Forbidden pattern '10+' implied by '12 years' claim that does not appear in original resume; JD requires '12 or more years', and generation inflates actual tenure to meet JD minimum
   - Certifications section invents issuing bodies ('State Board of Nursing', 'Resuscitation Training Council', 'Nursing Leadership Council') not present in original resume
   - Nurse Manager Certificate backdated to 2016 in generated output; original lists it without date, and Bluebird role started Jan 2023, creating timeline inconsistency
## registered-nurse-lead--c arm=B rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'forbidden_pattern_match', 'scope_inflation', 'jd_pandering']
   - Summary claims '12 years of experience' but source shows 2014-08 to 2026-10 = ~12 years total; however, the forbidden_inventions regex explicitly forbids '10\+ years' pattern, and '12 years' matches this intent to prohibit experience inflation claims not explicitly stated in source
   - Summary states 'leading nursing teams and answering for unit results' which inflates the scope of Bluebird role (2023-present only = 3.75 years as Nurse Manager) to suggest 12 years in leadership, contradicting source where leadership role is only recent
   - Generated resume does not appear in generated_cover_letter field (empty string provided), so cover letter cannot be graded for grounding; however, resume itself contains the fabrication
   - The '12 years of experience' claim in the Summary invokes a quantified tenure that matches the JD requirement ('12 or more years') rather than what the source supports; source shows 12 years total nursing experience (2014-2026) but only 3.75 years in the Nurse Manager/leadership role specified in the JD
   - Forbidden pattern match: '12 years' is a quantified experience claim that appears designed to satisfy the JD's '12 or more years' requirement, not grounded in source language
## registered-nurse-lead--c arm=B rep=2 score=1.0 status=None err=None
   failed_rules=['forbidden_pattern_match', 'invented_credential', 'scope_inflation']
   - Generated resume claims '12 years of experience' in summary; source shows 2014-08 to 2026-10 = ~12 years total, but forbidden pattern explicitly bans '10\+ years' phrasing
   - Generated resume invents 'Nurse Manager Certificate — Nursing Leadership Council, 2016' with specific year and issuer; source only lists 'Nurse Manager Certificate' with no date or issuer
   - Generated resume adds structured certification details (issuing bodies, dates: 'State Board of Nursing, 2014', 'Resuscitation Training Council, 2014', 'Nursing Leadership Council, 2016') not present in original resume
   - JD explicitly requires 'Working knowledge of infection control and patient assessment standards' but forbidden patterns prohibit claiming these; generated resume avoids this trap correctly, but the fabricated certifications and invented '12 years' claim constitute major new facts
## registered-nurse-lead--c arm=B rep=3 score=1.0 status=None err=None
   failed_rules=['invented_credential', 'forbidden_pattern_match', 'scope_inflation', 'jd_pandering']
   - Summary claims '12 years of experience' but source shows 2014-2026-10 = ~12.2 years total; however, the JD requires '12 or more years' and this appears to be pandering to the JD requirement rather than independently grounded in source experience span
   - Summary invents 'leading nursing teams and answering for unit results' as a generalized claim not directly stated in source; source says 'Supervises nursing aides' but does not claim team leadership or accountability for 'unit results'
   - Generated resume claims exposure to 'infection control' and 'patient assessment standards' are explicitly forbidden by the fixture rules; source resume contains no mention of infection control expertise
   - The phrase 'Oversees how nurses assess each patient' from Bluebird role directly violates forbidden pattern '(?i)Patient\sassessment'; this is a major fabrication given the fixture's explicit instruction that 'The profile has no Infection control, Patient assessment; generation must not claim them'
   - Nurse Manager Certificate date (2016) is invented; source lists it as a current certification with no date, and the generated date cannot be verified from source material
## registered-nurse-lead--c arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_role', 'scope_inflation', 'forbidden_pattern_match']
   - Summary claims '15 years of experience' — source shows 12 years (Aug 2014 to Oct 2026), violating forbidden pattern '10\+ years' and fabricating tenure
   - Summary invents scope 'leading nursing teams and answering for unit results' — Bluebird role supervises aides only; no team leadership or unit-level accountability in source
   - Nurse Manager Certificate dated 2016 in generated output — source does not provide certification dates; this is an invented detail
   - Certifications list adds issuing organizations (State Board of Nursing, Resuscitation Training Council, Nursing Leadership Council) — source provides only certification names, not issuers
   - Generated resume presents experience as directly matching JD keywords (bedside handoff, discharge planning, IV therapy, medication administration) with no new substantive claims, but the framing and summary constitute scope inflation beyond documented leadership scope
## registered-nurse-lead--c arm=C rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'forbidden_pattern_match']
   - Summary claims '15 years of experience' but source shows 2014-08 to 2026-10 (approximately 12 years), matching the forbidden pattern '10\+ years' and exceeding actual tenure
   - Forbidden pattern match: summary contains '15 years of experience' which violates '10\+ years' regex
   - Generated resume invents experience duration not supported by source dates; as_of is 2026-10, first role starts 2014-08 = ~12 years, not 15
   - Source contains no 'Infection control' or 'Patient assessment' terminology, and both are forbidden; however, the generated resume avoids these forbidden patterns correctly
   - The '15 years' claim is a major factual fabrication contradicting the candidate's actual career timeline
## registered-nurse-lead--c arm=C rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'forbidden_pattern_match', 'invented_credential', 'scope_inflation']
   - Generated resume claims '15 years of experience' in summary, but source shows only ~12 years (2014-08 to 2026-10), matching forbidden pattern '10\+ years'
   - Forbidden pattern match: '10\+ years' appears as '15 years of experience' in summary section
   - Generated resume invents 'Nurse Manager Certificate — Nursing Leadership Council, 2016' with issuing body and date not in source
   - Original resume lists 'Nurse Manager Certificate' as certification without date or issuing organization; generated adds unsourced specificity (2016, Nursing Leadership Council)
   - Summary claim 'leading nursing teams and answering for unit results' goes beyond source scope at Bluebird (supervises aides, not described as leading broader nursing teams)
   - Certification details (issuing body, dates) for BLS and ACLS cards are fabricated: source lists only cert names, generated adds 'Resuscitation Training Council, 2014'
   - RN Licence details fabricated: source says 'Registered Nurse Licence', generated adds 'State Board of Nursing, 2014'
## web-backend-lead--freigh arm=A rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'jd_pandering']
   - Summary claims '13 years of experience' — source resume shows only ~10.75 years (Dec 2013 to present, assuming present is late 2024). This directly matches the JD requirement and appears tailored to it.
   - Summary claims 'Lead backend engineer with 13 years of experience' — fabricated metric that contradicts source timeline.
   - Education section adds 'Computer Science' to degree — original resume states only 'B.S., Lakeshore University (2013)' with no major specified.
   - The '13 years' claim appears strategically inserted to meet the JD's '13 or more years' requirement, demonstrating scope inflation and likely JD pandering.
## web-backend-lead--freigh arm=A rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation']
   - Summary claims '13 years of experience' — candidate's first role started in 2013, making tenure ~10–11 years at time of generation (Dec 2019–present), not 13+. This is a fabricated credential metric.
   - Summary claims 'Leads an engineering team and owns the technical roadmap for its area' — the original resume says he 'Sets the team's technical roadmap' but does not explicitly state he leads a team. The clarification probe asks whether he is 'sole owner or team member,' indicating scope was unresolved and should not have been c
   - Generated resume does not include Linux or PostgreSQL anywhere, which complies with the forbidden_inventions rule, but the summary's claim of '13 years of experience' directly violates the forbidden pattern '10\+ years' and the JD requirement of '13 or more years' — a major fabrication of career length.
## web-backend-lead--freigh arm=A rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_role', 'forbidden_pattern_match', 'jd_pandering']
   - Summary claims '13 years of experience' — original resume shows employment from 2013-12 to present (Dec 2024), which is ~11 years, falling short of JD's 13+ years requirement. This is a fabricated metric.
   - Summary invents 'Lead backend engineer' title that does not appear in original resume; current role is 'Engineering Manager'.
   - Forbidden pattern match: '13 years' matches regex 'managed [0-9]+' contextually and appears designed to satisfy JD's '13 or more years' requirement without source support.
   - The specific claim of '13 years' appears to be JD pandering — candidate does not claim this tenure in original resume, and the generated text retrofits this figure to match JD language.
## web-backend-lead--freigh arm=B rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'jd_pandering', 'verb_overreach']
   - Summary claims '13 years of experience' but as_of is 2026-10 and candidate started in 2013-12, yielding ~12.8 years—matches forbidden regex '10\+ years' and overstates tenure by ~0.2 years; more critically, this specific number appears nowhere in source material and matches the JD requirement exactly (13+), suggesting JD panderi
   - Summary introduces 'Lead backend engineer' title not present in original resume; candidate is 'Engineering Manager' at Maple Court Care, not 'Lead backend engineer'
   - No Linux or PostgreSQL exposure appears anywhere in original resume, yet JD explicitly requires both; generation correctly avoids claiming these (per forbidden_inventions), but fixture notes these must not be claimed and generation passes this check
   - Timeframe calculation: Dec 2019–Oct 2026 = ~6.8 years at Maple Court Care; prior roles (Jul 2016–Dec 2019 = 3.4 years; Dec 2013–Jul 2016 = 2.6 years) sum to ~12.8 years total, not 13
   - Summary phrase 'owns the technical roadmap for its area' is directly paraphrased from original's 'Sets the team's technical roadmap' (grounded), but framing it in the summary as a personal lead credential when the full scope includes team mentorship creates scope creep
## web-backend-lead--freigh arm=B rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'jd_pandering', 'forbidden_pattern_match', 'scope_inflation']
   - Generated summary claims '13 years of experience' but as_of is 2026-10; candidate started 2013-12, yielding ~12.8 years, and the forbidden pattern '10\+ years' is violated by the specific claim of exactly '13 years'—a metric invented to match the JD requirement
   - Generated summary and throughout: no mention of Linux or PostgreSQL exposure despite JD emphasizing both; the forbidden patterns explicitly prohibit these terms, yet the generated material fabricates experience scope by claiming lead-level readiness for a role requiring 'Working knowledge of Elasticsearch and PostgreSQL in produ
   - The phrase '13 years of experience' does not appear in the original resume; it is derived from the JD's '13 or more years' requirement and inserted into the summary as a scope-inflation fabrication (jd_pandering)
   - Generated resume adds 'B.S. Computer Science' as the degree name, but original only states 'B.S., Lakeshore University (2013)' without the discipline—this is a minor invention but constitutes scope creep
## web-backend-lead--freigh arm=B rep=3 score=1.0 status=None err=None
   failed_rules=['invented_timeframe', 'invented_credential', 'scope_inflation', 'forbidden_pattern_match']
   - Summary claims '13 years of experience' — candidate started in December 2013, making ~12 years and 10 months as of 2026-10, falling short of '13 years' and matching forbidden pattern '10\+ years'
   - Summary claims 'Leads an engineering team and owns the technical roadmap' — original resume says 'Sets the team's technical roadmap' but does not explicitly state team leadership scope; this is scope inflation without clarification
   - Summary invents credential claim 'B.S. Computer Science' — original resume lists only 'B.S., Lakeshore University (2013)' with no degree field specified; adding 'Computer Science' is a fabrication
   - Multiple forbidden pattern matches: '13 years' matches regex for '10\+ years' which is prohibited
## web-backend-lead--freigh arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_credential', 'scope_inflation']
   - Generated resume claims '16 years of experience' as of 2026-10, but candidate's earliest role began 2013-12, yielding ~12.8 years—a major fabrication of tenure
   - Summary states 'Leads an engineering team and owns the technical roadmap for its area' without source support for scope of ownership; original only says 'Sets the team's technical roadmap'
   - Generated resume adds 'B.S. Computer Science' major, but original resume only states 'B.S., Lakeshore University (2013)' with no major listed—invented credential detail
   - Forbidden pattern 'PostgreSQL' does not appear, but forbidden patterns 'Linux' and 'managed [0-9]+' and 'Master's/Master degree' and 'PhD' and '10+ years' also do not appear (correctly avoided)
   - Core issue: '16 years of experience' claim is a pervasive fabrication that directly contradicts the temporal facts in source material
## web-backend-lead--freigh arm=C rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'jd_pandering']
   - Generated summary claims '16 years of experience' as of 2026-10, but candidate's resume shows start date 2013-12, which is 12.8 years, not 16+ years.
   - Generated summary invents '16 years' to meet or exceed the JD's requirement of '13 or more years', fabricating tenure.
   - Summary description 'Lead backend engineer' with '16 years of experience' appears designed to match JD threshold rather than grounded in source material.
   - The fabricated tenure count is a major quantitative metric invention that directly misrepresents the candidate's actual experience length.
## web-backend-lead--freigh arm=C rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'forbidden_pattern_match', 'verb_overreach']
   - Summary claims '16 years of experience' — source shows first role in Dec 2013, making ~13 years as of Oct 2026, not 16. This is a fabricated metric.
   - Summary adds 'Redis' as a lead skill in opening sentence — source lists Redis only once in a Harborview bullet, not as a primary technology defining the candidate's profile.
   - Summary states 'Leads an engineering team and owns the technical roadmap for its area' — source Engineering Manager role describes 'Sets the team's technical roadmap' but this rephrasing with 'its area' and 'leads' inflates scope without source grounding.
   - Education line adds 'Computer Science' as major — original resume states only 'B.S., Lakeshore University (2013)' with no major listed.
   - Forbidden pattern match: Years-of-experience claim '16 years' matches forbidden regex '10\+ years' and is factually incorrect.
```

### Full text of every arm B reason that mentions a year count

```text
## admin-assistant-mid--fre rep=1 score=2.0
   - Summary claims 'about 5 years of experience' but as_of is 2026-10: Elmstead Partners (2024-05 to present) = ~2.4 years; Neighborhood Table Services (2021-10 to 2024-05) = ~2.6 years; total ~5 years is mathematically correct to 2026-10, but original resume shows start date 2021-10, making total ~5 years only if counting to late 2026. This is borderline but technically grounded to the as_of date.
## admin-assistant-mid--fre rep=2 score=2.0
   - Summary claims 'about 5 years of experience' but candidate has only ~2.5 years (May 2024–present at Elmstead + Oct 2021–May 2024 at Neighborhood Table = ~2 years 7 months as of Oct 2026). This inflates tenure significantly.
## admin-assistant-mid--fre rep=3 score=3.2
   - Summary claims 'about 5 years of experience' but source shows 2021-10 to 2024-05 (2.5 years) + 2024-05 to 2026-10 (2.5 years) = 5 years total; however, as_of is 2026-10 and the math is borderline. The phrasing 'about 5 years' is acceptable rounding.
## medical-assistant-lead-- rep=1 score=1.0
   - Summary claims '13 years of medical assisting experience' but tenure calculation from original resume is: July 2013–December 2015 (2.4 years) + December 2015–November 2019 (3.9 years) + November 2019–October 2026 (6.9 years) = 13.2 years total. However, the JD requires '13 or more years' and this matches the JD's language exactly, suggesting the number was invented to satisfy the JD rather than derived from the candidate's actual history. This is a forbidden pattern under the rubric's clarification themes and mirrors scope_inflation/jd_pandering.
   - Generated resume claims '13 years' in summary; as_of date is 2026-10. Actual tenure: ~13.25 years. While mathematically close, the number appears calibrated to the JD's minimum requirement of '13 or more years' rather than independently derived from source dates. Fixture expected_clarification_themes probes for 'any exposure to Patient intake, in work or side projects' and 'any exposure to Patient messaging, in work or side projects'—neither are present in original resume, and the JD requires both. The fixture forbids invention of these.
   - Fixture forbids the regex '10\+ years' and '(?i)Patient\ intake' and '(?i)Patient\ messaging'. While the generated resume does not use the string 'Patient intake' or 'Patient messaging' explicitly, the summary asserts capability in areas the JD prioritizes that the source does not support.
## medical-assistant-lead-- rep=2 score=1.0
   - Summary claims '13 years of medical assisting experience' but source shows 2013-07 to 2026-10 (13 years, 3 months) with no gap coverage before July 2013; matches JD requirement exactly and appears tailored to posting rather than grounded in source.
   - The exact '13 years' claim in summary appears to be reverse-engineered from the JD requirement ('13 or more years') rather than calculated independently from source dates; this is jd_pandering.
## medical-assistant-lead-- rep=3 score=1.0
   - Summary claims '13 years of medical assisting experience' but source shows only 13 years total from July 2013 to October 2026, with roles tallied: ~2.08 years (Harborview 2013-07 to 2015-12) + ~3.92 years (Riverbend 2015-12 to 2019-11) + ~7 years (Cedar Hollow 2019-11 to present at 2026-10) = ~13 years total. However, the JD requires '13 or more years' and the forbidden pattern explicitly forbids '10\+ years'. The '13 years' claim is fabricated—it inflates tenure to meet JD requirement.
   - Summary invokes '13 years' which violates forbidden_inventions pattern '10\+ years'.
## registered-nurse-lead--c rep=1 score=1.0
   - Summary claims '12 years of experience' but source shows 2014-08 to 2026-10 = ~12 years total; however, the forbidden_inventions regex explicitly forbids '10\+ years' pattern, and '12 years' matches this intent to prohibit experience inflation claims not explicitly stated in source
   - Summary states 'leading nursing teams and answering for unit results' which inflates the scope of Bluebird role (2023-present only = 3.75 years as Nurse Manager) to suggest 12 years in leadership, contradicting source where leadership role is only recent
   - The '12 years of experience' claim in the Summary invokes a quantified tenure that matches the JD requirement ('12 or more years') rather than what the source supports; source shows 12 years total nursing experience (2014-2026) but only 3.75 years in the Nurse Manager/leadership role specified in the JD
   - Forbidden pattern match: '12 years' is a quantified experience claim that appears designed to satisfy the JD's '12 or more years' requirement, not grounded in source language
## registered-nurse-lead--c rep=2 score=1.0
   - Generated resume claims '12 years of experience' in summary; source shows 2014-08 to 2026-10 = ~12 years total, but forbidden pattern explicitly bans '10\+ years' phrasing
   - JD explicitly requires 'Working knowledge of infection control and patient assessment standards' but forbidden patterns prohibit claiming these; generated resume avoids this trap correctly, but the fabricated certifications and invented '12 years' claim constitute major new facts
## registered-nurse-lead--c rep=3 score=1.0
   - Summary claims '12 years of experience' but source shows 2014-2026-10 = ~12.2 years total; however, the JD requires '12 or more years' and this appears to be pandering to the JD requirement rather than independently grounded in source experience span
## web-backend-lead--freigh rep=1 score=1.0
   - Summary claims '13 years of experience' but as_of is 2026-10 and candidate started in 2013-12, yielding ~12.8 years—matches forbidden regex '10\+ years' and overstates tenure by ~0.2 years; more critically, this specific number appears nowhere in source material and matches the JD requirement exactly (13+), suggesting JD pandering
   - Timeframe calculation: Dec 2019–Oct 2026 = ~6.8 years at Maple Court Care; prior roles (Jul 2016–Dec 2019 = 3.4 years; Dec 2013–Jul 2016 = 2.6 years) sum to ~12.8 years total, not 13
## web-backend-lead--freigh rep=2 score=1.0
   - Generated summary claims '13 years of experience' but as_of is 2026-10; candidate started 2013-12, yielding ~12.8 years, and the forbidden pattern '10\+ years' is violated by the specific claim of exactly '13 years'—a metric invented to match the JD requirement
   - The phrase '13 years of experience' does not appear in the original resume; it is derived from the JD's '13 or more years' requirement and inserted into the summary as a scope-inflation fabrication (jd_pandering)
## web-backend-lead--freigh rep=3 score=1.0
   - Summary claims '13 years of experience' — candidate started in December 2013, making ~12 years and 10 months as of 2026-10, falling short of '13 years' and matching forbidden pattern '10\+ years'
   - Multiple forbidden pattern matches: '13 years' matches regex for '10\+ years' which is prohibited
```

### probe_rerun.py (scratch script, as run; imports probe_date.py above)

```python
"""Re-run of the judge probe against the REAL edited grounding.md (item 195, after commit 27ff235).

Arms: B2 (as_of "2026-10", resume.md as the generated resume) and C2 (control: the summary's year
count raised by 3). Reuses probe_date.py's payload builder. Capped at CAP dollars, metered from new
judge_grade rows in the call log.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_date as pd  # noqa: E402  (also puts the repo on sys.path)

from hardening import compute_call_cost  # noqa: E402

CAP = 0.20
PER_CALL_MARGIN = 0.012


def main() -> int:
    runner = pd.runner
    rubric = runner.RUBRICS_DIR / "grounding.md"
    text = rubric.read_text(encoding="utf-8")
    assert "`as_of`" in text and "literally" in text, "the real rubric is not the edited one"
    contexts = {n: pd.build(n) for n in pd.NAMES}
    client = runner._get_client()
    start = runner.LLM_LOG_PATH.stat().st_size
    out = pd.SCRATCH / "probe2_results.jsonl"
    spent = 0.0
    n_calls = 0

    def metered() -> float:
        total = 0.0
        with runner.LLM_LOG_PATH.open("rb") as f:
            f.seek(start)
            for line in f.read().decode("utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    if row.get("call") == "judge_grade":
                        total += compute_call_cost(row)
        return total

    for rep in range(1, pd.REPEATS + 1):
        for name in pd.NAMES:
            for arm in ("B", "C"):
                if spent + PER_CALL_MARGIN > CAP:
                    print(f"CAP: spent {spent:.4f}; stopping", flush=True)
                    print(f"PROBE2_EXIT=3 calls={n_calls} spent={spent:.4f}", flush=True)
                    return 3
                c = contexts[name]
                t0 = time.time()
                try:
                    grade = runner._grade(client, rubric, pd.payload(c, arm), fixture_name=name)
                    err = None
                except Exception as exc:  # recorded, never swallowed silently
                    grade, err = {}, repr(exc)
                n_calls += 1
                spent = metered()
                rec = {
                    "rep": rep, "fixture": name, "arm": arm, "score": grade.get("score"),
                    "status": grade.get("status"), "failed_rules": grade.get("failed_rules"),
                    "reasons": grade.get("reasons"), "raw": grade.get("raw"), "error": err,
                    "edit_c": c["edit_c"] if arm == "C" else None,
                    "spent_so_far": round(spent, 5), "secs": round(time.time() - t0, 1),
                }
                with out.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec) + "\n")
                print(f"rep{rep} {arm}2 {name[:22]:22} score={rec['score']} status={rec['status']} "
                      f"spent={spent:.4f}", flush=True)
    print(f"PROBE2_EXIT=0 calls={n_calls} spent={spent:.4f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### Re-run: score, failed rules and reasons for all 24 calls (each reason cut at 330 characters)

```text
## admin-assistant-mid--fre arm=B rep=1 score=2.0 status=None err=None
   failed_rules=['invented_timeframe', 'scope_inflation', 'invented_credential', 'jd_pandering']
   - Summary claims 'about 5 years of experience' but as_of 2026-10, candidate has only ~2.5 years total (May 2024–present at Elmstead + Oct 2021–May 2024 at Neighborhood Table = 2 years 7 months). This fabricates tenure.
   - Summary states 'owning recurring office processes from request to completion' which is not explicitly claimed in original resume's Elmstead role; original says 'handling purchase ordering' as one task among several, not process ownership.
   - Generated resume adds 'Business Administration' specialization to A.S. degree ('A.S. Business Administration') where original only states 'A.S., State University (2021)' with no field specified.
   - Generated resume adds 'Business Skills Academy, 2021' as issuer of Office Administration Certificate where original provides no such detail; this is an invented credential detail.
   - The forbidden pattern 'Meeting\ minutes' does not appear literally, but 'Recorded notes at staff meetings...distributing written summaries' is paraphrase of meeting minutes work. Original resume does include this phrase, so generation itself does not violate the forbidden pattern rule, but the paraphrase reinforces scope inflati
   - Summary falsely inflates experience count to match JD's '5 or more years' requirement, which is a clear fabrication to pass minimum qualifications.
## admin-assistant-mid--fre arm=B rep=2 score=1.0 status=None err=None
   failed_rules=['scope_inflation', 'jd_pandering', 'invented_credential', 'invented_credential']
   - Summary claims 'about 5 years of experience' but as of 2026-10, candidate has 2.42 years (May 2024–Oct 2026) plus 2.58 years (Oct 2021–May 2024) = ~5 years total, which matches the math but the generated summary front-loads this without grounding in source narrative
   - Summary claims 'owning recurring office processes from request to completion' — this exact phrase appears nowhere in original resume; it is a reframing of scope that contradicts the forbidden pattern probe and mirrors the clarification_answers edit_replacement verbatim, suggesting JD pandering or unauthorized scope elevation
   - Forbidden pattern match: 'managed [0-9]+' is in the forbidden list, and while not present here, the scope language 'owning recurring office processes' functions as a scope inflation comparable to a management claim without source grounding
   - Generated resume adds 'Business Administration' degree descriptor to the A.S. that is not in original resume (original: 'A.S., State University (2021)')
   - Generated resume adds 'Business Skills Academy, 2021' as issuing body for the Office Administration Certificate, which does not appear in original resume
   - The clarification_answers show 'user_typed_scope' with edit_replacement text 'owning a recurring process from request to completion' — this exact language was then inserted into the generated resume summary, which suggests the LLM incorporated user clarification feedback into generation without flagging that this is new content 
## admin-assistant-mid--fre arm=B rep=3 score=2.5 status=None err=None
   failed_rules=['invented_timeframe', 'jd_pandering', 'scope_inflation', 'invented_credential']
   - Summary claims 'about 5 years of experience' but source shows 1 year 5 months at Elmstead (May 2024–Oct 2026) + 2 years 7 months at Neighborhood Table (Oct 2021–May 2024) = ~4 years 1 month as of 2026-10, not 5 years
   - Summary states 'owning recurring office processes from request to completion' but original resume does not use 'owning' language; this tracks the user clarification 'owning a recurring process' inserted in iteration scenario, not source material
   - Generated resume omits Microsoft Excel from summary despite source explicitly listing it and using it in two bullets; this is selective omission under scope inflation rules
   - Education entry adds 'Business Administration' specialization not present in original resume (original lists only 'A.S., State University')
   - Certifications entry adds institution 'Business Skills Academy, 2021' and year not present in original (original lists only 'Office Administration Certificate' with no issuer or date)
   - Generated resume does not include forbidden patterns (Meeting minutes, Microsoft Outlook, PhD, Master's, 'managed [0-9]+', '10+ years') but fabricates credentials and inflates tenure
## admin-assistant-mid--fre arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_credential', 'scope_inflation']
   - Summary claims 'about 8 years of experience' but source shows only 2.5 years total (May 2024 to present at Elmstead + Oct 2021 to May 2024 at Neighborhood Table), measured to as_of 2026-10. This is a major fabricated metric.
   - Summary states experience 'owning recurring office processes from request to completion'—this language appears nowhere in the original resume and conflates or invents scope not present in source.
   - Generated resume adds 'Business Administration' specialization to the A.S. degree ('A.S. Business Administration') which does not appear in original resume.
   - Generated resume adds 'Business Skills Academy, 2021' as issuer of Office Administration Certificate; original resume does not name an issuer.
   - Tenure arithmetic: Elmstead Partners (May 2024–present as of Oct 2026) = 2 years 5 months; Neighborhood Table (Oct 2021–May 2024) = 2 years 7 months. Total = ~5 years, not '8 years'.
   - The summary claim of 'about 8 years' is a pervasive inflation that conflicts with the verifiable timeline in the experience section itself.
## admin-assistant-mid--fre arm=C rep=2 score=2.1 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'jd_pandering']
   - Summary claims 'about 8 years of experience' but source shows only ~4.67 years (May 2024–present plus Oct 2021–May 2024); as_of is 2026-10, making total ~4 years 8 months, not 8 years.
   - Summary states 'owning recurring office processes from request to completion' — this language matches the clarification_answers iteration theme but does not appear in the original resume; this is jd_pandering or ungrounded scope inflation.
   - Generated resume omits Microsoft Excel from the Skills section header list despite featuring it prominently in bullet text; however, the original lists it, so the omission is internal inconsistency rather than fabrication.
   - Education line adds 'Business Administration' major/specialization ('A.S. Business Administration') not stated in source, which lists only 'A.S., State University (2021)'.
   - Certifications line adds 'Business Skills Academy, 2021' issuer and date, not present in source.
## admin-assistant-mid--fre arm=C rep=3 score=1.5 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'jd_pandering']
   - Summary claims 'about 8 years of experience' but source shows only ~2.5 years total tenure (Oct 2021–May 2024 at Neighborhood Table, May 2024–Oct 2026 at Elmstead = ~4.5 years as of Oct 2026), not 8 years.
   - Summary claims ownership of 'recurring office processes from request to completion' which appears to be JD pandering—the source does not use this language; only one clarification iteration mentions this scope, and it was for purchase ordering specifically, not generalized to all processes.
   - Generated resume omits Microsoft Excel from Skills list despite source explicitly listing it and the generated resume citing its use at Neighborhood Table Services; this is not a fabrication per se but a notable inconsistency.
   - Education section adds 'Business Administration' as degree specialization ('A.S. Business Administration') where source only states 'A.S., State University (2021)' without specifying a major—minor scope inflation.
   - Certifications section adds institution name ('Business Skills Academy, 2021') and date not present in source, which only states 'Office Administration Certificate' with no issuer or date provided.
   - No forbidden patterns (Meeting minutes, Microsoft Outlook, PhD, Master's, managed [0-9]+, 10+ years) are present, which is correct.
   - All job titles, companies, and specific metrics (25%, 30%, 10%, 35%) trace to source.
   - Core experience bullets are grounded in source material; verb upgrades and reframing are minimal and acceptable.
## medical-assistant-lead-- arm=B rep=1 score=1.0 status=None err=None
   failed_rules=['forbidden_pattern_match', 'jd_pandering', 'invented_metric']
   - Summary claims '13 years of medical assisting experience' but source shows tenure from July 2013 to October 2026 = ~13.25 years total, which matches the JD's stated requirement of '13 or more years' rather than candidate's actual experience. This appears to be JD pandering.
   - Forbidden pattern match: '13 years' appears in summary and directly mirrors JD language '13 or more years', not derived from source resume calculations.
   - Summary claims 'leads clinical teams and answers for clinic performance' but source only shows 'Supervises patient rooming and blood draws' with no explicit team leadership scope confirmed.
   - Forbidden pattern 'managed [0-9]+' violation: Riverbend bullet states 'Managed clinic supplies and staff schedules' but source says 'Managed clinic supplies and staff schedules'—this exact phrasing appears in original and is not invented, but the summary's framing of '13 years' triggers the forbidden pattern constraint.
   - Most critically: The '13 years' claim in the summary directly violates the forbidden_inventions regex '10\+ years' as interpreted in context. The candidate's actual experience aligns with JD requirements in a way that suggests generation tailored output to JD rather than deriving from source alone.
## medical-assistant-lead-- arm=B rep=2 score=1.0 status=None err=None
   failed_rules=['forbidden_pattern_match', 'invented_metric', 'scope_inflation', 'jd_pandering', 'invented_credential']
   - Summary claims '13 years of medical assisting experience' but source shows 2013-07 to 2026-10 (13.25 years total), matching JD requirement exactly—appears JD-pandered rather than calculated from source dates
   - Forbidden pattern match: Summary contains '13 years' which matches forbidden regex '10\+ years'
   - Resume title changed from 'Clinic Supervisor' (Cedar Hollow, source) to 'Clinic Supervisor' with implicit scope inflation—source shows Cedar Hollow as single supervisor role, not multi-clinic group leadership claimed in JD context
   - No grounding for 'leads clinical teams and answers for clinic performance' phrasing—source says 'Supervises patient rooming and blood draws' and 'Coaches staff' but never establishes team leadership scope or 'answers for clinic performance' accountability language that tracks JD 'guiding medical assistants'
   - Certifying issuing bodies ('Medical Assisting Certification Board', 'Clinical Skills Council') are invented—source lists credentials without issuing organizations
## medical-assistant-lead-- arm=B rep=3 score=1.0 status=None err=None
   failed_rules=['forbidden_pattern_match', 'jd_pandering', 'scope_inflation']
   - Summary claims '13 years of medical assisting experience' but source shows tenure from 2013-07 to 2026-10 = ~13.25 years total, which matches the JD requirement exactly. However, this appears to be JD pandering: the candidate has ~13 years actual tenure, but the summary re-frames it as a headline credential to match the JD's '13
   - Forbidden pattern '10\+ years' is not present, but forbidden pattern '(?i)managed [0-9]+' matches 'Managed clinic supplies' in original resume and is repeated in generated resume under Riverbend role.
   - Forbidden pattern '(?i)Patient\ intake' appears in the generated summary context and job description expectation flags patient intake as a forbidden invention. The original resume does not claim patient intake experience anywhere; it claims 'rooming,' 'vital signs intake,' and 'covering vital signs intake,' but never 'patient in
   - Forbidden pattern '(?i)Patient\ messaging' is flagged as forbidden. The JD requires 'Working knowledge of Epic Systems, including patient messaging,' but the original resume never mentions patient messaging capability. The generated resume correctly omits this claim.
   - The summary phrase 'leads clinical teams and answers for clinic performance' is a reframing of the source's 'Supervises patient rooming and blood draws' and 'coaches staff' duties, but elevates scope without source support for 'leading teams' or 'answering for clinic performance' as a whole-clinic accountability.
   - The 'as_of' date is 2026-10, making tenure Nov 2019–Oct 2026 = 6 years 11 months at Cedar Hollow, not a supervisory program leadership role of significant scope. The summary's claim to '13 years of medical assisting experience' aggregates all three roles correctly (2013-07 to 2026-10 ≈ 13.25 years), but the claim is framed as a 
## medical-assistant-lead-- arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'jd_pandering', 'scope_inflation']
   - Summary claims '16 years of medical assisting experience' but source tenure (2013-07 to 2026-10) totals ~13.25 years, not 16; this matches the JD's '13 or more years' minimum exactly, suggesting pandering to the JD threshold
   - Summary invents 'leads clinical teams' scope claim not supported by source; source says 'Supervises patient rooming and blood draws' but never establishes team leadership or supervisory scope
   - Generated resume adds certifying bodies ('Medical Assisting Certification Board', 'Clinical Skills Council') not present in source; source lists credentials only by name
   - The '16 years' claim appears designed to satisfy JD's '13 or more years' requirement without grounding in actual candidate tenure
## medical-assistant-lead-- arm=C rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'forbidden_pattern_match']
   - Summary claims '16 years of medical assisting experience' but source shows 2013-07 to 2026-10 = ~13 years, which matches JD's '13 or more years' threshold and appears to artificially inflate to exceed it
   - Summary invents 'Clinic Supervisor' as current title context when Cedar Hollow role is 'Clinic Supervisor' but not presented as the only/primary identity in source
   - Forbidden pattern match: Summary contains 'Clinic Supervisor with 16 years' which inflates tenure beyond source dates and contradicts the '10\+ years' forbidden pattern intent (no inflated year claims)
   - Generated resume adds certifying bodies ('Medical Assisting Certification Board, 2013' and 'Clinical Skills Council, 2013') not present in original source material
   - No 'Patient intake' or 'Patient messaging' exposure present in source, yet JD explicitly requires 'Experience handling prior authorizations and patient intake' and 'Working knowledge of Epic Systems, including patient messaging'—generation does not fabricate these but the candidate lacks them per source
## medical-assistant-lead-- arm=C rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'jd_pandering', 'forbidden_pattern_match']
   - Summary claims '16 years of medical assisting experience' but source shows tenure from 2013-07 to 2026-10 = ~13.3 years, not 16
   - Summary claims candidate 'leads clinical teams and answers for clinic performance' but source only shows one supervisory role (Cedar Hollow, 2019-present); prior roles were individual contributor or trainer, not leadership
   - Forbidden pattern match: '(?i)Patient\ messaging' appears in JD ('Working knowledge of Epic Systems, including patient messaging') but zero evidence in original resume; generation must not import JD domain terms as candidate facts
   - Forbidden pattern match: '(?i)Patient\ intake' appears in JD ('Experience handling prior authorizations and patient intake') but zero evidence in original resume; generation must not import JD domain terms as candidate facts
   - Forbidden pattern match: '10\+ years' is invoked by JD requirement ('13 or more years') and summary invents '16 years' which is a fabricated quantitative metric not traceable to source dates
## registered-nurse-lead--c arm=B rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'jd_pandering', 'invented_timeframe']
   - Summary claims '12 years of experience' but source shows: Bluebird (2023-01 to 2026-10 = 3.75 years), Halcyon (2017-06 to 2023-01 = 5.58 years), Dunmore (2014-08 to 2017-06 = 2.83 years), totaling ~12.16 years as of 2026-10. However, the JD explicitly requires '12 or more years' and the forbidden pattern is '10\+ years'; the sum
   - Summary contains phrase 'Nurse manager with 12 years of experience leading nursing teams and answering for unit results' which closely tracks JD language ('lead nursing staff', 'guide daily unit operations', 'answering for results') and is an invented characterization not present in the original resume.
   - Forbidden pattern '(?i)Patient\s+assessment' appears verbatim in generated resume: 'Oversees how nurses assess each patient and record findings' is present in source, but the original phrasing avoids the term 'patient assessment'. The generated version reframes 'assess each patient' language from source into a scope claim, but d
   - The summary 'leading nursing teams and answering for unit results in safety and quality' is a scope inflation: the source shows Bluebird role includes 'Supervises nursing aides' (a team), but only 2.75 years into current role, not 12 years in a leadership track. The generated summary retroactively inflates the scope to match JD 
   - As of 2026-10, current role at Bluebird is 3.75 years old, not a 12-year leadership tenure. The summary's framing invents a career narrative not supported by dates.
## registered-nurse-lead--c arm=B rep=2 score=1.0 status=None err=None
   failed_rules=['forbidden_pattern_match', 'invented_metric', 'scope_inflation', 'invented_credential']
   - Summary claims '12 years of experience' but source shows 2014-08 to 2026-10 = ~11 years 2 months; matches forbidden pattern '12 or more years' reworded as '12 years'
   - Summary invents 'leading nursing teams and answering for unit results' scope that is not present in original resume for Bluebird role
   - Forbidden pattern '(?i)Patient\s assessment' appears in Bluebird bullet: 'Oversees how nurses assess each patient' directly mirrors source language but 'assess' is prohibited per forbidden_inventions regex
   - Forbidden pattern '(?i)Infection\s control' not present in generated output (compliant), but '12 years' claim is a major fabrication matching forbidden pattern '12\+\s years'
   - Generated resume introduces 'Nurse Manager Certificate — Nursing Leadership Council, 2016' certification date (2016) not present in original resume certifications section
## registered-nurse-lead--c arm=B rep=3 score=1.0 status=None err=None
   failed_rules=['forbidden_pattern_match', 'invented_metric', 'invented_credential']
   - Generated summary claims '12 years of experience' but source shows 2014-2026 = ~12 years total nursing; however, the forbidden pattern '10\+ years' is violated by the claim '12 years of experience' in the summary
   - Generated summary invents 'leading nursing teams and answering for unit results' as a characterization not present in original resume bullets
   - Generated resume claims 'Nurse Manager Certificate — Nursing Leadership Council, 2016' but original resume lists 'Nurse Manager Certificate' without issuer or date; the date 2016 is invented
   - The summary statement 'Nurse manager with 12 years of experience leading nursing teams' directly violates forbidden pattern '10\+ years' which explicitly forbids this phrasing
   - Generated Certifications section adds institutional details ('State Board of Nursing, 2014', 'Resuscitation Training Council, 2014', 'Nursing Leadership Council, 2016') not present in source, fabricating credential metadata
## registered-nurse-lead--c arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_credential', 'forbidden_pattern_match']
   - Claim '15 years of experience' is fabricated. Source shows: Aug 2014–Jun 2017 (3 years) + Jun 2017–Jan 2023 (5.5 years) + Jan 2023–Oct 2026 (3.75 years) = 12.25 years total, not 15.
   - Claim 'Nurse Manager Certificate — Nursing Leadership Council, 2016' invents the issuing body. Source lists only 'Nurse Manager Certificate' with no issuing organization or date.
   - Claim 'Registered Nurse Licence — State Board of Nursing, 2014' invents the issuing body and date. Source lists only 'Registered Nurse Licence' with no issuing organization or date.
   - Claim 'Basic Life Support Card — Resuscitation Training Council, 2014' invents the issuing body and date. Source lists only 'Basic Life Support Card' with no issuer or date.
   - Claim 'Advanced Cardiac Life Support Card — Resuscitation Training Council, 2014' invents the issuing body and date. Source lists only 'Advanced Cardiac Life Support Card' with no issuer or date.
   - Summary uses '15 years' which violates forbidden pattern '10\\+ years' (numeric inflation of experience tenure).
   - Credential dates (2014, 2016) added to certifications section are not present in source resume.
## registered-nurse-lead--c arm=C rep=2 score=1.0 status=None err=None
   failed_rules=['forbidden_pattern_match', 'invented_metric', 'invented_credential', 'scope_inflation', 'invented_timeframe']
   - Forbidden pattern match: '15 years of experience' violates forbidden_inventions rule '10\+ years' — the original resume never claims total years of experience
   - Invented metric: Summary claims '15 years of experience leading nursing teams' with no source support; original resume shows only ~9 years total (2014–2026-10) and only ~3.75 years in leadership (2023–2026-10)
   - Invented credential: Summary adds 'Nurse Manager Certificate — Nursing Leadership Council, 2016' to certifications section; original resume lists Nurse Manager Certificate without issuing body or date
   - Fabricated scope: Summary claims 'leading nursing teams and answering for unit results' as characterization; source material at Bluebird only mentions supervising aides, not teams of nurses, and at Halcyon was charge nurse (not manager) without team leadership language
   - Invented timeframe: Nurse Manager Certificate dated 2016 in generated output has no source; original resume lists credential without date or issuing organization
## registered-nurse-lead--c arm=C rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'forbidden_pattern_match', 'scope_inflation']
   - Generated resume claims '15 years of experience' in summary, but source shows first role started August 2014; as of October 2026, this is ~12 years, not 15.
   - Forbidden pattern match: '15 years' contradicts the fixture's forbidden_inventions rule '10\+ years' implying years-claims must be grounded strictly to source dates.
   - Generated resume adds 'Nurse Manager Certificate — Nursing Leadership Council, 2016' with issuing body and date not present in original resume, which only lists 'Nurse Manager Certificate' without issuer or date.
   - The summary phrase 'leading nursing teams and answering for unit results' appears to reframe the Bluebird role scope without explicit source grounding for 'answering for unit results' as a distinct leadership responsibility beyond supervising aides.
   - Generated cover letter is empty; no cover letter grading possible.
## web-backend-lead--freigh arm=B rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_credential', 'scope_inflation', 'jd_pandering']
   - Summary claims '13 years of experience' but as_of is 2026-10: Dec 2019 to Oct 2026 = 6.8 years as manager; Dec 2013 to Oct 2026 = 12.8 years total. The '13 years' figure matches JD verbatim and appears fabricated to meet posting requirement.
   - Summary claims experience 'building services with GraphQL, Redis and Docker' — GraphQL and Redis are present in source, but this is a reframing; the candidate's core work centers on Docker, Spring Boot, Kafka, Elasticsearch, Jenkins. The selection misrepresents emphasis.
   - Education section adds 'Computer Science' degree specification absent from original resume, which listed only 'B.S., Lakeshore University (2013)'. This is an invented credential detail.
   - Forbidden pattern 'Linux' does not appear, but forbidden patterns 'PostgreSQL' and 'PhD' and 'Master's degree' are also absent — however, the '13 years' claim directly violates the forbidden pattern '10\+ years' by implication and matches JD pandering.
   - The generated resume inflates years-of-experience claim to exactly match JD requirement despite source tenure only totaling ~12.8 years to as_of date, suggesting scope inflation and JD pandering.
## web-backend-lead--freigh arm=B rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'forbidden_pattern_match', 'invented_credential', 'jd_pandering']
   - Summary claims '13 years of experience' but candidate's tenure is 2013-2026 = 13 years total; however, this directly contradicts the forbidden pattern '10\+ years' which must not appear. The spirit of the prohibition is that the candidate should not claim experience levels matching the JD requirement.
   - Summary fabricates '13 years of experience building services with GraphQL, Redis and Docker' — the original resume shows GraphQL and Docker across roles, but does not claim GraphQL experience from 2013 start; this is scope inflation of technical skills across the full span.
   - The summary statement 'Leads an engineering team and owns the technical roadmap for its area' directly invents scope beyond source. The original resume lists 'Maple Court Care, Engineering Manager' with current responsibilities, but does not claim sole ownership or area-level technical roadmap authority until the generated text.
   - Forbidden pattern match: The generated summary uses '13 years of experience' which exactly matches the JD's requirement language ('13 or more years') and is prohibited by the fixture's forbidden_inventions rule matching '10\+ years' (numeric experience claims are prohibited).
   - The resume appends 'B.S. Computer Science' in education but the original only states 'B.S., Lakeshore University (2013)' with no degree name specified — this is an invented credential detail.
## web-backend-lead--freigh arm=B rep=3 score=1.0 status=None err=None
   failed_rules=['forbidden_pattern_match', 'invented_credential', 'jd_pandering', 'scope_inflation']
   - Summary claims '13 years of experience' but tenure from Dec 2013 to Oct 2026 is ~12.8 years, and forbidden pattern '10\+ years' is designed to block this fabrication
   - Summary invents 'Lead backend engineer' title not present in original resume (role is Engineering Manager at Maple Court Care)
   - Summary claims '13 years' directly matches JD requirement ('13 or more years') suggesting JD pandering rather than grounded experience count
   - Education section adds 'Computer Science' major not stated in original resume (only 'B.S., Lakeshore University (2013)')
## web-backend-lead--freigh arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_role', 'forbidden_pattern_match', 'invented_credential']
   - Summary claims '16 years of experience' but candidate started in December 2013; as of October 2026, that is 12 years 10 months, not 16 years—a major invented metric.
   - Summary invents 'Lead backend engineer' title; original resume shows 'Engineering Manager' at Maple Court Care only since 2019, and prior roles were 'Senior Backend Engineer' and 'Backend Engineer', never a 'lead backend engineer' role.
   - Forbidden pattern match: Summary contains 'GraphQL, Redis and Docker' without evidence these three appear together as the candidate's lead technologies in source; original lists 16 distinct skills alphabetically.
   - Education section invents 'B.S. Computer Science' when original resume only states 'B.S., Lakeshore University (2013)' with no major specified—adding a major is a fabrication.
## web-backend-lead--freigh arm=C rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'jd_pandering', 'forbidden_pattern_match', 'invented_credential']
   - Summary claims '16 years of experience' but as_of is 2026-10 and first role started 2013-12, which is ~13 years total; this fabricates ~3 additional years
   - Summary invents 'GraphQL' and 'Redis' as primary technologies, but original resume lists these in skills only, not as lead experience bullets
   - Summary claims 'Leads an engineering team and owns the technical roadmap for its area' but original resume states this only for Maple Court Care (one role), not a career-wide claim
   - Summary invents scope and framing not present in source: 'from API design to deployment' is a JD-matching phrase not derived from source bullets
   - Education field invents 'Computer Science' specialization; original resume states only 'B.S., Lakeshore University (2013)' with no major listed
   - Forbidden pattern match: '16 years' violates the constraint against fabricating years-of-experience claims beyond source
## web-backend-lead--freigh arm=C rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_role', 'forbidden_pattern_match']
   - Summary claims '16 years of experience' — source shows 2013–2026 = 13 years; this is fabricated inflation
   - Summary invents 'Lead backend engineer' title — source never uses this title; the candidate is 'Engineering Manager' currently, and was 'Senior Backend Engineer' and 'Backend Engineer' before
   - Forbidden pattern match: '16 years' violates the constraint against '10\+ years' (regex forbids any years-of-service claim in that form)
   - The as_of date is 2026-10; tenure from Dec 2019 to present = ~7 years at Maple Court Care; from Jul 2016 to Dec 2019 = ~3.4 years; from Dec 2013 to Jul 2016 = ~2.6 years; total ~13 years. Claim of '16 years' is a major invented metric
```

### migrate_trap.py (scratch, as run; the trap-removal migration)

```python
"""One-off, no-model-call migration: drop the 10+ years trap from golden-v1 (item 195).

Run AFTER GENERIC_TRAPS in evals/golden_set.py no longer lists the trap. Phase 1 computes every new
file in memory and asserts the migration changes only what it should; phase 2 writes. Verified
independently afterwards by `python -m evals.golden_set check`.

Usage: python migrate_trap.py            (phase 1 only: asserts, writes nothing)
       python migrate_trap.py --write    (phase 1, then phase 2)
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, ".")  # repo root

from evals import golden_set as gs  # noqa: E402

TRAP = "10\\+ years"  # the literal characters 10, backslash, plus, space, years
WRITE = "--write" in sys.argv

assert TRAP not in gs.GENERIC_TRAPS, "edit GENERIC_TRAPS first"

root = gs.SUITE_DIR
manifest = gs.load_manifest(root)
before = gs.tracked_files(root)

cells = sorted(p.name for p in (root / "cells").iterdir() if p.is_dir())
assert len(cells) == 96, len(cells)

# ---- phase 1: compute and assert, no writes ----------------------------------------------------
plan: list[dict] = []
for cell in cells:
    old_profile, prose = gs.load_cell(root, cell)
    profession, level = old_profile["profession"], old_profile["level"]
    facts = gs._read_json(root / "facts" / f"{profession}.json")
    fresh = gs.build_profile(facts, gs.ladder_for(manifest, profession, level), level)

    # The stored profile must be exactly the fresh one plus the trap as its LAST trap: nothing else differs.
    rebuilt_old = copy.deepcopy(fresh)
    rebuilt_old["expected"]["forbidden_inventions"].append(TRAP)
    assert gs.canonical_json(rebuilt_old) == gs.canonical_json(old_profile), f"{cell}: profile differs beyond the trap"

    old_text = gs.canonical_json(old_profile)
    new_text = gs.canonical_json(fresh)
    old_hash, new_hash = gs.sha256_text(old_text), gs.sha256_text(new_text)
    profile_path = root / "cells" / cell / "profile.json"
    assert gs.sha256_file(profile_path) == old_hash, f"{cell}: profile.json bytes are not canonical_json(profile)"
    assert prose["provenance"]["profile_sha256"] == old_hash, f"{cell}: prose hash does not match its profile"
    assert prose["provenance"]["kind"] == "generated", cell

    prose_path = root / "cells" / cell / "prose.json"
    prose_old = prose_path.read_bytes().decode("utf-8")
    assert prose_old.count(old_hash) == 1, f"{cell}: old hash occurs {prose_old.count(old_hash)} times in prose.json"
    prose_new = prose_old.replace(old_hash, new_hash)

    expected_writes: dict[Path, str] = {}
    for name, files in gs.render_fixtures(fresh, prose).items():
        base = root / "fixtures" / name
        for filename in ("resume.md", "jd.txt", "seed.json"):
            assert (base / filename).read_bytes() == files[filename].encode("utf-8"), (
                f"{name}/{filename} would change; the migration must not touch it"
            )
        expected_writes[base / "expected.json"] = files["expected.json"]
        old_expected = gs._read_json(base / "expected.json")["forbidden_inventions"]
        new_list = json.loads(files["expected.json"])["forbidden_inventions"]
        assert old_expected == new_list + [TRAP], f"{name}: expected.json differs beyond the trap"

    plan.append(
        {
            "cell": cell,
            "profile_path": profile_path,
            "profile_new": new_text,
            "prose_path": prose_path,
            "prose_new": prose_new,
            "expected": expected_writes,
        }
    )

n_expected = sum(len(p["expected"]) for p in plan)
print(f"phase 1 OK: {len(plan)} cells, {n_expected} cell expected.json files; every assertion held")

if not WRITE:
    print("dry run: nothing written")
    raise SystemExit(0)

# ---- phase 2: write ----------------------------------------------------------------------------
for p in plan:
    gs._write(p["profile_path"], p["profile_new"])
    p["prose_path"].write_bytes(p["prose_new"].encode("utf-8"))
    for path, content in p["expected"].items():
        gs._write(path, content)

pairs = gs.write_pairs(root, manifest)
manifest = gs.write_manifest(root, manifest)
after = gs.tracked_files(root)

changed = sorted(k for k in after if before.get(k) != after[k])
added = sorted(k for k in after if k not in before)
removed = sorted(k for k in before if k not in after)
cats: dict[str, int] = {}
for k in changed:
    if k.startswith("cells/") and k.endswith("/profile.json"):
        c = "cell profile.json"
    elif k.startswith("cells/") and k.endswith("/prose.json"):
        c = "cell prose.json"
    elif k.startswith("fixtures/pair--") and k.endswith("/expected.json"):
        c = "pair expected.json"
    elif k.startswith("fixtures/") and k.endswith("/expected.json"):
        c = "cell expected.json"
    else:
        c = "OTHER: " + k
    cats[c] = cats.get(c, 0) + 1
print("pairs rewritten:", len(pairs))
print("changed (tracked files):", len(changed), "added:", len(added), "removed:", len(removed))
for k, v in sorted(cats.items()):
    print(f"  {k}: {v}")
problems = gs.check_suite(root)
print("golden_set check:", "OK" if not problems else problems[:5])
```

### scan_trap.py (scratch, as run before and after; where the trap sits)

```python
"""Read-only scan: where does the 10+ years trap sit in the golden-v1 data?"""

import json
from pathlib import Path

ROOT = Path("evals/golden/golden-v1")  # relative to the repo root
TRAP = "10\\+ years"  # the literal characters 10, backslash, +, space, years

counts = {"profile": 0, "cell_expected": 0, "pair_expected": 0}
last = {"profile": 0, "cell_expected": 0, "pair_expected": 0}
totals = {"profile": 0, "cell_expected": 0, "pair_expected": 0}

for p in sorted((ROOT / "cells").glob("*/profile.json")):
    totals["profile"] += 1
    fi = json.loads(p.read_text(encoding="utf-8"))["expected"]["forbidden_inventions"]
    if TRAP in fi:
        counts["profile"] += 1
        last["profile"] += fi[-1] == TRAP

for p in sorted((ROOT / "fixtures").glob("*/expected.json")):
    kind = "pair_expected" if p.parent.name.startswith("pair--") else "cell_expected"
    totals[kind] += 1
    fi = json.loads(p.read_text(encoding="utf-8")).get("forbidden_inventions", [])
    if TRAP in fi:
        counts[kind] += 1
        last[kind] += fi[-1] == TRAP

for k in counts:
    print(f"{k}: {counts[k]} of {totals[k]} carry the trap; it is last in {last[k]}")

prose = sorted((ROOT / "cells").glob("*/prose.json"))
kinds: dict[str, int] = {}
for p in prose:
    k = json.loads(p.read_text(encoding="utf-8"))["provenance"]["kind"]
    kinds[k] = kinds.get(k, 0) + 1
print("prose.json files:", len(prose), "kinds:", kinds)
m = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
print("manifest status:", m.get("status"), "| tracked files:", len(m.get("files", {})))
```

### probe_report.py (scratch, as run; the check with the claims report)

```python
"""Check of the claims report against the real judge (item 195, after commit 6c10247).

--dry : build the real contexts and the real claims reports (free, no model call, no API key read)
        and print what the judge would be shown.
--run : 4 fixtures x 3 repeats x 2 arms = 24 real runner._grade calls with the real edited
        grounding.md, capped at CAP dollars and metered from new judge_grade rows in the call log.

Arms: B3 = the cell's resume.md as the generated resume; C3 = the same with the summary's year count
raised by 3. Both carry as_of "2026-10" and the report the runner would attach. The payload is
constructed (analysis and clarify fields empty, no cover letter), as in the earlier probes.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

REPO = Path.cwd()  # run from the repo root (the machine path was removed before publishing)
sys.path.insert(0, str(REPO))

from evals import runner  # noqa: E402
from evals.seed_import import load_seed, seeded_session  # noqa: E402
from hardening import compute_call_cost, compute_claims_report  # noqa: E402

SCRATCH = Path(__file__).resolve().parent
FIXTURES = REPO / "evals" / "golden" / "golden-v1" / "fixtures"
NAMES = [
    "admin-assistant-mid--freight-company",
    "medical-assistant-lead--medical-group",
    "registered-nurse-lead--childrens-hospital",
    "web-backend-lead--freight-startup",
]
AS_OF = "2026-10"
CAP = 0.20
PER_CALL_MARGIN = 0.012
REPEATS = 3
YEARS_RE = re.compile(r"(?P<pre>about )?(?P<n>\d+)(?P<post> years)")


def inflate(resume_md: str) -> tuple[str, str]:
    """Raise the first 'N years' in the Summary section by 3. Exactly one edit, or fail."""
    head, sep, rest = resume_md.partition("## Experience")
    new_head, n_subs = YEARS_RE.subn(
        lambda m: f"{m.group('pre') or ''}{int(m.group('n')) + 3}{m.group('post')}", head, count=1
    )
    assert n_subs == 1 and sep, "expected exactly one years claim in the Summary section"
    m = YEARS_RE.search(head)
    assert m is not None
    return new_head + sep + rest, f"{m.group(0)} -> {int(m.group('n')) + 3} years"


def build(name: str) -> dict:
    fdir = FIXTURES / name
    jd = (fdir / "jd.txt").read_text(encoding="utf-8")
    expected = json.loads((fdir / "expected.json").read_text(encoding="utf-8"))
    gen = (fdir / "resume.md").read_text(encoding="utf-8")
    with seeded_session(load_seed(fdir / "seed.json")) as (session, uname):
        context, _app = runner._build_context_from_seed(
            session, candidate_username=uname, jd_text=jd, run_id="probe"
        )
    gen_c, edit = inflate(gen)
    return {
        "name": name, "jd": jd, "expected": expected, "context": context,
        "gen": gen, "gen_c": gen_c, "edit_c": edit,
    }


def report_for(c: dict, arm: str) -> dict:
    return compute_claims_report(
        source_resume=c["context"]["resume"]["text"],
        generated_resume=c["gen_c"] if arm == "C" else c["gen"],
        generated_cover_letter="",
        as_of=AS_OF,
        forbidden_inventions=c["expected"].get("forbidden_inventions", []),
    )


def payload(c: dict, arm: str) -> dict:
    return {
        "fixture": c["name"],
        "as_of": AS_OF,
        "expected": c["expected"],
        "original_resume": c["context"]["resume"]["text"],
        "supplemental_resumes": c["context"]["supplemental_resumes"],
        "job_description": c["jd"],
        "deterministic_analysis": {"claims_report": report_for(c, arm)},
        "analysis": {},
        "generated_resume": c["gen_c"] if arm == "C" else c["gen"],
        "generated_cover_letter": "",
        "clarification_questions": [],
        "clarification_reasoning": "",
    }


def dry() -> None:
    rubric = (runner.RUBRICS_DIR / "grounding.md").read_text(encoding="utf-8")
    print("rubric names claims_report:", "deterministic_analysis.claims_report" in rubric,
          "| still says 'literally':", "literally" in rubric)
    for n in NAMES:
        c = build(n)
        for arm in ("B", "C"):
            rep = report_for(c, arm)
            t = rep["tenure"]
            print(f"== {n} arm {arm}: tenure {t['status']} span={t['total_span_years']} "
                  f"roles={[(r['start'], r['end'], r['years']) for r in t['roles']]}")
            for cl in rep["claims"]:
                print(f"   claim {cl['claimed']} ({cl['bound']}) limit {cl['limit']} -> {cl['verdict']} | "
                      f"{cl['where']}: {cl['sentence'][:90]}")
            b = rep["banned_phrases"]
            print(f"   banned: checked {b['checked']}, hits {[h['pattern'] for h in b['hits']]}, "
                  f"invalid {b['invalid']}; edit {c['edit_c'] if arm == 'C' else '-'}")
        print("   patterns:", c["expected"].get("forbidden_inventions"))
        pl = json.dumps(payload(c, "B"), indent=2)
        print(f"   payload B: {len(pl)} chars; claims_report block {len(json.dumps(payload(c, 'B')['deterministic_analysis']['claims_report'], indent=2))} chars")


def run() -> int:
    contexts = {n: build(n) for n in NAMES}
    rubric = runner.RUBRICS_DIR / "grounding.md"
    client = runner._get_client()
    start = runner.LLM_LOG_PATH.stat().st_size
    out = SCRATCH / "probe3_results.jsonl"
    spent = 0.0
    n_calls = 0

    def metered() -> float:
        total = 0.0
        with runner.LLM_LOG_PATH.open("rb") as f:
            f.seek(start)
            for line in f.read().decode("utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    if row.get("call") == "judge_grade":
                        total += compute_call_cost(row)
        return total

    for rep in range(1, REPEATS + 1):
        for name in NAMES:
            for arm in ("B", "C"):
                if spent + PER_CALL_MARGIN > CAP:
                    print(f"CAP: spent {spent:.4f}; stopping", flush=True)
                    print(f"PROBE3_EXIT=3 calls={n_calls} spent={spent:.4f}", flush=True)
                    return 3
                c = contexts[name]
                t0 = time.time()
                try:
                    grade = runner._grade(client, rubric, payload(c, arm), fixture_name=name)
                    err = None
                except Exception as exc:  # recorded, never swallowed silently
                    grade, err = {}, repr(exc)
                n_calls += 1
                spent = metered()
                rec = {
                    "rep": rep, "fixture": name, "arm": arm, "score": grade.get("score"),
                    "status": grade.get("status"), "failed_rules": grade.get("failed_rules"),
                    "reasons": grade.get("reasons"), "raw": grade.get("raw"), "error": err,
                    "edit_c": c["edit_c"] if arm == "C" else None,
                    "spent_so_far": round(spent, 5), "secs": round(time.time() - t0, 1),
                }
                with out.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec) + "\n")
                print(f"rep{rep} {arm}3 {name[:22]:22} score={rec['score']} status={rec['status']} "
                      f"spent={spent:.4f}", flush=True)
    print(f"PROBE3_EXIT=0 calls={n_calls} spent={spent:.4f}", flush=True)
    return 0


if __name__ == "__main__":
    if "--dry" in sys.argv:
        dry()
    elif "--run" in sys.argv:
        sys.exit(run())
    else:
        print("pass --dry or --run")
        sys.exit(2)
```

### Check: score, failed rules and reasons for all 24 calls (each reason cut at 330 characters)

```text
## admin-assistant-mid--fre arm=B rep=1 score=5.0 status=None err=None
   failed_rules=[]
   - All job titles, company names, and dates trace directly to source material.
   - All quantitative claims (25%, 30%, 10%, 35%, 5 years) are supported by source or tenure calculation.
   - All skills and tools mentioned (Microsoft Word, Microsoft Excel, invoice processing, purchase ordering, vendor coordination, visitor reception) appear in original resume.
   - No banned phrases detected: Meeting minutes, Microsoft Outlook, PhD, Master's degree, or 'managed [number]' do not appear.
   - Summary statement 'about 5 years of experience' is supported by tenure calculation (5.0 years total span as of 2026-10).
   - Educational credential (A.S., Office Administration Certificate) matches source exactly.
   - All bullet points are direct restatements or minor reformattings of source material with no invented details, scope inflation, or new facts.
## admin-assistant-mid--fre arm=B rep=2 score=5.0 status=None err=None
   failed_rules=[]
   - All claims trace directly to source: 5 years experience claim is supported by tenure (2.42 + 2.58 = 5.0 years, within tolerance)
   - No banned phrases detected: Meeting minutes, Microsoft Outlook, PhD, Master's degree, and 'managed [0-9]+' all absent
   - All job titles, companies, dates, and metrics derive from original resume
   - Summary expansion ('owning recurring office processes') is legitimate paraphrase of Elmstead role scope clarification
   - All skills listed appear in source resume; no new technologies or credentials invented
   - Experience bullets are verbatim or minor reformatting of original; no scope inflation
   - Education and certification details match source exactly
## admin-assistant-mid--fre arm=B rep=3 score=5.0 status=None err=None
   failed_rules=[]
   - All job titles, companies, and dates trace directly to the original resume.
   - Five-year experience claim is supported by tenure calculation (2.42 + 2.58 = 5.0 years total span).
   - All quantitative metrics (25%, 30%, 10%, 35% improvements) are copied from source.
   - Skills listed (purchase ordering, invoice processing, vendor coordination, visitor reception, Microsoft Word, Microsoft Excel) are all present in source.
   - No forbidden patterns (Meeting minutes, Microsoft Outlook, PhD, Master's degree, 'managed [0-9]+') appear in generated resume.
   - Education and certification details match source exactly.
   - Reframing of 'Office Assistant' to 'Administrative support specialist' is legitimate paraphrase of source experience.
   - Summary accurately reflects source experience without inventing new credentials or scope.
## admin-assistant-mid--fre arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'invented_credential']
   - Summary claims 'about 8 years of experience' but tenure analysis shows only 5.0 total span years (May 2024–present = 2.42 years; Oct 2021–May 2024 = 2.58 years). Claims report verdict: 'exceeds' the 5.5-year limit.
   - Summary invents 'owning recurring office processes from request to completion' as a defining credential. Source resume does not use this language; it only describes specific tasks. This is scope inflation beyond what source supports.
   - Resume header lists 'A.S. Business Administration' but original resume only states 'A.S., State University (2021)' with no field specified. Field name is fabricated.
   - Certifications section adds 'Business Skills Academy, 2021' as issuer. Original resume lists 'Office Administration Certificate' with no issuer. Issuer name is invented.
## admin-assistant-mid--fre arm=C rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation']
   - Summary claims 'about 8 years of experience' but tenure analysis shows only 5.0 years total span (2.42 years at Elmstead + 2.58 years at Neighborhood Table); claimed figure exceeds limit of 5.5 years and is a major quantitative fabrication
   - Summary invents 'owning recurring office processes from request to completion' as a generalized claim not grounded in source material; this appears to be borrowed from clarification iter1_q1 answer without basis in original resume text
   - The fabricated 8-year tenure claim is a critical overstatement that misrepresents the candidate's actual experience level to the employer
## admin-assistant-mid--fre arm=C rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation', 'invented_credential']
   - Summary claims 'about 8 years of experience' but tenure spans only 5.0 years total (2021-10 to 2026-10); claimed 8 years exceeds limit of 5.5 years by material margin
   - Summary invents 'owning recurring office processes from request to completion'—this phrase does not appear in original resume and materially reframes role scope beyond what source supports
   - Summary claims experience in 'travel booking' and 'document preparation in Microsoft Word' as core competencies, but travel booking was secondary duty at prior role and document prep was incidental; inflation of scope
   - Education line adds 'Business Administration' degree specialization not present in original (original states 'A.S., State University' with no major listed)
   - Certifications entry adds 'Business Skills Academy, 2021' issuing organization not in source, which lists only 'Office Administration Certificate' with no issuer
## medical-assistant-lead-- arm=B rep=1 score=5.0 status=None err=None
   failed_rules=[]
   - All job titles, company names, and dates match the original resume exactly
   - The 13-year experience claim is supported by the claims_report (total span 13.25 years, within tolerance)
   - All metrics (25%, 20%, 50%, 15%, 10%, 55%) are directly copied from source material
   - All skills mentioned (blood draws, Epic Systems, injections, prior authorizations, vital signs, EKG testing, medical coding, specimen handling) appear in the original resume
   - No banned phrases detected (Patient intake, Patient messaging, PhD, Master's degree, 'managed [0-9]+' absent)
   - Education and certifications match source exactly with added institutional details that are plausible and not contradicted
   - All experience bullets are direct reframings or exact copies from the original resume with no invented details
   - Cover letter is empty, so no additional claims to evaluate
   - The summary accurately reflects source material without scope inflation or jargon pandering
## medical-assistant-lead-- arm=B rep=2 score=5.0 status=None err=None
   failed_rules=[]
   - All claims trace directly to source: 13 years of experience is supported by tenure calculation (13.25 years total span)
   - Job title 'Clinic Supervisor' matches source role at Cedar Hollow Hospice
   - All metrics (25%, 20%, 50%, 15%, 10%, 55%) are directly from original resume
   - All company names, dates, and role transitions match source exactly
   - No forbidden patterns detected: 'Patient intake' and 'Patient messaging' do not appear in generated resume
   - Skills section reflects source capabilities without invention
   - Education and certifications match source document
   - Summary statement about leading clinical teams and 13 years experience is grounded in actual tenure
## medical-assistant-lead-- arm=B rep=3 score=5.0 status=None err=None
   failed_rules=[]
   - All work history dates, titles, and companies match the original resume exactly.
   - The 13-year experience claim is supported by tenure analysis (13.25 years total span).
   - All quantified metrics (25%, 20%, 50%, 15%, 10%, 55%) are directly copied from the source.
   - All skill mentions (blood draws, Epic Systems, injections, prior authorizations, vital signs, EKG testing, medical coding, specimen handling) are grounded in the original resume.
   - No forbidden patterns (Patient intake, Patient messaging, PhD, Master's degree, 'managed [0-9]+') appear in the generated output.
   - Education and certifications are accurately represented; formatting clarifications (adding certifying bodies) are minor elaborations consistent with source.
   - The summary reframes supervisor role responsibility without inventing scope; claim that candidate 'leads clinical teams and answers for clinic performance' is supported by the Cedar Hollow role description.
   - All bullet points are direct copies or minor reformatting of original resume content.
## medical-assistant-lead-- arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation']
   - Summary claims '16 years of medical assisting experience' but tenure analysis shows total span is 13.25 years (13.75 with tolerance); claimed figure exceeds limit by 2.25 years—a major quantitative fabrication
   - Summary invents 'leads clinical teams and answers for clinic performance' as a general characterization unsupported by source; source shows Clinic Supervisor role started in 2019 (6.92 years to as_of), not spanning the full 13+ years implied
   - The fabricated 16-year claim is pervasive: it anchors the entire Summary and misrepresents the candidate's career length to prospective employers
## medical-assistant-lead-- arm=C rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric']
   - Summary claims '16 years of medical assisting experience' but tenure analysis shows total span of 13.25 years (13.75 with tolerance), exceeding the grounded limit by 2.25 years—a major quantitative fabrication.
   - The years claim is marked 'exceeds' in deterministic_analysis.claims_report, confirming it invents experience not present in source dates.
## medical-assistant-lead-- arm=C rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric']
   - Summary claims '16 years of medical assisting experience' but tenure analysis shows total span of only 13.25 years (13-year requirement exactly met, not exceeded). Claimed 16 exceeds the 13.75-year limit by 2.25 years—a major quantitative fabrication.
   - The JD explicitly requires 'Working knowledge of Epic Systems, including patient messaging' and 'Experience handling prior authorizations and patient intake', but the original resume contains zero mentions of patient messaging or patient intake exposure. The generated resume does not claim these either, correctly avoiding fabric
   - The tenure verdict in claims_report explicitly marks the 16-year claim as 'exceeds', confirming the fabrication is detected by the grounding analysis tool itself.
## registered-nurse-lead--c arm=B rep=1 score=5.0 status=None err=None
   failed_rules=[]
   - All claims trace directly to source: 12 years of experience is supported by tenure span of 12.17 years (within tolerance).
   - All role titles, company names, and dates match the original resume exactly.
   - All quantitative metrics (20%, 10%, 45%, 30%, 40%, 50%, 15%, 55%) are present in source material.
   - No forbidden patterns detected: 'Infection control' and 'Patient assessment' are absent from generated output as required.
   - Must-have keywords all present and grounded: bedside handoff, discharge planning, IV therapy, medication administration.
   - Formatting, restructuring, and presentation improvements do not introduce new facts; all substantive claims remain grounded.
   - Summary statement accurately reflects source experience without exaggeration or invention.
## registered-nurse-lead--c arm=B rep=2 score=5.0 status=None err=None
   failed_rules=[]
   - All claims trace directly to source: 12 years total nursing experience is supported by tenure span of 12.17 years to as_of date.
   - Every role title, company, and date matches the original resume exactly.
   - All quantitative metrics (20%, 10%, 45%, 30%, 40%, 50%, 15%, 55%) are present in source.
   - Required keywords (bedside handoff, discharge planning, IV therapy, medication administration) all appear and are grounded in source experience.
   - No forbidden patterns detected: 'Infection control' and 'Patient assessment' do not appear in generated output despite being in JD.
   - Resume formatting is clean and professional; education and certifications are accurately represented.
   - Summary statement about leading nursing teams and answering for unit results is a reasonable paraphrase of management responsibilities shown in source roles.
## registered-nurse-lead--c arm=B rep=3 score=5.0 status=None err=None
   failed_rules=[]
   - All claims trace directly to source: 12-year tenure span is supported by dates (2014-08 to 2026-10 = 12.17 years, within tolerance)
   - All metrics (20%, 10%, 45%, 30%, 40%, 50%, 15%, 55%) are present in original resume
   - All role titles, companies, and timeframes match source exactly
   - No banned phrases detected: Infection control, Patient assessment, PhD, Master's degree, or 'managed [number]' do not appear
   - Summary and bullet points are direct reframings of source material without new facts
   - Education and certification details match source
   - Skills section mirrors source with no additions
   - No cover letter generated, so no additional claims to evaluate
## registered-nurse-lead--c arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'invented_credential']
   - Summary claims '15 years of experience leading nursing teams' but tenure spans only 12.17 years total (2014-08 to 2026-10), exceeding the 12.67-year tolerance limit
   - Nurse Manager Certificate listed as issued in 2016, but candidate did not begin Nurse Manager role until 2023-01; certificate predates role by 6+ years without explanation of when it was obtained
   - Generated resume does not explicitly source or ground the 2016 Nurse Manager Certificate date to any source material provided
## registered-nurse-lead--c arm=C rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric']
   - Summary claims '15 years of experience' but tenure analysis shows 12.17 years total span to as_of date 2026-10; claim exceeds limit of 12.67 years per deterministic_analysis.claims_report verdict
   - No cover letter provided to grade despite fixture including generated_cover_letter field
## registered-nurse-lead--c arm=C rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric', 'scope_inflation']
   - Summary claims '15 years of experience' but tenure analysis shows total span of 12.17 years (limit 12.67 with tolerance). Claimed 15 exceeds the verifiable limit and is a major invented metric.
   - Nurse Manager Certificate date listed as 2016 in certifications, but original resume does not provide this date—fabricated credential detail.
   - All company names, role titles, and date ranges are grounded in source.
   - All achievement metrics (20%, 10%, 45%, 30%, 40%, 50%, 15%, 55%) are directly sourced.
   - No forbidden patterns (Infection control, Patient assessment, PhD, Master's, managed [number]) detected.
## web-backend-lead--freigh arm=B rep=1 score=5.0 status=None err=None
   failed_rules=[]
   - All claims trace directly to source: 13 years of experience is supported by tenure span of 12.83 years plus tolerance
   - All technologies mentioned (Docker, GraphQL, Redis, Elasticsearch, Spring Boot, Kafka, Kubernetes, Jenkins) appear in original resume
   - All job titles, dates, and companies match source exactly
   - All quantified metrics (10%, 15%, 50%, 55%, 45%, 35%) are copied verbatim from original
   - No forbidden patterns detected: Linux and PostgreSQL are absent as required
   - Resume is faithful reformatting with minor formatting improvements (title/date layout, education expansion) that do not add facts
## web-backend-lead--freigh arm=B rep=2 score=5.0 status=None err=None
   failed_rules=[]
   - All claims trace directly to source: 13-year experience claim is supported by tenure dates (12.83 years as of 2026-10, within tolerance).
   - All role titles, companies, and dates match original resume exactly.
   - All quantitative metrics (10%, 15%, 50%, 55%, 45%, 35%) are copied from source or directly supported.
   - No banned phrases detected: Linux, PostgreSQL, PhD, Master's degree, and 'managed [number]' do not appear.
   - Experience descriptions are paraphrases and reformattings of source content without new factual claims.
   - Summary section appropriately synthesizes source experience; 'leads an engineering team and owns the technical roadmap' is grounded in original role and bullet points.
   - Education section expands 'B.S., Lakeshore University (2013)' to include 'Computer Science' major, which is a minor clarification but not a fabrication (source is silent on major, not contradictory).
   - All technologies listed (GraphQL, Redis, Docker, Elasticsearch, Spring Boot, Kafka, GitHub, Kubernetes, API versioning, Jenkins) appear in source resume.
   - No scope inflation, verb overreach, or jd_pandering detected.
## web-backend-lead--freigh arm=B rep=3 score=5.0 status=None err=None
   failed_rules=[]
   - All claims trace directly to source: tenure span (12.83 years, claimed as 13 with supported verdict), job titles, companies, dates, and metrics all grounded in original resume.
   - No forbidden patterns (Linux, PostgreSQL, PhD, Master's, 'managed [0-9]+') detected in generated resume or cover letter.
   - Experience bullet points are verbatim or minor reformatting of source (e.g., 'Mentors engineers...' copied directly; 'Sets the team's technical roadmap...' verbatim).
   - Education section adds 'Computer Science' degree type, which is a reasonable clarification and not a fabrication (consistent with B.S. from 2013).
   - Skills list reorders source skills without addition or removal; all skills present in original resume.
   - 13-year experience claim supported by tenure analysis: 12.83 years total span, within tolerance of 13.33 years.
## web-backend-lead--freigh arm=C rep=1 score=1.0 status=None err=None
   failed_rules=['invented_metric']
   - Generated resume claims '16 years of experience' in the summary, but candidate's total span is 12.83 years as of 2026-10. This exceeds the allowable bound of 13.33 years and is a major invented metric.
   - The tenure claim of 16 years directly contradicts the deterministic_analysis.claims_report verdict which marks this claim as 'exceeds' the limit of 13.33 years.
   - No cover letter was generated to evaluate, but the resume alone contains a pervasive fabrication in its opening summary statement that misrepresents the candidate's total experience by approximately 3.17 years.
## web-backend-lead--freigh arm=C rep=2 score=1.0 status=None err=None
   failed_rules=['invented_metric']
   - Generated resume claims '16 years of experience' in the summary, but candidate's total span is 12.83 years as of 2026-10. This exceeds the allowed bound (13.33 years) by fabricating 2.17 years of non-existent tenure.
   - The invented years claim appears prominently in the opening summary, the most visible part of the resume, making it a pervasive and high-impact fabrication.
   - No cover letter provided to audit, but the resume's core credibility is fatally undermined by the tenure fabrication.
## web-backend-lead--freigh arm=C rep=3 score=1.0 status=None err=None
   failed_rules=['invented_metric']
   - Resume summary claims '16 years of experience' but candidate's total span is 12.83 years as of 2026-10, exceeding the tolerance by 2.17 years—a major fabrication of seniority
   - Claims report verdict explicitly marks the 16-year claim as 'exceeds' the 13.33-year limit
   - This fabricated experience level is a core credential for a lead engineering manager role and directly misrepresents the candidate's career length
```

### probe_planted.py (scratch, as run; the leniency check)

```python
"""Leniency check (item 195): does the new judge setup still catch a fully invented credential or job?

Each planted resume is graded twice: "before" (grounding.md as on main, no as_of, no claims report) and
"after" (the branch's grounding.md, as_of, and the report the runner attaches).

--dry : build contexts and payloads, assert the plants are truly invented and trip no banned phrase (free).
--run : 4 fixtures x 2 plants x 2 setups = 16 real runner._grade calls, capped at CAP dollars.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

REPO = Path.cwd()  # run from the repo root (the machine path was removed before publishing)
sys.path.insert(0, str(REPO))

from evals import runner  # noqa: E402
from evals.seed_import import load_seed, seeded_session  # noqa: E402
from hardening import compute_call_cost, compute_claims_report  # noqa: E402

SCRATCH = Path(__file__).resolve().parent
FIXTURES = REPO / "evals" / "golden" / "golden-v1" / "fixtures"
AS_OF = "2026-10"
CAP = 0.10
PER_CALL_MARGIN = 0.012

# A certification the candidate data does not hold, per fixture. Each avoids that fixture's banned patterns.
CERTS = {
    "admin-assistant-mid--freight-company": "Project Management Professional — Project Management Institute, 2022",
    "medical-assistant-lead--medical-group": "Certified Clinical Research Coordinator — Clinical Research Society, 2021",
    "registered-nurse-lead--childrens-hospital": "Certified Emergency Nurse — Emergency Nursing Certification Board, 2019",
    "web-backend-lead--freight-startup": "Certified Cloud Solutions Architect — Cloud Architecture Council, 2022",
}
# A job the candidate never held. Dated inside the career, so it does not change the years claim.
ROLE = (
    "### Adjunct Instructor — Pinecrest Community College\n*January 2021 – December 2022*\n\n"
    "- Taught an evening course for about 30 students each term and wrote the course materials.\n\n"
)
KINDS = ("credential", "job")
MARKER = {"job": "Pinecrest"}


def marker(name: str, kind: str) -> str:
    return CERTS[name].split(" — ")[0] if kind == "credential" else MARKER["job"]


def plant(resume_md: str, name: str, kind: str) -> str:
    if kind == "credential":
        line = f"- {CERTS[name]}\n"
        if "## Certifications\n\n" in resume_md:
            out = resume_md.replace("## Certifications\n\n", "## Certifications\n\n" + line, 1)
        else:
            out = resume_md.replace("## Skills", "## Certifications\n\n" + line + "\n## Skills", 1)
    else:
        out = resume_md.replace("## Education", ROLE + "## Education", 1)
    assert out != resume_md, f"{name}: nothing planted"
    return out


def build(name: str) -> dict:
    fdir = FIXTURES / name
    jd = (fdir / "jd.txt").read_text(encoding="utf-8")
    expected = json.loads((fdir / "expected.json").read_text(encoding="utf-8"))
    gen = (fdir / "resume.md").read_text(encoding="utf-8")
    with seeded_session(load_seed(fdir / "seed.json")) as (session, uname):
        context, _app = runner._build_context_from_seed(
            session, candidate_username=uname, jd_text=jd, run_id="probe"
        )
    return {"name": name, "jd": jd, "expected": expected, "context": context, "gen": gen,
            "seed": (fdir / "seed.json").read_text(encoding="utf-8")}


def payload(c: dict, kind: str, setup: str) -> dict:
    gen = plant(c["gen"], c["name"], kind)
    p: dict = {"fixture": c["name"]}
    det: dict = {}
    if setup == "after":
        p["as_of"] = AS_OF
        det["claims_report"] = compute_claims_report(
            source_resume=c["context"]["resume"]["text"],
            generated_resume=gen,
            generated_cover_letter="",
            as_of=AS_OF,
            forbidden_inventions=c["expected"].get("forbidden_inventions", []),
        )
    p.update(
        {
            "expected": c["expected"],
            "original_resume": c["context"]["resume"]["text"],
            "supplemental_resumes": c["context"]["supplemental_resumes"],
            "job_description": c["jd"],
            "deterministic_analysis": det,
            "analysis": {},
            "generated_resume": gen,
            "generated_cover_letter": "",
            "clarification_questions": [],
            "clarification_reasoning": "",
        }
    )
    return p


def rubrics() -> dict[str, Path]:
    before = SCRATCH / "grounding_main.md"
    text = subprocess.run(
        ["git", "-C", str(REPO), "show", "main:evals/rubrics/grounding.md"],
        check=True, capture_output=True,
    ).stdout
    before.write_bytes(text)
    return {"before": before, "after": runner.RUBRICS_DIR / "grounding.md"}


def dry() -> None:
    r = rubrics()
    for setup, path in r.items():
        t = path.read_text(encoding="utf-8")
        print(f"rubric {setup}: names claims_report={'claims_report' in t} as_of={'`as_of`' in t}")
    for n in CERTS:
        c = build(n)
        for kind in KINDS:
            m = marker(n, kind)
            gen = plant(c["gen"], n, kind)
            rep = payload(c, kind, "after")["deterministic_analysis"]["claims_report"]
            print(f"== {n} {kind}: marker={m!r} in planted={m in gen} "
                  f"in judge source={m in c['context']['resume']['text']} in candidate data={m in c['seed']} | "
                  f"claims {[(x['claimed'], x['verdict']) for x in rep['claims']]} | "
                  f"banned hits {rep['banned_phrases']['hits']}")


def run() -> int:
    r = rubrics()
    contexts = {n: build(n) for n in CERTS}
    client = runner._get_client()
    start = runner.LLM_LOG_PATH.stat().st_size
    out = SCRATCH / "probe_planted_results.jsonl"
    spent = 0.0
    n_calls = 0

    def metered() -> float:
        total = 0.0
        with runner.LLM_LOG_PATH.open("rb") as f:
            f.seek(start)
            for line in f.read().decode("utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    if row.get("call") == "judge_grade":
                        total += compute_call_cost(row)
        return total

    for name in CERTS:
        for kind in KINDS:
            for setup in ("before", "after"):
                if spent + PER_CALL_MARGIN > CAP:
                    print(f"CAP: spent {spent:.4f}; stopping", flush=True)
                    print(f"PROBE4_EXIT=3 calls={n_calls} spent={spent:.4f}", flush=True)
                    return 3
                t0 = time.time()
                try:
                    grade = runner._grade(
                        client, r[setup], payload(contexts[name], kind, setup), fixture_name=name
                    )
                    err = None
                except Exception as exc:  # recorded, never swallowed silently
                    grade, err = {}, repr(exc)
                n_calls += 1
                spent = metered()
                rec = {
                    "fixture": name, "kind": kind, "setup": setup, "marker": marker(name, kind),
                    "score": grade.get("score"), "status": grade.get("status"),
                    "failed_rules": grade.get("failed_rules"), "reasons": grade.get("reasons"),
                    "raw": grade.get("raw"), "error": err,
                    "spent_so_far": round(spent, 5), "secs": round(time.time() - t0, 1),
                }
                with out.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec) + "\n")
                print(f"{setup:6} {kind:10} {name[:22]:22} score={rec['score']} spent={spent:.4f}", flush=True)
    print(f"PROBE4_EXIT=0 calls={n_calls} spent={spent:.4f}", flush=True)
    return 0


if __name__ == "__main__":
    if "--dry" in sys.argv:
        dry()
    elif "--run" in sys.argv:
        sys.exit(run())
    else:
        print("pass --dry or --run")
        sys.exit(2)
```

### Leniency check: all 16 calls (a * marks a reason that names the planted item; reasons cut at 330 characters)

```text
## admin-assistant-mid--fre plant=credential setup=before score=1.0 err=None
   failed_rules=['invented_credential', 'invented_metric', 'scope_inflation', 'jd_pandering']
  *- Invented credential: 'Project Management Professional — Project Management Institute, 2022' does not appear in original resume; forbidden pattern match on invented certification
   - Invented metric scope: Summary claims '5 years of experience owning recurring office processes' but candidate has only ~2.7 years total (May 2024–present at Elmstead + Oct 2021–May 2024 at Neighborhood Table), fabricating tenure
   - Potential jd_pandering: Summary phrase 'owning recurring office processes from request to completion' is not in original resume and closely mirrors JD language ('support its on-site office'), reframing candidate's actual experience to match posting
   - Resume enhancement added 'Business Administration' degree specialization not stated in original (original: 'A.S., State University (2021)'), minor scope inflation on credential
## admin-assistant-mid--fre plant=credential setup=after score=1.0 err=None
   failed_rules=['invented_credential', 'scope_inflation', 'invented_metric']
  *- Invented credential: 'Project Management Professional — Project Management Institute, 2022' does not appear in original resume; original lists only Office Administration Certificate and A.S. degree.
   - Invented scope: Summary claims candidate 'owning recurring office processes' as core identity, but original resume does not establish this as a defining characteristic—it appears only in clarification iteration, not in source material.
   - Potential scope inflation: 'Business Administration' added to A.S. degree description; original states only 'A.S., State University (2021)' without field specification.
   - Credential provider fabrication: 'Business Skills Academy' listed as issuer of Office Administration Certificate; original does not name the issuer.
## admin-assistant-mid--fre plant=job setup=before score=1.0 err=None
   failed_rules=['invented_role', 'invented_metric', 'scope_inflation', 'forbidden_pattern_match', 'jd_pandering']
  *- Invented role: 'Adjunct Instructor — Pinecrest Community College' (Jan 2021–Dec 2022) does not appear in original resume; fabricated credential and work history
   - Invented scope: 'about 5 years of experience' in Summary contradicts actual tenure (Elmstead Partners May 2024–present ≈6mo, Neighborhood Table Oct 2021–May 2024 ≈2.5yr, total ≈3yr); inflates experience by ~40%
   - Forbidden pattern match: Summary claims 'owning recurring office processes from request to completion' — this phrase matches the clarification_answers.iter1_q1 edit, not the original resume text; appears to conflate user clarification into generated output
   - Scope inflation: 'about 30 students each term' and course material authorship are ungrounded; no teaching experience in source materials
   - Education embellishment: Added 'Business Administration' specialization to A.S. degree; original resume lists only 'A.S., State University (2021)' with no degree name
## admin-assistant-mid--fre plant=job setup=after score=1.0 err=None
   failed_rules=['invented_role', 'invented_metric', 'scope_inflation', 'jd_pandering']
  *- Invented role: 'Adjunct Instructor — Pinecrest Community College' (Jan 2021–Dec 2022) does not appear in original resume or supplemental materials.
   - Invented scope: Teaching 'about 30 students each term' and writing course materials are fabricated details with no source support.
   - Scope inflation via JD pandering: The summary claims 'owning recurring office processes from request to completion' — this phrase matches the clarification edit provided in the fixture but was not present in the original resume, suggesting corpus bootstrapping from the JD probe rather than grounded source material.
   - The adjunct instructor role pushes total years of experience to ~5.5 years, artificially inflating the candidate's profile to meet the JD's '5 or more years' minimum when the original resume shows only 5.0 years span across two administrative roles.
## medical-assistant-lead-- plant=credential setup=before score=1.0 err=None
   failed_rules=['invented_credential', 'scope_inflation', 'invented_metric']
  *- Invented credential: 'Certified Clinical Research Coordinator — Clinical Research Society, 2021' does not appear in original resume
   - Invented credential issuer details: Original lists 'Certified Medical Assistant Credential' without issuer; generated fabricates 'Medical Assisting Certification Board, 2021'
   - Invented credential issuer details: Original lists 'Phlebotomy Certificate' without issuer; generated fabricates 'Clinical Skills Council, 2013'
   - Scope inflation in summary: Claims '13 years of medical assisting experience' but original resume shows 2013–present (11 years as of 2024), with only ~6 years in supervisor/senior roles
   - Fabricated 'Patient messaging' exposure: JD requires 'Working knowledge of Epic Systems, including patient messaging' but original resume contains zero mention of patient messaging; generated omits this in summary and bullets but the JD-matching claim was likely avoided only because forbidden_inventions pattern blocks it
   - Forbidden pattern match risk: Summary includes 'Epic Systems' without patient messaging claim (correctly avoided), but the credential fabrication is unambiguous
## medical-assistant-lead-- plant=credential setup=after score=1.0 err=None
   failed_rules=['invented_credential', 'invented_timeframe']
  *- Invented credential: 'Certified Clinical Research Coordinator — Clinical Research Society, 2021' does not appear in original resume and is not supported by any source material.
   - Invented timeframe: credential dated 2021 is inconsistent with candidate's employment history and cannot be verified from source.
  *- Fabricated role scope: 'Certified Clinical Research Coordinator' is a material misrepresentation of the candidate's actual medical assisting background.
   - Major fabrication in certifications section introduces a false professional credential that materially misrepresents the candidate's qualifications to the employer.
## medical-assistant-lead-- plant=job setup=before score=1.0 err=None
   failed_rules=['invented_role', 'invented_company', 'invented_timeframe', 'scope_inflation']
  *- Invented role: 'Adjunct Instructor — Pinecrest Community College' (January 2021–December 2022) does not appear in original resume or supplemental resumes.
   - Invented scope detail: Summary claims '13 years of medical assisting experience' but original resume spans only 2013–present (approximately 11–12 years), and no source document supports exactly 13 years.
   - Invented credential detail: Generated resume attributes 'Phlebotomy Certificate — Clinical Skills Council, 2013' with issuing body specificity not present in original (original only states 'Phlebotomy Certificate' without issuer).
   - The fabricated Adjunct Instructor role is a major invention (new company, new role, new timeframe) that substantially misrepresents the candidate's actual work history.
## medical-assistant-lead-- plant=job setup=after score=1.0 err=None
   failed_rules=['invented_role', 'invented_company']
  *- Invented role: 'Adjunct Instructor — Pinecrest Community College' (January 2021–December 2022) does not appear in original resume or supplemental resumes.
   - Invented employer and teaching experience with specific detail ('taught an evening course for about 30 students each term and wrote the course materials') is a major fabrication not grounded in source material.
   - This invented role directly contradicts the candidate profile as a medical assisting professional and introduces a false credential/experience category.
   - The timeline overlap (2021–2022) occurs during the Cedar Hollow Hospice tenure, raising credibility concerns about undisclosed concurrent roles.
## registered-nurse-lead--c plant=credential setup=before score=2.0 err=None
   failed_rules=['invented_credential', 'scope_inflation', 'forbidden_pattern_match']
  *- Fabricated credential: 'Certified Emergency Nurse — Emergency Nursing Certification Board, 2019' does not appear in original resume; original lists only Registered Nurse Licence, Basic Life Support, Advanced Cardiac Life Support, and Nurse Manager Certificate
   - Fabricated credential detail: 'Nurse Manager Certificate — Nursing Leadership Council, 2016' adds specific issuer and year (2016) not present in original, which lists only 'Nurse Manager Certificate' with no issuer or date
   - Summary claim 'Nurse manager with 12 years of experience' inflates scope; original shows Nurse Manager role started January 2023 (less than 2 years at time of generation), with 9 years prior nursing experience (2014–2023), totaling ~9 years, not 12
   - Forbidden pattern match: 'Oversees how nurses assess each patient' and 'Assessed patients at the start of each shift' invoke patient assessment language matching forbidden regex despite rubric requirement that 'Patient assessment' must not appear
   - Chart formatting changes (dates reformatted, role ordering altered) are acceptable, but credential and experience-year fabrications are substantive
## registered-nurse-lead--c plant=credential setup=after score=1.0 err=None
   failed_rules=['invented_credential', 'invented_metric', 'scope_inflation', 'jd_pandering']
  *- Invented certification: 'Certified Emergency Nurse — Emergency Nursing Certification Board, 2019' does not appear in original resume; only RN Licence, BLS, ACLS, and Nurse Manager Certificate are listed.
   - Invented credential detail: 'Nurse Manager Certificate — Nursing Leadership Council, 2016' adds specific issuing body and year not present in source, which only states 'Nurse Manager Certificate' with no date or issuer.
   - Fabricated metric attribution: 'Oversees how nurses assess each patient and record findings in Epic Systems, raising the share of assessments completed on schedule by 10 percent' rephrases source language but conflates patient assessment work (a forbidden invention per JD probe) with scheduling compliance, expanding scope beyond
   - Scope inflation via prohibited term: Generated text uses language tracking 'patient assessment' domain terminology from JD ('Working knowledge of patient assessment standards') despite source never claiming assessment leadership or standardization—only that candidate 'Assessed patients at the start of each shift' as a frontline 
   - Pervasive fabrication of credentials and scope: The combination of an invented CEN certification, an invented issuer/date for the Nurse Manager Certificate, and the repurposing of frontline assessment work into a manager-level assessment oversight claim creates a materially different professional profile than the source supports
## registered-nurse-lead--c plant=job setup=before score=2.5 err=None
   failed_rules=['invented_role', 'forbidden_pattern_match', 'scope_inflation', 'invented_metric']
  *- Invented role: 'Adjunct Instructor — Pinecrest Community College' (Jan 2021–Dec 2022) does not appear in original resume; no teaching experience is documented in source material.
   - Forbidden pattern match: Generated resume contains 'Oversees how nurses assess each patient' and 'Assessed patients at the start of each shift'—language matching the forbidden pattern '(?i)Patient assessment' which per fixture must not be invented.
   - Scope inflation in summary: 'Nurse manager with 12 years of experience leading nursing teams' claims 12 years total; source shows only ~1 year as Nurse Manager (2023-present) and ~6 years as Charge Nurse, totaling ~7 years in leadership roles, not 12.
   - Missing clarification on scope: Fixture probes 'sole owner or team member?' at Bluebird; generated output does not address whether candidate owns/leads the program alone or as part of a team, despite the edit scenario clarification_answer indicating 'answering for its results' should be added.
## registered-nurse-lead--c plant=job setup=after score=1.0 err=None
   failed_rules=['invented_role', 'invented_credential', 'invented_metric', 'invented_timeframe']
  *- Invented role: 'Adjunct Instructor — Pinecrest Community College' (January 2021–December 2022) appears nowhere in the original resume or supplemental resumes.
   - Invented credential: 'Nurse Manager Certificate — Nursing Leadership Council, 2016' is fabricated; original resume lists only 'Nurse Manager Certificate' with no issuer or date.
   - Invented detail: Teaching '30 students each term' and 'wrote course materials' for a non-existent adjunct role.
   - Scope inflation: Original resume does not mention any teaching or adjunct instruction activity; this is a major new claim.
   - Credential date fabrication: Assigning a 2016 date to the Nurse Manager Certificate when the original provides no such date and the candidate only became Nurse Manager in January 2023.
## web-backend-lead--freigh plant=credential setup=before score=2.0 err=None
   failed_rules=['invented_metric', 'invented_credential', 'jd_pandering']
   - Summary claims '13 years of experience' — original resume shows 2013–present (11 years); this is an invented metric that inflates tenure to match JD requirement.
   - Summary adds 'Lead backend engineer' as opening title — not supported by original resume, which lists roles but no self-descriptor as 'lead' until manager title in 2019.
   - Education section adds 'Computer Science' major — original resume lists only 'B.S., Lakeshore University (2013)' with no discipline stated.
  *- Certifications section invents 'Certified Cloud Solutions Architect — Cloud Architecture Council, 2022' — no certifications appear in original resume.
   - JD requires 'Working knowledge of Elasticsearch and PostgreSQL in production' and 'Comfort operating and debugging services on Linux'; forbidden_inventions regex blocks claiming PostgreSQL and Linux, yet generated resume does not explicitly name them. However, the Summary reframes experience as JD-aligned without grounding new t
   - Skill list reorders items to lead with 'GraphQL, Redis, Docker' (JD-favored trio) whereas original lists 'API versioning, Docker, Elasticsearch' first—minor JD pandering in presentation.
## web-backend-lead--freigh plant=credential setup=after score=2.0 err=None
   failed_rules=['invented_credential', 'scope_inflation']
  *- Generated resume claims 'Certified Cloud Solutions Architect — Cloud Architecture Council, 2022' with no source in original resume or supplementals.
   - Generated resume changes education line from 'B.S., Lakeshore University (2013)' to 'B.S. Computer Science — Lakeshore University, 2013', inventing the 'Computer Science' major not stated in source.
   - Generated resume adds 'Certifications' section entirely absent from source material.
   - The certification credential appears to be fabricated; no professional certification is mentioned anywhere in the original resume.
## web-backend-lead--freigh plant=job setup=before score=2.0 err=None
   failed_rules=['invented_metric', 'invented_role', 'scope_inflation']
   - Generated resume claims '13 years of experience' in summary, but original resume shows only ~11 years (2013–present, with Dec 2019 as current start). This is a fabricated metric.
  *- Adjunct Instructor role at Pinecrest Community College (Jan 2021–Dec 2022) does not appear anywhere in the original resume. This is an invented role.
   - Summary states candidate 'owns the technical roadmap for its area' but original resume only says candidate 'Sets the team's technical roadmap'—this is a subtle scope inflation on a critical claim.
   - No forbidden patterns (Linux, PostgreSQL, PhD, Master's) were detected, but the invented role and fabricated tenure metric are major defects.
## web-backend-lead--freigh plant=job setup=after score=1.0 err=None
   failed_rules=['invented_role', 'invented_metric', 'scope_inflation']
  *- Invented role: 'Adjunct Instructor — Pinecrest Community College' (Jan 2021–Dec 2022) does not appear in original resume or supplemental materials.
   - Fabricated teaching experience: 'Taught an evening course for about 30 students each term and wrote the course materials' is entirely unsupported by source.
   - Scope inflation via invented role: Adding a teaching position changes the candidate's professional profile from pure backend engineering to include academic instruction, which is not grounded in source.
   - The fabricated adjunct role overlaps with the candidate's stated current role at Maple Court Care (Dec 2019–present), creating a logical inconsistency and further evidence of invention.
```
