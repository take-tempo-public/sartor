# Diagnosis — the extraction pass writes bullet ids into `keyword_placement` (item 140)

> **Status:** hypothesis only. Phase 1 of 3 (evidence and instrument). No model call was made for this
> file; the paid "before" probe has not run yet. Nothing below under `## Inferred` is proven.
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
  `analyze_extraction_retry` rows in `logs/llm_calls.jsonl` (2518 lines on 2026-12-10).

---

## Falsified

- **"The pairs were 0 of 4 because their guard was inert"** (the inference in
  `extraction-retry-rate.md` §Inferred). Dead: `_corpus_guard` is on for all four pair fixtures at
  `b3fef7de` and at HEAD (Observed). The 0 of 4 is unexplained; by a two-sided Fisher test against 13 of
  24 cells it is not significant at this size (hypergeometric, 0 of 4 drawn from 13 of 28: p = 0.10), so it
  may be chance.
- **"A fixed property of the fixture decides the leak."** Dead as a sole cause:
  `registered-nurse-lead` was rejected on 2026-11-01 and accepted twice on 2026-12-10 under the same
  `prompt_version` (Observed). Corpus size does not separate the sweep's rejected from accepted cells
  either: rejected 3/3/3/4 and accepted 3/3/3/2 at 4/8/12/15 bullets.
- **"An eval or probe at `b3fef7de` repeats the sweep's requests."** Dead: 15 of 27 extraction prompts
  differ (Observed). A "before" arm meant to match the sweep must run at `62e84e43`; `b3fef7de` is the
  version-`2026-10-17.2` code just before item 202.
- **Truncation.** Already ruled out by `extraction-retry-rate.md` (every reply `end_turn`, at most 1342
  of 8192 output tokens); nothing here reopens it.

---

## Inferred

Hypotheses, ranked by how well they fit what is observed. None is tested.

1. **H1: no locator except the id.** The schema asks WHERE to put a keyword. In corpus mode the request
   holds no résumé and no section headings, and the only thing that identifies a bullet on its own line
   is `id="b…"`; "company and role" means joining a parent attribute with a sibling element's text. The
   id is the cheapest precise answer to "where". Fits: every first leak is in `keyword_placement`, 9 of 12
   in `suggested_location`, the field that asks "where", and the one surviving retry leak used `e` ids
   (the experience's only locator) in that same field. Separate it with: a variant that gives each bullet
   (or each experience) a human locator in the schema's own words, or asks for `bullet_id` in a
   declared id field next to prose. If H1 holds, the rate drops sharply; if only H3 holds, a variant that
   gives the locator but keeps the negative clause should still leak.
   *Fix direction (one line): give the field a locator it can legally use, for example a separate id
   field plus a prose label.*
2. **H2: the field reads as data, not prose.** The extraction persona says "You output structured
   lists, not prose ... your output is data, not narrative", and the shared rule bans ids only in "prose
   fields" and allows them in "a JSON field that asks for an id"; `suggested_location` is in neither list
   and asks for a location, which a structured-data writer can read as an id-valued field. Fits the
   `suggested_location` 9 against `how` 3 split (`how` reads more like prose). Separate it from H1 with:
   naming `suggested_location` and `how` as prose in the rule (or the schema) without adding a locator;
   if the rate drops as much as an H1 variant does, H2 carries it.
   *Fix direction: say in the schema that both fields are read by a person and are prose.*
3. **H3: the negative clause primes the id.** "Never a bullet or experience id" sits inside the value the
   model copies the shape of, and the leak persisted after it was added. Separate it with: the same
   schema line with the negative clause removed and a positive instruction only; a rise or no change
   argues against H3.
   *Fix direction: state only what to write, not what not to.*
4. **H4: sampling variance on a near-threshold behaviour.** No temperature is sent, the same fixture
   flips between runs, and no fixture feature separates the outcomes. This is not a cause of the leak
   but it bounds every comparison: one call per fixture cannot attribute a change of a few calls.
   Separate it with: repeated calls per fixture (k of 3 or more) in each arm.
   *Fix direction: none; it sets the sample size of phases 2 and 3.*
5. **H5: item 202's profile lines raised the rate** (4 of 8 against 1 of 8). The extraction request
   differs between the two versions only in those lines (Observed), so the probe's before/after on the
   same 28 fixtures measures exactly this. No mechanism is proposed for why profile lines would matter.
   *Fix direction: none unless the probe shows a difference beyond H4's spread.*
6. **H6: item 196's keyword-list change moved the rate without a version bump.** The `<deterministic_analysis>`
   lines changed between the sweep's code and `b3fef7de` (Observed); the "missing keywords" list is what
   `keyword_placement` answers, so its contents could change how many placements, and so how many
   chances to leak, a reply has. Separate it with: a `62e84e43` arm against a `b3fef7de` arm, and leaks per
   placement item rather than per reply.
   *Fix direction: none for item 140; it would be a version-attribution gap to record.*

What would have to be SEEN: the raw first-pass replies (the probe keeps them), so the wording around each
leaked id shows whether the model used it as a locator ("Under b304"), as a citation ("as shown in b302"),
or otherwise; and the per-arm rates with enough repeats to exceed H4's spread.

---

## Falsification

Phase 2 (after the paid "before" data). The probe `probe140.py` sends one first-pass call per fixture,
validates it with the repo's own model and guard, and records accepted or rejected, the leak paths and
handles, tokens and cost, and the raw reply. Before any prompt change:

- **If the HEAD arm and the `b3fef7de` arm differ by more than the spread a repeated arm shows:** H5 is
  live and the item 202 change needs its own note.
- **If the raw replies show ids used as locators in `suggested_location`:** H1/H2 are live; the phase-2
  variants above separate them.
- **If the first-pass rejection rate on the 28 is near 0 at HEAD:** the sweep's rate does not reproduce
  and the hypotheses above are moot for the calibration budget; stop and report.

---

## The fix

_Not started. Phase 2 comes after the "before" data._

---

## Acceptance bar

_To be set in phase 2 from the measured "before" rate and its spread._
