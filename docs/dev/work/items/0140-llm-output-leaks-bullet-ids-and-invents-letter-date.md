```toml
schema = 1
id = 140
kind = "item"
title = "LLM output leaks internal bullet ids (b173, b180) into user text, and the cover letter invents its date"
status = "closed"
resolution = "The extraction-pass leak measured 0 rejections in 132 first replies and 0 of 132 cover letters carried a handle or a wrong date (golden-v1 calibration run, 2026-12-10). The two leaks still measured continue under item 205."
closure_exception = "Owner (amodal1), 2026-12-10, question dialog: 'Close + file narrow item (Recommended)'. The original cover-letter carrier never reproduced, so no test pins it; handles in clarify.reasoning and recommend rationales are still live and move to item 205."
decision_owner = "agent"
branches = ["feat/docs-assets-enforcement", "fix/llm-handle-leak-and-letter-date", "fix/capture-generate-stall", "fix/ds-junior-score-drop", "fix/extraction-placement-handle-leak"]
refs = [
  "analyzer.py:_corpus_block",
  "analyzer.py:generate_cover_letter_against_resume",
  "docs/dev/diagnosis/llm-handle-leak-and-letter-date.md",
  "docs/dev/diagnosis/capture-generate-stall.md",
  "docs/dev/diagnosis/ds-junior-score-drop.md",
  "docs/dev/diagnosis/extraction-placement-handle-leak.md",
  "docs/dev/blast-radius/llm-handle-leak-and-letter-date.md",
  "docs/screenshots/readme_hero_wizard-step1-filled.png",
  "docs/screenshots/walkthrough_coverletter_first-generation.png",
]
summary = "Fix built, measured, screenshots recaptured; score drop not specific to the change; carrier hypothesis never reproduced."
```

**Observed (2026-10-01, D4 screenshot capture, live Sonnet 5 run, synthetic Priya fixture).**
Both shots are committed on this branch:
- **Step 1 analysis, "Where to focus" item 3** (`readme_hero_wizard-step1-filled.png`): "…the
  real-time shipment tracking / routing engine domain match is implied by company name and
  **b173** ('4M+ daily shipments')…"
- **Cover letter** (`walkthrough_coverletter_first-generation.png`): "Earlier, at **b180**, I
  led a monolithic-to-event-driven refactor…" The letter is also dated **"March 2025"**, on a
  run made 2026-10-01.

**Read in code, not yet proven as the mechanism.** Bullets reach the model as
`<bullet id="b{b["id"]}" …>` (`analyzer.py:1183`), and no prompt rule found says the handle
must not appear in prose. `generate_cover_letter_against_resume` (`analyzer.py:2903`) passes
no date input, so the model makes one up.

**Why it matters:** a user sees an internal id in their own analysis and, worse, in a cover
letter they might send. An invented date on a letter is an ungrounded fact (charter C-3).

**Fix direction.** This is a prompt change with `PROMPT_VERSION` discipline and an eval
A/B. Two parts: a rule that ids are handles for `selected_bullets` only, never prose, with
a worked NOT-OK example; and passing today's date into the cover-letter call. **Then
recapture** the two screenshots above.

## Updates

**2026-10-17, `fix/llm-handle-leak-and-letter-date`.** The fix is built and measured; the item stays **open** because
two acceptance parts are not met. The full record is `docs/dev/diagnosis/llm-handle-leak-and-letter-date.md`.

- **Reproduced first (C-7), then fixed.** On unchanged prompts, all six fixture-runs put ids in the analysis (105
  b/e/t findings in the audited run), and all six dated letters carried a wrong date. The "read in code, not yet
  proven" carrier above is still **untested**: no letter carried a handle in 23 completed runs, so the original `b180`
  letter has not reproduced.
- **Built:** a no-ids rule on 14 persona constants, `<letter_date>` in both cover-letter prompts, the analyze schemas
  reworded (`PROMPT_VERSION 2026-10-17.2`), a validator that re-asks once (a hard error only for `resume_content` /
  `cover_letter_content`), and a `leaked_handles` eval metric. After the change: no b/e/t handle in the completed
  runs, and all 12 dated letters carry the run date.
- **Open 1:** `walkthrough_coverletter_first-generation.png` still shows `b180` and `March 2025`. The capture script
  stopped at the Template to Generate step (no `generate` call logged); cause not established. The hero shot was
  recaptured and shows no ids.
- **Open 2:** `data-scientist-junior` grounding scores fell after the prompt changes (generate `2.1`, `3.2` to `1.2`,
  `1.2`; assemble `4.8` x4 to `1.2` once). Not established whether the change or run-to-run variance; the experiment
  is named in the dossier and not run.
- **Seen, not fixed here:** `_parse_or_retry`'s retry drops `max_tokens`; `pm-senior` generate mode intermittently gets
  an empty response (`Expecting value`); `evals/fixtures/synthetic/corpus` is picked up as a fixture and fails to
  load; analyses saved before the fix that already contain ids will keep feeding later prompts.

