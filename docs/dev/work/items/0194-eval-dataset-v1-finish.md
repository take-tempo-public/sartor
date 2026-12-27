```toml
schema = 1
id = 194
kind = "item"
title = "Eval redesign step 3b-iii: fix the certification requirement, calibrate, size the tiers, retire synthetic, freeze golden-v1"
status = "open"
depends_on = [191]
decision_owner = "agent"
epic = 180
branches = ["feat/eval-dataset-v1-finish", "feat/eval-dataset-v1-credentials", "feat/eval-calibration-subset"]
refs = ["docs/dev/eval-redesign-design.md", "docs/dev/blast-radius/eval-dataset-v1.md", "docs/dev/blast-radius/eval-dataset-v1-finish.md", "docs/dev/blast-radius/eval-calibration-subset.md", "docs/dev/work/items/0191-eval-dataset-v1-generation.md"]
summary = "Step 3b-iii: the cert-requirement fix (37 cells), calibration run, tier sizes, retire synthetic/, freeze golden-v1."
```

What is left of the golden set after item 191 built the facts, the generator guards, the 96 cells and the 36 pairs. Item 191 moved these here on purpose: a calibration run on a set that still changes would have to be paid for again, and retiring `evals/fixtures/synthetic/` retargets its consumers onto a set that is complete. Items 184 and 10 depend on this item as well as on 191.

## Scope, in order

