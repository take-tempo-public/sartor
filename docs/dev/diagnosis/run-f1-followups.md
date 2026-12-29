# Run brief — f1-followups: run D1's follow-ups, the console's major findings, and small free items

> **Purpose:** the brief for run `f1-followups`: the findings run `d1-correctness` left (items 258 to 261), the major
> console findings of item 113 with items 72 and 197's check, and five small items no owner answer blocks. One run
> branch, one pull request, a close-out unit.
> **Audience:** `dev` — the units that run it, and the owner, who reads it after.
> **Authoritative for:** nothing. The run's approved plan holds the owner's answers, what the approval covers, the
> method and the stop rules. Each unit reads that plan, then its own section here. Each unit's log is its own entry
> file, `docs/dev/diagnosis/run-f1-followups/<unit>.md` (`python scripts/run_queue.py entry <unit>`). Units never
> edit this brief.

Run id `f1-followups`, branch `chore/run-f1-followups`. Written by session `616b4e21` on 2026-12-28, at the sitting.
The method is [`../unattended-runs.md`](../unattended-runs.md), second method.

## Where every decision comes from

- **This sitting, 2026-12-28** (question dialogs): loop start "I merge the brief; you start the loop
  (Recommended)"; unit model "Opus (Recommended)"; memory stop "Wait and retry once (Recommended)"; a cancelled
  advisory job with no log at close-out "Re-run that job once, then park (Recommended)"; optional scope, all three
  picked: "258 point 2: late generate", "Guards: items 251 and 249", "177 point 12: audit only"; item 197 "Browser
  check only; rule stays open (Recommended)"; item 259 point 2 "Reproduce and propose only".
- **The order.** This run goes ahead of runs C and D2, which wait on the owner
  ([`alpha-readiness-program-2026-12-17.md`](alpha-readiness-program-2026-12-17.md), "The revised run sequence").
  It takes run F1's majors, and pieces the program lists under runs D2, E and A2, each named in its unit.
- **Carried from earlier sittings:** the owner merges the run's pull request (`a1-merge` "Keep it: I merge each
  morning").
- **Spend** was not offered at the sitting. No paid call.

## What the sitting read, and what it did not

Two read-only reviewers read every candidate against the code at `a565b331`. Each unit's section below gives what
they reported. **The session that wrote this brief did not re-read the code they cite.** So every statement below
about the code is a reviewer's reading, to be re-checked by the unit before it acts (charter C-7, C-12). Line numbers
are theirs and will have moved.

## Limits for every unit of this run

- **No paid call. No prompt template or `PROMPT_VERSION` change. No schema migration.** A unit that finds it needs
  one parks.
- **No eval metric, rubric or golden cell change.** `ground113` does not touch `compute_fabricated_specifics` or its
  two help texts. `review259` does not change the golden round trip or a committed seed.
- Nothing from part 1 of the handoff `docs/dev/handoffs/run-d1-correctness.md` beyond what a unit below names. No
  tag, release workflow, version bump or Dependabot merge. No edit to the plan gate. **Only `guards` edits a guard.**
  `git stash` entry `4bd59e24` is not touched.
- Records are not rewritten; a correction goes in `docs/dev/record-errata.md`.
- **Re-check the evidence first.** A finding that no longer holds is recorded in the entry and on the item, and is
  not fixed.
- A test is red first, its failure line quoted in the entry, before the edit it covers. A new browser test is looped
  as a whole file, at least 20 runs, with ERROR lines shown and not only FAILED, before the gate.
- Before the first edit, the entry lists the consumers of what the unit changes (C-10), whether or not the file is
  on the gated-surface list (`scripts/enforcement/blast_radius.py`). A gated file also needs its dossier at
  `docs/dev/blast-radius/run-f1-followups.md`, and is edited only with Edit or Write, never through the shell.
- A new Flask route follows the `_safe_username` / `secure_filename` / `_within` pattern.
- `done` needs `python -m scripts.gate --fast`; the full gate is the close-out's. The entry is committed before the
  gate. The fast gate does not run the browser tier, so a unit that changes `static/app.js` or the dashboard also
  runs the browser tests of the area it touched and names them in its entry.