**2026-10-17, `fix/capture-generate-stall`.** Open 1 is closed: the cover-letter screenshot is recaptured. The full record
is `docs/dev/diagnosis/capture-generate-stall.md`.

- **Cause (observed, then confirmed):** the capture script returned from `WizardComposePage.wait_cards()` at the first
  experience card and clicked Save and continue while Compose's arrival `draft_summary` call was still in flight. The
  freeze stamped its digest first, the draft then wrote `composition_overrides.summary_text`, the approval went stale, and
  `wizardGoTo(5)` refused with the app's own "You changed your composition after approving it" toast. It was not the
  item-139 stale rows. Probe run 1 recorded the state and the toast; a route-level test confirms that a draft persisted
  after the freeze stales the approval.
- **Fix:** `wait_cards()` also waits for `Compose.SETTLED` (the gate every UX-suite path already used). A recording-page
  test fails without it. No app code changed.
- **Verified:** one live capture ran end to end; `walkthrough_coverletter_first-generation.png` was read and shows
  "October 17, 2026" and no id. Spend `$0.306` (telemetry).
- **Still open on this item:** Open 2 (the `data-scientist-junior` score drop) and the untested carrier hypothesis. Whether
  to close the item over them, with a `closure_exception`, is the owner's call.
- **Declared, not fixed (the owner's call):** a real user who clicks Save and continue while an arrival draft is in flight
  hits the same lock, with a message saying they changed something they did not. `TestDraftLandingAfterTheFreeze`
  pins today's behavior and says it is not a statement that it is right.

**2026-10-18, `fix/ds-junior-score-drop`.** Open 2 (the `data-scientist-junior` score drop) is settled as far as this n
allows. The full record, with the per-run table, is `docs/dev/diagnosis/ds-junior-score-drop.md`.

- **Measured:** an interleaved A/B of the old code (`a970033`, `2026-08-14.1`) against `main` (`2026-10-17.2`), assemble
  mode, grounding rubric, N = 4 per arm, design and decision rule registered before any run. Old arm scores `1.2`, `0.0`,
  `4.8`, `5.0`; new arm `0.0`, `4.9`, `0.0`, `5.0`. **Low (`< 3.0`) in 2 of 4 runs under BOTH.** By the registered rule, the
  `1.2` is not evidence of a regression; consistent with variance. Exact 95% interval for 2 of 4 is `[0.068, 0.932]`, so
  this does **not** show the rates are equal; the outcome is bimodal and the earlier "`4.8` x4" was four high draws.
- **Re-replicated on this fixture:** `b` handles in the analysis in 4 of 4 old-arm runs and 0 of 4 new-arm runs; letter
  date correct 0 of 4 vs 4 of 4. No letter carried a handle in any of the 8.
- **Spend** `$0.6678` by telemetry (cap `$2.50`); stage 2 was not needed by the rule.
- **Still open on this item:** hypothesis B, the original `b180` carrier. It has not reproduced in 31 letters: the 23 from
  the first item-140 session (11 under the old prompts, 12 under the new) and the 8 here (4 and 4), so 15 of the 31 were
  written under the old prompts that produced the original. The guard covers it regardless (a handle in `cover_letter_content` is a hard error). Nothing
  to build. Closing the item needs a named `closure_exception` or a `verified_by`; that is the owner's call and the item
  stays `open` until they make it.

### 2026-12-09 -- the calibration sweep's extraction retries are this item's leak, in a field the fix did not cover or did not cure

Read from existing logs, no model call (`docs/dev/diagnosis/extraction-retry-rate.md`, on `feat/eval-keep-generated-text`).

- In the 2026-11-01 calibration sweep (`prompt_version` `2026-10-17.2`), 13 of 28 first-pass `analyze_extraction` replies were rejected and retried: 13 of the 24 cells, 0 of the 4 pairs. (The figure quoted elsewhere as "13 of 24" counts cells only.)
- For the 12 whose reason survives, the reason is the handle-leak guard every time: a `b`-prefixed bullet id in `keyword_placement[].suggested_location` (9) or `keyword_placement[].how` (3). The 13th has no run log.
- Truncation is ruled out: every reply ended `end_turn`, at most 1241 output tokens against a limit of 8192.
- The guard did its job: no leaked id reached output, at the price of one retry on about half the cells (retries $0.0939; the rejected first replies, also paid for, $0.0896).
- **Not verified:** whether the prompt changes this item measured (`b` handles in the analysis in 0 of 4 new-arm runs) were in `prompt_version` `2026-10-17.2`. If they were, the fix does not hold for `keyword_placement` in the extraction pass on the golden cells; if they were not, the sweep ran before it. Check before deciding anything.
- **Owner's decision, and its timing:** reduce the leak at the source (a prompt change with a `PROMPT_VERSION` bump, its own branch, an eval before and after), or accept roughly one extraction retry per two cells and budget for it. A prompt change after the paid calibration run (item 194) would make that run's baseline stale, so the choice belongs before it.
- Item 203 covers the logging gap that made the 13th unreadable.

### 2026-12-10 -- two facts from item 202's session (orchestrator)

- **The prompt fix was in the sweep's version.** A read-only check during planning found item 140's prompt change in
  `2026-10-17.2` (commit `692a392f`), with the leak still present on the readable cases. This is an agent's report with
  file cites; the orchestrator did not re-read every cite. By the owner's decision 4 the fix is a prompt or schema
  change on its own branch, with a version bump and a paid before-and-after.
- **Item 202's A/B (16 assemble runs, `evals/TUNING_LOG.md` entry `2026-12-10.1`):** the handle guard rejected
  `analyze_extraction` in 4 of 8 runs on `2026-12-10.1` and 1 of 8 on `2026-10-17.2`; all four were on two cells run
  twice (`electrician-senior--industrial-contractor`, `registered-nurse-lead--childrens-hospital`), where the old
  version had none in 4 runs. One `recommend` rationale was rejected the same way. Too few runs to say the new
  `<candidate_profile>` lines raise the rate. **The probe on the 28 sweep fixtures should compare the retry rate by
  prompt version before any prompt change**, so the calibration run's retry budget rests on a measured rate.
- Handles of the `q1` kind in `clarify.reasoning` reached shipped output on 5 of the 16 runs (4 old, 1 new).

### 2026-12-10 -- the extraction-pass leak is fixed by measurement; the item is not

On `fix/extraction-placement-handle-leak` (`docs/dev/diagnosis/extraction-placement-handle-leak.md`,
`evals/TUNING_LOG.md` entry `2026-12-10.2`).

- **Before** (`2026-12-10.1`, probe of one first-pass `analyze_extraction` call per fixture, the 28 sweep
  fixtures, two repeats): 27 of 56 replies rejected by the handle guard, all in `keyword_placement`. Reading
  the 28 rejected replies: the id was a parenthetical after a description the model had already written (29
  fields), the bullet's name (29), or evidence in reasoning (9).
- **Change:** prompt text only, in `_analyze_extraction_prompt`: the two fields are sentences the candidate
  reads, corpus ids are for machine id fields, point at a bullet by company, role title and its own words in
  quotes, one NOT OK / OK pair. `PROMPT_VERSION` `2026-12-10.2`. The shared `_NO_HANDLES_IN_PROSE_RULE` and
  the guard are unchanged.
- **After:** 1 of 56, the parenthetical kind, in `keyword_placement[].how`. The owner's landing rule (13 or
  fewer, no new rejection reason) is met. Probe spend $0.8728.
