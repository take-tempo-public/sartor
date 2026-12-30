```toml
schema = 1
id = 177
kind = "item"
title = "Repo defects and gaps found while sweeping memory for item 7"
status = "open"
decision_owner = "agent"
refs = [
  "scripts/gate.py:39",
  "evals/README.md:97",
  "hardening.py:1992",
  "docs/dev/work/items/0025-apprun-threaded-governance-decision.md",
  "docs/dev/work/items/0174-model-pricing-disagrees-with-pricing-page.md:80",
  "tests/test_wiki_relevance_classification.py:248",
  "tests/conftest.py:234",
  "AGENTS.md:44",
]
summary = "Sweep found a threaded-server contradiction, a wrong gate.py item path, README min_* claims and stale counts."
```

Found by item 7's sweep and adversarial read (2026-10-18). **Each is an agent observation from reading code and running a
read-only command; none is fixed, and the first one needs a C-7 instrument before any change.** Split into branches as
you work them.

1. **Is the production server threaded? The repo says no; the installed Flask says yes.** `hardening.py:1992-1993` says
   `app.run(...)` has no `threaded=True` and "Werkzeug defaults to `threaded=False`", and item 25's premise ("single-threaded
   `app.run()` freezes the app during a diagnostics run") rests on it. On 2026-10-18 `inspect.getsource(flask.app.Flask.run)`
   on the installed Flask 3.1.3 contains `options.setdefault("threaded", True)`, and `app.py:494` calls
   `app.run(host=..., debug=..., port=...)` with no `threaded` argument. `docs/dev/diagnosis/context-write-lost-update-gap.md`
   (Observed 8 to 9) records the single-threaded behaviour as observed. **Both cannot be right. Reproduce first** (start the app,
   issue two overlapping requests, one of them slow, and record the result); then correct whichever of the docstring, item 25
   and the dossier is wrong. Not verified here beyond reading Flask's source.
2. `scripts/gate.py:39-40` cites `docs/dev/work/items/0108-gate-memory-preflight-refusal.md`; the file is
   `0108-gate-preflight-resource-check.md`.
3. `evals/README.md:97` and `:153` describe per-fixture `min_*_score` thresholds; `evals/runner.py` has no `min_` use, so the
   README describes a mechanism the runner does not implement. Either implement it or correct the README. Tracked nowhere else.
4. `docs/dev/work/items/0174-model-pricing-disagrees-with-pricing-page.md:80` still says `hardening.py` is a C-10 gated
   surface; it is not (`scripts/enforcement/blast_radius.py` lists it as acknowledged-not-gated). Item 173's record repeats the
   claim. `docs/dev/diagnosis/model-pricing-rates.md:65` already corrects it.
5. `tests/test_wiki_relevance_classification.py:248` says "13 of" the cited files were missing; `docs/dev/diagnosis/wiki-relevance-cited-scripts.md:55`
   measured 20 missing and 2 stale.
6. `tests/conftest.py:234` (docstring of the `app` fixture) says a factory-built app carries the assistant and dashboard
   blueprints but not the 93 module-level routes; `app.py` has no module-level routes now and registers ten blueprints
   (`app.py:52-84`).