- A hook refusal stops the unit, except a way through named in the refusal's own message. Two failed attempts park
  it. A gate stopped for low memory: wait 10 minutes, confirm nothing of the run's is running, retry once, then
  park. Free memory is recorded at every gate start.
- **The board is over its ceiling (open 11 of 10).** A unit that finds something new does not file an item: it
  writes the finding in its entry and on its card, and `closeout` carries it in the handoff. A unit closes an item
  only when everything the item asks for is done and its tests pass, citing them (`verified_by`); an item with work
  left stays as it is, with a dated update. Before changing an item's status, grep `tests/` for its id.
- A unit that parks commits only its entry and leaves the tree clean. Only `closeout` writes the CHANGELOG, runs the
  wiki pass, pushes, opens the pull request and waits for green. **Never a merge.**

## Units

Every unit is independent of the others, except `late258`, which builds on `newrun258`.

### ciwait261 — the rerun scan reads logs job by job

Item 261 ([`../work/items/0261-ci-wait-cannot-go-green-when-an-advisory-job-has-no-log.md`](../work/items/0261-ci-wait-cannot-go-green-when-an-advisory-job-has-no-log.md)).

- Reviewer's reading: `_scan_run` in `scripts/ci_wait.py` runs `gh run view <run> --log` for each of
  `distinct_run_ids(required)`, and any broken scan returns the error exit. `parse_job_id` exists and
  `_report_failures` already uses `gh run view --job`. Neither file is gated.
- Build: the scan reads the log of each **required** check's own job. An advisory job with no log cannot block it.
- **A required check with no job id, or whose job has no log, still refuses.** It is never skipped. Test this.
- Red first: a test built from the job list in item 261 (one cancelled advisory job with no log beside passing
  required jobs) that exits 2 today and 0 after. Keep the UX tier's pre-drain report read; a test for that too.
- The second half, a non-required job still queued: the wait says so and keeps waiting inside its deadline instead
  of spending its three tries. Whether `gh` serves a finished job's log while its run is still in progress was not
  verified by anyone. Do not assume it; if it cannot be settled from `gh`'s documented behaviour or a read of a real
  run, build the first half only and say so.
- Update the docstring's exit-code text and `docs/dev/maintainer-lane.md` only if what they say becomes untrue.
- Close item 261 only if both halves are done; otherwise a dated update.

### newrun258 — a pending refinement does not outlive its run

Item 258, point 1 ([`../work/items/0258-run-state-survives-a-new-run-or-a-profile-switch.md`](../work/items/0258-run-state-survives-a-new-run-or-a-profile-switch.md)).

- Reviewer's reading: `startNewTailoring` calls `_resetRunState`, which clears neither `_composeLoopbackNote` nor
  `_composeRefinementProposal`; `onUserSelect` clears both. `resumeApplicationIntoWizard` sets
  `_composeApplicationId` without clearing either, so resuming another application of the same profile likely shows
  the proposal too (read, not run).
- Red first, in a browser: a proposal left undecided, then "Start new tailoring", then Compose of the next
  application shows no proposal. A second test for the resume path; if that path does not show the fault, record it.
- Fix where both callers get it. Put the new test beside
  `tests/ux/regression/test_20261228_new_run_drops_application_handle.py`.
- Item 258 stays open for point 2; add a dated update.

### late258 — a generate that answers after the run changed is dropped

Item 258, point 2. After `newrun258`. The program lists this class under run E; the owner picked it for tonight:
"258 point 2: late generate".

- Reviewer's reading: `_runGenerationOnce` captures nothing before it waits, then writes `lastResumePath`, renders
  and advances to step 6. `_statusGen` and `_navGen` do not fit: they move on every status write and every tab
  click. Analyze, cover letter and refine have the same shape and are **out of scope tonight**.
- **Reproduce first** with a held request: start a generate, switch profile, release it, and see the old profile's
  document under the new profile. The reproduction is committed before the fix (C-7).
- Fix, generate only: a run counter raised in `_resetRunState`, read before the wait and compared after it. A late
  answer is dropped without touching the page.
- **Park** if the fix needs more than that counter, or if it would drop an answer the person is still waiting for
  (a generate whose run did not change). Harm prevented: a finished document silently discarded.