- **Not measured:** rubric scores under the new wording (no judge was run; unmeasured until the calibration
  run); the net cost (retries the before arm would have paid were not sent); why the model added ids (H1 to
  H3 not separated). 4 of 222 quoted bullet phrases in after-arm replies are not verbatim, and nothing
  downstream verifies a quoted phrase: `keyword_placement` is passed as JSON into the synthesis, clarify and
  generate prompts and shown in the UI, so a misquote can travel. Not measured further.
- **Corpus contexts only.** The new wording is sent only when the context has a `career_corpus`; a legacy
  (file-based) context gets the `2026-12-10.1` extraction prompt byte for byte (hash-pinned in
  `tests/test_handle_prompts.py`). Legacy contexts are unchanged by construction and were not measured; the
  leak cannot occur there, because no handles are shipped and the guard is inert.
- **Still open on this item, so this is not the whole item fixed:** (1) the original `b180` cover-letter
  carrier, never reproduced (the guard makes a handle in `cover_letter_content` a hard error); (2) `q1`-style
  handles in `clarify.reasoning` reaching shipped output (5 of 16 runs on 2026-12-10); (3) handle leaks in
  `recommend` rationales and the synthesis pass's `comparison.strengths`, seen in the 2026-11-01 sweep logs
  (`customer-support-entry`, `hr-entry`, `security-mid` `recommendations[0].rationale`;
  `carpenter-foreman-senior` `comparison.strengths[4]`) and once in item 202's A/B. Status stays `open`.

### 2026-12-11 -- closed by the owner's pick; the live leaks move to item 205 (`chore/board-picks-2026-12`)

The owner chose "Close + file narrow item (Recommended)" from `docs/dev/diagnosis/owner-options-2026-12.md`.

- **Measured gone** (`docs/dev/diagnosis/eval-calibration-run.md`): the extraction pass was rejected 0 times in 132 under
  `PROMPT_VERSION` `2026-12-10.2`; no cover letter of 132 carried a handle and every letter's date matched the run date.
- **Never reproduced:** the original `b180` cover-letter carrier. Nothing pins it, which is why this closes by
  `closure_exception` and not by `verified_by`.
- **Still live, now item 205:** `q1`-style handles in shipped `clarify.reasoning` (40 of 132 cells) and handles in
  `recommend` rationales (15 of 132 first replies rejected for it; one cell shipped them after its retry leaked too).
