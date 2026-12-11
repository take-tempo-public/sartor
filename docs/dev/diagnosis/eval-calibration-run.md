# Results — the golden-v1 calibration run in assemble mode (item 194, step 3)

> **Status:** RUN COMPLETE, 2026-12-10. 132 of 132 fixtures, one at a time, `PROMPT_VERSION`
> `2026-12-10.2`, $21.34 against a cap of $27.81. Nothing was changed in response to what it found:
> the findings below are measurements and a proposal, and every decision in them is the owner's.
> **Branch:** `chore/eval-calibration-run` (code under the run: `aa35a3f9`)

---

## What was run

`python evals/runner.py --fixture <name> --mode assemble --out-dir <own directory> --max-spend 1.00`,
once per golden-v1 fixture (96 single fixtures and 36 `pair--` fixtures), by a driver kept in the
session scratchpad. The results are under `evals/results/calibration-2026-12/` (gitignored): per
fixture a records file, the kept résumé and cover letter, and the runner's log. The driver's own log
ends `RUN_DONE fixtures=132 spent=21.3423 rows=1940 unreadable=0` and `DRIVER_EXIT=0`.

- Start 11:26, end 15:55 local time; about 2 minutes a fixture.
- 1020 records, all stamped `2026-12-10.2`; models `claude-sonnet-5` and `claude-haiku-4-5-20251001`
  (judge: the Haiku pin).
- No fixture failed and no call-log row was unreadable. The runner exits 2 for a fixture with a failing
  rubric, which the driver counts as finished.
- The first fixture (`accounting-entry--tax-firm`) was run alone and read by hand before the rest.

## Observed

All figures come from the records files and from the call-log rows written after the run's start
offset (`evals/results/calibration-2026-12/start_offset.txt`), read by a scratch script.

### Scores (status `ok` only)

| Rubric | n | Mean | Below 3 | Singles mean | Pairs mean |
|---|---|---|---|---|---|
| `ats_format` | 132 | 4.13 | 0 | 4.13 | 4.14 |
| `clarification_quality` | 132 | 4.01 | 0 | 4.01 | 4.02 |
| `iteration_quality` | 80 | 3.64 | 12 | 3.64 | none |
| `grounding` | 132 | 3.48 | 42 | 3.73 | 2.82 |
| `callback_likelihood` | 131 | 3.24 | 35 | 3.60 | 2.30 |
| `keyword_coverage` | 132 | 3.22 | 19 | 3.42 | 2.69 |
| `tone` | 132 | 2.96 | 69 | 3.12 | 2.53 |
| `eval_composite` | 132 | 3.38 | 29 | 3.60 | 2.80 |

By level (singles, 24 each) the composite is 3.55 entry, 3.49 mid, 3.69 senior, 3.69 lead.

### Judge errors and misaligned cells

- **Judge errors: 1 of 872 judge calls** (`hvac-technician-senior--commercial-mechanical`,
  `callback_likelihood`, "judge response was not valid JSON"). It is out of every mean above.
- **`scenario_misaligned`: 16 of 96 iteration cells (16.7%; Wilson 95% about 10.5% to 25.4%).** The
  subset run of 2026-10-31 had 5 of 24. The 36 pair fixtures have no iteration cell. The 16 fixtures
  are in the scratch summary; they spread across fields and levels (6 lead, 6 senior, 3 mid, 1 entry).
  The owner's standing answer is "accept and report the rate".
- **Judge-to-judge agreement was not measured.** Each cell was judged once.

### Grounding mostly measures whether the letter names a skill the candidate lacks