- Say in the entry what the person sees when a late answer is dropped, and list the three sibling sites as not done.

### intro259 — a pending role intro can be accepted

Item 259, point 1 ([`../work/items/0259-review-state-gaps-around-role-intros-and-seeds.md`](../work/items/0259-review-state-gaps-around-role-intros-and-seeds.md)).

- Reviewer's reading: `_renderExperienceSummaryRow` in `static/app.js` offers only Rename and Retire; "Accept all
  pending" and the bulk routes cover titles and bullets only. Import stores these rows with `is_pending_review=1`.
  `PUT /api/experience-summaries/<id>` already accepts `is_pending_review`.
- Reproduce first in a browser: an imported intro shows as pending with no way to accept it.
- Build an Accept control on a pending intro, in the shape titles and bullets use. No new route unless the existing
  one cannot do it. If "Accept all pending" should also cover intros, say what you did and why.
- A new selector in `ui_pages/selectors.py` is a gated edit: consumer list first.

### review259 — two review-state gaps, and the role merge shown

Item 259, points 3, 4 and 2.

- **Point 3.** Reviewer's reading: `recommend_application_experience_summaries` in `blueprints/applications.py` has
  no `is_pending_review` filter. Red first in `tests/test_recommend_experience_summaries.py`: another application's
  unreviewed intro is not staged. The call to the model is mocked. Follow what Compose's own list offers the person,
  so nothing is recommended that cannot be picked; state the rule in the entry.
- **Point 4.** Reviewer's reading: `_skill_row` in `scripts/export_corpus_seed.py` emits no `is_active` or
  `is_pending_review`, and `evals/seed_import.py` reads neither. Emit each only when it is not the default, and read
  them on import. Leave `source` alone: `tests/test_golden_set.py::test_the_round_trip_comparison_still_notices_a_dropped_key`
  uses it as its ignored key. **Park this point** if the golden round trip or a committed seed would have to change.
  Harm prevented: the frozen-set inputs moved before run C.
- **Point 2, the owner's pick "Reproduce and propose only".** Reviewer's reading: `merge_experience` moves titles
  and bullets and deletes the source; its intros go with it, and nothing moves its Summary. Write a test that shows
  the loss, marked as a strict expected failure with `raises=AssertionError` and the shared control helper
  (`tests/_controls.py`). Write the proposal in the entry: what a merge would keep, in the words the owner would
  read. **Change nothing in `merge_experience`.**
- Item 259 stays open; add a dated update.

### drawer260 — the Edit drawer's two gaps

Item 260, its run F1 half ([`../work/items/0260-edit-drawer-gaps-and-loggers-a-migration-disables.md`](../work/items/0260-edit-drawer-gaps-and-loggers-a-migration-disables.md)).

- Reviewer's reading, gap 1: `submitRefinement` returns into `_submitSurgicalRefinement` when an application is
  composed, before `_gateEditsBeforeAction`, so Refine never asks about unsaved typed edits. The drawer's hint and
  `docs/user/iterating.md` say it does.
- Gap 1: reproduce in a browser, then make Refine ask, as the docs say. Check that the question's words still read
  right on this path. The test stubs `/api/validate-refinement` and `/draft-refinement`.
- Reviewer's reading, gap 2: `openEditDrawer` and `closeEditDrawer` attach no key handler and restore no focus, and
  the markup has `aria-modal="true"`. `openSettingsDrawer` is a model, but its focusable selector omits the
  `contenteditable` editor.
- Gap 2: Escape closes the drawer, Tab stays inside it, and focus returns to the control that opened it.
  **`test_20261228_edit_drawer_help_bubble.py` requires that Escape in the help bubble leaves the drawer open.** Keep
  it passing unchanged.
- Item 260 stays open for the loggers; add a dated update.

### tuning113 — the Tuning tab keeps its place and its text

Item 113's findings UX-23 and UX-28
([`../work/items/0113-console-ux-audit-out-of-scope-findings.md`](../work/items/0113-console-ux-audit-out-of-scope-findings.md),
[`../reviews/epic-c-console-ux-audit.md`](../reviews/epic-c-console-ux-audit.md)).