7. `AGENTS.md:44` says the five load-bearing principles are frozen in `docs/governance/charter.md` ("The 10 Principles
   backbone"); `git grep -i "Principles backbone" docs/governance` finds nothing, and the section is at `vision.md:205`.
8. Tracked files still name the e2e instance directory (`docs/dev/RELEASE_ARC.md:1351`, `docs/dev/RELEASE_CHECKLIST.md:718`,
   `:2623`, `:2633`, `docs/dev/handoffs/chore-scrub-local-eval-paths.md:85`). These are history records describing the scrub that
   removed live references, so whether they break the owner's rule that nothing committed may reference it is the owner's call.
9. A C-11 guardrail is owed for the Workflow tool relaying the last user prompt as the triggering prompt (recorded in
   memory as "guardrail owed"); no work item exists for it.
10. `static/app.js:2581` says tab-level help is "a later branch"; the owner's decision recorded in memory is that
    only panel-level help icons were chosen. One of them is out of date; ask the owner.
11. `docs/dev/AGENT_HANDOFF_TEMPLATE.md:228` names `feedback_hook_discipline`, and `CLAUDE.local.md:30` points at
    `feedback-interrogative-is-not-a-work-order.md` by path. Both are memory files outside the repo. If either file is ever
    deleted or renamed, these pointers dangle.
12. **(added 2026-10-18, from point 1)** Item 156 (closed) left "the threaded UX `live_server` could expose a route's optimistic
    read to the same Windows `PermissionError`" as out of scope because production was believed single-threaded
    (`docs/dev/diagnosis/test-reliability.md`). Production is threaded, so a route's optimistic context read outside
    `context_transaction` can race an `os.replace` there too. **Not observed in production**; nobody has audited which routes
    read a context file outside the transaction.
13. **(added 2026-10-18, from point 1)** `docs/dev/handoffs/diagnostics-run-cancel.md` (and the run-cancel code comments, if any)
    justify disconnect-as-cancel by "a real `POST /cancel` couldn't be serviced" on a single-threaded server (`git grep` finds no
    such comment in the code). That reason is false. Whether the design should change is a product question; the single-flight 409 slot in `blueprints/diagnostics.py`
    is what actually stops a second paid run. Not examined further.

## Updates

### 2026-10-18 - filed during `chore/memory-consolidation` (item 7)

Nothing is fixed here. Item 1 is the one with potential product impact (it bears on the lost-update lock's stated
rationale and on item 25); the rest are one-line corrections.

### 2026-10-18 - point 1 resolved, `fix/threaded-server-claim`

**The production server is threaded** (Flask's `run()` default). Reproduced with `tests/test_production_server_concurrency.py`
(positive and negative controls, then `python app.py` in both debug modes; 10 of 10 runs); record
`docs/dev/diagnosis/threaded-server-claim.md`. Corrected: the `context_transaction` docstring in `hardening.py`, and errata appended to the
dossiers and reviews that repeated the claim; item 25 got an Updates entry. The two consequences are new points 12 and 13 above.

### 2026-12-09 - point 11 probed, template edit withheld (`chore/handoff-template-drift`, unattended run S4)

Point 11's template site (`docs/dev/AGENT_HANDOFF_TEMPLATE.md:228`, `feedback_hook_discipline`) is
inside the `## Binding rules` verbatim section, so repointing it at a repo file blocks every
handoff written from the current template on `--event consumed`. Probed on four real handoffs
with a scratch copy of the template (all four BLOCKED; unedited template: all four pass): see
`docs/dev/blast-radius/handoff-template-drift.md`. Not edited. It rides on the owner's choice
recorded in item 135's 2026-12-09 update (options A to D). The candidate repoint tried in the
probe was `AGENTS.md` §"Branch before code changes". The other pointer (`CLAUDE.local.md:30`,
gitignored) was not touched. Point 11 stays open; item status unchanged.
Points 2 to 11 are untouched. This item stays open for them.

### 2026-12-09 - points 2 to 7 corrected on `chore/repo-defects-sweep` (not merged)

Each was re-checked against the tree before the edit.

- **2** `scripts/gate.py` now cites `0108-gate-preflight-resource-check.md`, the file that exists.
- **3** corrected by fixing the README, not by building the thresholds: `evals/README.md` now says the
  `min_*_score` fields are recorded and not enforced. `git grep` finds writers of those fields
  (`evals/annotation.py`, `evals/golden_set.py`) and no code that compares a score against one.
  Whether to build the thresholds is a separate decision nobody has made.
- **4** `0174…md:80` carries an inline correction. The same file already said it correctly further
  down; item 173's record cites the registry lines without the wrong claim.
- **5** `tests/test_wiki_relevance_classification.py` says 20, the measured number.
- **6** `tests/conftest.py`'s `app` fixture docstring no longer describes 93 module-level routes.
- **7** `AGENTS.md` points at `vision.md` §"Principles backbone", where the section is.

**Still open:**
- **8, 10, 13:** the owner's calls.
- **9, 12:** need a design.
- **11:** not touched. It asks for a decision about pointers to memory files, and one of the two
  sites is the handoff template, which this run was told not to edit.

### 2026-12-11 - point 11: the template edit is now safe to make (`feat/handoff-template-at-own-commit`)

The consume step now checks a handoff against the template at the handoff's own stamped commit
(item 135's option C; `docs/dev/prov/SPEC.md` section 4). Editing `AGENT_HANDOFF_TEMPLATE.md:228`
no longer blocks handoffs written before the edit. The edit itself, and what `:228` should point
at, are still the owner's. Point 11 stays open.

### 2026-12-11 - point 11: the template site edited (`docs/handoff-template-text`)

The owner's pick of 2026-12-11 ("Fix all three plus charter") covered `:228`. Rule 3 in the
template now reads ``(see `AGENTS.md`, "Branch before code changes")`` in place of
`feedback_hook_discipline`. Consumer list, written first:
`docs/dev/blast-radius/handoff-template-text.md`. **The other site of point 11 is untouched:**
`CLAUDE.local.md:30` is the owner's private file. Point 11 is done for the repo and open for that
file; the item stays open for its other points.

### 2026-12-13 -- the owner's pick: what is left, listed; not closed (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:27 UTC: "List what is left, close if only my file remains". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)".

**What is left, read from this item's own entries and not re-checked against the tree today:**

- **Point 8** (tracked files name the e2e instance directory): the owner's call. Open.
- **Point 9** (a guardrail owed for the Workflow tool relaying the last user prompt): needs a design. Open.
- **Point 10** (`static/app.js` says tab-level help is "a later branch"): the owner's call. Open.
- **Point 11:** the template site is done; the other site is `CLAUDE.local.md:30`, the owner's private file.
- **Point 12** (item 156's note about the threaded `live_server`): needs a design. Open.
- **Point 13** (`docs/dev/handoffs/diagnostics-run-cancel.md` and the threaded-server claim): the owner's call. Open.
- Points 1 to 7 are recorded as corrected in the entries above.

**More than the owner's file remains (points 8, 9, 10, 12 and 13), so the item is not closed.** Status unchanged.

### 2026-12-14 -- the pick re-read: still not closed (`chore/run-picks-2026-12-14`)

The pick "List what is left, close if only my file remains" was carried into this run's plan. The list of
2026-12-13 above stands; re-checked against the tree for point 10 only: `static/app.js:2788` still says "tab-level
help is a later branch". Points 8, 9, 10, 12 and 13 remain beside the owner's file, so the condition is not met and
the status is unchanged.

### 2026-12-15 -- from the frozen declared-not-filed lines (run `loop-2026-12-15`, unit a3-3, `chore/a3-frozen-lines-migration`)

Two more repo defects found in the frozen lines, both still true on this branch. Status unchanged.

- `evals/README.md:141` says "All four rubrics"; `evals/rubrics/` holds seven files.
- `python -m scripts.check_doc_links` fails with `ModuleNotFoundError: No module named 'check_doc_frontmatter'`
  (`scripts/check_doc_links.py:91`); `python scripts/check_doc_links.py` works.

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:1158 (session `item181-session`): **`evals/README.md` still says four rubrics ship** (seven do) and gives contradictory cost figures; that is item 177 and was not touched.
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:1145 (session `item182-session`): **`python -m scripts.check_doc_links` fails** with `ModuleNotFoundError: check_doc_frontmatter`; run it as `python scripts/check_doc_links.py`.

### 2026-12-16 -- the two 2026-12-15 defects fixed, narrow (run `loop-2026-12-17`, unit u177, `chore/run-loop-2026-12-17`)

Owner, scope sitting 2026-12-16 (question dialog): "Narrow; list the rest (Rec.)". Status unchanged: points 8, 9, 10,
12 and 13 remain the owner's.

- **`python -m scripts.check_doc_links` fixed.** Red first: `tests/test_doc_links.py::test_checker_runs_the_module_way`
  failed with `ModuleNotFoundError: No module named 'check_doc_frontmatter'`; with the fix (`scripts/check_doc_links.py`
  puts `scripts/` on `sys.path` only when `__package__` is set) it passes, beside the path-mode test.
- **`evals/README.md:141` now says "All seven rubrics in `evals/rubrics/`".** The count is the loader's:
  `evals/runner.py:1023` (`_select_rubrics`) globs every `*.md` in `evals/rubrics/`, and `full` returns all of them; the
  directory holds seven. All seven files state "Scoring (0.0–5.0, one-decimal precision)", so the sentence's scale claim
  holds for each.

**The rest, listed and not fixed:**

- Six more scripts import siblings bare and fail the same way run as a module (`python -m scripts.<name> --help`,
  measured 2026-12-16): `check_doc_frontmatter` (no `doc_corpus`), `check_doc_single_home` (no
  `check_doc_frontmatter`), `check_docs_site_mermaid` (no `doc_registry`), `doc_lints` (no `doc_corpus`), `docs_move`
  (no `doc_registry`), `project_docs_to_mdx` (no `doc_registry`). The gate and CI run them by path
  (`.github/workflows/docs-deploy.yml:70,114`), so none breaks a check today.
- `evals/README.md:130` heads "The four shipped rubrics" and its table (lines 132 to 137) lists four of the seven
  (`callback_likelihood`, `clarification_quality` and `iteration_quality` have no row).
- `evals/README.md:213` says `--subset full` "runs all four"; it runs all seven (`iteration_quality` only on fixtures
  with an iteration scenario).

### 2026-12-17 -- the listed rest fixed (run `loop-2026-12-18`, unit u177b, `chore/run-loop-2026-12-18`)

- **The six scripts import run as a module.** `tests/test_scripts_module_mode.py` imports each as `scripts.<name>` in
  a fresh interpreter (an import, not a run: `project_docs_to_mdx` and `docs_move` write files, and
  `check_docs_site_mermaid` needs a built site). Red first: 6 failed, each with `ModuleNotFoundError` (`doc_corpus`
  for `check_doc_frontmatter` and `doc_lints`, `check_doc_frontmatter` for `check_doc_single_home`, `doc_registry` for
  the other three). Each script now carries the guard `scripts/check_doc_links.py` carries (put `scripts/` on
  `sys.path` only when `__package__` is set); the six pass, beside `tests/test_doc_links.py`. Path mode checked by hand:
  `python scripts/check_doc_frontmatter.py` and `python scripts/doc_lints.py` exit 0, as do their `-m` forms.
- **`evals/README.md`** now heads "The seven shipped rubrics", says `--subset full` grades every file in
  `evals/rubrics/` (`_select_rubrics`), and has a row for `callback_likelihood`, `clarification_quality` and
  `iteration_quality`, each from its rubric file's opening paragraph. The `--subset` row says `full` runs all seven
  (`iteration_quality` only on fixtures with an iteration scenario).
- **Status unchanged:** points 8, 9, 10, 12 and 13 remain the owner's.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-177` (round 1, "The owner's picks, 2026-12-18"): "Also build tab-level help". Note: "tab level help would be searchable links to documentation and the assistant?"
- `a2-tabhelp` (round 2, "Round 2 picks, 2026-12-18", the question back on that note): "Description, guide links and assistant button". Note: "the documentation (not the local md, the web based documentation) has a search. this should be sufficient for search for v1 along with the in-app assistant link".
- `a1-threaded` (round 1, "The owner's picks, 2026-12-18"): "Audit and fix in run E" (rec.). The doc's handoff-line table routes line 33 (this item) to "`a1-177` and `a1-threaded`", and its 2026-12-17 run E row reads "Item 177 point 12, context reads outside the lock on a threaded server".
- **Run:** D1 ("177 points 8, 10, 13"), E ("177 point 12") and F1/F2 ("tab-level help (description, guide links, assistant button)"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-28 -- points 10 and 13 corrected, point 8 listed again (run `d1-correctness`, unit `copy`)

- **Point 10, done.** The comment in `static/app.js` above `_initHelp` no longer says "a later branch". It names the owner's
  pick `a2-tabhelp` ("Description, guide links and assistant button") and says it is run F's work.
- **Point 13, done but for the CHANGELOG.** The false reason stood in two merged handoffs, `diagnostics-run-cancel.md` and
  `context-write-lost-update-gap.md`; each has a row in `docs/dev/record-errata.md`. `docs/dev/RELEASE_ARC.md:1355` has an
  erratum in place. The review `docs/dev/reviews/2026-07-diagnostics-round2-findings.md` has had one since 2026-10-18. The
  unreleased CHANGELOG entry (`CHANGELOG.md:2992-2995`) still gives the reason; the run's close-out owns that file.
- **Point 8, nothing changed: the owner's call.** The five places at this tip: `docs/dev/RELEASE_ARC.md:1351`,
  `docs/dev/RELEASE_CHECKLIST.md:718`, `:2626` and `:2636`, and `docs/dev/handoffs/chore-scrub-local-eval-paths.md:85`. A
  sixth is item 7's own record, `docs/dev/work/items/0007-px46-memory-consolidation.md:241`.
- **Still open:** points 8, 9 and 12, and point 11's private file. Status unchanged.
- **Point 13, now whole (unit `closeout`, 2026-12-28).** The unreleased CHANGELOG entry gives the true reason.

### 2026-12-29 -- point 12 audited, nothing fixed (run `f1-followups`, unit `audit177`)

Owner's pick, 2026-12-28: "177 point 12: audit only". The list is
[`docs/dev/diagnosis/context-reads-outside-the-lock.md`](../../diagnosis/context-reads-outside-the-lock.md): 27 of the 28
context-file reads are outside the lock. Six of them answer as if the file were empty when the read is refused. That was
seen for four of the six with a refusal made on purpose; it did not happen by itself in 683 requests against a
constant writer. The fix is run E's. Status unchanged: points 8, 9 and 12 stay open, and point 11's private file.

### 2026-12-29 -- points 14 and 15 added (run `f1-followups`, unit `closeout`)

Two product faults that units of this run saw and that no other item covers. Neither is fixed.

14. **Two analyses of one profile finished in the same second share one context file, and the first application can no
    longer be resumed.** `hardening.save_context_set` names the file by the second and writes over what is there. Seen
    with a pinned clock. `save_iteration_context` builds its name the same way (read, not run). A gated file, for run E:
    `docs/dev/diagnosis/run-f1-followups/drawer260.md`, and the audit of point 12 names it under "Related, and not a read".
15. **A cover letter ignores an uploaded template's font until a resume has been previewed,** when that template has no
    companion files yet. Seen in the edited-letter preview and pinned there as a strict expected failure
    (`tests/test_live_preview_route.py`). The preview route, the `.docx` and the `.pdf` of the letter have the same line
    (read, not run): `docs/dev/diagnosis/run-f1-followups/tests88.md`.

### 2026-12-29 -- the broken list after run `f1-followups` (review session `e5c2eb30`)

A snapshot for the next run's brief, not a maintained register: each line's home is the number or file it names, and the
home governs. "Seen" means a unit of the run saw it happen; "read" means it was only read in the code.

**Product, seen:**

- A role merge drops the merged-in role's intros and Summary (259; strict expected failure).
- A late generate still lands when a second posting is analyzed or another application is resumed (258).
- Two analyses of one profile in one second share a context file (point 14).
- A cover letter ignores an uploaded template's font until a resume has been previewed (point 15; strict expected
  failure).
- A refused context read answers as if the file were empty; seen only with a refusal made on purpose (point 12).
- "Use edits as baseline" leaves the page asking again at the next Generate (260).
- The corpus banner says ready while an imported intro waits (259).
- An "Other lines" row is cut at 120 characters, so the flagged word is often not shown (197).
- `pip-audit` is red on pillow 13.0.0 (253).

**Product, read only:**

- Analyze, cover letter and refine can answer late into another run; the "answers are saved" banner and a refinement
  still being drafted outlive their run (258).
- A typed edit saved while Generate runs stays in the old context file (point 12,
  [`context-reads-outside-the-lock.md`](../../diagnosis/context-reads-outside-the-lock.md)).
- The Groundedness trend joins fixtures into one line; an eval's reload drops pasted job descriptions and an A/B's score
  table (113).
- Intro text boxes have no accessible name; a merge loses the intro a half-composed application had picked (259).
- The Settings drawer ignores Escape after a click on its plain text (260).

**Tools and tests, on no item until now:**

16. A dossier `TEMPLATE.md` that is missing or locked reads as empty, which turns off the untouched-copy check.
    `capture-before-compact` would raise on one that is not UTF-8 (read, not run).
    `docs/dev/diagnosis/run-f1-followups/guards.md`.
17. One `pytest -n 3` run of `tests/test_enforcement_core.py` printed every result and never ended (seen once, not
    looked into). Same entry.
18. Two looped browser tests each had one run of about 120 s against a usual 15 to 40 s, cause unknown (seen):
    `newrun258.md` (116 s) and `ground113.md` (120 s), under `docs/dev/diagnosis/run-f1-followups/`.
19. `docs/dev/run-unit-orientation.md` section 6 says a unit never runs `export`; `docs/dev/unattended-runs.md` has the
    close-out run it. One wording is owed.
20. Nothing enforces that an "upgrade adds a column" test restores the old shape first: revision 0001 builds from the
    live models (`docs/dev/diagnosis/run-f1-followups/tests88.md`). Unenforced.