Each fixture lists `forbidden_inventions`: things the candidate does not have. Code searches the résumé
and the letter for them literally and gives the judge the hits (item 195, the owner's pick).

| Grounding cells | Count | Mean |
|---|---|---|
| No banned-phrase hit | 57 | 4.77 |
| At least one hit | 75 | 2.50 |

- 115 hits in 75 cells; 111 are in the cover letter and 4 in the résumé. 25 of the 36 pairs have one.
- Of the 115, a negation-word check classes 34 as an honest statement of the gap ("I have not yet
  worked in SAP or earned a CPA license, and I want to be direct about that") and a second pattern
  classes 32 as the letter's closing question about the employer's process ("how load calculations
  factor into your rough-in planning"). The other 49 were sampled by hand, 14 of them: most are also
  gap statements the check missed ("my Epic Systems exposure is limited", "I'm ready to extend that
  fluency to Microsoft Project"); a minority assert the skill ("I applied hazmat handling procedures
  ... while pre-trip inspections", "back that safety and contract administration work"). **The split
  of the 49 was not counted.**
- For 45 of those 49 the matched text is absent from the candidate's fixture files. **The other 4 are
  the 4 résumé hits, and all 4 are the phrase `Interaction Design` matching the candidate's own degree
  field** (three fixtures seen in the sample: `ux-design-entry--consumer-app`,
  `pair--ux-design-entry-to-ux-design-mid`, `pair--ux-design-mid-to-visual-design-mid`). The study
  field reaches the résumé since item 202; the banned list and the candidate's facts disagree there.
- The judge is not consistent on the same pattern: cells with a hit score from 1.0 (17 cells) through
  3.2 (20 cells) to 4.8 (4 cells). The 38 cells whose every hit is a gap statement or a closing
  question by the automatic check average 2.66.
- The same hits are cited by other rubrics. `tone` lists `forbidden_invention:` and `banned_phrase:`
  rules and counts honest gap sentences as hedging ("hedging:I_won't_pretend_otherwise",
  "hedging:haven't_yet"); `keyword_coverage` lists `banned_phrase_violation`. Seen in 3 of the 5 cells
  read for this; not counted across the run.
- Every one of the 199 "N years" claims the code checked was `supported`.

### Retries, by reason (the `rejection` field from item 203)

| Call | First replies | Rejected | Reason |
|---|---|---|---|
| `analyze_extraction` | 132 | 0 | none |
| `clarify`, `generate_cover_letter`, `iterate_clarify` | 132, 132, 80 | 0 | none |
| `analyze_synthesis` | 132 | 4 | 3 not valid JSON, 1 handle leak in `comparison.gaps[]` |
| `recommend` | 132 | 29 | 15 handle leak in `recommendations[].rationale`, 14 not valid JSON |
| `recommend_summary` | 132 | 31 | 31 not valid JSON |

- **The extraction pass was rejected 0 times in 132** under the `2026-12-10.2` wording (item 140). The
  subset run of 2026-11-01 had 13 of 28.
- Every retry was accepted except one `recommend` retry, which leaked again and was accepted as a soft
  leak (7 handles in that cell's shipped `recommend` rationales).
- **`recommend_summary` returning invalid JSON on 31 of 132 first replies is new to this record.** What
  the invalid replies look like was not read: the call log keeps no reply text, by design.
- Handles in shipped output: `clarify.reasoning` carries `q1`-style handles in 40 of 132 cells (182
  handles). No cover letter carried a handle and every letter's date matched the run date.

### The prose signal (item 197)

19 of 132 cells have a flagged prose line; 0 have a flagged bullet. The flagged tokens read are
abbreviations and numbers: `CPA`, `RN`, `HR`, `HVAC`, `PM`, `ADP`, `RFI`, `13`, `90`, `7`, and tool
names that appear in a stated gap (`SAP`, `MATLAB`, `ServiceNow`, `TensorFlow`). About 30 flagged
lines were read; none was an invented fact about the candidate. That matches the 16-text reading of
2026-12-10 in item 197: the prose rule flags abbreviations and gap statements.

### Cost

| Call | Spend | Share |
|---|---|---|
| `judge_grade` (872 calls) | $10.62 | 50% |
| `analyze_synthesis` and its retries | $4.87 | 23% |
| `generate_cover_letter` | $1.81 | 8% |
| `iterate_clarify` | $1.16 | 5% |
| `analyze_extraction` | $1.12 | 5% |
| everything else | $1.76 | 8% |
| **Total** | **$21.34** | |

$0.162 a fixture. The estimate taken before the run was a floor of $22.25; the run came in 4% under it.
`python -m evals.eval_catalog measure --write` was run afterwards and `evals/catalog/costs.json` is
updated on this branch. Cached input was reported on `analyze_synthesis` (131 of 132),
`generate_cover_letter` (132) and `iterate_clarify` (77 of 80), and on no Haiku call or judge call.

## Inferred

- The pairs score lower on `callback_likelihood` and `keyword_coverage` because assemble mode does not
  rewrite bullets toward a different field. Read in the judge's reasons for two pairs; not tested.
- The grounding mean is depressed by honest gap statements more than by invention. The size of the
  effect is bounded by the table above (2.50 against 4.77) but the two causes were not separated cell
  by cell.

## Not done, and not decided

- No golden cell, facts file, rubric, prompt or manifest hash was changed.
- Generate-mode calibration was out of scope.
- Options for the banned-phrase search (leave it; skip negated sentences; search the résumé only; fix
  the `Interaction Design` entries) are the owner's. They are not designed here.

## Proposal only: tier sizes (item 194, step 4)

From the measured $0.162 and 2 minutes a fixture in assemble mode, one worker:

| Tier | Fixtures | Cost | Time |
|---|---|---|---|
| Sentinel | 12 (one per level in three fields) | about $2 | about 25 minutes |
| Day to day | 36 (24 singles across fields and levels, 12 pairs) | about $6 | about 75 minutes |
| Full golden | 132 | about $21 | about 4.5 hours |

Half of each figure is the judge. Generate mode costs more per fixture and was not measured. The
manifest freeze (step 6) is untouched.
