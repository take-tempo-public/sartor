# Run brief — d1-correctness: run D1 of the alpha-readiness program, product correctness

> **Purpose:** the brief for run `d1-correctness`: the product-correctness fixes the program lists as run D1, plus
> item 257. One run branch, one pull request, a close-out unit.
> **Audience:** `dev` — the units that run it, and the owner, who reads it after.
> **Authoritative for:** nothing. The run's approved plan holds the owner's answers, what the approval covers, the
> method and the stop rules. Each unit reads that plan, then its own section here. Each unit's log is its own entry
> file, `docs/dev/diagnosis/run-d1-correctness/<unit>.md` (`python scripts/run_queue.py entry <unit>`). Units never
> edit this brief.

Run id `d1-correctness`, branch `chore/run-d1-correctness`. Written by session `64a1da14` on 2026-12-27, at the
sitting. The method is [`../unattended-runs.md`](../unattended-runs.md), second method.

## Where every decision comes from

- **This sitting, 2026-12-27** (question dialogs): scope "Run D1 whole (Recommended)", which is D1 as the program
  lists it plus item 257, run ahead of run C; loop start "I merge the brief; you start the loop (Recommended)";
  unit model "Opus (Recommended)".
- **The design of each fix** was picked by the owner on 2026-12-18 and is quoted in
  [`alpha-readiness-program-2026-12-17.md`](alpha-readiness-program-2026-12-17.md) ("The owner's picks" and
  "Round 2 picks"). Each unit's section below quotes its pick.
- **Carried from earlier sittings:** the owner merges the run's pull request (`a1-merge` "Keep it: I merge each
  morning"); memory stop "Wait and retry once (Recommended)" (2026-12-27).
- **Spend** was not offered at the sitting. No paid call.

## Limits for every unit of this run

- **No paid call. No prompt template or `PROMPT_VERSION` change.** `skills240` and `intro69` change what the
  context holds, not a template. A unit that finds it needs a template edit parks.
- **No schema migration.** No new column, no Alembic revision. A unit that needs one parks.
- No golden cell, rubric or eval change. Nothing from part 1 of the handoff `docs/dev/handoffs/run-item5-fix.md`
  (items 105, 41 and 194, the tiers). Item 107 is run D2's.
- No tag, release workflow, version bump or Dependabot merge. No edit to the plan gate or a guard. `git stash`
  entry `4bd59e24` is not touched.
- Records are not rewritten; a correction goes in `docs/dev/record-errata.md`.
- **Re-check the item's evidence first.** Every item here was read from code weeks or months ago, and its line
  numbers have moved. A finding that no longer holds is recorded in the entry and on the item, and is not fixed.
- A test is red first, its failure line quoted in the entry, before the edit it covers. A new browser test is
  looped as a whole file, at least 20 runs, before the gate.
- Before the first edit, the entry lists the consumers of what the unit changes (C-10), whether or not the file is
  on the gated-surface list (`scripts/enforcement/blast_radius.py`). A gated file also needs its dossier at
  `docs/dev/blast-radius/run-d1-correctness.md`, as the guard's message says.
- A new Flask route follows the `_safe_username` / `secure_filename` / `_within` pattern.
- `done` needs `python -m scripts.gate --fast`; the full gate is the close-out's. The entry is committed before
  the gate.
- A hook refusal stops the unit, except a way through named in the refusal's own message. Two failed attempts park
  it. A gate stopped for low memory: wait 10 minutes, confirm nothing of the run's is running, retry once, then
  park. Free memory is recorded at every gate start.
- **The board is at its ceiling (open 10 of 10).** A unit that finds something new does not file an item: it
  writes the finding in its entry and on its card, and `closeout` carries it in the handoff. A unit closes its own
  item only when its tests pass, citing them (`verified_by`); an item with work left stays as it is, with a dated
  update.
- A unit that parks commits only its entry and leaves the tree clean. Only `closeout` writes the CHANGELOG, runs
  the wiki pass, pushes, opens the pull request and waits for green. **Never a merge.**

## Units

Every unit is independent of the others: a park holds nothing back.

### skills240 — pending and retired skills no longer reach the prompt

Item 240 ([`../work/items/0240-pending-and-retired-skills-reach-the-prompt.md`](../work/items/0240-pending-and-retired-skills-reach-the-prompt.md)).
The owner's pick `a1-skills`: "File and fix in run D".