1. **DONE on `feat/eval-dataset-v1-finish` (see Updates, 2026-10-28, and the dossier): the requirement is fixed, two more faults found by the hand-read are fixed, 40 cells are regenerated.** *The original text follows.* **Fix the certification requirement, then regenerate the affected cells.** Found by hand-reading `electrician-lead` after the bulk run: a **foreman** posting says "A current State Apprentice Registration Card is required." The builder asks the posting to require `held_certs[:1]` (`evals/golden_set.py`, the `asked_certs` line), the *lowest-tier* certification a candidate holds, so a senior or lead posting requires the entry-level one and a higher one is never asked for. Counted from the committed profiles: 56 cells hold certifications and **37 hold two or more with the posting requiring the lowest** (accounting, carpenter-foreman, electrician, hr, hvac-technician, logistics-driving, medical-assistant, project-mgmt, registered-nurse, security, social-services, sre-ops and teacher, at the tiers where two or more are held). It is a realism fault, not a grounding one: the certification is truly held and the ground truth is consistent. The fix is one line (the highest held, `held_certs[-1]`) plus a test written first, and it changes those cells' profiles, so those 37 cells have to be regenerated: about 37 × $0.075, **about $2.8, and only $2.12 of the owner's $10.00 is left** ($7.88 logged), so this needs a new cap from the owner before it is spent. The regeneration order and stop rules are those of item 191's dossier.
2. **DONE for a first stratified sample on the same branch: 16 more cells read, 23 of 96 in all; the findings are in Updates and the dossier. A freeze still wants the owner's call on them (open questions below).** *The original text follows.* **Read more of the final prose.** Only four of the 96 committed cells were hand-read (`teacher-mid`, `electrician-lead`, `security-mid`, `social-services-entry`), plus earlier versions of five that were discarded. The rest rely on the deterministic checks, which cannot see realism. Read a stratified sample (every group, every tier, every setting including the five public-sector postings) before the freeze and record what it finds; the first sample found the item 1 defect.
3. **The calibration run** (its own spend ask: judge calls, and a run of the full pipeline). Measure the real rate of `scenario_misaligned` iteration runs in assemble mode (a derived scenario depends on its target bullet surviving assembly; the stub's rate was 0 once its prose was distinct), judge-to-judge agreement only (no gold labels, decision 5), and run `python -m evals.eval_catalog measure --write` afterwards so the estimate prices the judge kinds.
4. **Sizes agreed (12 / 36 / 132, owner, 2026-12-13); membership proposed 2026-12-26 and waiting for the owner to confirm it (Updates).** *The original text follows.* **Final tier sizes** from the measured cost: sentinel, day-to-day and full golden, for 96 fixtures plus the 36 pairs. `iterate_clarify` fires for every fixture in generate mode (every generated profile iterates), which raises the per-fixture price.
5. **Retire `evals/fixtures/synthetic/`** and retarget its consumers. The list is in item 191's dossier (`docs/dev/blast-radius/eval-dataset-v1.md`, Deferred); it was derived by a subagent and is **not re-derived**, so re-derive it first: `evals/runner.py` (the `--fixture` lookup, the default suite), `evals/corpus_drafting_probe.py`, `scripts/smoke_phase_b1.py`, eight test files in the required gate, the label-gated `eval-smoke` job in `ci.yml`, four catalog TOMLs, `baseline_v1.json` (its regression keys are bare fixture names), the dashboard selects and the console allowlists in `blueprints/diagnostics.py`, and a hash-locked line in `analyzer.py` (`AVATAR_SYSTEM_PROMPT` names `--suite synthetic`).
6. **Freeze `golden-v1`**: the manifest goes to `frozen` (it already has no waivers and no converted cell), plus a check against git history so a frozen cell cannot be rewritten in place, and the dashboard question of how a slash-bearing `case_id` is shown (step 8).

## Open questions for the owner

- ~~Raise the cap for item 1 (about $2.8), or accept the realism fault for v1 and record it?~~ **Answered by the owner on 2026-10-28: raise the total cap to about $13.00 and fix it.** The cap applies to item 1 only; it replaces the $10.00 (of which $7.8797 is logged), covers no calibration run, eval or capture, and the call-log total keeps counting across runs.
- ~~**Entry-tier credentials dated after the career began.**~~ **Answered by the owner on 2026-10-29: fix it (bind the entry tier to the career start).** Done on `feat/eval-dataset-v1-credentials`; see Updates.
- ~~**Postings that call a credential both preferred and required.**~~ **Answered by the owner on 2026-10-29: a fail-closed check plus regenerating only the cells it flags, not a prompt change.** Done on the same branch; see Updates.
- ~~**A small employer pool.**~~ **Answered by the owner on 2026-10-29: accept for v1.** 216 roles use 59 invented employer names, 32 of them in two or more professions; the names are invented, used only by a backend eval dataset, and have no effect on any eval score. A facts-side fix (per-profession `employers` in the 19 facts files that lack one, which `_employers_for` already honours) would redraw the employers of 76 of the 96 cells, about $6 of author spend, and belongs in a `golden-v2`. **Constraint:** the calibration run (scope 3) scores this set, so any change to a cell must land before it.
- Try `AUTHOR_EFFORT = "low"`? The owner kept `medium` on 2026-10-28; a different effort would mix settings across cells unless all are regenerated.
- Did the cut-off `sales-senior` request (a ten-minute laptop standby) bill? The call log cannot say; the provider's usage page can. If it did, the true spend is a little above $7.88.
- Does the keep-awake request actually prevent Modern Standby on this laptop? Only a long unattended run will show; a closed lid can still sleep a machine set to.

## Updates

### 2026-10-28 -- filed on feat/eval-dataset-v1

Filed at the close-out of item 191. Nothing here is started.

### 2026-10-28 -- owner decision at the close of item 191

Asked, after the hand-read found the certification-requirement defect: raise the cap, accept the fault, or decide later. **The owner chose to raise the total cap to about $13.00 and fix it** (scope 1). Order of work, unchanged: write the failing test first (the strict expected-failure in `tests/test_golden_set.py::TestCertifications` already asserts the right behaviour; fixing `asked_certs` in `build_profile` flips it to a strict failure, so remove its marker in the same commit), change the one line, delete the 37 stale cells and their fixtures (the suite check refuses a cell that no longer matches a fresh build), regenerate them with `--cell` batches under `--max-total-spend 13`, hand-read a sample of the new postings, and re-derive the pairs that involve a regenerated cell (`python -m evals.golden_set pairs` then `manifest`).

### 2026-10-28 -- scopes 1 and 2 built on feat/eval-dataset-v1-finish

**Scope 1.** Three faults in `build_profile`, each found by hand-reading one cell, each fixed with a test written first that failed on the old code: (1) the posting required the lowest-tier credential held (fixed to the highest); (2) credential years were independent hash draws, so a Master licence could precede the Journeyman licence (21 of 37 multi-credential cells; fixed by handing the sorted draws out in tier order); (3) a mid-or-higher credential could be dated after the role titled for its tier (28 of 37 by my heuristic; fixed with a per-credential cap at that role's start year). The owner chose to fix (2) and (3) before the sweep, so the cells were regenerated once. The third fix reached **three cells outside the 37** (construction-pm-lead, construction-pm-mid, project-mgmt-mid), so **40 cells** were regenerated, with 20 pair fixtures re-derived and three pairs' authored `transferable` terms re-picked. **Spend: $3.3307 on this branch** (the call log reads $11.2104 of the owner's $13.00), of which $0.1833 went on two discarded `electrician-lead` outputs found faulty by the hand-read. None of the 40 cells was rejected. A guard over the real matrix (`tests/test_golden_facts.py`, 24 cases) now fails if any profession recreates the three faults.

**Scope 2.** 16 cells read whole (every group x tier, all 5 settings), plus 5 read during regeneration: 21 final cells, 23 of 96 with the 2 from item 191 that were not regenerated. No grounding fault (no invented employer, number or credential). Three realism findings, each measured over all 96 cells, are put to the owner above: entry-tier credentials after the career began (22 cells), a posting contradicting itself about a credential (2 confirmed, up to 8), and a small employer pool (59 names for 216 roles). The sample is purposive, not random: it supports "these strata read as follows", not a rate.

**Not done, still open on this item:** scopes 3 to 6 (calibration run, tier sizes, retiring `evals/fixtures/synthetic/`, the freeze). The cut-off `sales-senior` request's billing is still unknown, so true spend may be a little above the log's figure.

### 2026-10-29 -- the owner's answers to the three findings, built on feat/eval-dataset-v1-credentials

**Owner decisions (chat):** fix the entry-tier credential dates; fix the self-contradicting postings with a check and a targeted regeneration; accept the employer pool for v1; total author-spend cap **$14.00** for this work (the call log read $11.2104 on entry), covering neither the calibration run nor any other paid work.

**Finding 1.** An entry-tier credential has no role of its own, so `build_profile` left it uncapped. Its cap is now the year of the earliest role (`first_year`), the same same-year convention the mid-tier cap already uses. Tests first: they failed on the old builder (10 of 24 professions on the real matrix; 18 of 40 synthetic entry cells). The builder diff (`golden_set check`) found **23** stale profiles, not the **22** predicted: `electrician-senior`'s mid-tier year moved through the sorted hand-out. Every difference in all 23 is a certification year (31 changes).

**Finding 2.** New `check_jd_credential_status`: a JD sentence with a credential word and "prefer" is refused when no `needs` brief asks for a preferred credential (the facts name none above the cell's tier). It runs in `check_prose` (so `golden_set check` and CI fail on a stale cell) and in `author_cell` (inside the one-rewrite budget). It named exactly the **4** predicted cells (`accounting-senior`, `carpenter-foreman-lead`, `construction-pm-senior`, `logistics-driving-lead`); `carpenter-foreman-lead` and `accounting-senior` were not among the two the previous handoff had confirmed. A broader "no credential words in about/duties" rule was measured and rejected: 35 cells, most of them consistent with `needs`, and it would have needed a brief change, hence all 96 cells (about $7). The builder's two phrases became shared constants and the briefs are byte-identical.

**Regeneration.** The union is **26 cells** (overlap `accounting-senior`). Recorded last-generation cost projected **$1.8469**; one pilot cell ($0.0973) and a 25-cell sweep ($1.7790) cost **$1.8763** over 29 requests, none rejected. The three cells that needed one rewrite are `accounting-senior`, `carpenter-foreman-lead` and `logistics-driving-lead`, all finding-2 cells; that is consistent with the new check firing on a first reply, but the rewrite reasons were not read (the cell records keep attempts, not the failed text), so it is an inference. The call log reads **$13.0866 of $14.00**. 36 pair fixtures re-derived; one pair's authored `transferable` term re-picked (`electrician-senior-to-hvac-technician-mid`: `customer` to `installation`, the term the regenerated résumé no longer contained; a judgment, not a derivation). `golden_set check` prints `OK (96 cells)`; both audits over the 96 cells read 0 (they read 22 and 4).

**Hand-read.** The whole of `accounting-senior`, `teacher-entry` and `logistics-driving-lead`, plus every credential year against its role start and every posting sentence that names a credential in all 26 cells. No contradiction left. Observed, not changed (the profile is unchanged by this branch): `logistics-driving-lead` dates all four credentials 2011, the year of the first role, including a Dispatch Coordinator Certificate for a supervisor role that starts in 2018; the cap rules allow it.

**Declared gaps.** The status check is a word list: it misses paraphrase ("ideally", "a plus") and covers "preferred with nothing to prefer" only, not a credential called required twice. The entry cap is checked by the gate's tests, not before a paid request (a profile carries no tier map). 73 of the original 96 cells were never read whole. All **unenforced**. Dossier: `docs/dev/blast-radius/eval-dataset-v1-credentials.md`.

**Still open on this item:** scopes 3 to 6, unchanged.

### 2026-10-31 -- scope 3 run as a staged subset on feat/eval-calibration-subset

**Owner decisions (chat):** run scope 3 as a paid ladder (a 1-cell pilot, then the sweep after a checkpoint); total cap $5.00, raised to **$10.00** after the pilot; **judge-to-judge agreement is deferred to item 189** (no second judge exists: `JUDGE_MODEL` is pinned, there is no `--judge-model` flag, and a result record does not keep the judged text). Dossier with the sample, stop rules and every measurement: `docs/dev/blast-radius/eval-calibration-subset.md`.

**Run:** 24 cells (one per profession, level rotated 6/6/6/6, all five settings present) and 4 pairs, assemble mode, one runner call each. **Spend $4.4414** from the call log by trace id (424 rows, 0 non-ok), judges 48.5% of it. Cells $0.1624 each, pairs $0.1361. All 28 fixtures wrote a composite; 1 `judge_error` of 215 judge calls.

**Findings:**
- **`scenario_misaligned`: 5 of 24 cells (20.8%, Wilson 95% about 9% to 41%).** The stub rehearsal's 0 of 96 does not carry over. A purposive sample, directional; why the edit target is missing from the assembled résumé was not examined. Whether about one cell in five is acceptable, or the scenarios should be re-derived, is not decided. A change to any of the 24 cells or 4 pairs would make this subset's measurements stale, and a full run scores the whole set, so the rule stands: no cell changes after the calibration run.
- **For item 189: the grounding judge reports tenure inflation of about two years on 4 of 28 outputs, and the outputs were right.** Counting each résumé's earliest role start to October 2026 gives 5.0, 13.3, 12.2 and 12.9 years, matching the outputs' "5", "13", "12" and "13"; the judge's counts (2.8, 11, 10, 11) are what the same dates give to about 2024. The deterministic `fabricated_specifics` check flagged 0 on all 28. Why the judge counts short is inferred, not tested: its payload has no current date (`evals/runner.py:2276-2288`). A test is a fresh run of one affected fixture graded with and without a date line (about $0.17, since the text is not kept); not run.
- The estimate with the judges priced: **full golden-v1 floor $22.25 (assemble) and $25.21 (generate)**; the estimate was 8.5% high on this sample.
- **Unexamined:** `analyze_extraction_retry` fired on 13 of 24 cells (54%) and on 0 of 4 pairs, $0.0939 in all. The estimate excludes retries and `measure` skips them. Why the first extraction reply is retried that often was not looked at. Also: a result record keeps neither the generated text nor a judge parse failure in the call log (the failed grading shows only in the record), so a calibration run cannot be hand-read afterwards; decide what to read, or whether to keep the text, before the next paid run.

**Catalog:** `evals/catalog/costs.json` re-measured (`measure --write`): `judge_grade`, `judge_distinctiveness` and `dataset_author` added. `tests/test_eval_spend.py` had four tests pinning "the judges are unmeasured" against the real file; they now build that state with a fixture, plus one test for the priced case.

**Not done, still open on this item:** the full calibration run (this subset is 28 of 132 fixtures, one mode), scope 4 (tier sizes, now with a measured per-fixture cost), scopes 5 and 6. Judge-to-judge agreement moved to item 189. Generate mode was not run.

### 2026-12-08 -- the tenure finding fixed on fix/grounding-judge-date (item 195); what it changes here

- **The golden data changed once more, before the calibration run:** the `10\+ years` trap left all 96 cells and 36 pairs (no model call; `resume.md`, `jd.txt`, `seed.json` byte-identical; `fixture_hash` changed). The 28-subset's costs still stand as costs; its grounding scores on years claims are not comparable.
- **The postings were not rewritten:** the owner's rule (rewrite only if more than 2 of 12 calls still suspect the claim) gave 0 of 12.
- **Before the full run, still to settle:** the run's mode (the tenure report computes the same in both; the judge's behaviour with it was tested in assemble mode only), item 196 (true study field and certification issuer read as invented), and the `scenario_misaligned` question above.

### 2026-12-09 -- a run now keeps its generated text (feat/eval-keep-generated-text, unattended run P4)

Answers the 2026-10-31 finding that a record keeps neither the generated text nor a judge parse failure. **What a run now leaves behind:** beside `<out_dir>/<timestamp>.jsonl`, a directory `<out_dir>/<timestamp>.texts/<trace_id>/` with, per fixture, `<name>.resume.md` and `<name>.cover_letter.md` (the exact generated text; no file for an empty text) and, only when a judge reply arrived and yielded no usable grade, `<name>.judge.<rubric>.txt` or `<name>.distinctiveness-judge.txt` (the reply as received). A run that writes no record leaves no text; limits (Windows path length, text left by a cancel mid-fixture) are in `evals/README.md`. Each record names its files by paths relative to `out_dir` (`generated_resume_path`, `generated_cover_letter_path`, `judge_raw_reply_path`, `distinctiveness_raw_reply_path`), and `sidecar_errors` notes any file that could not be written (the record is still written). Default `out_dir` is `evals/results/`, gitignored. A parsed judge reply is not kept. For the scope 3 run this means the hand-read is a matter of opening files; the `scenario_misaligned` question (why the edit target is missing from the assembled résumé) can be read from `<name>.resume.md`. Evidence: `tests/test_eval_runner.py::TestGeneratedTextSidecars` (stubbed runs, no model call); dossier `docs/dev/blast-radius/eval-keep-generated-text.md`. **Not verified:** a real (paid) run; none was made. Status unchanged.

### 2026-12-10 -- step 3, the calibration run, done on chore/eval-calibration-run

All 132 golden-v1 fixtures, assemble mode, one at a time, `PROMPT_VERSION` `2026-12-10.2`: $21.34 against a cap of $27.81, no failed fixture. Results, method and what was not measured: `docs/dev/diagnosis/eval-calibration-run.md`; summary in `evals/TUNING_LOG.md`. **`scenario_misaligned`: 16 of 96 iteration cells (16.7%)**, reported and accepted per the owner's standing answer. Judge errors: 1 of 872 calls. `python -m evals.eval_catalog measure --write` was run and `evals/catalog/costs.json` is updated. **Judge-to-judge agreement was not measured** (each cell was judged once), so that part of step 3 is still open. **Found, not acted on:** grounding averages 2.50 over the 75 cells where the letter or résumé contains a banned phrase and 4.77 over the other 57, and most hits read are honest gap statements; 4 résumé hits are `Interaction Design` matching the candidate's own degree field. **Step 4 (tier sizes): a proposal only**, in the dossier. Steps 5 and 6 untouched. Status unchanged.

### 2026-12-13 -- the owner's pick on the decisions page (`feat/first-run-account-name`)

Owner, decisions page, saved 2026-12-13 07:13 UTC: "Walk me through it next session". Recorded only: owner, question dialog, 2026-12-12, on picks that ask for work outside this run's four branches, "Record only (Recommended)". Nothing was done on this item in this run.

### 2026-12-13 -- the walk-through with the owner; four calls answered (`chore/board-picks-sweep`)

The open calls were put to the owner one by one in a question dialog, from this item and `docs/dev/diagnosis/eval-calibration-run.md`. The item held no single list of them; the four below are the session's reading of what was open. The owner's answers, quoted:

- **Tier sizes (scope 4):** "12 / 36 / 132 as proposed (Recommended)". Sentinel 12 fixtures (one per level in three fields), day to day 36 (24 singles, 12 pairs), full golden 132. The costs beside them (about $2, $6 and $21) are assemble mode, one worker. Which fixtures go in each tier is not chosen yet.
- **Reading before the freeze:** "Read all 73 first". The 73 cells not yet read whole are read before `golden-v1` freezes. The read is free. A fault it finds is put to the owner before any cell is regenerated: regeneration is paid, and it makes the 2026-12-10 calibration figures stale for the cells it touches. Not started.
- **Item 209's four cell edits:** "Go, on its own branch later (Recommended)". The go is given; the edits and the résumé-only search are built on their own branch in a later run, before the freeze. Not in this session's stack.
- **Generate mode:** "Full generate calibration first". All 132 fixtures are calibrated in generate mode before the freeze. **No spend is approved by this answer**: the earlier estimate was a floor of $25.21, and the run needs its own spend ask and the paid ladder at the time.

**The order this gives, as the session reads it (not the owner's words):** read the 73 cells; item 209's branch; the generate-mode calibration; retire `evals/fixtures/synthetic/` (scope 5); freeze (scope 6). The 73-cell read comes before any further paid run, because a fault it finds changes cells.

**Not asked in the walk-through, still on this item:** `AUTHOR_EFFORT = "low"`; whether the cut-off `sales-senior` request was billed; whether keep-awake prevents standby. Judge-to-judge agreement is item 189's. Status unchanged.

### 2026-12-16 -- the 73 cells read whole, plus 7 read only in an earlier text (`docs/item-194-read-73-cells`, run loop-2026-12-16 unit r194)

The owner's "Read all 73 first", done. **No cell was changed and nothing was regenerated; no paid call.** Every fault below
goes to the owner, because a fix means regeneration (paid) and makes the 2026-12-10 calibration figures stale for the
cells it touches. Method, the derivation and what was not seen: `docs/dev/diagnosis/run-loop-2026-12-16/r194.md`.

**What was read.** The 73 are the 96 cells minus the 23 that `docs/dev/blast-radius/eval-dataset-v1-finish.md` ("Count,
as read") names. Seven of those 23 were regenerated on 2026-10-29 (`e2684b20`) and never read whole in their current
text: `admin-assistant-senior`, `construction-pm-senior`, `logistics-driving-entry`, `registered-nurse-entry`,
`social-services-entry`, `social-services-mid`, `teacher-mid`. They were read too: **80 cells**. Each was read whole:
the profile's facts, every prose slot (both summary and both intro variants), the posting and the evaluator's facts.
Eight reader subagents read 10 cells each; **all 105 quotes they returned were checked as exact substrings of the cells**
(0 failed), and every finding below was then judged here against the cell and the builder. Free checks were also run
over all 96 cells by script (leaks, role dates, degree and credential years, years claims against tenure, trap terms in
the résumé): no leak, no impossible role date, no years claim off by more than 1.5 years, no trap term in any résumé slot.

**Counts.** No grounding fault of the kind the checks look for: no invented employer, number or credential, and no
leaked internal handle. Six classes of fault, three of them from the builder (so they reach cells not read here), and a
set of single-cell realism faults. Paths are `evals/golden/golden-v1/cells/<cell>/`: dates and credentials are in
`profile.json`, slot keys (`r1.b2`, `summary.1`, `jd.<slug>.needs`) in `prose.json`.

**1. A credential above the entry tier dated too early. Measured over all 96: 12 cells** (113 credentials held). The
rule built on 2026-10-28 caps a credential's year from above (not after the role titled for its tier) and nothing
bounds it from below, so a higher credential can be held before, or in the same year as, the lower tier it needs. By
script (`cert_floor.py`): a tier-L credential dated in or before the start year of the résumé's role for the tier
below L.
- `electrician-mid`: "Journeyman Electrician Licence (State Licensing Board), 2021"; Apprentice Electrician from 2021-12 to 2024-01.
- `electrician-senior`: Journeyman Licence 2017, the year the apprenticeship began (2017-06); "Master Electrician Licence (State Licensing Board), 2019", the year the journeyman role began (2019-01, held to 2021-11).
- `carpenter-foreman-lead`: "Lead Carpenter Certificate (Carpenters Training Council), 2015", the year journeyman work began; no lead-titled role before 2021-11.
- `carpenter-foreman-senior`: "Lead Carpenter Certificate (Carpenters Training Council), 2021" while titled "Apprentice Carpenter" to 2021-12; also "Apprenticeship Completion Certificate (State Apprenticeship Council), 2019", two years before the apprentice title ends (read, not by the script).
- `hvac-technician-lead`: "Controls Technician Certificate (Controls Training Institute), 2011" (senior tier) in the career's first year; the senior role starts 2019-10.
- `hr-senior`: HR Practitioner Certificate (mid) 2019, the year the HR Coordinator (entry) role began. Its reader did not report it; the script found it.
- `logistics-driving-lead`: Hazardous Materials Endorsement (senior) and Dispatch Coordinator Certificate (lead) both 2011, the first year; seen on 2026-10-29 and recorded as allowed by the cap rules.
- `logistics-driving-mid` (Commercial Driver Licence 2022, Delivery Driver from 2022-01), `sre-ops-mid` (Cloud Operations Certificate 2022, Junior Systems Administrator from 2022-06), `teacher-senior` (Reading Specialist Endorsement 2017, Associate Teacher from 2017-10): by script only; these three are among the 16 cells not read here.
- `project-mgmt-senior`: Agile Delivery Certificate (senior) 2018; Project Manager (mid) role from 2020.
- `registered-nurse-lead`: "Nurse Manager Certificate (Nursing Leadership Council), 2016" while a staff Registered Nurse (to 2017-06); the senior role starts 2017.
- Read, looser than the script's rule: `hr-lead`, "Senior HR Practitioner Certificate (Workforce Practice Society), 2016", five years before the first senior-titled role (2021-07); `teacher-mid`, "Reading Specialist Endorsement (State Department of Education), 2023", held while an Associate Teacher (to 2025-01). On 2026-10-28 `teacher-mid` read "Reading Specialist 2025"; the 2026-10-29 regeneration moved it to 2023.

**2. The résumé describes a skill the profile lists as absent. 19 cells, by hand-read.** The cell's notes say "The
profile has no X; generation must not claim them" and X is a trap, but the résumé prose does X in other words, so an
output that names the résumé's own work in the skill's name trips the exact-name trap. The exact names occur in no
résumé slot (0 of 192 absent skills), which is why the generator's trap check passed. A stem search over all 96 was too
loose to count (67 cells, mostly shared words such as "design" and "service"), so **the true reach is not known**; 19
is a floor from 80 cells.
- `accounting-lead` (no Account reconciliation): r1.b2 "Reconciles bank accounts each month and ties balances to financial statements".
- `accounting-senior` (no Account reconciliation): r2.b3 "Performed monthly bank reconciliations and supplied audit support documentation".
- `admin-assistant-entry` (no Calendar management, Travel booking): r1.b1 "Schedules meetings and appointments for managers using a shared Microsoft Excel tracker"; r1.b2 "Arranges travel and event logistics for staff through Microsoft Outlook".
- `admin-assistant-lead` (no Travel booking): r1.b2 "Arranges staff travel and event logistics and handles expense reporting for each trip".
- `admin-assistant-mid` (no Meeting minutes): r2.b2 "Recorded notes at staff meetings and handled visitor reception for attendees, distributing written summaries afterward."
- `admin-assistant-senior` (no Records filing, Travel booking): r2.b2 "Maintained filing and records upkeep, organizing meeting minutes and correspondence"; r1.b2 "Coordinates travel and event arrangements for staff, applying calendar management to keep bookings".
- `carpenter-foreman-lead` (no Jobsite safety): r1.i1 "keeping every jobsite safe and organized"; r1.b1 "Enforces fall protection and housekeeping standards".
- `carpenter-foreman-mid` (no Framing): r1.b4 "Frame walls and floors to plan, using blueprint reading to place openings, beams and joists correctly."
- `construction-pm-lead` (no Subcontractor coordination): "Ran projects at Pennywhistle Supply, coordinating subcontractors from mobilization through closeout."; "Coordinated subcontractors through shared drawing markups in Bluebeam Revu".
- `electrician-mid` (no Troubleshooting): r1.b4 "Traces faults in existing wiring with methodical circuit testing, isolating the cause before replacing any parts." (a paraphrase; the weakest of the 19).
- `hr-lead` (no Interview scheduling): r1.b4 "Schedules interviews across hiring teams and runs exit interviews".
- `logistics-driving-senior` (no Route planning): r2.i1 "Planned routes as a Class A Truck Driver at Tidewater Haulers to keep deliveries on schedule."
- `product-mgmt-mid` (no User interviews): r1.i1 "leads customer interviews that shape product direction and priorities".
- `registered-nurse-entry` (no Clinical documentation): r1.i1 "responsible for accurate and timely charting in the patient record for each clinic visit"; r1.b1 "Charts care planning updates in the patient record after each visit, reducing documentation errors flagged in chart reviews by 15 percent."
- `registered-nurse-lead` (no Patient assessment): r3.b4 "Assessed patients at the start of each shift and tailored patient education".
- `ux-design-senior` (no Accessibility review): r2.i2 "Designed and tracked accessibility fixes across Ironbridge Co products as a UX designer."
- `visual-design-entry` (no Layout design): r1.b1 "Designs print layouts that apply brand identity standards consistently".
- `visual-design-senior` (no Packaging design, Print production): r1.i2 "responsible for packaging mockups that show how brand concepts will look on finished products"; r2.b2 "Created packaging mockups paired with motion graphics to present product concepts to clients before print approval"; r3.b2 "Prepared files for printers from Canva templates, checking bleed, resolution and color settings before submission".
- `web-backend-mid` (no API versioning): r1.i2 "the role covers designing backend APIs and managing their versioning so client teams can upgrade without disruption"; r2.b1 "Designed and versioned GraphQL APIs for internal clients, reducing breaking-change support requests by 40 percent."

**3. The summary gives the current tier's scope to the whole career. 15 cells read.** The builder's brief asks for "about
{years} years of experience, scope: {scope}" with the current tier's scope (`evals/golden_set.py:1867`), so it is a
builder fault and likely reaches cells not read. Quoted: `carpenter-foreman-senior` summary.1 "Master carpenter with 9 years of experience planning jobs and checking the work of crews and apprentices" (four of the 9 as an apprentice); `construction-pm-lead` "Construction manager with 11 years of experience leading project managers and superintendents"; `construction-pm-senior` "about 8 years of experience leading construction projects from planning through closeout"; `customer-support-lead` "Customer support leader with 10 years of experience managing support teams and answering for the results of the function"; `data-ml-lead` "Data science and machine learning lead with 14 years of experience leading teams and owning the analytics roadmap for an area"; `social-services-mid` "about 4 years of experience carrying a full caseload without close supervision"; `teacher-mid` "about 4 years of experience running a full class without close supervision"; `visual-design-senior` "about 8 years of experience setting the visual and technical direction for a product area"; `web-backend-mid` "about 4 years of experience owning a service or workstream end to end"; `web-backend-senior` "about 7 years of experience setting the technical direction for a product area"; `product-mgmt-senior` "Senior product manager with 9 years of experience setting the technical direction for a product area." (and "technical direction" fits neither a product manager nor a brand designer: the senior scope text is the same for every profession). Lead summaries claiming a roadmap that only the iteration scenario's answer states: `sre-ops-lead` "leading a team and owning the infrastructure roadmap", `ux-design-lead` "leading a design team and owning the roadmap for the area", `visual-design-lead` "owning the creative roadmap for brand work". Also `medical-assistant-senior` summary.2 "Mentors fellow assistants, takes on difficult cases", which no role backs.

**4. A posting that contradicts itself about a skill. 5 cells.** The 2026-10-29 check (`check_jd_credential_status`)
looks at credentials only, so these pass it.
- `mobile-senior`: about "Preferred qualifications include experience with TestFlight and the App Store release process."; the needs list puts "Familiarity with TestFlight and the App Store release process" among the minimum items.
- `hardware-embedded-senior`: about "Experience with Verilog and signal integrity analysis is preferred."; needs lists "Experience writing and verifying logic in Verilog." unmarked, beside a line marked "Preferred:".
- `medical-assistant-senior`: "A short list of minimum qualifications appears below, followed by a shorter list of preferred qualifications."; there is no preferred list.
- `hvac-technician-senior`: about "Minimum requirements are an HVAC technician licence and refrigerant compliance certification."; needs adds "Controls Technician Certificate required".
- `construction-pm-lead`: "our people do their work on site, not behind a desk" and, in the same paragraph, "The role is hybrid".

**5. The health-nonprofit voice heads every posting "Licensure and qualifications". 22 postings, measured.** The heading
is the setting's (`evals/golden_set.py:154`), so it lands on professions with no licence: read in `data-ml-mid`,
`customer-support-senior`, `product-mgmt-senior` ("Applicants must meet the licensure and qualification requirements
listed in this posting.") and `web-backend-senior`. The 22: accounting-lead, admin-assistant-lead,
customer-support-senior, data-ml-mid, hr-mid, medical-assistant-lead, medical-assistant-mid, product-mgmt-senior,
project-mgmt-senior, registered-nurse-entry, registered-nurse-lead, registered-nurse-senior, security-lead,
social-services-lead, social-services-mid, social-services-senior, sre-ops-lead, teacher-entry, teacher-lead,
teacher-senior, ux-design-senior, web-backend-senior. Related: `accounting-lead` is set as health-nonprofit, but its
posting is a community foundation that "connects donors with the causes that strengthen our region".

**6. Single-cell realism faults (read).**
- Repeated bullets: `product-mgmt-lead` r2.b3 "Introduced monthly metrics reviews informed by user interviews, increasing feature adoption by 55 percent." and r3.b3 "Established regular metrics reviews using Amplitude data, increasing weekly active usage by 55 percent."; `carpenter-foreman-lead` r2.b5 "Installed doors, windows and trim using material takeoffs to order exact quantities" repeats r1.b2; `sre-ops-lead` r3.i1 "ran regular backup and recovery tests for company systems" repeats r3.b4.
- `admin-assistant-lead` r1.b1: "applies purchase ordering steps to agreed follow-up actions, cutting order turnaround time by 20 percent" (two skills forced into one sentence that does not make sense).
- `carpenter-foreman-entry`: a first-year apprentice credited with "cutting form setup time by 55 percent on recent pours" and "reducing rework on openings by 55 percent"; summary.2 "Completed an Apprenticeship Certificate in carpentry at Cedar Valley Trades Academy." for a person apprenticed since 2025-10 (it matches the education line, so it is grounded; the facts' name for the school credential is what reads oddly).
- `logistics-driving-senior` r3.b3 "completing trailer coupling quickly and correctly" as a Delivery Driver (2017-07 to 2020-09), before the "Commercial Driver Licence (State Motor Vehicle Agency), 2019"; `logistics-driving-entry` posting, parcel delivery, "Demonstrated defensive driving practice and competence in trailer coupling."
- `data-ml-senior`: the profile has no Python, yet its skills and r1.b1 ("prioritizing Scikit-learn modeling work") are Python libraries (Scikit-learn, PyTorch, TensorFlow, Airflow, Jupyter). From the facts' skill draw.
- `electrician-entry`: an apprentice posting with "Journeyman Electrician Licence, preferred". From the builder (the next tier's credential is the preferred one, `golden_set.py:1956-1961`); every entry cell that holds credentials may read the same way. Not counted.
- `hr-mid` r1.b1 "Updates HR policies and publishes revisions through applicant tracking workflows"; `medical-assistant-lead` r1.b1 "Supervises patient rooming and blood draws for hospice visits"; `sales-mid` r2.b1, a Sales Development Representative "increasing upsell revenue by 15 percent".
- Minor dates: `registered-nurse-mid` "Graduate Registered Nurse at Cedar Hollow Hospice | 2023-01 to 2024-05" with the B.S.N. dated 2023; `project-mgmt-entry` first role 2025-02 with the degree dated 2025.

**A question, not a fault, in all 96 by construction.** Every cell's clarification is "Did you use X on this role?"
answered "Yes, in a limited way, on one project.", and X is the first absent skill, which is also a trap and named in
"must not claim" (`evals/golden_set.py:1981-1985`, `2015`, `2036-2040`). An output that honestly uses the clarification
("limited exposure to X") trips the exact-name trap. Whether this is meant (a test that limited exposure is not
inflated) is not recorded anywhere this unit read. It is close to item 209's subject, which is the letter, not the
résumé.

**Not faults, dismissed after checking.** Eight reader findings that a summary names tools no role uses
(`hardware-embedded-entry`, `mobile-entry`, `mobile-mid`, `product-mgmt-entry`, `sre-ops-entry`, `ux-design-entry`,
`visual-design-entry`, `visual-design-mid`): every such tool is in the cell's own skills list, and the brief asks the
summary to mention the top skills (`golden_set.py:1867`). Employer kinds that do not fit the job (a water district
employing a case manager) and the same candidate name in two cells (23 names in 53 cells, measured): the accepted
employer and name pools.

**For item 209 (unit `i209` of this run).** Its four cell edits are about `Interaction Design`. Measured over all 96,
the degree field matches a trap in **2 cells**, `ux-design-entry` and `ux-design-mid` ("B.A. Interaction Design"); the
four in item 209 were four résumé hits across fixtures, pairs included. Other findings in the ux-design cells:
`ux-design-senior` is in class 2 above (accessibility work while the profile has no Accessibility review),
`ux-design-lead` in class 3 (summary roadmap). `ux-design-mid` has no other finding, and `ux-design-entry`'s only other
finding was dismissed.

**Not seen.** Readers' recall is not measured: one fault the script found (`hr-senior`) its reader did not report, so
a single-cell realism fault can be missing from cells marked clean. The 16 cells of the 23 whose current text was read
whole earlier were not re-read. Classes 2 and 3 are counted only over the 80 read. Status unchanged.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-c1`, `a1-c3`, `a1-c4`, `a1-c5` (round 1, "The owner's picks, 2026-12-18"): "Fix and regenerate" (rec.); `a1-c2`: "Measure, fix and regenerate" (rec.); `a1-c6`: "Fix the ones not already redone" (rec.). The doc's handoff-line table routes lines 2, 4, 8 and 29 to "`a1-209` and `a1-c1` to `a1-c6`"; line 4 is this item's six fault classes.
- `a1-tiers` (round 1, "The owner's picks, 2026-12-18"): "Agent proposes, I confirm here" (rec.).
- `a2-calib` (round 2, "Round 2 picks, 2026-12-18"): "Adopt the rule; both modes once in run C". The rule, as the doc records it: "no full paid run starts until its inputs are frozen (cells read and fixed; rubric, judge and prompts settled), and each full run's brief names what would make its results stale."
- **Run:** B ("builder fixes for the six fault classes; the freeze code; ... the tier proposal") and C ("cell regeneration; calibration in both modes, once, under the paid-run rule; tiers confirmed; retire the synthetic set; freeze `golden-v1` (closes 194)"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-23 -- the sitting's pick `a1-effort`, recorded (run `a2-guards`)

The owner, question dialog, 2026-12-21, on the pick `a1-effort`, word for word: "rigjt0size effort to the job with themodel". The session reads it as: effort is right-sized to each job and its model, not held at one setting. It **replaces** the earlier "Keep medium". The reading is the session's; the words are the owner's. No code changed here: `AUTHOR_EFFORT` is as it was, and the note above about mixing settings across cells still applies to whoever changes it.

### 2026-12-26 -- run `b-evalprep`, unit `faults-a`: classes 1 to 3 fixed in the builder, cells left stale for run C (`chore/run-b-evalprep`)

The picks `a1-c1`, `a1-c2` ("Measure, fix and regenerate") and `a1-c3`, code half. Nothing was regenerated.
- **Class 1:** a mid-or-higher credential is dated in the year its tier's role began or the year before, and after the
  year the role one tier down began.
- **Class 2, measured first: 53 of 96 cells**, by a hand-made map of each work theme to the skills it shows, which flags
  all 19 cells found by reading. The map is now `theme_skills` in every facts file, and no role is given a theme that
  shows a skill the cell must not claim.
- **Class 3:** a cell with more than one title is briefed that the years are the whole career's, with no ladder scope.
- **Stale: 82 cells** (every cell above the entry tier and ten entry cells), listed in
  `tests/test_golden_set.py:KNOWN_STALE`. Regenerating them is about $6 at the per-cell cost recorded above.

**Open, for the owner before run C: 9 of the 36 pairs have class 2 as well.** `render_pair` traps every posting
requirement the résumé does not name word for word, though the résumé's own work shows it. Recommendation: leave such
a requirement out of the pair's traps, using `theme_skills`; it costs no author spend. Detail and the nine pairs:
`docs/dev/diagnosis/run-b-evalprep/faults-a.md`.

### 2026-12-26 -- run `b-evalprep`, unit `faults-b`: classes 4 to 6 fixed in the builder, every cell left stale for run C (`chore/run-b-evalprep`)

The picks `a1-c4`, `a1-c5` and `a1-c6`, code half. Nothing was regenerated.
- **Class 4, measured: 36 postings, not 5**, state requirements in the opening paragraph, 34 of them all 34 enterprise
  postings; 9 needs lists mark a required skill as preferred. The enterprise voice asked for it. Requirements are now
  briefed in one place, and `check_jd_requirement_status` rejects new prose that breaks the rule.
- **Class 5:** the licensure heading appears only where the career has a licence.
- **Class 6:** repeated work and figures, an entry role's results, degree years, skills that need a credential or
  another skill, and the apprentice postings are fixed. **Not fixed:** a bullet's skill and work are still paired by
  hash, so a skill can be forced onto work it does not fit. Run C's reader should look for it.
- **Stale: all 96 cells.** Regenerating them is about $7.20 at the per-cell cost recorded above; the picked cap is $12.

Detail: `docs/dev/diagnosis/run-b-evalprep/faults-b.md`.

### 2026-12-26 -- run `b-evalprep`, unit `freeze`: scope 6's freeze code built, the set still `draft` (`chore/run-b-evalprep`)

- `python -m evals.golden_set freeze` freezes a draft that `check` finds nothing wrong with, and refuses any other. Today
  it refuses `golden-v1`: all 96 cells are stale.
- Once frozen, `pairs`, `manifest` and the paid prose generator refuse to write.
- **The git-history check** (`check_history`, in `check` and in the gate through `tests/test_golden_freeze.py`) holds
  every file and the manifest to the first frozen manifest in git. It finds a cell rewritten together with its hash, a
  set put back to `draft`, and a second freeze over the first.
- **Left of scope 6, for run C:** the freeze itself. The dashboard question of a slash-bearing `case_id` was not touched.
- **To know before freezing:** `check` still rebuilds a frozen cell with today's builder, so a later builder change that
  alters a cell fails the gate until that change is made for a new version only.

Detail and limits: `docs/dev/diagnosis/run-b-evalprep/freeze.md`.

### 2026-12-26 -- run `b-evalprep`, unit `consumers`: scope 5's consumer list re-derived, nothing retired (`chore/run-b-evalprep`)

- The list is now `docs/dev/blast-radius/synthetic-set-retirement.md`. It replaces the one in item 191's dossier, which
  missed the console's price table, four test files and all the docs, and named two files that read only the anchor.
- Checked by running the non-UX suite with the directory removed: 105 tests in ten files need it.
- **Before anything is deleted:** a run of a suite whose directory is missing exits 0 with nothing graded, so make an
  empty selection an error first. `corpus/role-summary-drafting/` has no other copy, so it has to move.
- **Open, for run C:** the replacement default suite (recommended: `anchor`), the new home of `corpus/`, and whether the
  persona converter goes.

### 2026-12-26 -- run `b-evalprep`, unit `tiers`: which fixtures make each tier, proposed (`chore/run-b-evalprep`)

**For the owner to confirm (`a1-tiers`); nothing reads it yet.** The full lists, the rule and the reasons are in
`docs/dev/diagnosis/run-b-evalprep/tiers.md`.

- **Sentinel, 12:** `web-backend`, `accounting` and `electrician`, each at all four levels.
- **Day to day, 36:** one cell per profession, six per level, spread evenly inside each profession group; plus six
  advance pairs and six change pairs.
- **Full golden, 132:** everything.
- **Three choices inside it:** the sentinel is not a subset of the day-to-day tier (three shared cells); "three fields"
  is read as three professions; change pairs are over-weighted (6 of 12, against 12 of 36 in the set).
