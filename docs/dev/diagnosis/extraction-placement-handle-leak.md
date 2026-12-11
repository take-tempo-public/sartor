# Diagnosis — the extraction pass writes bullet ids into `keyword_placement` (item 140)

> **Status:** FIXED BY MEASUREMENT against the owner's landing rule: first-pass extraction replies
> rejected by the handle guard fell from 27 of 56 (`2026-12-10.1`) to 1 of 56 (`2026-12-10.2`), with no
> new rejection reason. The change applies to corpus contexts only; legacy contexts are byte-identical
> and were not measured. Which part of the wording did it is not known: H1, H2 and H3 were NOT separated.
> No judge or rubric score was run on the new wording.
> **Branch:** `fix/extraction-placement-handle-leak`

---

## Symptom

The first-pass `analyze_extraction` reply (Haiku) is rejected by the handle-leak guard about half the
time on golden-v1 cells, because a `keyword_placement` item names a corpus bullet by its id (`b304`)
instead of by company, role or a quote. Each rejection costs one retry. The prompt fix in
`2026-10-17.2` told the schema not to do this, and the leak persisted.

---

## Observed

Facts read from the repo, the local call log and the gitignored sweep logs on 2026-12-10. The request
text was rebuilt locally with a scratch script (session scratchpad, not committed) that calls the same
functions an assemble-mode eval run calls: `evals.runner._select_fixtures("golden-v1", name)`,
`runner._load_fixture(..., seed_mode=True, seed_path=<dir>/seed.json)`,
`evals.seed_import.seeded_session`, `runner._build_context_from_seed`, then
`analyzer._stable_user_prefix`, `analyzer._analyze_extraction_prompt`,
`analyzer._resolve_system_prompt("EXTRACTION_SYSTEM_PROMPT")` and `analyzer._corpus_guard`. No client
was built.

- **The sweep's rejection rate and reason** (prior record, re-read, not re-derived):
  `docs/dev/diagnosis/extraction-retry-rate.md` records 13 of 28 first-pass `analyze_extraction` replies
  `rejected_retried` on 2026-11-01, `prompt_version` `2026-10-17.2`, and for the 12 with a run log the
  reason is the handle-leak guard, first leak at `keyword_placement[].suggested_location` 9 times and
  `keyword_placement[].how` 3 times, every named handle `b`-prefixed.
- **The warning lines themselves**, extracted with
  `grep -o "internal id handle(s) [a-z0-9, ]* (first at [^)]*)" */runner.log` in
  `evals/results/calibration-2026-10/` (only `analyze_extraction` lines kept; the same grep also returns
  synthesis `comparison.strengths` and `recommend` rationale leaks, which are other calls):

  ```text
  accounting-entry--tax-firm               b304, b302               keyword_placement[1].suggested_location
  data-ml-mid--health-research             b304, b302               keyword_placement[3].suggested_location
  hr-entry--food-processing                b302                     keyword_placement[5].suggested_location
  hvac-technician-mid--residential-hvac    b303, b301, b305, b306   keyword_placement[0].how
  logistics-driving-senior--produce-hauler b301                     keyword_placement[1].suggested_location
  medical-assistant-lead--medical-group    b301, b308               keyword_placement[1].how
  mobile-entry--fitness-startup            b304, b302               keyword_placement[1].suggested_location
  product-mgmt-mid--commerce-enterprise    b302, b306               keyword_placement[1].suggested_location
  project-mgmt-senior--medical-center      b310                     keyword_placement[2].suggested_location
  registered-nurse-lead--childrens-hospital b302                    keyword_placement[6].suggested_location
  registered-nurse-lead (retry reply)      e101, e102, e103         keyword_placement[2].suggested_location
  sre-ops-lead--hospital-network           b307                     keyword_placement[4].suggested_location
  visual-design-senior--home-goods         b306, b310, b307         keyword_placement[0].how
  ```

  Example source line: `evals/results/calibration-2026-10/accounting-entry--tax-firm/runner.log:23`.
  The warning names only the first path, so a reply's other leak paths are not known.