- The `Skill` query in `db/build_context.py` has no lifecycle filter; the experiences and education queries beside
  it have one. `Skill` carries `is_active` and `is_pending_review`.
- Red first: a test that seeds an accepted, a pending and a retired skill and reads the built context.
- Consumers before the edit: every reader of the context's skills, `hardening.assemble_source_union`, and the
  Skills tab's own filter. Say in the entry whether the grounding source union narrows, and whether that is right.
- Close item 240 when the test passes.

### intro69 — a pending intro no longer reaches the draft prompt

Item 69 ([`../work/items/0069-active-intros-by-experience-same-pending-leak-class.md`](../work/items/0069-active-intros-by-experience-same-pending-leak-class.md)).
Listed under "Fix before the alpha".

- `_active_intros_by_experience` in `blueprints/applications.py` filters on `is_active` only, so an intro kept
  but not yet reviewed for another application is sent as "existing intros". `db/build_context.py`'s
  `_experience_summary_groups` already excludes pending rows; mirror it.
- Red first: a pending intro of another application is absent from the targets' `existing_intros`; a reviewed
  one is still present.
- Decide and state in the entry whether a pending intro of **this** application should stay. If the code has no
  per-application record to tell them apart, exclude every pending row, which is the narrower setting.
- Close item 69 when the test passes.

### summary59 — the role Summary box saves a role-intro variant

Item 59 ([`../work/items/0059-role-card-two-summary-editors.md`](../work/items/0059-role-card-two-summary-editors.md)).
The owner's pick `a1-59`: "Make the box save as a variant". The program doc: "Run D keeps the Summary box and
makes it write a role-intro variant".

- **Answer the item's three open questions first, by running code, and write the answers in the entry:** what an
  edit of the box does to the backing `ExperienceSummaryItem` today; which of the two the generation pipeline
  reads; whether Alembic 0008's backfill is still the only writer of the legacy column.
- Then make a save of the box write a role-intro variant, so the résumé reads what the user typed. Say in the
  entry what happens to `Experience.summary` afterwards, and why.
- Red first: a route test that saves the box and reads the variant; a browser test only if the page's own call
  changes.
- **Park** if this needs a schema change, or if any path would drop text already stored in the legacy field. The
  harm that prevents: a user's summary lost.
- Close item 59 when the tests pass.

### lock68 — the step 5 lock says why, from the server

Item 68 ([`../work/items/0068-step5-lock-reason-names-compose-only.md`](../work/items/0068-step5-lock-reason-names-compose-only.md)).
The owner's pick `a1-68`: "Reason code from the server". The program doc: "A payload change: consumers enumerated
first (C-10), run D".

- `hardening.frozen_composition_doc` returns `None` for two user-visible causes; the client holds one boolean.
  Add a reason code beside the boolean in what `/api/applications/<id>` and the `/composition` POST answer, and
  have `_wizardLockReason(5)` name the right recovery for each: Compose, or the Career Corpus tab and a new
  analyze.
- **The consumer list comes first**, grep-complete, in the entry and in the dossier if a gated file is touched:
  every reader of both answers in `static/app.js`, the tests, `ui_pages/`, the OpenAPI surface and the docs. The
  field is added; nothing existing is renamed or removed.
- Red first: a route test per cause, and a browser test that the lock's text matches the cause.
- **Park** if the list shows a consumer the unit cannot check, or if the reason cannot be had without changing
  `frozen_composition_doc`'s return for its existing callers. The harm that prevents: a consumer broken unseen.
- Close item 68 when the tests pass.

### gpa91 — the education score renders in all four personas

Item 91 ([`../work/items/0091-spacious-omits-education-score.md`](../work/items/0091-spacious-omits-education-score.md)).
The owner's pick `a1-91`: "Show it in all four".

- Only `personas/bundled/classic.html` renders `education[].score`. Add it to the other three bundled personas,
  each in its own layout's manner.
- Check the `.docx` path too (`generator.py`) and say in the entry whether the download already shows the score;
  the download and the preview must agree. If the `.docx` path lacks it and the fix is more than a few lines,
  record it and leave it.
- Red first: a render test per persona with a score present, and one with it absent (no empty label).
- Close item 91 when the tests pass.

