```toml
schema = 1
id = 189
kind = "item"
title = "Eval redesign step 9: pinned judge, schema parse, judge-to-judge calibration"
status = "blocked"
blocked_on = "step 8 (item 188) has not landed"
depends_on = [188]
decision_owner = "agent"
epic = 180
branches = ["feat/eval-judge-calibration"]
refs = ["docs/dev/eval-redesign-design.md"]
summary = "Pinned judge, schema parse, judge-to-judge agreement (no gold set), over-suppression check; owner picks the judge."
```

Step 9 of the eval redesign build order: docs/dev/eval-redesign-design.md section 9, row 9. Scope lives there.
Owner decisions 3 and 5: the judge model is chosen here with data, and there is no human-labelled gold set, so agreement is judge-to-judge (consistency, not correctness). Label it so. Re-check Haiku 4.5's status first; it was not re-checked on 2026-10-20.

## Updates

### 2026-12-11 -- inputs from the full golden-v1 calibration run; no separate item filed (`chore/board-picks-2026-12`)

The owner asked for judge-to-judge agreement to be filed as an item. It is already this item (moved here by the owner
on 2026-10-31), so a second one was not filed; the owner was told. What the full run adds
(`docs/dev/diagnosis/eval-calibration-run.md`):

- **Still unmeasured.** Each of the 872 judge calls graded its cell once.
- **A re-judge may not need the pipeline again:** the run kept every generated résumé and cover letter under
  `evals/results/calibration-2026-12/` (gitignored, on the owner's machine). Whether the runner can judge a kept text
  as it stands was not checked.
- **Decide after item 209.** The owner picked a change to what the grounding judge is given (résumé-only search, and a
  rubric line on stated gaps). Agreement measured before that change would describe a judge input that is about to move.
- **The judge is not consistent on one pattern:** grounding cells with a banned-phrase hit score from 1.0 (17 cells)
  through 3.2 (20 cells) to 4.8 (4 cells).
- **One judge reply was not valid JSON** (1 of 872).

### 2026-12-08 -- the tenure defect below is fixed (item 195); what else the work showed about this judge

- **Fixed:** the payload carries `as_of`, and golden cases carry a code-computed claims report (both run modes; judge behaviour tested in assemble mode only). The judge-input change makes earlier grounding scores not comparable on years claims.
- **For judge choice:** Haiku 4.5 reasoned about a regex's intent instead of executing it (it read `10\+ years` as banning any years claim, and matched `Patient\s+assessment` against "assess each patient"); an instruction to match literally did not change it. It also made arithmetic slips with the date given (9 to 11 of 12 correct). A candidate judge can be tested on the same cases.
- **A source of false alarms that is not the judge's fault:** its source résumé drops the study field and certification issuer (item 196).
- Evidence: `docs/dev/diagnosis/grounding-judge-date.md`.

### 2026-10-31 -- inputs from item 194's calibration subset (feat/eval-calibration-subset)

Item 194 scope 3 asked for judge-to-judge agreement; the owner moved it here. Nothing on that branch measures agreement. What it leaves for this item (dossier: `docs/dev/blast-radius/eval-calibration-subset.md`):
- **Judge cost, measured:** `judge_grade` about $0.0113 per call (187 calls), `judge_distinctiveness` about $0.0012 (28 calls); 48.5% of a 28-fixture assemble run's spend. A second judge on every record would add about that much again, or more on a larger pin.
- **No harness support for a second judge:** `JUDGE_MODEL` is fixed (`evals/runner.py:131`), `--model-override` cannot move it, and a result record does not keep the judged text (`runner.py:469`), so a second judge has to be added to the live run, not run later over saved results.
- **A judge parse failure is invisible in the call log:** 1 `judge_error` ("judge response was not valid JSON", recorded as score 0) while the log showed 0 non-ok rows.
- **A judge defect to check first:** on 4 of 28 outputs the grounding judge counted about two fewer years of experience than the generated text claimed (for example 13 against 11), and the deterministic check flagged none. Counting the fixtures' own earliest role start to October 2026 gives the outputs' numbers (5.0, 13.3, 12.2, 12.9 years), so the outputs were right and the judge was short by about two years. The judge payload carries no current date (`evals/runner.py:2276-2288`). Inferred, untested: that the missing date is the cause. Grounding scores of 1.0 to 1.5 on three cells came from this; the grounding rubric needs the date in its payload before agreement, or any score of this set, means anything. A test: one fresh run of an affected fixture (for example `admin-assistant-mid--freight-company`) graded with and without a date line, about $0.17.

### 2026-10-20 -- filed during docs/eval-redesign-decisions

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-judge` (round 1, "The owner's picks, 2026-12-18"): "Decide at step 9 with the measurement" (rec.). Note: "sonnet 5.5 or haiku 5.5, but retire 4.5".
- `a2-judge` (round 2, "Round 2 picks, 2026-12-18"): "Those two candidates; 4.5 once as the baseline, then removed".
- **Run:** J ("189 attended (Haiku 5.5 against Sonnet 5.5, Haiku 4.5 once as baseline)"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-23 -- the sitting's pick `a1-later`, recorded (run `a2-guards`)

The owner, question dialog, 2026-12-21, on the pick `a1-later` ("All four before the alpha"): "Yes, items 187 to 190 (Recommended)". So items 187, 188, 189 and 190 are all wanted before the alpha (run J). No status change.