- **The extraction schema as sent today** (`analyzer.py:2675-2681`, and line 104 of the rebuilt request
  for `accounting-entry--tax-firm`):

  ```text
  "keyword_placement": [
    {
      "keyword": "missing keyword (atomic)",
      "suggested_location": "Where in the résumé to add it: the section, or the company and role of the bullet area. Never a bullet or experience id",
      "how": "How to incorporate naturally without keyword-stuffing. Name a bullet by its company and role or a short quote, never by id"
    }
  ]
  ```

  This is the wording commit `692a392f` (2026-10-17, `2026-10-17.2`) introduced; before it the line was
  `"Where in the résumé to add it (section / bullet area)"` (`git show 692a392f -- analyzer.py`).
  `692a392f` is an ancestor of the sweep's code (`git merge-base --is-ancestor 692a392f 62e84e43`
  succeeds), so the sweep ran with this wording.
- **Everything else in the request that mentions ids or locators**, from the rebuilt request for
  `pair--accounting-entry-to-accounting-mid` (line numbers of that file; system prompt lines come from
  `analyzer.py:1340-1361` and `analyzer.py:1297-1302`):

  ```text
  6:  You output structured lists, not prose. You do NOT write candidate-positioning narrative, ...
  15: - Never write strategic prose, candidate comparisons, or positioning recommendations — your output is data, not narrative
  24: INTERNAL IDS — NEVER IN PROSE. Values like e7, t4, b12, s44, or a bare numeric id are machine handles. Write one ONLY in a JSON field that asks for an id (bullet_ids, experience_id, selected_bullets, summary_item_id, ...). In every prose field — analysis, rationale, notes, questions, résumé text, cover letter — never write one. Name the company and role, or quote the bullet's own words, instead.
  25:   NOT OK: "Earlier, at b12, I led the migration."  /  "e7 bullet b14 shows streaming depth."
  26:   OK: "Earlier, at Northwind Freight, I led the migration."  /  "The Calder Analytics streaming-pipeline bullet shows depth."
  53: <career_corpus iteration="0">
  54:   <experience id="e101" company="Northfield Group" dates="2025-09 → present">
  55:     <eligible_title id="t201" official="true">Staff Accountant</eligible_title>
  56:     <bullet id="b301" tags="" has_outcome="true">...</bullet>
  61: </career_corpus>
  ```

  The block is emitted by `analyzer._corpus_block` (`analyzer.py:1874-1912`): a bullet's only attribute
  that identifies it is `id="b…"`; the company is an attribute of the parent `<experience>`, and the role
  is the text of a sibling `<eligible_title id="t…">`.
- **What the request does NOT contain.** Neither rebuilt request has a `<resume` block
  (`grep -c "<resume"` returns 0 for both files): in corpus mode `_stable_user_prefix` emits
  `<career_corpus>` in place of `<resume>` (`analyzer.py:1635-1782`). No text outside the block itself
  names or explains `career_corpus`, its sections, or what `e`/`t`/`b` ids are; the schema's
  "Where in the résumé ... the section" has no résumé and no section heading in the request to point at.
- **The extraction request is identical in instruction text across the two versions.**
  `git diff b3fef7de HEAD -- analyzer.py` changes `PROMPT_VERSION`, the `<candidate_profile>` lines and the
  rejection helpers, not `_analyze_extraction_prompt` or `EXTRACTION_SYSTEM_PROMPT`. The rebuilt request
  for `accounting-entry--tax-firm` at `b3fef7de` versus HEAD differs only in the profile lines:

  ```text
  69,70c69,72
  < Certifications: Bookkeeping Certificate
  < Education: State University
  ---
  > Certifications:
  > - Bookkeeping Certificate — Accounting Training Council, 2025
  > Education:
  > - B.S. — Accounting, State University (2025)
  ```