### repair201 — stale profile rows repaired once at start-up

Item 201 ([`../work/items/0201-repair-profile-rows-stale-before-item-130.md`](../work/items/0201-repair-profile-rows-stale-before-item-130.md)).
The owner's pick `a1-201`: "Repair once at start-up". Read
[`profile-edits-reach-ai.md`](profile-edits-reach-ai.md) first.

- At start-up, once, copy the six Settings-owned fields from each profile's config to its candidate row, with the
  copy a Settings save already makes (`web_infra/provisioning.py:sync_candidate_profile`). Reuse it; do not
  restate it.
- "Once" needs a marker that is not a schema change (a file in the data folder, or what the code already has for
  one-time steps). The entry says which and why. A row with no config file is left alone.
- **This is eager work at start-up, so the site carries its reason and a measurement** (the time it adds with a
  handful of profiles), and it must not run per request.
- A failure of the repair must not stop the app from starting; it is logged.
- Red first: a stale row is repaired at start-up; a second start does not write again; a row without a config is
  untouched; a failing copy does not stop start-up.
- **Park** if it needs a migration, or if it cannot be told which side is newer in a way that could overwrite a
  newer row with an older config. Since item 130 every Settings save copies to the row, so the config is never
  older; say in the entry whether that holds for every writer of the row.
- Close item 201 when the tests pass.

### edu236 — a school seeded from Settings is not offered again

Item 236 ([`../work/items/0236-education-import-review-findings.md`](../work/items/0236-education-import-review-findings.md)),
finding 1. The owner's pick `a1-236`: "Containment match".

- In `_insert_pending_education`: also skip an entry whose institution appears, case ignored, inside the
  institution of an existing row whose `notes` mark it as the seeded summary. No extra query per entry.
- The pinned test is `tests/test_education_review_findings.py::test_seeded_summary_school_is_not_offered_again`
  (`xfail(strict=True)`): the marker comes off and it passes. Add the risk the item names as a test: a short name
  contained in an unrelated, non-seeded row is still offered.
- Close item 236 when the tests pass.

### page228 — the handle a new run leaves set, and the profile browser tests' gaps

Items 228 ([`../work/items/0228-profile-page-state-and-browser-test-gaps.md`](../work/items/0228-profile-page-state-and-browser-test-gaps.md))
and 64, which the owner accepted as a limit.

- **Trace first:** `startNewTailoring` clears `lastContextPath` and not `_composeApplicationId`. Show, with a
  browser test, whether a new run can act on the previous application. If it can, clear the handle and keep the
  test. If it cannot, keep the test as the proof and say so on the item.
- Then the three test gaps the item lists: two clicks on create; a real analysis followed by a profile switch;
  the wait that an earlier selection can meet early.
- Item 64 is not reopened: add a dated line there only if the trace answers its question.
- Close item 228 when all four are done; otherwise update it with what is left.

### copy — the busy banner's wording, the Edit drawer's help, three stale statements

- **Item 63**, the owner's pick `a1-63`: "Advisory wording". The banner blocks nothing, so its text stops reading
  as blocking, and the unused `body.cb-busy` class toggle goes. Count the `_setBusy` call sites again; the item's
  two counts disagree. Check every changed string against the live labels the user docs quote. Close item 63.
- **Item 241.** Add an `editDrawer` entry to `_HELP_REGISTRY`, after checking that `#editDrawer` has the header
  `_initHelp` looks for. Item 138's four browser tests are the pattern; red first. The help text describes only
  what the drawer does, in the house voice (`docs/dev/doc-style-guide.md`), and the handoff lists it for the
  owner to confirm. Close item 241.
- **Item 177, points 8, 10 and 13.** Point 10: the comment in `static/app.js` that calls tab-level help "a later
  branch" is corrected to the owner's pick `a2-tabhelp`, "Description, guide links and assistant button", which
  is run F's work. Point 13: the false reason is corrected where it is stated, through
  `docs/dev/record-errata.md` if the file is a record. Point 8: the five places are history records of a scrub,
  and whether they break the owner's rule is the owner's call; **change nothing**, list them again at this tip,
  and say so on the item. Item 177 stays open.

### profiles — profile-delete leftovers and messages, and sample names in another letter case