- Reviewer's reading, UX-23: the dashboard calls `location.reload()` after an eval and always opens the Pipeline
  tab; nothing keeps the tab or the Tuning candidate text. The audit allows either form: a tab kept in the address,
  or results refreshed without a reload. Take the smaller one and say which.
- Reviewer's reading, UX-28: `#tuneConstant` has no `change` listener, "Load current text" overwrites without
  asking, and a run sends the text under whichever constant is selected. So text for one constant can go into a paid
  A/B under another. Either reload the text on a change, asking first when it was edited, or warn of the mismatch
  and refuse to start.
- **No live eval and no A/B.** Stub them in the browser tests.
- If the two will not fit one context, end `done` after UX-23 with a card that says UX-28 is left.
- Item 113 stays open; add a dated update. `ground113` writes the note on UX-25, 26 and 27, not this unit.

### ground113 — the Groundedness headline names its fixture; item 197's browser check

Item 113's finding UX-29, and item 197
([`../work/items/0197-specifics-check-blind-to-summary-and-derived-years.md`](../work/items/0197-specifics-check-blind-to-summary-and-derived-years.md)).

- Reviewer's reading, UX-29: the tile says "one fixture's specifics, from the latest eval run" and names neither;
  `_latest_groundedness_detail` in `dashboard/routes.py` already returns `fixture`. Name the fixture and the run on
  the tile or its detail panel. Test it.
- **Item 197, the owner's pick "Browser check only; rule stays open (Recommended)".** Open the Groundedness tile and
  the "Other lines" table in a browser, on data that has prose lines, and record what they show, as a browser test
  if it can be one. **No change to the rule, none to the two help texts, and item 197 is not closed.**
- Records: a dated update on item 113 saying UX-25, UX-26 and UX-27 read as already fixed at `a565b331` (by items
  257, 5 and 134), each with the test that covers it, after you have read that test. Item 113's `blocked_on` text
  looks stale against its own updates; say so in the update and leave the field, whose owner is the user.

### pipeline72 — a pending-proposals count on Pipeline rows

Item 72 ([`../work/items/0072-pipeline-row-no-pending-indicator.md`](../work/items/0072-pipeline-row-no-pending-indicator.md)).
Its update of 2026-12-20 records the owner's pick "Restore it"; read it there before building.

- Reviewer's reading: `_renderPipelineRow` in `static/app.js` renders no count, and the roster payload in
  `blueprints/users.py` does not carry `pending_proposals`. The value is on `list_applications` in
  `blueprints/applications.py`, which the page no longer calls. So the roster route needs the count.
- **Count in one query for the whole roster, never one per row.** State the query's shape in the entry.
- `ui_pages/selectors.py` is gated: consumer list first, in the dossier. **Park** if the list cannot be made
  complete. Harm prevented: a consumer broken unseen.
- Red first: a route test for the count, and a browser test for the row. Item 74's test pins one roster request per
  trigger; keep it passing unchanged.

### tests88 — two missing tests

Items 88 and 61
([`../work/items/0088-companion-resolution-call-site-integration-coverage.md`](../work/items/0088-companion-resolution-call-site-integration-coverage.md),
[`../work/items/0061-migration-upgrade-tests-skip-the-add-column-they-name.md`](../work/items/0061-migration-upgrade-tests-skip-the-add-column-they-name.md)).
Tests only; **no product change and no migration edit.**

- Item 88. Reviewer's reading: `tests/test_live_preview_route.py` covers the lazy companion for one preview route,
  for an absent companion only. Add the other two preview routes and the PDF path, for an absent and a stale
  companion. `render_pdf` is imported inside its function, so patch `pdf_render.render_pdf`.
- Item 61. Reviewer's reading: `test_upgrade_0015_to_head_adds_is_active_no_row_loss` in
  `tests/test_migrations_data_safety.py` never runs its column add, because revision 0001 builds from the live
  models. Take the item's second option: drop the column first, as `_database_as_before_0017` does, so the upgrade
  really adds it.
- **Each new test is shown to fail when the thing it covers is broken** (break it locally, quote the failure, put it
  back). A test that cannot fail is not added.
- A test that shows a real product fault is recorded, marked as a strict expected failure, and left for the owner.

### audit177 — every context read outside the lock, listed