- **`b3fef7de` does not reproduce the sweep's request, although both say `2026-10-17.2`.** Character
  counts of the rebuilt request, compared with each sweep cell's `runner.log` line
  `LLM call starting — call=analyze_extraction cached_prefix=N chars, prompt=M chars` (e.g.
  `evals/results/calibration-2026-10/accounting-entry--tax-firm/runner.log:19`, `cached_prefix=2590 chars, prompt=2194 chars`):
  at `b3fef7de` the prefix matches on all 27 cells that have a run log and the extraction prompt differs on
  15 of 27 (by 5 to 25 characters); at `62e84e43` (the parent of item 196's `51464e57`) both match on all
  27. The difference is the `<deterministic_analysis>` keyword lines, e.g. `registered-nurse-lead`:

  ```text
  < Keyword match score: 0.26          (62e84e43)
  > Keyword match score: 0.21          (b3fef7de)
  ```

  with `registered` and `support` dropping out of the matched list. Only character counts were compared
  with the sweep, not bytes. The rebuilt request is deterministic across processes (three runs with
  random hash seeds and two with `PYTHONHASHSEED=0` gave identical prompt sizes for six fixtures).
- **The guard is on for every one of the 28, pairs included.** Rebuilt at both `b3fef7de` and HEAD,
  `_corpus_guard` returns a guard for all 28 fixtures (it returns `None` only when no handle was shipped,
  `analyzer.py:537-538`), with 6 to 21 prefixed handles shipped. Corpus sizes across the 28: 1 to 3
  experiences, 4 to 15 bullets. The four pairs, from the scratch script's output at `b3fef7de`:

  ```text
  pair--accounting-entry-to-accounting-mid: experiences=1 titles=1 bullets=4 guard=on prefixed_handles=6
  pair--admin-assistant-mid-to-admin-assistant-senior: experiences=2 titles=2 bullets=8 guard=on prefixed_handles=12
  pair--mobile-lead-to-ux-design-lead: experiences=3 titles=3 bullets=15 guard=on prefixed_handles=21
  pair--web-backend-mid-to-data-ml-mid: experiences=2 titles=2 bullets=8 guard=on prefixed_handles=12
  ```
- **The same fixture at the same version can go either way.** `logs/llm_calls.jsonl` lines 2424 and
  2487 (2026-12-10, `2026-10-17.2`, `eval:registered-nurse-lead--childrens-hospital`) are
  `accepted_first_try`; the same fixture at the same version was rejected in the 2026-11-01 sweep (table
  above). Lines 2439 and 2502 (same fixture, `2026-12-10.1`) are both `rejected_retried`.
- **Item 202's A/B counts, re-read from the call log** (rows dated 2026-12-10, first pass): `2026-10-17.2`
  7 `accepted_first_try`, 1 `rejected_retried`; `2026-12-10.1` 4 and 4. The four `2026-12-10.1`
  rejections are lines 2317, 2439, 2455, 2502 (two fixtures, twice each).
- **Request settings.** Every extraction row's `request_settings` is
  `{'model': 'claude-haiku-4-5-20251001', 'max_tokens': 8192}` (e.g. `logs/llm_calls.jsonl:2272`): no
  `temperature` is sent, so the API default applies.
- **Size and price of one call.** First-pass extraction rows since 2026-11-01: `2026-10-17.2` n=36, input
  tokens 1984 / 2445 / 2658 (min / median / max), output 702 / 891.5 / 1342; `2026-12-10.1` n=8, input
  2268 / 2559 / 2683, output 657 / 984 / 1317; cache read and write 0 on every row. Haiku pricing in
  `hardening.py:471-476`: $1.00 in, $5.00 out per million.
- **No row yet carries item 203's `rejection` field**: 0 of the 235 `analyze_extraction` and
  `analyze_extraction_retry` rows in `logs/llm_calls.jsonl` (2518 lines on 2026-12-10), before the
  probe ran.

### The "before" probe (paid, 2026-12-10, run by the orchestrator)

The probe sent one first-pass extraction call per fixture over the 28 sweep fixtures, twice, on the
checkout at `1a7df8d5` (`prompt_version` `2026-12-10.1`). The run directories (`before_head_a`,
`before_head_b`, `before_head_r1`) were in the session scratchpad and are not kept; the figures below are
the record. Their call-log rows carry `username` `probe140:<label>:<fixture>` and `parse_outcome`
`refused` for a rejection (one attempt allowed, no retry). Read from each run's `summary.json`:

```text
before_head_a   head 1a7df8d5  2026-12-10.1  28 done  15 rejected  kinds {handle_leak: 15}
                first leak: keyword_placement[].suggested_location 8, keyword_placement[].how 7
                handle prefix: b 15                                             $0.2033
before_head_b   head 1a7df8d5  2026-12-10.1  28 done  12 rejected  kinds {handle_leak: 12}
                first leak: keyword_placement[].suggested_location 2, keyword_placement[].how 10
                handle prefix: b 12, e 1                                        $0.1965
before_head_r1  head 1a7df8d5  2026-12-10.1   1 done   1 rejected  (accounting-entry--tax-firm)  $0.0073
```

- **Rate:** 27 of 56 (48%) on the two full runs. Rejected in both runs 7 fixtures, only in a 8, only in
  b 5. Three of the four pairs were rejected at least once. Every rejection is `handle_leak`, and every
  leak path in all 28 rejected replies is inside `keyword_placement` (no other field, no schema failure).
- **How the ids are used.** Every leaked field in the 28 rejected replies (`results.jsonl` leak paths,
  then the field's text read from the raw reply) was read and sorted by hand into three classes. A field
  counts once, by its main use.

  | use of the id | run a | run b | r1 | total |
  |---|---|---|---|---|
  | parenthetical after a description the model already wrote ("the expense-report bullet (b304)") | 16 | 12 | 1 | 29 |
  | the id IS the bullet's name ("bullet b304", "Expand b302", "the existing b302 bullet") | 13 | 14 | 2 | 29 |
  | cited as evidence inside reasoning ("e.g., b306", "health checks (b307)") | 8 | 1 | 0 | 9 |
  | leaked fields | 37 | 27 | 3 | 67 |

  In almost every field the model also wrote the company, the role or a description or quote of the
  bullet, so the id was an addition, not the only locator it had. Verbatim phrases (fixture, field):

  ```text
  admin-assistant-mid (a, [2].suggested_location): "Elmstead Partners — Administrative Assistant; strengthen the existing expense-report bullet (b304)"
  construction-pm-lead (a, [4].suggested_location): "Juniper Row Construction Manager bullet b304 or add as a standalone bullet if gap exists."
  hvac-technician-mid (a, [1].how): "Expand b302 at Evergreen to explicitly state 'heat pump service' ..."
  pair--web-backend-mid-to-data-ml-mid (a, [3].how): "... describe query tuning (b302, b308) as selecting and optimizing key data signals."
  visual-design-senior (a, [2].how): "Rename or extend the client revisions bullet (b307) to explicitly invoke 'brand standards' ..."
  hr-entry (b, [7].how): "In b302 bullet, expand 'compliance reporting' mention to include 'HR records audit' ..."
  sales-entry (b, [3].how): "... ensure b304 uses the exact phrase 'territory planning' verbatim ..."
  visual-design-senior (b, [1].how): "Current e102 bullet b306 mentions 'packaging mockups paired with motion graphics' ..."
  accounting-entry (r1, [5].suggested_location): "Northfield Group experience, specifically bullet b304."
  ```

- **The `how` field points at specific bullets as often as `suggested_location` does** (`how` was the
  first leak in 17 of 27, `suggested_location` in 10), because its advice is to rewrite a particular
  bullet. Both fields already hold sentences in every reply read; none tried to put a bare id as the
  whole value.

### The "after" probe (paid, 2026-12-10, run by the orchestrator)

The same probe, fixtures and repeat count, on the edited tree (`2026-12-10.2`, uncommitted on
`1a7df8d5`). The run directories (`after_c1_a`, `after_c1_b`) were in the session scratchpad and are not
kept. From each run's `summary.json`:

```text
after_c1_a   2026-12-10.2  28 done  0 rejected                                   in 71,410  out 32,330  $0.2331
after_c1_b   2026-12-10.2  28 done  1 rejected  kinds {handle_leak: 1}            in 71,410  out 32,241  $0.2326
             first leak keyword_placement[].how, prefix b (hardware-embedded-lead--robotics-startup)
before (a/b) 2026-12-10.1  28 done  15 / 12 rejected                              in 66,118  out 27,439 / 26,076  $0.2033 / $0.1965
```

- **Rate:** 1 of 56 after, against 27 of 56 before. Both after rows carry only `2026-12-10.2`
  (`row_prompt_versions`).
- **The one remaining leak** (after_c1_b, `hardware-embedded-lead`, `[1].how`), verbatim:
  `Change 'Leads validation test plans' (current b301 language) to ...`: the parenthetical class, next to
  a correct quote.
- **What the placements look like now** (verbatim, from the raw replies):

  ```text
  sre-ops-lead (after_c1_a, [2].suggested_location): "Skills section or Bluebird Family Services, Infrastructure Manager: the bullet 'Writes post-incident reviews from Splunk log searches'"
  accounting-entry (after_c1_a, [1].suggested_location): "Northfield Group, Staff Accountant: the bullet 'Prepares draft financial statements from posted journal entries and supporting schedules for review by a colleague.'"
  sales-entry (after_c1_b, [0].suggested_location): "Brightwater Labs, Sales Development Representative: the bullet 'Qualifies incoming leads in Salesforce against agreed criteria' or a new bullet if Sales Navigator use is not yet named."
  ```

- **Are the quoted bullet words the bullet's own?** A scratch script took every quoted phrase of 8 or more
  characters in `suggested_location` across all 56 after-arm replies (222 phrases) and searched for it in
  that fixture's corpus bullets, ignoring case, spacing and trailing punctuation: **214 of 222 are
  verbatim substrings of a bullet**, 3 are JD phrases or credential names (`field experience`,
  `Registered Nurse Licence`, `a portfolio of shipped work`), 1 is a section name (`Projects`), and **4
  are presented as a bullet's words but are not verbatim**: a dropped comma (`Took part in design reviews
  using MATLAB models`), a tense change (`Tracks feature launches in Tableau` for "Tracked ..."), and two
  that merge or reword a bullet (`logistics-driving-senior` "Keeps delivery paperwork accurate and get
  customer signoff at each stop"; `registered-nurse-lead` "Serves as charge nurse for assigned shifts,
  setting assignments and responding to changes in patient acuity", whose closest bullet reads "Served as
  charge nurse for assigned shifts and ran bedside handoff ..."). Quotes inside `how` were not scored:
  most are proposed rewrites, not locators.
- **Output grew.** Output tokens per 28 calls rose from 27,439 / 26,076 to 32,330 / 32,241 (about +21%):
  the replies now quote bullets. Input rose from 66,118 to 71,410 (+8%).

---

## Falsified

- **"The pairs do not leak"** and **"the pairs were 0 of 4 because their guard was inert"** (the
  inference in `extraction-retry-rate.md` §Inferred). Both dead: `_corpus_guard` is on for all four pair
  fixtures at `b3fef7de` and at HEAD, and three of the four pairs were rejected at least once in the
  before probe (Observed). The sweep's 0 of 4 was chance at that size (p = 0.10).
- **"A fixed property of the fixture decides the leak."** Dead as a sole cause:
  `registered-nurse-lead` flipped between runs at one version, and in the before probe only 7 fixtures
  were rejected in both runs while 13 were rejected in one (Observed). Corpus size does not separate the
  sweep's rejected from accepted cells either: rejected 3/3/3/4 and accepted 3/3/3/2 at 4/8/12/15 bullets.
- **"An eval or probe at `b3fef7de` repeats the sweep's requests."** Dead: 15 of 27 extraction prompts
  differ (Observed). A "before" arm meant to match the sweep must run at `62e84e43`.
- **"The id is the only locator the model can produce"** (the strong form of H1). Dead: in nearly every
  leaked field the model also wrote the company, the role, a description or a quote of the bullet, and 29
  of 67 leaked fields add the id in parentheses after such a description (Observed). The model can name a
  bullet without the id; it adds the id anyway.
- **"The leak is a different failure some of the time."** Not seen: all 27 rejections are `handle_leak`
  inside `keyword_placement`, none a schema or JSON failure (Observed).
- **Truncation.** Already ruled out by `extraction-retry-rate.md`; nothing here reopens it.

---

## Inferred

Hypotheses, ranked by how well they fit the wording now observed. None is tested, and **H1, H2 and H3 were
not separated**: the phase-2 candidate addresses all three at once, on purpose, because the owner's bar
is the rate, not the attribution.

1. **H1 (weak form): the id is the most precise way to point at a bullet, and the model wants
   precision.** It pairs the id with a description (29 fields) or uses it as the bullet's name (29), and
   both are what a writer does when it thinks the reader can look the id up. The `how` field leaks as
   often as `suggested_location` because its advice is "rewrite THIS bullet". Fix direction: give a
   precise locator that is not the id (company, role title and the bullet's own words in quotes).
2. **H2: nothing tells the model the reader cannot see ids.** The persona says the output is "data, not
   narrative", the shared rule allows ids in "a JSON field that asks for an id", and the request never
   says who reads `keyword_placement`. The parenthetical class reads as a cross-reference for a machine
   or an editor. Fix direction: say the two fields are sentences the candidate reads and that the id
   attributes are for machine fields, which this output does not have.
3. **H3: the negative clause primes the id.** Still possible; the wording observed neither supports nor
   argues against it. Fix direction: replace the negative-only schema clause with a positive recipe.
4. **H4: sampling variance.** Confirmed as a bound, not a cause: 13 of 20 fixtures that were ever
   rejected were rejected in only one of two runs. Every arm needs the same fixtures and the same number
   of repeats (2 x 28) to compare.
5. **H5 / H6: items 202 and 196 raised the rate.** Not tested and not falsified. The older-version arm was
   not run: 13 of 28 in the 2026-11-01 sweep against 27 of 56 now shows no sign of a rise, but the sweep
   ran different code (item 196's keyword lines, item 202's profile lines), so this is not a controlled
   comparison.

---

## Falsification

The candidate (`2026-12-10.2`, below) is judged by the acceptance bar, on the same 28 fixtures with the
same two repeats, by the same probe. If the bar is not met, the candidate is reverted and nothing about
H1 to H3 is learned beyond "this wording did not help".

---

## The fix

The change, which met the acceptance bar (outcome below), prompt text only (`analyzer._analyze_extraction_prompt`; no field added or renamed, no system
prompt changed, the shared `_NO_HANDLES_IN_PROSE_RULE` and the guard untouched), `PROMPT_VERSION`
`2026-12-10.1` to `2026-12-10.2`:

- one paragraph before the schema: `suggested_location` and `how` are sentences the candidate reads; the
  `<career_corpus>` id attributes are for machine id fields, this output has none, so no id even in
  parentheses after a description; to point at one bullet, give the company, the role title and three to
  six of the bullet's own words in quotes; one NOT OK / OK pair covering the parenthetical and the
  id-as-name classes;
- the two schema lines say "Sentence: ..." and give the locator recipe; the negative-only
  "Never a bullet or experience id" / "never by id" clauses are gone.

About 680 more characters per extraction call: about 190 input tokens per call, measured (+8%:
(71,410 - 66,118) / 28 from the probe totals), about $0.0002 at Haiku rates.

**Corpus contexts only.** The paragraph and the new field lines are sent only when the context has a
truthy `career_corpus`, the same test `_stable_user_prefix` uses to emit `<career_corpus>`. A legacy
(file-based) context gets the `2026-12-10.1` extraction prompt byte for byte. Evidence: for three golden
fixtures built in legacy mode, the extraction prompt's sha256 on this tree equals the one built from
`feat/call-log-rejection-reason` (`00bf2a8f…` before the mode split, `51a5a878…` now and pre-branch, for
`accounting-entry--tax-firm`; same for `sre-ops-lead--hospital-network` and
`pair--mobile-lead-to-ux-design-lead`); and the probe's `request_sha256` (system, prefix and user prompt)
for all 28 fixtures in corpus mode equals the after arm's (28 of 28, a dry run against `after_c1_a`).
`tests/test_handle_prompts.py` pins both hashes for a minimal context. Legacy contexts are unchanged by
construction and were not measured; the leak cannot occur there, because no handles are shipped and the
guard is inert (`_handle_guard` returns `None`, `analyzer.py:537-538`).

**Risk from quotes.** Nothing downstream verifies a quoted phrase. `keyword_placement` is passed as JSON
into the synthesis, clarify and generate prompts and shown in the UI, so a misquote (4 of 222 in the after
arm) can travel. Not measured further.

**Where the text goes next.** `keyword_placement` is dumped as JSON into the synthesis prompt
(`analyzer.py` `_analyze_synthesis_prompt`, "Keyword placement suggestions"), the clarify prompt
(`clarify`, "Keyword placements suggested") and the generate prompt (`_build_generate_prompt`, "Missing
keywords"). The change asks for quoted words of the candidate's own bullets in place of ids, so those
prompts receive bullet text the corpus block already shows them, and no id the wording itself introduces:
the only ids in the new text are the example handles `e7`, `t4`, `b12` in the instruction paragraph,
which no golden-v1 corpus ships (its handles start at `e101`, `t201`, `b301`) and which the existing
shared rule already uses.

---

## Acceptance bar

Owner-approved landing rule. The change lands only if BOTH hold:

1. **Rate:** rejected first replies fall to half or fewer of the before count, on the same 28 fixtures
   with the same number of repeats (two). Before: 27 of 56, so after must be **13 or fewer of 56**.
2. **No new rejection reason:** every rejection in the after arm is `handle_leak` inside
   `keyword_placement`. Any other rejection (a schema or JSON failure, a leak in a field other than
   `keyword_placement`) counts as new and fails the bar.

Otherwise the code change is reverted and the branch lands as the dossier and the item update only.

**Outcome (2026-12-10): met.** After: 1 of 56 (0 and 1), against a limit of 13. The one rejection is
`handle_leak` in `keyword_placement[].how`, a reason already in the before set, so no new reason. Probe
spend for the branch $0.8728 by the run summaries (cap $2).

**Not measured:** the net cost (the before arm would also have paid for 12 to 15 retries the probe did not
send, so the extra ~$0.033 per 28 first-pass calls is offset by an unmeasured amount); any judge or rubric
score under the new wording (unmeasured until the calibration run); the effect of `how` now proposing
rewritten bullet text more often (it did so before too; grounding of that text was not checked).