The program's handoff lines 37 and 38 (`docs/dev/handoffs/run-loop-2026-12-18.md`, part 1), both "Fix before the
alpha" in round 2. Their history is on item 133 (closed) and in
[`../handoffs/next-run-handoff.md`](../handoffs/next-run-handoff.md).

- **Line 37**, quoted: "an empty leftover folder or a same-named file does not refuse a name (the stricter reading
  is a one-line change); nothing in the product removes leftovers; the busy-database delete's message names an
  open file, and the lock is held about six seconds." Three parts, each red first:
  1. a leftover folder or same-named file refuses the name, with a message that says what is in the way;
  2. the busy-database delete answers with a message a user can act on, and the entry says, from a reproduction,
     whether any data is lost (the owner's earlier pick: "Reproduce first, fix if data is lost");
  3. "nothing removes leftovers" is not built here: it is a new feature. Record it for the owner.
- **Line 38**, quoted: "Profiles already under `Example` or `Bundled` in another letter case are not flagged or
  migrated." Creation already refuses these names. Make an existing one visible: flag it where profiles are
  listed, with a test. **No rename and no move of anyone's data**; the rename tool is run D2's.
- Every route touched keeps the containment pattern. **Park** a part that would delete or move a user's files.

### tests — one missing test, one import check, one guide

- **Item 74**, the owner's note: "follow the recommended text", so the roster-wide reload is accepted and the
  missing test is added. Read the item for which test it names; if it names none, add the one that pins what the
  owner accepted: each of the seven triggers makes one roster request, and not more. Then close item 74.
- **Item 90's import check.** `evals/seed_import.py` passes `institution` through unvalidated. Refuse, with a
  message naming the entry, a seed whose education entry has no institution, and the same for a work entry with
  no name, at import. The emitter's grammar is not changed: `_split_h3_header` is load-bearing. Item 90 stays
  open for the grammar, with a dated update.
- **Item 16**, the owner's pick `a2-16`: "Keep as bring-your-own, with the message and the guide". `--suite
  real` with no usable fixture ends with a message that says what a fixture needs and where the guide is, and
  spends nothing. The guide is written with the `doc-writing` skill's order (`skills/doc-writing/`), and says
  that the folder is ignored by git and that real fixtures hold personal data and stay local. No fixture is
  committed. Close item 16 when the message's test passes.

### annot257 — Reload on the Annotate tab

Item 257 ([`../work/items/0257-reload-does-not-discard-a-restored-draft.md`](../work/items/0257-reload-does-not-discard-a-restored-draft.md)).

- The page tells the user to "Reload to discard" a restored draft, and Reload only refreshes the list. Give the
  restore message a control that discards the stored draft and loads the saved file; the Reload button keeps its
  meaning.
- Red first, in a browser: restore a draft, discard it, see the saved labels; reload the page and see no draft.
  Loop the file whole, at least 20 runs.
- `fix5`'s tests in `tests/ux/regression/test_20261226_grounding_score_persistence.py` still pass.
- Close item 257.

### closeout — the handoff, the full gate, the pull request

CHANGELOG, wiki pass, run record, handoff, then the full gate, push, pull request and `ci_wait`.

- One CHANGELOG entry for the run, written once.
- The scoped wiki pass covers this branch's own diff; the checkpoint is not advanced.
- The run record, `docs/dev/diagnosis/run-d1-correctness/closeout.md`, has one row per unit: outcome, commit, the
  fast gate's line, free memory at the start.
- The handoff's owner list carries part 1 of `docs/dev/handoffs/run-item5-fix.md` as it stands, less its lines 1
  and 2, which were done at this sitting (the merge of #308, the memory note, the two branches pruned; CodeQL
  alert 504 dismissed as a false positive). It adds: every parked unit; every finding a unit could not file; the
  Edit drawer's help text for the owner to confirm; item 177 point 8; "nothing removes leftovers".
- The board: after the closes, say the header's numbers and whether a reduction sprint is still due.
- `ci_wait` exit 0 marks the unit green. Exit 3, or any other, parks it with the verdict as the note.
- **Never a merge.**

## The monitor

Optional. The setup and prompt are in [`../unattended-runs.md`](../unattended-runs.md), "The monitor: a read-only
status report every 30 minutes", with `<run>` replaced by `d1-correctness`.