Item 177, point 12 ([`../work/items/0177-repo-defects-found-by-the-memory-sweep.md`](../work/items/0177-repo-defects-found-by-the-memory-sweep.md)).
The owner's pick: "177 point 12: audit only".

- Write `docs/dev/diagnosis/context-reads-outside-the-lock.md` with the docs header the lints ask for: every place a
  route or helper reads a context file, whether it is inside `context_transaction`, what it does with the value, and
  whether a torn or missing read there could be seen by a person. Derive the list with `git grep`, name every
  pattern searched, and record the patterns that found nothing.
- **No fix. No product code changes.** Run E fixes, on a `fix/*` branch, evidence first.
- Nothing here was observed in production, by the item's own words. Keep "read" and "seen" apart in the doc.
- Register the doc wherever the doc lints require. Item 177 stays open; add a dated update.

### guards — a failed read is a refusal; false blocks that reproduce

Items 251 and 249
([`../work/items/0251-guards-read-a-failed-read-as-empty.md`](../work/items/0251-guards-read-a-failed-read-as-empty.md),
[`../work/items/0249-guard-false-blocks-seen-in-run-a2.md`](../work/items/0249-guard-false-blocks-seen-in-run-a2.md)).
The owner's pick: "Guards: items 251 and 249". It runs last before `closeout`, because a later unit would work under
what it changes.

- Item 251. Reviewer's reading: `staged_files` returns `[]` and `staged_content` returns `""` when git fails, and
  `check_secrets` skips a file it cannot read. Callers: `block_secrets`, `route_security_lint`, `ruff_changed`,
  `validate_context`. The item: "each failed read is a refusal that says so".
- `scripts/enforcement/gitutil.py` is gated: the consumer list goes in the dossier first, every caller decided.
- Red first, per guard: a failed read passes today and refuses after, with a message naming the guard and the read
  that failed. The limit of a refusal's claim is stated in its message (C-0).
- **Park** if the consumer list cannot be made complete, or if the change makes an existing guard test fail in a
  way you cannot explain. Harm prevented: a guard that refuses everything, or nothing.
- **Before the gate, prove the guards still let ordinary work through:** in this checkout, a normal `git commit` of
  the unit's own work passes every hook. That commit is the proof; say so in the entry.
- Item 249: reproduce each of the three false blocks first. Change `verify_binary_on_path` only for a shape that
  reproduces. Do not edit `shell_split.py` unless both the guards that use it are tested. For the merge-guard one,
  the item expects a line in `docs/dev/tooling.md`, not code. The reviewer notes `tooling.md` still says "seven";
  check that count.
- Close an item only if all of it is done.

### closeout — the handoff, the full gate, the pull request

CHANGELOG, wiki pass, run record, handoff, then the full gate, push, pull request and `ci_wait`.

- One CHANGELOG entry for the run, written once.
- The scoped wiki pass covers this branch's own diff; the checkpoint is not advanced.
- The run record, `docs/dev/diagnosis/run-f1-followups/closeout.md`, has one row per unit: outcome, commit, the fast
  gate's line, free memory at the start. **Export the queue before the last commit** (`python
  scripts/run_queue.py export`): the export is a tracked file and has to land with the pull request.
- The handoff's owner list carries part 1 of `docs/dev/handoffs/run-d1-correctness.md` as it stands, less its lines
  1 and 2, which this run answers. It adds: every parked unit; every finding a unit could not file; the role-merge
  proposal from `review259` for the owner to pick; item 197's rule, still the owner's; the three sibling sites
  `late258` left; whatever `audit177` found for run E.
- The board: say the header's numbers, and that a reduction sprint is due while it is over its ceiling.
- `ci_wait` exit 0 marks the unit green. **If an advisory job was cancelled with no log** and that alone keeps
  `ci_wait` from exit 0, re-run that one job once (`gh run rerun <run> --job <id>`) and wait again; the owner's pick.
  A second stall, exit 3, or any other exit parks the unit with the verdict as the note.
- **Never a merge.**

## The monitor

Optional. The setup and prompt are in [`../unattended-runs.md`](../unattended-runs.md), "The monitor: a read-only
status report every 30 minutes", with `<run>` replaced by `f1-followups`.
