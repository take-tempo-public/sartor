<!-- provenance: schema=1 session=596a34f4-eab1-451a-a441-128252ce16a5 branch=chore/handoff-template-drift commit=0e53dd62 actor=amodal1 agent=anthropic/claude-sonnet-5-5 generated_at=2026-12-09 -->

# Agent handoff — the unattended run of 2026-12-09, final handoff: the handoff-template drift (items 135 and 177 point 11) stopped by the plan's rule; the six-branch stack and its state; the complete owed list; branch `chore/handoff-template-drift`, the last of the stack; PRs not yet opened

**Branch to create:** none; this is the last of the six stack branches that follow PRs #222 to #224 in the 2026-12-09 run, and the handoff for the whole run.
**Base branch:** `main`

> - **Session `596a34f4-eab1-451a-a441-128252ce16a5`** consumed `docs/dev/handoffs/repo-defects-sweep.md` @ `main` (`7f9fc66`): pointer check exit 0, `consumed` fingerprint `d59e86892f51`. The ledger file was first committed on `chore/board-closes` (`bb96c0e`); it is in this branch's history with every `generated` line of the run, and this handoff adds its own.
> - **State, said plainly:** this branch was cut from the tip of `fix/corpus-count-retired` before PRs #222 to #224 merged. It does **not** contain `main`'s three merge commits (`570c62c4`, `33b45039`, `9c02af98`); its content includes everything they merged, and it contains all five branches before it. Nothing is pushed and no PR is open: the orchestrator pushes the six branches and opens the six PRs into `main`, in stack order, after this handoff; if GitHub reports a PR as behind its base, that is handled on GitHub's side. Nothing from the six branches is on `main`.
> - **What this branch itself did (items 135 and 177 point 11): it STOPPED, by the plan's own stop rule, and committed docs only.** The wanted edits to `docs/dev/AGENT_HANDOFF_TEMPLATE.md` were two: (a) `:320`, step 1 of the close-out checklist, from `ruff check .` + `mypy .` + `pytest` to `python -m scripts.gate` (item 135); (b) `:228`, rule 3 of the binding rules, which cites `feedback_hook_discipline` (a memory note, not a repo path), to a repo reference (item 177 point 11; item 177 does not say what to repoint it at, and the implementer's candidate was the `AGENTS.md` section "Branch before code changes", which holds the "escape hatches belong to the user" paragraph, **not verified as the owner's preference**). **The template was not edited.** The plan's rule: make no template edit if the change would make an earlier handoff fail a `consumed` check. It would.
> - **The probe (Sonnet implementer, `daa7a71c`):** `scripts/verify_doc_template.py --event consumed` compares a handoff's `<!-- verbatim -->` sections with whatever template path is passed on the command line (the lane passes the live working-tree file) and records **no template version**; its fingerprint check compares the handoff with the ledger's `generated` line and does not hash the template. Both wanted lines sit in verbatim sections (rule 3 in the binding rules; step 1 in the close-out checklist). On a scratch copy of the template carrying the two edits, with the ledger directory pointed at a scratch copy of the ledger, `board-closes`, `judge-source-field-issuer`, `seed-import-unknown-keys` and `repo-defects-sweep` all passed `--event consumed` against the unedited template (exit 0) and were all BLOCKED (exit 1, two verbatim mismatches each: the binding rules and the close-out checklist) against the edited one. `git status` was clean after the probe and no ledger line leaked. **Not verified:** each edit blocking on its own (it follows from the code and the one-error-per-section output; not run singly); the handoffs of the five later branches (not yet written at the probe; written since against the unedited template, so each would be blocked by an edited one by the same comparison, **not run**). **This final handoff is also written against the unedited template and would be blocked by an edited one.**
> - **Four options for the owner (recorded on items 135 and 177):** (A) edit the template and re-stamp the handoffs still to be consumed; (B) edit last, after the stack's pointers are consumed, with the final handoff written from the new text; (C) make the lane's consume step check each handoff against the template at its own commit (`git show <commit>:docs/dev/AGENT_HANDOFF_TEMPLATE.md`), which ends the class but touches the lane and possibly the charter ceremony; (D) leave it. Also: whether template line `:273` (the Hard constraints block, the same stale gate text) goes with `:320`; item 135 names only `:320`, so `:273` was flagged in the dossier and not touched. The charter line, `docs/governance/charter.md:206` in the item, was **not** edited (the charter has its own ceremony); the same sentence is now at `charter.md:239-241`. `CLAUDE.local.md:30` (gitignored) was untouched. Details and costs: `docs/dev/blast-radius/handoff-template-drift.md` (17 consumer rows; no test, hook, gate step or lint checks the handoffs in bulk against the template, so no test goes red from an edit; the break is only at consume time; `scripts/doc_lints.py:256-269` carries reviewed exceptions whose reason text already says item 135's line is the owner's call).
> - **Commits on this branch:** `daa7a71c` (the dossier, dated updates on items 135 and 177, the implementer's report `docs/dev/diagnosis/unattended-run-2026-12-09/s4-implementer.md`); `c9eacc3d` (run log and working context); `2d434453` (a ledger line); the merge of `fix/corpus-count-retired` into this branch and, in this branch's final commit, this handoff with the deletion of the working context `docs/dev/diagnosis/unattended-run-2026-12-09/CONTEXT.md`. **Not reviewed by a second agent:** no production or contract file changed.
> - **Checks on this branch's docs-only change (the implementer's):** `python -m scripts.work_items check` exit 0 (203 files); `python -m pytest tests/test_doc_lints.py tests/test_verify_doc_template.py` exit 0 (60 passed); `python -m ruff check .`, `python -m ruff format --check .` and `python -m mypy .` (475 files) exit 0. `scripts.wiki_relevance.is_wiki_relevant` returned False for all four changed paths, so no wiki edit was owed. No `CHANGELOG.md` line: no contract changed.
> - **The run, in one paragraph (the record is the run log):** six branches were built unattended after PRs #222 to #224, each by an implementer subagent and each reviewed by independent Sonnet reviewers (rounds and findings are in each branch's handoff). Memory held the full gate back from 2026-12-10T00:10Z. At 01:54Z the owner said "run the gate now"; it ran at `c9eacc3d` with 2.21 GB free and **failed on one real failure** (`tests/test_tree_walk_gate.py::test_every_walk_in_tests_and_scripts_is_listed_with_its_exact_count`: unlisted recursive walks in two new test files, `tests/test_capture_cleanup.py` 1 and `tests/test_eval_runner.py` 3). Repaired on the branches that introduced them (`4f780c22` on `feat/eval-keep-generated-text`, `9bcc3264` on `fix/capture-cleanup-demo-state`) and merged forward. The second gate **passed** at `dd38e924` (this branch, before this handoff): `gate: all steps passed.`, `GATE_EXIT=0`, 2.93 GB free at its preflight; `pytest -m "not ux" -n auto` **4543 passed, 9 skipped**; `pytest -m ux` **195 passed, 2 xpassed**; **0 `RERUN` lines**; `python -m scripts.gate --result` read `PASSED on this tree -- exit 0, failed step None, HEAD dd38e92`. **None of the six branches was gated at its own tip**; that one tree holds every commit of all six. At 02:15Z the owner said "merge 222, 223 and 224" and #222 `570c62c4`, #223 `33b45039`, #224 `9c02af98` were merged in that order (each `MERGEABLE CLEAN`, merge commit). The owner also said "keep going when the gate finishes" (handoffs, pushes, PRs and CI waits for the remaining six branches without a further check-in); merges stay the owner's, PR by PR. The run log is `docs/dev/diagnosis/unattended-run-2026-12-09.md`.
> - **The working context file is deleted in this branch's final commit.** `docs/dev/diagnosis/unattended-run-2026-12-09/CONTEXT.md` said of itself that it is deleted in the final handoff commit. Its owed lists, the six concerns about item 197, its facts with no permanent home, the owner's chat decisions, the run's prohibitions and its gate and subagent notes are absorbed below (the grouped owed list and the "Declared, not filed" block), and its state is in the run log. The run log still names the file in its past-tense text; the file is in git history.
> - **Compactions:** the session ledger holds three `compacted` lines (2026-12-09T22:17:25Z, 2026-12-09T23:03:57Z, 2026-12-10T02:02:23Z). State was re-read from git each time.

The stack, oldest first. Each branch was cut from the one before; **none was gated at its own tip**; the one passing gate ran at `dd38e924`, a tree that holds every commit of all six. Tips are as of this handoff's writing, before this handoff's own commit.

| Branch | Item | Tip commit | PR | Gate |
|---|---|---|---|---|
| `fix/specifics-check-nonbullet-lines` | 197 | `4b305202` | to be opened by the orchestrator after this handoff | covered by the tip gate at `dd38e924`; not gated at its own tip |
| `feat/eval-keep-generated-text` | 194 preparation, 203 | `d1b73adf` | to be opened by the orchestrator after this handoff | covered by the tip gate at `dd38e924`; not gated at its own tip |
| `fix/console-smoke-cost-copy` | 134 | `29f33daf` | to be opened by the orchestrator after this handoff | covered by the tip gate at `dd38e924`; not gated at its own tip |
| `fix/capture-cleanup-demo-state` | 139 | `8e07dce1` | to be opened by the orchestrator after this handoff | covered by the tip gate at `dd38e924`; not gated at its own tip |
| `fix/corpus-count-retired` | 60 | `6bf7f5df` | to be opened by the orchestrator after this handoff | covered by the tip gate at `dd38e924`; not gated at its own tip |
| `chore/handoff-template-drift` | 135, 177 point 11 (stopped, docs only) | the commit that adds this file (the pointer line names it); before it, the merge `0e53dd62` | to be opened by the orchestrator after this handoff | the tip gate ran at this branch's commit `dd38e924`, before this handoff; this handoff's own commit is docs only |

---

## Documents to read before any tool call (in this order)
<!-- verbatim -->

1. `docs/dev/RELEASE_ARC.md` — authoritative branch sequence,
   architectural decisions, and acceptance criteria for v1.0.2 → v1.1.0.
   The durable plan. Do not deviate without user sign-off.
2. `docs/dev/RELEASE_CHECKLIST.md` — what is open, closed,
   and deferred per release. Before proposing anything, check here first.
3. `docs/dev/AGENT_FAILURE_PATTERNS.md` —
   failure patterns to avoid. Read in full before writing any code.
   **§5f ("Guessing the mechanism") is the expensive one — it is why the
   Binding-rules block below exists.**
4. `docs/governance/charter.md` — the binding
   constitution. **C-7 (evidence before mechanism) and C-8 (durable before
   deep) are enforced by hooks, not by your judgment.**
5. `docs/dev/architecture.md` — module map and LLM routing
   boundary. The deterministic / LLM split is load-bearing.
6. `evals/TUNING_LOG.md` — baseline floors and
   prompt change history.
7. **If this branch is a `fix/*`:** its diagnosis dossier at
   `docs/dev/diagnosis/<branch-slug>.md`, if one exists. It is the durable
   evidence record — what was **observed**, what was **falsified** (do not
   re-chase those; each one cost real money to kill), and what is still only
   **inferred**. The `restore-evidence` SessionStart hook replays it into your
   context automatically, including after a compaction.

---

## Where we are in the arc

**Stream:** Epic E, `epic/e-release` (board 40). The open-item drawdown before 1.1.0 alpha staging, plus the eval redesign filed as epic 180.
**Sequencing rule:** strictly sequential. This run's stack is an owner-approved exception (plan approved 2026-12-09): branches cut one from another and landed in order.
**Blocked until this stream tags:** the 1.1.x epic series.

- ~~`fix/wheel-install`~~ ✓ — PR #215, merged.
- ~~`chore/release-rehearsal-path`~~ ✓ — PR #216, merged.
- ~~`fix/profile-edits-reach-ai`~~ ✓ — PR #217, merged.
- ~~`fix/retired-applications-findable`~~ ✓ — PR #218, merged.
- ~~`chore/repo-defects-sweep`~~ ✓ — PR #219, merged.
- ~~`chore/board-closes`~~ ✓ — PR #222, merged 2026-12-10.
- ~~`fix/judge-source-field-issuer`~~ ✓ — PR #223, merged 2026-12-10 (item 196).
- ~~`fix/seed-import-unknown-keys`~~ ✓ — PR #224, merged 2026-12-10 (item 192).
- `fix/specifics-check-nonbullet-lines` (item 197), `feat/eval-keep-generated-text` (item 194 preparation, item 203), `fix/console-smoke-cost-copy` (item 134), `fix/capture-cleanup-demo-state` (item 139) and `fix/corpus-count-retired` (item 60): built, reviewed, handoffs written; PRs to be opened by the orchestrator after this handoff; not merged.
- **`chore/handoff-template-drift`** ← this branch, the last of the stack (items 135 and 177 point 11): **stopped by the plan's rule**, docs only, the template unedited; covered by the tip gate (this branch's tip at the gated commit `dd38e924`); PR to be opened by the orchestrator; not merged. Its handoff, this file, is the final handoff of the run.
- Then the owner's choice: the paid calibration run (item 194), items 184 to 186, the launcher (item 145).

**Do not start the cut, the version bump or the CHANGELOG cut.** **Do not push a tag or dispatch `release.yml` or `docker.yml`.** **Do not run any paid eval without the owner's spend approval.** **Do not merge any Dependabot PR** (owner, 2026-12-08: leave them entirely alone). **Do not hand-edit a golden cell, a facts file or the manifest hashes.** **Do not move a model pin.** The earlier handoffs' other prohibitions stand.

---

## What just landed on `main`

**PRs #222, #223 and #224** merged on the owner's word (chat, 2026-12-10), in order, each as a merge commit: #222 `570c62c4` (`chore/board-closes`: items 130, 131, 198, 195, 175, 179 and 191 closed, item 201 filed), #223 `33b45039` (item 196: the corpus rendering carries the field of study and the certification issuer), #224 `9c02af98` (item 192: the seed validator refuses an education key the importer does not read). `main` is `9c02af98`. Before them, **PRs #215 to #219** (items 198, 3/99 partial, 130, 131, 177 points 2 to 7), merged 2026-12-09.

**This branch was cut before PRs #222 to #224 merged and does not contain `main`'s three merge commits; its content includes everything they merged.** Nothing from this branch is on `main` as of writing.

---

## Carried-forward observations (cumulative open ledger — render the full still-open subset)

The authoritative home is `docs/dev/work/BOARD.md`. Header on this branch: **Open 28 / 10 ceiling -- OVER** | Blocked 4 | Deferred 9 | Watching 46 | Epics 7 | Closed 103

**Changes from the previous handoff (`corpus-count-retired`):** no item closed or filed on this branch; items 135 and 177 got dated updates (they stay `open`). The board header reads Open 28 / 10 ceiling, as on the previous branches. The first block below is the **complete owed list of the run**, grouped by what each decision unblocks; it restates every "new from this session" block of the six handoffs of this stack, plus the owed lists of the run's working context (`CONTEXT.md`, deleted in this commit), and drops nothing; the 'not verified' markers are kept as the sources wrote them. The blocks after it are the previous handoff's ledger byte-for-byte (the earlier handoffs' own blocks, including the run's five branch blocks, are repeated there under their original headings and are not removed). Decisions carried from before this run are not restated in the grouped list except where the working context listed them at the start of the run. Some carried bullets name items now closed (130, 131, 175, 179, 195) or PRs now merged (#222 to #224); they are left as written, and the board is the authority on status. **The board is over its ceiling (Open 28 against 10): the template asks that a reduction sprint be flagged at about 8 to 10 open items.**

### Decisions the owner owes, new from this session — the complete list for the run, grouped by what each decision unblocks

**0. Landing the stack (unblocks everything below)**

- **Merge the six PRs, in stack order, each on the owner's go:** `fix/specifics-check-nonbullet-lines` (item 197), `feat/eval-keep-generated-text` (items 194 preparation and 203), `fix/console-smoke-cost-copy` (item 134), `fix/capture-cleanup-demo-state` (item 139), `fix/corpus-count-retired` (item 60), `chore/handoff-template-drift` (items 135 and 177 point 11, docs only). The orchestrator pushes them and opens the PRs after this handoff and waits for CI with `python -m scripts.ci_wait <n>`. Every branch was cut before #222 to #224 merged, so GitHub may report each PR as behind its base; the earlier handoffs' pattern was an update-branch and a CI pass after the PR before it merges. The merges of #222, #223 and #224 are **done** (owed at the start of the run; merged in that order on the owner's word, 2026-12-10 02:15Z).
- **Close items 196 and 192 now that PRs #223 and #224 have merged** (both are `watching`). `verified_by` for 196 would be the tests added in `tests/test_build_context_db.py`: `TestStudyFieldAndIssuerRendered` and `TestEducationAndCertificationLineEdges`. For 192 it would be `tests/test_seed_import.py::TestUnknownEducationKeys` and `tests/test_golden_set.py::TestSeed::test_the_round_trip_comparison_still_notices_a_dropped_key`. The run closes nothing without the owner.
- **The stack's items and their status:** 197 and 60 are left `watching`; 134, 139, 135, 177, 194 and 203 are left `open`. Closing any of them needs a falsifiable `verified_by` or an owner-named `closure_exception` (charter C-11); the record proposed none for 197, 60, 134, 139 or 203.

**1. The paid calibration run (item 194, and the decisions that must come before it)**

- **Its mode:** assemble, generate, or both (carried: tenure computes the same in both; only assemble was tested against the judge).
- **`scenario_misaligned`:** accept about one cell in five (5 of 24 sampled, 20.8%), or re-derive the scenarios? **A cell change after the full calibration run is forbidden**, so the choice has to be made before that run.
- **The spend cap:** the floor is $22.25 in assemble mode and $25.21 in generate mode (retries excluded; the estimate ran 8.5% high on the subset), 132 fixtures; the run needs the owner's spend approval.
- **The extraction-retry rate** (replaces the older "worth a look before the full run?" question; evidence `docs/dev/diagnosis/extraction-retry-rate.md`, `b53a4ff8`): 13 of 28 first-pass extraction calls were rejected (24 cells plus 4 pairs; 0 of the pairs; the older "13 of 24" counts cells only). The cause is known for 12 of the 13: the handle-leak guard, a `b`-prefixed bullet id in `keyword_placement` prose, which is item 140's leak (item 140 now carries a dated update). **Decide, before the run:** reduce it at the source (a prompt change and a `PROMPT_VERSION` bump, its own branch, an eval before and after), or accept about one retry per two cells and budget for it ($0.0939 in retries plus $0.0896 in rejected first replies on the last sweep). **Check first, not verified:** whether item 140's prompt fix was already in `prompt_version 2026-10-17.2`, the version the sweep ran under.
- **Item 203 (filed, open, `decision_owner = "agent"`):** the call log records that a reply was rejected, not why. A small build on `analyzer.py` (a gated surface, so the consumer list comes first); best landed before the paid run. **Seen and not examined (in item 203):** every extraction row reports 0 cached input tokens though a code comment says the retry hits the prompt cache; the 4 pair fixtures may run with the guard inert.
- **What is hand-read, now that the runner keeps the text** (`feat/eval-keep-generated-text`): each run writes `<out_dir>/<timestamp>.texts/<trace_id>/` with each fixture's generated résumé and cover letter and any judge reply that gave no usable grade. What the owner reads of them is the owner's decision. Raw replies for successful parses are not kept (about 900 extra files on a full golden run, the implementer's estimate): keep, or leave? Declared limits: a relative sidecar path up to 167 characters, so a Windows output directory longer than about 90 characters can fail to write texts (the record survives, with the reason); a text written just before a cancel mid-fixture has no record; the stem rule was not measured over the 132 golden names; `_grade` now raises `_UnusableJudgeReply` (same message) where it raised `IndexError` or `AttributeError`, with no record outcome changed. **Not verified:** a real run against the API writing the sidecars; no dashboard or console view of the texts exists.
- **Comparability:** grounding and keyword-overlap figures from before item 196's change are not comparable with figures after it (keyword overlap shifts on 95 of 135 seeds; grounding overlap, the claims report and tenure did not move on the same seeds). Item 197's change is narrower (see concern 5 below). The calibration run should come after both, and nothing measured before this run should be compared with it.
- **Item 202 (open):** the `<career_corpus>` block the product prompts read carries no field of study and no certification issuer, and `<candidate_profile>` carries certification names and institutions only. Should it? A prompt-input change: its own branch, consumer list and eval. Also there: the product rendering prints the field twice when the degree already names it, and the degree placeholder in `static/app.js` invites that input; fix, or leave?
- **Correction owed, said in chat already:** the orchestrator's question for item 196 said the shared fix "changes product prompt input"; that was wrong for corpus mode.
- **Item 197, the orchestrator's six concerns, with the review's outcome** (kept for the owner's later discussion; none is deleted because it was fixed): (1) *years claims may be checked by nothing outside the golden set*: **confirmed** by the reviewer (the claims report has one caller, `evals/runner.py`, golden-v1 only; the specifics check runs for every suite and in `evals/corpus_drafting_probe.py`; no product or dashboard code calls it), then **settled by rule A** in fix round 1: a years figure is skipped only when the role dates are readable and support it; residual: tenure is readable only from a corpus-rendered source or a golden fixture's own seed, so a file-based fixture of another suite is unchanged. (2) *the unchecked planning statement came from the orchestrator's brief, the third time this run*: see group 6. (3) *the narrower rule is a behaviour choice about a shared deterministic check*: **open, the owner's call**; it was built safe by default (no `as_of`, no change); hold the years half, or keep the prose half only? (4) *the prose-line rule is a heuristic*: declared limits stay (a non-tenure duration within the dates such as "5 years of data" is skipped; an address line ending in a full stop is read; a summary with no final stop is missed; job-ad facts in a letter can flag; a wholly bold or italic line is not read; a numbered list is read only if its last item ends in a full stop; a line starting with an em dash, `+` or `>` is read as prose; tenure is read from all source texts joined); how often on real generated text is **not measured**, and cover letters were not measured. (5) *comparability*: not re-ruled by the orchestrator; the six pre-existing keys equal the old function's output on 132 of 132 golden fixtures with `as_of` supplied (no years claim in a bullet there), prose results sit in new keys. (6) *land before the calibration run, or not*: the owner's call; the check is warn-only and item 197 is `watching`; the lean before the review was the prose half is a clear gain and the years half only with the narrower rule; both landed, with the narrower rule. Also: the proposed help-text wording for `dashGroundedness` and `dashTileFlagged` appears not to have been applied (a `git grep` finding only the tile and the "Other lines" fold; not verified beyond that), and the rendered tile and the "Other lines" table were **not checked in a browser**.
- **The console's cost figures** (`fix/console-smoke-cost-copy`, item 134): **paste the corrected figures into two files the run was told not to edit** (text is ready in `docs/dev/diagnosis/console-smoke-cost-copy.md`, "Owed by the owner", and on item 134): `AGENTS.md:274` (`~$0.30-0.40, all 4 rubrics × 3 fixtures`, to `from about $0.55 to $0.60, every rubric × 3 fixtures`) and `docs/dev/architecture.md:980` (`~$0.30-0.40 per full run under Sonnet 5`, to `from about $0.55 to $0.60 per full run under Sonnet 5`). **The one-fixture cost bands are not verified for a real seeded fixture** (they rest on synthetic fixtures). The full-run figures are estimate floors, not a measured run (the one recorded smoke measurement is about $0.37 against a floor of $0.3431); keep the full half of the change, or revert it and keep the smoke fix? **Not verified:** whether `evals/README.md` lines 955 to 956 (`≈$0.60 full`) were among the lines corrected.
- **Sequencing:** may item 184's run-size flags start before golden-v1 is frozen? **Not verified.**

**2. The release console and the tag (items 3 and 10)**

- **Item 3, the console steps** (`docs/dev/releasing.md`): a pending publisher on TestPyPI and on PyPI; the `testpypi` and `pypi` environments with a required reviewer on `pypi`; GHCR visibility; `enforce_admins`; make "Wheel build + install smoke" a required check (branch protection, owner-only). The first TestPyPI run needs a pre-release version in `pyproject.toml` (it is `1.0.9` now), which is part of the cut and is not started.
- **Item 10 and the alpha** (carried): item 3, item 7 and the owner's alpha approval. The run did not start the cut, the version bump or the CHANGELOG cut.

**3. The board (what to close, keep, build or re-file)**

- **Item 201:** build the repair for profile rows that went stale before item 130's fix, and when?
- **Item 192, scope and a stated decision:** widen the unknown-key refusal beyond education? The synthetic seed's skills carry five keys nothing reads (`display_order`, `is_active`, `is_pending_review`, `source`, `tag_links`); not filed. A declared limit: `validate_seed` accepts a non-list `educations` or a non-dict entry and `import_seed` then raises a raw `TypeError`. A hand-made seed that carries `candidate_id` in an education is now refused; keep, or allow it?
- **Epic 19:** close it, or keep it open for items 30 and 57 (both `watching`).
- **Item 130 follow-up:** the held Notes user doc was not written.
- **Close, keep or re-file:** item 140 (the original `b180` carrier has not reproduced in 31 letters; it now also carries the extraction-retry update); item 25 (its premise, that the server is single-threaded, is false: close, or re-file for the freeze itself); item 129; item 133 (no way to delete a candidate profile; owner-decided; `fix/capture-cleanup-demo-state` is a script-private removal of one fixed username and does not pre-empt it).
- **Item 7:** six remaining memory-consolidation decisions (the 12 merged files; the 15 draft-list FOLD files; the 2 PARTIAL rows; batches C and D, 24 files; whether to apply the sweep's STALE flags; closing item 7 and deleting `memory-backup-2026-10-18`).
- **Item 177, points 3, 8, 10, 12, 13:** point 3 is whether to build the `min_*_score` thresholds `evals/README.md` now describes as not enforced; points 12 and 13 are in the carried bullet below; points 8 and 10 are named in the working context without a description, so read item 177 for them. (Point 11 is group 6.)
- **Item 139, from the final safety check:** should the snapshot's database read open the database read-only? (WAL sidecar effects **not verified**.) `--purge-demo` deletes by the name `demo` alone (a real profile with that name would lose its rows and files under that flag; a default run never deletes pre-existing state). A killed process leaves state (the next default run refuses and names it). Also caveats: no runtime guard on an empty `DEMO_USER`; symlinked demo paths untested; a second Ctrl-C skips the remaining cleanup. **Not verified:** a real capture run; that the tests' stub of `ensure_demo_user` matches the app's real user creation; the implementer's own mutation check of the new tests; `os.path.lexists` on a failed stat (not relied on); a case-insensitive filesystem for a user named `Demo`; `SARTOR_HOME` (file paths follow the repo root, the database path follows `sartor_home`). The monthly screenshot workflow runs this script (`.github/workflows/capture-smoke.yml:93`, `--headless --smoke`); it was checked when the fix was first built and **not re-checked after the refuse-to-start change** (a fresh checkout holds no demo state, so it should not refuse; not verified).
- **Item 60, two neighbouring corpus-count states** (recorded on the item, left as found): (a) with "Show retired" unticked and every role retired, the hint reads "No experiences yet. Click + Import résumé..." although retired roles exist; (b) the onboarding banner can say the corpus is ready beside a count that reads "0 experiences · N retired". **Not verified:** the other UX tests that tick "Show retired" were not run on that branch alone; the PNG screenshots were not checked for a visible count.
- **Item 134:** stays `open` until the two pasted lines in group 1 are done.

**4. CI and dependencies**

- **Item 199:** add an API key secret for the screenshot workflow, build a key-free demo import, or drop the monthly schedule.
- **Item 200:** Windows and macOS test jobs; a triage branch for the 46 high CodeQL alerts; a Dependabot `docker` entry.
- **Item 171:** 19 Dependabot PRs open (the working context's count; the earlier handoffs said 17), untouched by owner direction (2026-12-08: leave them entirely alone); the carried Q1 to Q4 (auto-merge for the auto classes; the 2026-08-07 docs-site alert carve-out; the four Actions majors before the tag; a merge queue or the squared CI cost under `strict: true`) stand.
- **Observed, for the owner's information (carried, in the handoffs):** PR #216's red py3.13 check went green on attempt 2 of run `48255618096`, a pass on retry, so the item 46 timing flake is unproven and live; PR #218 merged with two failed non-required checks (the docs-site build job and the CodeQL results check), not examined.

**5. The launcher (item 145, branch 2)**

- The C-2 wording; the PEP 668 fallback; whether bare `sartor` runs `up`; whether `sartor` is free on PyPI; separate native and container data.

**6. Process and governance**

- **Items 135 and 177 point 11, the handoff template:** choose among (A) edit and re-stamp the handoffs still to be consumed, (B) edit last, after the stack's pointers are consumed, (C) make the lane's consume step check each handoff against the template at its own commit, (D) leave it (the head of this handoff has the probe and the consequences); and whether `:273` goes with `:320`; and what `:228` should point at (the `AGENTS.md` section "Branch before code changes" was the implementer's candidate, **not verified as the owner's preference**). The plan's approval signs off editing the template at two sites only; the charter is not edited. **The charter line** (`docs/governance/charter.md:206` in item 135; the same sentence is now at `charter.md:239-241`) is item 135's second half and has its own ceremony.
- **The orchestrator-brief class (declared gap, no mechanism):** three briefs this run carried a statement taken from an item's text and not checked against the code (P0: item 191's stale "not covered" wording; P1: "the product prompts read `resume.text`"; P3: item 197's candidate fix repeated as the design), each caught by an independent reviewer (for P3 the implementer noticed first). Nothing fails closed on it. Want a mechanism, and what shape?
- **The tree-walk miss (no new mechanism):** two new test files this run walked a temporary directory recursively without listing the walk in `tests/test_tree_walk_gate.py`; the implementers' targeted checks could not see it and the full gate did. Should an implementer's targeted check list always include the repo-wide gate tests?
- **Memory and the gate:** free RAM sat between 2.2 and 2.9 GB all run (read at 1.96 to 2.45 GB from 00:10Z); one gate was stopped by the harness (and its orphan finished red on subprocess tests); the full gate waited from 00:10Z to 01:54Z on the orchestrator's own 2.5 GB start rule, which is unenforced and which the owner overrode at 2.21 GB. `scripts/gate.py`'s own preflight floor is 1.00 GB. Keep the 2.5 GB rule, or drop it?
- **The witness pause after every subagent hand-back** (item 169's class): each cleared by re-running the identical call; a subagent hand-back re-arms the witness.
- **The end-of-session review:** the owner reviews the owed decisions at the end of this session, after the merges, to plan the next long session and its handoff (owner decision 6 below).

### Declared, not filed — new from this session (moved out of the working context)

- **The owner's chat decisions of 2026-12-09:** (1) item 196: fix the shared rendering in `db/build_context.py` (done); (2) close 130, 131, 198, 195, 175, 179 and 191 with a named test each (done); (3) push each branch with a PR into `main`, merge nothing (the plan; the owner merged #222 to #224 on 2026-12-10); (4) stretch allowed: 134, 139 and 60, and the template drift (135 and 177 point 11), where the plan approval is the sign-off for editing the handoff template at two sites only and the charter is not edited; (5) keep the working context current; (6) the owner reviews the still-owed decisions at the end of the session, after the merges, to plan the next long session and its handoff, with the full list presented in chat grouped by what each decision unblocks.
- **The run's prohibitions:** no paid model call; no merge, tag, workflow dispatch or Dependabot PR; no golden cell, facts file or manifest hash edited; no model pin or prompt template change; no hook bypass; production files edited with Edit and Write only. The plan is `~/.claude/plans/do-not-write-anything-purrfect-sun-of-596a34f4-eab1-451a-a441-128252ce16a5.md`. The run started 2026-12-09T20:34Z; no new package was to start after 2026-12-10T04:34Z.
- **Gate rules the run followed:** start only at 2.5 GB free or more (the orchestrator's own rule); the gate wrapper writes `GATE_EXIT=` and the evidence is that marker plus `python -m scripts.gate --result`, never a background-task notification; count `RERUN` lines; if the harness stops a gate for memory, look for the orphaned `python -m scripts.gate` process first (the wrapper dies, the gate does not), its red result on subprocess tests is not evidence, and the gate is not restarted on that tip.
- **The subagent pattern that worked:** the implementer writes dossiers first, then the red test, the fix and targeted checks, a report file under `docs/dev/diagnosis/unattended-run-2026-12-09/`, and replies in about 150 words; findings go back to the same implementer by `SendMessage`; the witness hook pauses the first Edit or Write after every hand-back (item 169) and the identical call is re-run. A handoff written on an earlier branch is merged forward docs-only into the next.
- **Facts with no permanent home:** PR #216's red py3.13 check (above, and in the handoffs). Nothing else was left unhomed in the working context; open reviewer findings: none.
- **Scratch only, not in the repo:** `build_ho.py`, the per-branch content files and the commit-message files for the six handoffs in the session scratchpad.

### Decisions the owner owes, carried from the `fix/corpus-count-retired` handoff (same run; this session re-verified none of them except where the list above says so)

- **Merge of this branch**, the fifth of the six stack PRs, in stack order; the merge is the owner's go. The branch was cut before #222 to #224 merged; GitHub may report the PR as behind its base.
- **The two neighbouring corpus-count states, recorded on item 60 and left as found (owner's call, one decision each):** (a) with "Show retired" **unticked** and every role retired, the hint reads "No experiences yet. Click + Import résumé..." although retired roles exist; (b) the onboarding banner can say the corpus is ready beside a count that reads "0 experiences · N retired". Neither was changed: both are outside item 60's scope.
- **Item 60 stays `watching`.** The new regression test is `tests/ux/regression/test_20261209_corpus_count_retired.py::test_corpus_count_names_the_retired_cards_the_list_shows` (5 cases). Closing the item needs a `verified_by`; none was proposed by the record.
- **Not verified:** the other UX tests that tick "Show retired" (`tests/ux/regression/test_20260629_corpus_retire_and_busy.py`) were not run on this branch (a grep found no test asserting the count text other than the new one); the PNG screenshots were not checked for a visible count; no wiki page beyond a grep for `corpusCount`, `_corpusLiveCount`, `toggleCorpusRetired` and `live roles` was read for the old count text.

### Declared, not filed — carried from the `fix/corpus-count-retired` handoff (same run; this session re-verified none of it)

- **Classifier friction, no bypass:** the permission classifier refused one shell-run Python edit of the new test file; it was redone with the Edit tool (the run's rule: Edit and Write only for repo files).
- **The item's own wording was slightly off** ("empty hint"): the hint is right and the count is the odd one out. Corrected in the diagnosis and the item update.
- **Scratch only, not in the repo:** the red and green logs and the commit-message files in the session scratchpad.

### Decisions the owner owes, carried from the `fix/capture-cleanup-demo-state` handoff (same run; this session re-verified none of them except where the list above says so)

- **Merge of this branch**, the fourth of the six stack PRs, in stack order; the merge is the owner's go. The branch was cut before #222 to #224 merged; GitHub may report the PR as behind its base.
- **Should the snapshot's database read open the database read-only?** Today it is a read (`SELECT`) through the ordinary connection; whether that touches WAL sidecar files is **not verified**. Recorded on item 139 as a caveat of the final safety check.
- **`--purge-demo` deletes by name alone.** A real profile called `demo` would lose its rows and files under that flag (a default run never deletes pre-existing state). Accept, or add a guard? Also recorded as caveats: no runtime guard on an empty `DEMO_USER`; symlinked demo paths are untested; a second Ctrl-C skips the remaining cleanup.
- **A killed process leaves state** (no `finally` runs); the next default run refuses to start and names what is left, and `--purge-demo` is the one-command way back. Accepted as a declared limit; say if it should be handled differently.
- **Item 139 stays `open`.** Closing it needs a `verified_by`; the run proposed none, and a real capture run (app server, a browser, `.api_key`, paid calls) was not made. **Not verified:** that a run which fails midway now ends clean against the real app and database.
- **Not verified, from the implementer's reports:** that the tests' stub of `ensure_demo_user` matches the app's real user creation (read from `blueprints/users.py:128-153` and `onboarding/corpus_import.py:176-190`, not run); the implementer's own mutation check of the new tests (not run; the harness declined the first temporary edit and it was not retried, nor worked around); `os.path.lexists` behaviour on a failed stat (the code no longer relies on it, and a test patches `Path.lstat` to fail); behaviour on a case-insensitive filesystem for a user named `Demo`; and the effect of `SARTOR_HOME` (the file paths follow the repo root, the database path follows `sartor_home`).
- **The monthly screenshot workflow runs this script** (`.github/workflows/capture-smoke.yml:93`, `--headless --smoke`); that consumer was checked when the fix was first built, and **was not re-checked after the refuse-to-start change** (a fresh checkout holds no demo state, so it should not refuse; not verified). Item 199, carried below, asks whether that schedule stays.
- **Item 133 (no way to delete a candidate profile) is untouched:** this fix is a script-private removal of one fixed username and does not pre-empt it.

### Declared, not filed — carried from the `fix/capture-cleanup-demo-state` handoff (same run; this session re-verified none of it)

- **The script was never run and no browser or server was started;** nothing touched the real database, `configs/`, `resumes/` or `output/`.
- **Declared gaps of the script itself:** the files are looked for under the checkout and the database at `sartor_home` (these differ when `SARTOR_HOME` is set); file names match case-insensitively on Windows while the database match is exact; `write_priya_docx` overwrote a pre-existing `resumes/demo/priya_master.docx` before the refuse-to-start rule (now a default run refuses first).
- **Item 139's toml `refs` line numbers have drifted** (`:408` and `:536`, now about `:411` and `:542` and shifted again); not edited.
- **Scratch only, not in the repo:** the commit-message files and logs in the session scratchpad.

### Decisions the owner owes, carried from the `fix/console-smoke-cost-copy` handoff (same run; this session re-verified none of them except where the list above says so)

- **Merge of this branch**, the third of the six stack PRs, in stack order; the merge is the owner's go. The branch was cut before #222 to #224 merged; GitHub may report the PR as behind its base.
- **Paste the corrected cost figures into two files the run was told not to edit (owed, text is ready):** `AGENTS.md:274` still reads `~$0.30-0.40, all 4 rubrics × 3 fixtures` and `docs/dev/architecture.md:980` still reads `~$0.30-0.40 per full run under Sonnet 5`. The dossier `docs/dev/diagnosis/console-smoke-cost-copy.md` (its "Owed by the owner" block) and item 134 hold the replacement text: `from about $0.55 to $0.60, every rubric × 3 fixtures` for the first, `from about $0.55 to $0.60 per full run under Sonnet 5` for the second. `AGENTS.md:273` (`~$0.35-0.40`) is correct; "from about $0.35 to $0.40" would match the console's wording. No wiki page cites these figures.
- **The one-fixture cost bands are not verified for a real seeded fixture.** They rest on synthetic fixtures (the run-one and tune-one bands in the console table), while those actions run on a real seeded fixture. The caveat is on item 134.
- **The full-run figures are estimate floors, not a measured run** (not verified): the one recorded smoke measurement is about $0.37 against a floor of $0.3431 (about 8% over, `evals/README.md`, `CHANGELOG.md`), so the 10% headroom is that rounded up; for the full run there is no measured run and the headroom is an extrapolation. Keep the full half of this change, or revert it and keep the smoke fix?
- **Two judgment calls the implementer asked to have checked** (the re-review found no problem with either): the one table in the template (a bigger change than editing strings; it makes the sites impossible to drift apart and is what the test pins); and the correction of the `evals/README.md` sentence on pipeline calls beyond the three lines named.
- **Not verified:** whether `evals/README.md` lines 955 to 956 (a `≈$0.60 full` figure the first report called stale) were among the README lines the round 1 corrected; the round 1 report names line 44, the 2x gate sentence, the Cost table and footnote, and the "pipeline calls" sentence.
- **Item 134 stays `open`.** Closing it waits on the two pasted lines above.

### Declared, not filed — carried from the `fix/console-smoke-cost-copy` handoff (same run; this session re-verified none of it)

- **Hook and classifier friction, no bypass:** `block-doubled-backslash` blocked two Bash commands (a grep with escaped dollar signs); both were redone with the Grep tool. The auto-mode classifier denied one Python heredoc patch of the dossier before it ran (nothing was written); the edits were redone with Edit.
- **An Edit whose `old_string` ends in a space can lose that space** (it produced `groundingsignals`, found by the reviewer); the fix anchors the edit on the following text, and a test now fails where two pieces of the joined help text meet without a space.
- **Built while the gate waited on memory** (1.96 to 2.08 GB free); the memory wait is recorded in the previous handoff's recurrences.
- **Scratch only, not in the repo:** the throwaway node script that rendered the help text, in the session scratchpad.

### Decisions the owner owes, carried from the `feat/eval-keep-generated-text` handoff (same run; this session re-verified none of them except where the list above says so)

- **Merge of this branch**, the second of the six stack PRs, in stack order; the merge is the owner's go. The branch was cut before #222 to #224 merged; GitHub may report the PR as behind its base.
- **The extraction-retry rate, before the paid calibration run (replaces the older "worth a look before the full run?" bullet below):** the cause is known for 12 of 13 rejected first replies, the handle-leak guard on `keyword_placement` prose, which is item 140's leak. **Decide:** reduce it at the source (a prompt change and a `PROMPT_VERSION` bump, its own branch, an eval before and after), or accept about one retry per two cells and budget for it (the last sweep paid $0.0939 for the 13 retries and $0.0896 for the 13 rejected first replies). **Check first, not verified:** whether item 140's prompt fix was already in `prompt_version 2026-10-17.2`, the version the sweep ran under.
- **Item 203 (filed, open, `decision_owner = "agent"`):** the call log records `rejected_retried` but not why. A small build on `analyzer.py` (a gated surface, so the consumer list comes first): one field on the rejected row naming the error class, guard name, field paths and matched handles, no candidate text. Best landed before the paid run; whether to do it first is the owner's call.
- **Count correction:** 13 rejected of 28 first-pass calls (24 cells plus 4 pairs; 0 of the pairs). The older "13 of 24" counts cells only; cite `docs/dev/diagnosis/extraction-retry-rate.md`.
- **Seen and not examined (in item 203):** every extraction row reports 0 cached input tokens though a code comment says the retry hits the prompt cache (the prefix is about 2.6k characters, which may be under the model's cache minimum: a guess); the 4 pair fixtures may run with the guard inert (not checked against the pair fixtures' context).
- **What is hand-read before paying, now that the runner keeps the text:** the previous handoffs asked to decide what to read, or whether the runner should keep the text, before paying. The runner now keeps the texts and the unusable judge replies; what the owner reads of them is still the owner's decision. **Not verified:** a real run writing the sidecars.
- **Raw judge replies for successful parses are not kept** (about 900 extra files on a full golden run, the implementer's estimate, for text the record already holds parsed; `judge_request_id` joins to the call-log row). Keep, or leave?
- **Declared limits of the sidecars:** the relative sidecar path is at most 167 characters (148 with today's rubrics), so on Windows without long paths an output directory longer than about 90 characters can fail to write texts (the record survives, with the reason in `sidecar_errors`); a text written just before a cancel mid-fixture, with earlier records in the run, has no record pointing at it; a golden fixture name outside the safe character set is shortened and hashed (the stem rule was not measured over the 132 golden names).
- **A behaviour change outside the sidecars to keep or revert:** `_grade` raises `_UnusableJudgeReply` where it raised `IndexError` or `AttributeError`; no record outcome changed.
- **Item 194 stays `open`.** The full calibration run, its mode, `scenario_misaligned` and the spend cap are carried below, unchanged.

### Declared, not filed — carried from the `feat/eval-keep-generated-text` handoff (same run; this session re-verified none of it)

- **Hook friction, no bypass:** one Bash call was blocked before it ran (`block-doubled-backslash` and `block-long-bash-command`, a heredoc append of the test class); the tests were written with Edit instead. The witness hook paused the first Edit or Write after each subagent hand-back (item 169's class), each cleared by re-running the identical call.
- **The first tip gate was run under the 2.5 GB start rule the orchestrator had been holding to, at 2.21 GB free, on the owner's word** ("run the gate now", chat, 2026-12-10 01:54Z); it ran to completion. The gate waited for memory from 2026-12-10T00:10Z (free memory read 1.96 to 2.45 GB at every reading; no process of this session was running).
- **Scratch only, not in the repo:** `p4_probe.py` and the commit-message files in the session scratchpad.

### Decisions the owner owes, carried from the `fix/specifics-check-nonbullet-lines` handoff (same run; this session re-verified none of them except where the list above says so)

- **Merge of this branch**, the first of the six stack PRs, in stack order; the merge is the owner's go. The branch was cut before #222 to #224 merged; GitHub may report the PR as behind its base.
- **The orchestrator's six concerns about item 197, with the review's outcome (the owner asked on 2026-12-09 that these be kept for a later discussion; none is deleted because it was fixed, each says how it was settled):**
  1. **Years claims may be checked by nothing outside the golden set. Confirmed by the reviewer, then settled by rule A.** `compute_claims_report` has one caller (`evals/runner.py`, golden-v1 only) and is not a metric; `compute_fabricated_specifics` runs for every suite and in `evals/corpus_drafting_probe.py`; no product or dashboard code calls it. The first design (skip every years figure) did turn an inflated "15 years" from flagged into unflagged outside the golden set. Fix round 1 skips a years figure only when the role dates are readable and support it. **Residual:** tenure is readable only from a corpus-rendered source (any seeded fixture) or a golden fixture's own seed; a file-based fixture of another suite is unchanged by this branch.
  2. **The unchecked planning statement came from the orchestrator's brief, the third time this run.** The brief repeated the item's candidate fix as the design without asking where the claims report runs; the implementer noticed and said so. See the recurrences section: no fail-closed mechanism exists.
  3. **The narrower rule is a behaviour choice about a shared deterministic check. Open, the owner's call.** It was built safe by default (no `as_of`, no change), but the owner may prefer to hold the years half, or to keep the prose half only.
  4. **The prose-line rule is a heuristic. Partly measured.** Declared limits that stay: a non-tenure duration within the dates ("5 years of data") is skipped; an address line ending in a full stop is read; a summary with no final stop is missed; job-ad facts in a letter can flag; a wholly bold or italic line is not read; a numbered list is read only if its last item ends in a full stop; a line starting with an em dash, `+` or `>` is read as prose; tenure is read from all source texts joined. How often any of these occurs on real generated text is **not measured**: the golden fixtures' authored text showed 0 prose flags, which shows no false flag on clean text and nothing about recall, and **cover letters were not measured** (no generated letter is committed).
  5. **Comparability.** Not re-ruled by the orchestrator; what the record shows: the six pre-existing keys equal the old function's output on 132 of 132 golden fixtures with `as_of` supplied (those fixtures hold no years claim in a bullet), and prose results sit in new keys; a bullet that carries a date-verified years figure would count differently from before. Item 196's break (keyword overlap shifts on 95 of 135 seeds) stands.
  6. **Land before the calibration run, or not.** The owner's call. The check is warn-only and item 197 is `watching`. The orchestrator's lean before the review: the prose half is a clear gain, the years half only with the narrower rule; both landed, with the narrower rule.
- **Item 197 stays `watching`.** Closing it needs a `verified_by`; none was proposed by the record.
- **The dashboard help text was not changed.** The implementer proposed new wording for the `dashGroundedness` and `dashTileFlagged` help bodies and left it to the orchestrator; a `git grep` for the proposed words in `dashboard/templates/` finds only the tile and the "Other lines" fold, so the help bodies appear not to have been edited. Not verified beyond that grep. Apply it, or leave it?
- **The rendered tile and the "Other lines" table were not checked in a browser** (the implementer's statement). Whether any UX test renders a record carrying the prose keys is not verified.

### Declared, not filed — carried from the `fix/specifics-check-nonbullet-lines` handoff (same run; this session re-verified none of it)

- **Left true, not edited:** `tests/test_hardening.py:722-724` (a comment), `dashboard/README.md:87` and `CHANGELOG.md:9009` still read correctly after this change (the implementer's reading).
- **Hook friction, no bypass:** the `ruff-changed` hook refused the first red-test commit (RUF012, a mutable class attribute); fixed and re-committed. The witness hook paused the first Edit or Write after each subagent hand-back (item 169's class), each cleared by re-running the identical call.
- **Scratch only, not in the repo:** `measure_197.py`, `measure_197_detail.py`, `measure_197_r1.py`, `repro_197.py`, `verify_review.py` and `verify_r2.py` in the session scratchpad.

### Decisions the owner owes, carried from the `fix/seed-import-unknown-keys` handoff (same run; this session re-verified none of them except where the list above says so)

- **Merge of this branch**, after the two before it (`chore/board-closes`, then `fix/judge-source-field-issuer`); each merge is the owner's go.
- **Close item 192 after its PR merges?** It is `watching`. `verified_by` would be `tests/test_seed_import.py::TestUnknownEducationKeys` and `tests/test_golden_set.py::TestSeed::test_the_round_trip_comparison_still_notices_a_dropped_key`.
- **Widen the refusal beyond education? (not addressed, not filed)** The synthetic seed's skills carry `display_order`, `is_active`, `is_pending_review`, `source` and `tag_links`, which neither the exporter nor the importer reads; refusing unknown keys for every entity would refuse that seed. Education only was built.
- **A declared limit:** `validate_seed` accepts a non-list `educations` or a non-dict entry, and `import_seed` then raises a raw `TypeError` (loud; nothing is dropped silently). Not widened.
- **A stated decision:** a hand-made seed that carries `candidate_id` in an education is now refused (the importer sets it itself and never reads it from the seed); the refusal message lists the allowed keys. Keep, or allow it?

### Decisions the owner owes, carried from the `fix/judge-source-field-issuer` handoff (same run; this session re-verified none of them except where the list above says so)

- **Merge of this branch**, after PR #222 (`chore/board-closes`); each merge is the owner's go.
- **Close item 196 after its PR merges?** It is left open. `verified_by` would be the tests added in `tests/test_build_context_db.py` on this branch: `TestStudyFieldAndIssuerRendered` and `TestEducationAndCertificationLineEdges`.
- **Item 202:** should the product prompts be shown the field of study and the certification issuer? Today `<career_corpus>` carries neither and `<candidate_profile>` carries certification names and institutions only. A prompt-input change: its own branch, consumer list and eval.
- **The doubled field in the product rendering:** it prints the field twice when a degree already names it, and the degree placeholder in `static/app.js` invites that input. Fix, or leave? (In item 202 and the dossier.)
- **Figures before and after this branch are not comparable:** grounding and keyword-overlap figures from before this branch are not comparable with figures after it (keyword overlap shifts on 95 of 135 seeds; grounding overlap, the claims report and tenure did not move on the same seeds).
- **Correction owed, said in chat already:** the orchestrator's question for item 196 said the shared fix "changes product prompt input"; that was wrong for corpus mode (see the preamble).

### Decisions the owner owes, carried from the `chore/board-closes` handoff (same run; this session re-verified none of them except where the list above says so)

- **Merge of this branch**, first of the stack; each merge is the owner's go.
- **Item 201:** build the stale-profile-row repair, and when.
- **Before the paid calibration run:** its mode (assemble, generate or both); `scenario_misaligned` (accept about one cell in five, or re-derive); the spend cap (floor $22.25 assemble, $25.21 generate).
- **Epic 19:** close it, or keep it open for items 30 and 57 (both watching).
- **Item 25:** its premise is false (the server is threaded); close, or re-file for the freeze itself.
- **May item 184's run-size flags start before golden-v1 is frozen?** Not verified.
- **Observed, for the owner's information:** PR #216's red py3.13 check went green on attempt 2 of run `48255618096`, a pass on retry, so the item 46 timing flake is unproven and live. PR #218 merged with two failed non-required checks (the docs-site build job and the CodeQL results check); why the docs-site build failed on that PR was not examined. PRs #216 to #218 merged a minute apart without update-branch (each merge commit's second parent is the branch's own tip); under strict protection that needs an admin and `enforce_admins` is off; inferred from the parents, not confirmed.

### Decisions the owner owes, carried from the `chore/repo-defects-sweep` handoff (this session re-verified none of them except where the list above says so)

- **Merge of this branch**, last of the five.
- **Item 177 point 3:** whether to build the `min_*_score` thresholds `evals/README.md` now describes as not enforced.
- **Item 177 point 11:** it needs an edit to the handoff template, which is the owner's to direct.

### Decisions the owner owes, carried from the `fix/retired-applications-findable` handoff (same run; none re-verified here)

- **Merge of this branch**, after the three before it.
- **Whether to close item 131.**

### Decisions the owner owes, carried from the `fix/profile-edits-reach-ai` handoff (same run; none re-verified here)

- **Merge of this branch**, after PRs #215 and #216.
- **PR #216's red check:** re-run the py3.13 job, or have `tests/test_hardening.py::TestWriteContextAtomic::test_reader_never_observes_a_partial_file` looked at first (run `48255618096`; read as a timing flake, not proven).
- **Item 130 follow-up:** whether to add a one-time repair for profile rows that are already stale, and whether to close the item.
- **The held Notes user doc** named in item 130 was not written.

### Decisions the owner owes, carried from the `chore/release-rehearsal-path` handoff (same run; none re-verified here)

- **Merge of this branch**, after PR #215.
- **The console steps in `docs/dev/releasing.md`:** a pending publisher on TestPyPI and on PyPI, the `testpypi` and `pypi` environments, a required reviewer on `pypi`.
- **When to rehearse:** the first TestPyPI run needs a pre-release version in `pyproject.toml` (it is `1.0.9` now), which is part of the cut and is not started.

### Decisions the owner owes, carried from the `fix/wheel-install` handoff (same run; none re-verified here)

- **Merge of this branch and the stack behind it** (each PR, in order; each later one needs `gh pr update-branch` and a CI pass after the one before it merges).
- **Make "Wheel build + install smoke" a required check** (branch protection, owner-only).
- **Item 199:** add an API key secret for the screenshot workflow, build a key-free demo import, or drop the monthly schedule.
- **Item 200:** Windows and macOS test jobs; a triage branch for the 46 high CodeQL alerts; a Dependabot `docker` entry.
- **Item 171 stays untouched** by owner direction (17 Dependabot PRs open).
- **PyPI and TestPyPI console steps** (item 3): pending publishers and the two environments; `docs/dev/releasing.md` is rewritten on the next branch of the stack.

### Decisions the owner owes, carried from the item 195 session (this session re-verified none of them except where the list above says so; 'this session' in the bullets below means that session)

- **Push, PR and merge of this branch** (outward-facing on a public repo: code, tests, golden data, docs; no personal data).
- **Item 196, before the full run or not:** the judge's source résumé drops the study field and certification issuer, so true details read as invented. A fix changes a shared rendering (`db/build_context.py`) that product prompts also read.
- **The calibration run's mode** (assemble, generate, or both): tenure computes the same in both; only assemble was tested against the judge.
- **Item 195, close or keep open:** `verified_by` would be `tests/test_hardening.py::TestComputeClaimsReport`, `tests/test_eval_runner.py::TestClaimsReportInPayload` and the dossier's check sections.
- **The posting rewrite:** the rule says it is not needed for readable scores; rewriting for realism remains the owner's call, and only before the full run.

### Decisions the owner owes, carried from the item 194 scope 3 session (this session re-verified none of them except where noted above; 'this session' in the bullets below means that session)

- **`scenario_misaligned`: accept about one cell in five, or re-derive the scenarios? (new, owner's call)** 5 of 24 sampled cells (20.8%, Wilson 95% about 9% to 41%) skipped the iteration rubric in assemble mode because the simulated edit's target text is not in the generated résumé (`evals/runner.py:1193-1207`). Why it is missing was not examined. Re-deriving scenarios changes cells, and **a cell change after the full calibration run is forbidden**, so the choice has to be made before that run. By level in the sample: entry 1 of 6, mid 0 of 6, senior 2 of 6, lead 2 of 6 (counts, not a trend).
- **The grounding judge has no current date (new, found, untested cause; item 189's input):** see the preamble. Add the date to the judge payload before the full run, or accept that a correct years claim can score as an invention? The test is about $0.17 and needs the owner's spend approval. The owner declined it for this branch and handed it to item 189.
- **The full calibration run (new, a spend ask):** floor $22.25 in assemble mode, $25.21 in generate mode (retries excluded; the estimate ran 8.5% high on the subset), 132 fixtures. One mode or both, and what is hand-read: a result record keeps neither the generated text nor a judge parse failure in the call log, so decide what to read (or whether the runner should keep the text) **before** paying.
- **Judge-to-judge agreement is now item 189's (new, moved by the owner):** nothing measures it; no second judge exists and `--model-override` cannot move `JUDGE_MODEL`.
- **`analyze_extraction_retry` on 13 of 24 cells (new, unexamined):** 54% of cells, 0 of 4 pairs, $0.0939. Worth a look before the full run? It is also why the extraction call's measured mean moved.
- **The `costs.json` means now lean on golden-v1 assemble runs (new, declared):** the aggregate has no window or trace filter, so for several kinds (`iterate_clarify`: 4 rows became 23, `generate_cover_letter` 28 became 56, `recommend` 97 became 125) the committed means mix the sweep with earlier rows. Re-measure whenever the mix matters.

### Decisions the owner owes, carried from the item 194 findings 1 and 2 session (this session re-verified none of them; 'this session' in the bullets below means that session)

- **Whether to try `AUTHOR_EFFORT = "low"` (carried, owner's call):** the owner kept `medium`; a different effort would mix recorded settings across cells unless all are regenerated.
- **Did the cut-off `sales-senior` request bill? (carried, unknown):** the call log cannot say; the provider's usage page can. If it did, true spend is a little above the logged $11.2104.
- **How a pair is graded, and whether results pool across pairs and cells (steps 8 and 9, carried):** the 36 pairs exist; their `expected.json` says the gate is grounding and no invention, not callback, and sets no keyword-coverage minimum, but no code enforces `min_*` keys and the judge sees the whole dict.
- **Per-field results are directional only (carried, a stated limit of the design):** the binomial rule (5 discordant cases in one direction for a one-sided p below 0.05) cannot be met inside one profession (4 cases) and is marginal inside a group (about 24). Written in design doc 6.4.
- **Re-read before relying (carried):** the DDaT ladders for roles other than software developer and the OGL v3.0 text are still unread. The licence forbids the possessive form of the O\*NET name; other prose in the repo may still use it.
- **Pair `transferable` terms are authored, and I re-picked one (new, declared):** `electrician-senior-to-hvac-technician-mid`, `customer` to `installation`, because the regenerated electrician-senior résumé no longer contained `customer` and no skill name was in both documents. `installation` is in the résumé's "Lighting installation" skill and the posting's "thermostat installation". A different reasonable pick exists; the choice is a judgment, not a derivation. (The three re-picked on the previous branch stand.)

### Decisions the owner owes, carried from earlier sessions (this session re-verified none of them)

- **The level ladder and the non-tech levels are authored, not sourced (new, accepted 2026-10-21):** every rule in `manifest.json` has `rule_source = "authored"`; the DDaT ladders for these professions were not read. Revise if a source is found.
- **Opus 5.5 as the author, and no fallback model (new, declared):** chosen by the owner outside both arms of item 137's comparison; a fallback would make the recorded model wrong for the text, so a refusal raises and writes nothing.
- **Four `lean` statements and the `flows` group for the judge kinds are authored, not measured (new, owner's call):** `clarify`, `iterate_clarify`, `generate` and `generate_cover_letter` carry `lean = "false_positive"` with a `lean_why` that cites a rubric rule or `AGENTS.md`; both judge kinds sit in `flows` because the end-to-end flows are what call them. Accept or revise.
- **A bad `--max-spend` value exits 2 (new, owner's call):** that is argparse's usage error, the same code as "a grading failed". The README says so. A distinct code would need a custom error path.
- **`--estimate` under `--model-override` is approximate (new, declared):** the token means were measured on the pin and are priced at the candidate model. The README says so.
- **The plan counts `iterate_clarify` even when the scripted edit does not land (new, declared):** a `scenario_misaligned` run skips it. The plan is a plan, not a prediction; the tie test uses a résumé that contains the edit.
- **How the dashboard shows a slash-bearing `case_id` (carried, deferred to step 8):** the form is now `golden-v1/<cell>--<industry>`; no dashboard code reads `case_id` today (grep, `docs/dev/blast-radius/eval-catalog-skeleton.md` and `eval-dataset-format.md`).
- **The wiki scribe wrote overstated prose again (carried class of items 168 and 178):** this session 5 defects on `eval-harness` (fixtures called "generated", `_check_mode` said to select the mode, `PREDICATES` said to define the traps, `REACHABILITY` said to pair cells with routes, an unsourced prediction), caught by my review before the auditors; one more unsupported claim was in a sentence I added myself and the auditor caught it (`docs/wiki/log.md`). The auditors' catch rate is unmeasured again because the review ran first.
- **Carry sartor's producer-id recipe to spolia (carried, owner's call):** `call_identity.producer_id` (recipe version 1: call kind without `_retry`, prompt hash, answering model else requested, request settings; `sha256:` form) is built and tested. Spolia's P-0004 (agent identity and producer id) is reserved and unwritten, and the owner said sartor learns from the siblings and is outside Isidium's scope. Sending it is a proposal the owner carries (spolia `docs/proposals/README.md`); nothing was written into another project's repo.
- **Dashboard embeds whole raw rows (carried, owner's call):** `dashboard/templates/dashboard.html:2019` puts the last 200 rows in the page, so the two 71-byte hashes add roughly 28 KB (arithmetic, not measured). Trimming the embed is a dashboard change; left.
- **Judge rows keep `run_id ""` (carried, owner's call):** giving them the fixture's `run_id` would change `_run_trace` (it drops empty `run_id`) and `/api/run/<id>`. The trace and case ids carry the join today.
- **`cost_usd` on the iteration records (carried, found, not changed):** `_run_iteration_phase` recomputes it later, so those records include the `iterate_clarify` row and the other rubric records of the same fixture do not. Align them, or leave?
- **A hand-edited prompt lock passes (carried, C-11, owner's call):** `scripts/prompt_lock.py --write` refuses a changed hash under an unchanged version, but editing the hash and the version by hand in `evals/prompt_hashes.json` passes. Comparing the lock against `origin/main`'s copy would close it and is fragile on shallow CI clones. Not built.
- **User-prompt templates are unhashed (carried, declared, UNENFORCED):** about 25 inline f-strings with dynamic content; a change there still relies on the convention.
- **The mypy-strict roster is not gated for a new root module (carried, found by experiment, owner's call):** see recurrence 2.
- **Make the gate refuse untracked files (carried, item 52's class, owner's call):** the local gate passed while CI failed because the new files were untracked and several checks read `git ls-files` (recurrence 6). Candidate: `scripts/gate.py` refuses, or loudly warns, when `git ls-files --others --exclude-standard` is non-empty. Item 52 holds the mechanism choice; nothing was changed in `gate.py`.
- **The eval redesign: all eight section 8 decisions and the four follow-on questions (9 to 12) are ANSWERED (recorded in `docs/dev/eval-redesign-design.md` section 8).** Open follow-ons: (a) **USAJOBS: decided 2026-10-27, no fetch** (design doc 6.5). (b) **NYC Jobs:** not targeted (Q12); its open-data statute ruling is parked. (c) With no gold labels (decision 5), step 9's calibration is judge-to-judge agreement only, which shows consistency, not correctness. (d) Haiku 4.5's status was not re-checked; re-check before step 9 picks the judge. (e) Tier sizes (21 / 12 / 96 fixtures plus the pairs) and the per-arm cost are still proposals; step 3b's calibration run measures them.
- **Item 137, what is left (updated):** the A/B itself (step 11 of the build order, item 137 under epic 180, depending on item 190; pre-registered on the full run with the four answers already recorded); the subagent pins (`agents/*.md`, after the product decision); how soon to move off Haiku 4.5 (past its earliest retirement date, still Active, no notice listed; it is also the eval judge and two subagent pins); the stale "no Haiku 5" sentence in `CHANGELOG.md`'s 2026-07-05 entry (a dated record, not edited). Opus 5.5 is now priced as the dataset author's model, with no `THINKING_POLICY` row on purpose; an Opus 5.5 *product* call would still need the policy chosen by probing the API.
- **The `analyze_*` user-prefix breakpoint (carried, Finding 2):** cents over five months, written for a `generate` that rarely follows in
  product. Drop it on product synthesis, keep it, or leave it? A behaviour change in `analyzer.py` with its own branch and eval.
- **`commands/bench.md:20` (carried):** it describes six call-log fields no row carries yet (they start appearing with the next logged call).
  Edit the line, or leave it until rows exist?
- **The 89 top-level result files (carried, replaces "the 88"; owner's call):** none was verified to be a real paid run. Worth checking before they seed the A/B baseline?
- **Item 179, close or keep open (carried):** needs a `verified_by`: the regression test
  `tests/test_eval_runner.py::TestRunSuite::test_run_suite_default_out_dir_follows_patched_results_dir` and the `pytest_sessionfinish` check in
  `tests/conftest.py`. Keep open if you want the check shown to fire under `-n auto` first.
- **The 337 quarantined files (carried):** delete `evals/results/_test_stubs_quarantine/` whenever you do not want them; nothing reads it.
- **Model override on the console route (carried, owner's call):** `POST /api/tune/run` (`blueprints/diagnostics.py`) takes no model override; the
  flag is CLI-only. Wanted in the browser, or is the CLI enough for the A/B?
- **`_load_baseline_scores` ignores `eval_mode` (carried, not touched):** an assemble-mode run still seeds a generate-mode run's baseline. A
  different population problem from candidates; file as an item, or leave?
- **A gate for "every baseline view skips candidates" (carried, C-11, owner's call):** nothing enumerates the dashboard's aggregations, so a NEW
  baseline view that forgets `is_candidate_record` would pass every test. A test that walks the aggregation functions is possible; not built.
- **`LLMConfigurationError` for an unlisted model (carried, owner's call):** it fails closed, but the type's name and message read as a credential problem. A dedicated subclass or a plain `ValueError` would be clearer; the cost is the 19 handlers keyed on `LLMResponseError`. Not changed.
- **Item 178, which mechanism, if any (carried):** the cite check passes a line cite whose content moved; 17 bare line cites remain allowed. Not built.
- **Item 65, the class (carried):** the counter will re-diverge on the next scoped pass.
- **Item 168 (carried):** one full-window data point for the Sonnet auditor, no Haiku comparison and no per-call cost.
- **Item 175, close or keep open (carried):** needs a `verified_by` (the probe re-run in `docs/dev/diagnosis/llm-call-provenance.md` plus the two new test files) or a `closure_exception`. Follow-ons D-2 and D-4 in its blast-radius dossier are not filed.
- **Item 140, close or keep open (carried):** the original `b180` carrier has not reproduced in 31 letters.
- **The Pipeline tab mixes eval and product spend (carried):** `dashboard/routes.py` filters only by date, user and model. Product question, not filed.
- **Item 25 (carried):** its premise ("single-threaded `app.run()` freezes the app") is false; the server is threaded. Stay deferred, close, or become a new item for the freeze itself (never observed)?
- **Item 177, points 12 and 13 (carried):** 12 is the unaudited production exposure of the optimistic context read to the Windows `PermissionError`; 13 is the false "a real `POST /cancel` couldn't be serviced" rationale. Points 2 to 11 are untouched.
- **Item 7, six remaining decisions (carried):** the 12 merged files; the 15 draft-list FOLD files; the 2 PARTIAL rows; batches C and D (24 files); whether to apply the sweep's STALE flags; closing item 7 and deleting `memory-backup-2026-10-18`.
- **Item 176 (deferred by the owner):** the 44 fold-ins and the 26 unhomed leftover lines. Nothing started.
- **The app-side race (carried, not fixed):** a Save-and-continue during an in-flight arrival draft can lock Generate behind "You changed your composition after approving it". C-10 territory.
- **Item 171, Q1 to Q4 (carried):** auto-merge for the auto classes; the 2026-08-07 docs-site alert carve-out; the four Actions majors before the tag; a merge queue or the squared CI cost under `strict: true`.
- **The `EnterWorktree` question (carried):** may agents use the harness worktree location inside the repo?
- **Item 145, branch 2's start (carried):** the C-2 wording, the PEP 668 fallback, whether bare `sartor` runs `up`, whether `sartor` is free on PyPI, separate native and container data.
- **Item 10 and the alpha (carried):** item 3 (GitHub toggles), item 7, and the owner's alpha approval.
- **Whether to file a gate for the per-branch wiki obligation (carried, C-11):** possible, not built; it changes `scripts/gate.py`, a C-10 gated surface.


### Declared, not filed — carried from the item 194 scope 3 session (this session re-verified none of it)

- **Plan-gate friction, no bypass:** the interrogative witness paused the first `Write` after a prompt three times (the plan file, the sweep driver, the analysis script), each cleared by re-running the identical call after checking the prompt was a directive or a continuation of the approved plan; `ExitPlanMode` ran in its own message after the plan Write. `verify-binary-on-path` blocked one Bash call that used `free` (not on PATH); nothing ran, and the retry dropped it.
- **The notification's exit code was the wrapper's, as the memory says:** the pilot, the sweep and the gate each wrote their own marker (`PILOT_EXIT=2`, `SWEEP_DONE` then `SWEEP_PROC_EXIT=0`, `GATE_EXIT=`), and those were read, not the notification. The sweep ran in one `run_in_background` call carrying `timeout=600000` for far longer than ten minutes without being killed.
- **The driver held the laptop awake in-process** (`SetThreadExecutionState`); whether that is what prevented Modern Standby, or nothing tried to sleep, was not tested.
- **The working directory drifted** into `evals/golden/golden-v1/fixtures` after a `cd` in a command that ran there (the harness announced it); later commands used absolute paths.
- **The gate started with 1.21 GB free against a 1.00 GB floor.** See the preamble for how it ended.
- **A Pyright hint run on the scratch analysis script** reported `list[... | None]` typing for two `mean` calls on lists already filtered for `None`; scratch, not fixed. The unused-argument hints on `tests/test_eval_spend.py` lines I did not touch are old.
- **Scratch only, not in the repo:** `sample.py`, `logtotal.py`, `rehearse.sh`, `pilot.sh`, `sweep.py`, `sweep.sh`, `readrun.py`, `analyze.py`, `gate.sh`, `build_handoff.py`, `fixtures.txt`, `progress.log`, the commit message files and the red/green logs, in the session scratchpad. The 28 result files are under `evals/results/calibration-2026-10/` (gitignored) and each has a `runner.log`.

### Declared, not filed — carried from the item 194 findings 1 and 2 session (this session re-verified none of it; any 'this session' wording refers to that session)

- **The employer pool is accepted for v1 (owner, 2026-10-29).** 216 roles use 59 invented employer names, 32 of them in two or more professions ("Riverbend Health Network" and "Ironbridge Co" in 8 each); only 5 of the 24 facts files name their own employers. The owner's reason: invented names in a backend eval dataset, no effect on any score. I know of no eval check that reads employer names except the grounding source union; I did not audit every check. A fix (an `employers` list of at least three names in the 19 facts files that lack one, which `_employers_for` already honours) would redraw the employers of 76 of the 96 cells, about $6, and belongs in a `golden-v2`. **The calibration run (item 194 scope 3) scores this set, so any cell change has to land before it.**
- **The status check is a word list** (`check_jd_credential_status`, `evals/golden_set.py`): a JD sentence with `certif|licen[cs]|credential|endorsement|accredit` and "prefer" is refused when no `needs` brief asks for a preferred credential. It misses a paraphrase ("ideally", "a plus"), cannot tell which credential a sentence means, and does not catch a credential called required twice or a second credential required. **Unenforced** for those. Three hits of the facts-based rule were read and are not contradictions (a "Licensure and qualifications" heading in `product-mgmt-senior` and `web-backend-senior`; a negation in `ux-design-senior`).
- **The entry cap is checked by the gate's tests, not before a paid request:** a profile carries names, issuers and years, not which credential is entry-tier, so `_certification_problems` cannot check it. **Unenforced at the point of spend.**
- **Observed, not changed:** `logistics-driving-lead` dates all four credentials 2011 (the year of the first role), including a Dispatch Coordinator Certificate for a supervisor role that starts in 2018. The profile is unchanged by this branch and the cap rules allow it. It reads oddly; whether to tighten the cap for the top tier is the owner's call.
- **I quoted a cost from a regex before running the rule over the whole matrix.** About $0.6 for finding 2 came from a 9-hit scan for "preferred" near a credential word; the broad "credential word in about/duties" rule flagged 35 cells (most consistent; some false positives such as "licensed electricians"), and the facts-based rule flagged 4. The union cost $1.85. Recorded in the memory `paid-generation-ladder`.
- **The builder diff found 23 stale profiles, not the 22 I predicted** (`electrician-senior`: the entry draw moved, and the sorted hand-out shifted a mid-tier year). Every difference in all 23 was a certification year (31 changes), which also shows the hoisted phrase constants left the briefs byte-identical.
- **Three cells needed one rewrite** (`accounting-senior`, `carpenter-foreman-lead`, `logistics-driving-lead`; 29 requests for 26 cells). All three are finding-2 cells, which is consistent with the new check firing on a first reply, but the cell records keep attempts and not the failed text, so that is an inference.
- **The first gate attempt was killed by Claude Code's low-memory reaper** at the `pytest -m "not ux" -n auto` step (free RAM 1.70 GB; the log's `GATE_EXIT=1` was the wrapper's exit). It was not restarted until the owner asked; the second ran clean (see the preamble). Memory notes `shared-machine-oom-kills-bg-runs` and `background-bash-kill-ceiling` apply.
- **A shell loop reported success from its own counter** ("removed 26") while every `git rm` had failed: the cell list was written by Python on Windows with CRLF line endings, so each path ended in `\r`. `ls` showed all 96 cells still present; the loop was rerun with the `\r` stripped and with the counter incrementing only on success. Recorded in the memory `paid-generation-ladder`.
- **The working directory drifted** to `evals/golden/golden-v1` and then `fixtures` after a `cd` in a command that ran there; later commands used absolute paths or an explicit `cd /c/Dev/sartor`.
- **Two processes I did not start are still running:** an orphaned `sh.exe` under `pytest-7339` and its `isidium.signer.page` children (since 2026-10-28). Nothing this session started is left running.
- **Plan-gate friction, no bypass:** the interrogative witness paused the first `Write` after a prompt (twice, on the plan file), each cleared by re-running the identical call; `ExitPlanMode` was refused once by `plan-write-landed` because the paused Write had not landed, and the Write and the `ExitPlanMode` were then run in separate messages. `control()` in `tests/_controls.py` takes a second argument (`what`); Pyright caught the one-argument calls I first wrote.
- **Scratch only, not in the repo:** `regen_cells.txt`, the commit message files, the red/green and sweep logs, and `build_handoff.py` in the session scratchpad. Every audit script was an inline `python -` run.

### Declared, not filed — carried from the item 194 scopes 1 and 2 session (this session re-verified none of it; any 'this session' wording in the bullets below refers to that session)

- **The gate's memory preflight refused three times** (0.45, 0.60 and about 1.1 GB free against a 1.00 GB floor), with WSL (about 1.5 GB), Chrome, VS Code, Spotify and NordVPN the largest users; none was started by this session. The owner chose to run at the margin; the gate was retried only on a preflight refusal. Memory notes `shared-machine-oom-kills-bg-runs` and `never-suggest-wsl-shutdown` apply.
- **A detached `( ... ) &` job inside a background Bash command makes the harness notification fire at once** (the wrapper exited). The job's own log marker (`SWEEP_EXIT=`) was read instead, and a PowerShell waiter on that marker was used for a time-bounded wait. This is the known class in memory `background-bash-kill-ceiling`; run the real process as the foreground of the background command next time.
- **The first paid cell was paid for three times** ($0.0877, $0.0956, $0.0870) because three builder faults were found one at a time by hand-reading it. The free whole-set audit would have shown them together. Recorded in memory `paid-generation-ladder`; the point-of-spend guard covers two of the three (see the recurrences section).
- **Pyright reported `_certification_problems` undefined** between the two edits that added it and its call site; mypy and the tests are the authority.
- **Scratch only, not in the repo:** `consumers.py`, `compare.py`, `predict.py`, `diff3.py`, `cert_years.py`, `audit_titles.py`, `audit_titles_narrow.py`, `entry_residue.py`, `patterns.py`, `pair_terms.py`, `fix_terms.py`, `missing_cells.py`, `sample_plan.py`, `pick_sample.py`, `rm_stale.py`, `gate_retry.sh` and `build_handoff.py` in the session scratchpad, and the two discarded `electrician-lead` outputs.

### Declared, not filed — carried unchanged from earlier sessions (this session re-verified none of it)

- **A pipe hid a failing check and a commit shipped it.** `python -m mypy . | tail -1 && git commit` committed with one mypy-strict error (`__exit__ -> bool`); the next commit fixed it. See the recurrences section. The gate would have caught it at close-out.
- **`python -X utf8` does not reach child processes.** `tests/test_doc_links.py`, `test_doc_frontmatter_gate.py` and `test_doc_single_home_gate.py` failed with `TypeError: ... 'NoneType' and 'str'` under `-X utf8`; they pass with `PYTHONUTF8=1`. In the memory notes.
- **`verify-binary-on-path` false-BLOCKed a commit message with an apostrophe** (item 53's class). Worked around with `git commit -F <file>`, a message written with the Write tool.
- **The interrogative witness paused edits four times** on directive work (the plan stub, a wiki edit pair, a log entry), each cleared by re-running the identical call; a subagent hand-back re-arms it (item 169).
- **A background command's notification reported exit 0 within seconds** while the gate it had launched ran for many minutes (the wrapper's exit, not the gate's). The log's own `GATE_EXIT=` marker was the evidence. A later watcher was reaped under memory pressure and not restarted.
- **The sibling-repo conventions were not re-read this session.** The catalog entry format still follows the earlier subagent report (see the carried section). The `exempt` entry for `dataset_author` uses the format as built.
- **The mypy 'annotation-unchecked' notes** in `tests/test_composition_staleness.py:145` and `tests/test_regenerate_cover_letter.py:278` are pre-existing and not errors.
- **Scratch only, not in the repo:** `make_pilots.py`, `mutate_runner_seeds.py`, `mutate_author.py`, `mutate_reach.py`, `show_fired.py` and `build_handoff.py` in the session scratchpad; the `claude-api` skill was loaded for the Opus 5.5 request rules.

### Declared, not filed — carried from item 182's session (no session since has re-verified it)

- **The sibling conventions came from a subagent.** The entry format's `schema`/`kind` head, the no-floats rule, filename-is-key and the length rule for an exemption reason are as an Explore subagent reported them from spolia, the factory and isidium; the dossier and design doc cite them as reported. Re-read the siblings at source before step 3 extends the format.
- **The tables the dossier rests on were checked, not trusted:** the 26-site table was re-derived by my own AST script (`sites.py`, scratch), and the registration-surface report was confirmed by running the tests it predicted (66, then 314 passed).
- **Two Bash calls were refused with "The server-side auto mode classifier gave no verdict"** (the first `check_handoff_pointer` and the first `--event consumed`); each ran on the identical retry and nothing had run before. The previous handoff recorded the same refusal once. Cause not examined.
- **`verify-binary-on-path` blocked a bare `ruff` / `mypy`.** Use `python -m ruff` and `python -m mypy`.
- **`python -m scripts.check_doc_links` fails** with `ModuleNotFoundError: check_doc_frontmatter`; run it as `python scripts/check_doc_links.py`.
- **Pyright (the IDE) reports unreachable-code hints in `run_suite`** because `stop_reason` is rebound through `nonlocal` in `_cancelled`; mypy and `test_a_run_stops_before_the_next_phase_once_the_cap_is_reached` are the authority.
- **A blanket `sed` over my own entries (UTC date to local day) also changed one correct UTC timestamp** in item 181. I grepped for `Z`-stamps, found it and restored it before committing. No gate would have caught it.
- **`/wiki-lint` was not run as the command.** I ran its structural checks with a throwaway script over all 42 pages: 0 real errors, 0 warnings, and one false positive on the literal text `[[wikilink]]` inside backticks in `docs-information-architecture.md` (untouched by this branch).
- **`run_suite` names its result file to the second and appends** (memory note `reference-run-suite-result-file-same-second`): a test that runs it twice must give each run its own `out_dir`.
- **Scratch only, not in the repo:** `mutate_catalog.py`, `mutate_runner.py`, `sites.py`, `wiki_lint_structural.py` and `build_handoff.py` in the session scratchpad.
- **The wiki audit covered changed hunks only;** `evals/README.md`, `SECURITY.md`, the design doc and `CHANGELOG.md` were edited by hand and not audited.

### Declared, not filed — carried from item 181's session (this session re-verified none of it)

- **The first full-suite run overlapped my own edits** (a detached subshell run, no completion notification, an empty log until it finished). It found two real failures that I fixed (the `py-modules` roster; two wiki cites of a removed function), and is not evidence for the final tree. The gate run in the preamble is.
- **Spolia's files were uncommitted and moving** (branch `design/item-279-weights-and-model-map`, many modified items and new evidence notes) when I read them. Every convention cited from them is dated 2026-10-21 and should be re-read before it is cited again.
- **The wiki audit covered the changed hunks only.** `SECURITY.md`, `evals/README.md`, `docs/governance/enforcement.md`, `commands/bench.md` and the design doc were edited by hand and are not wiki pages, so nothing audited them.
- **`evals/README.md` still says four rubrics ship** (seven do) and gives contradictory cost figures; that is item 177 and was not touched.
- **Scratch only, not in the repo:** `scratchpad/mutate_leak.py` (the mutation check that made the leak test fail on the old selection rule).
- **Pyright shows `@contextmanager` -> `Iterator` deprecation hints and `reportTypedDict*` errors in `analyzer.py`.** Pre-existing; `mypy .` and `ruff` are clean and are the gate.

### Declared, not filed — carried from the session before that (this session re-verified only that `git fetch --prune` deleted `origin/feat/eval-record-identity`, the stale-ref mechanism this section describes)

- **Stale remote-tracking refs, cause now examined:** `git ls-remote --heads origin 'docs/*'` returned nothing while `git branch -a` still listed `origin/docs/eval-dataset-research` and `origin/docs/eval-redesign-decisions`. So the remote copies were deleted on merge (the repo's delete-on-merge works) and the local refs were only stale; `git fetch --prune` clears them. This resolves the previous handoff's "cause not examined" bullets for `origin/chore/wiki-checkpoint-pass`, `origin/fix/llm-call-provenance` and `origin/fix/eval-results-test-leak` as far as the mechanism goes; I did not re-check those three names.
- **One Bash call was refused with "The server-side auto mode classifier gave no verdict"** (the first `--event consumed` attempt, issued right after plan approval). Nothing ran: the tree was clean afterwards and no ledger file existed. The same command ran on the next attempt. Cause not examined.
- **Unread, listed in the design doc's 6.4 "did not settle" list:** NYC Jobs statute; DDaT ladders other than software developer; the OGL text; O\*NET's "Except as noted below" text; ESCO's licence page; ResumeBench; arXiv 2509.09229's dataset link. This session read none of them.

### Declared, not filed — carried unchanged from the previous handoff; this session re-verified none of it (any 'this session' wording in the bullets below refers to an earlier session)


The full set is in `docs/dev/handoffs/gate-skips-linked-worktrees.md` and, behind it, `docs/dev/handoffs/dependabot-triage-item.md` and `docs/dev/handoffs/data-root.md` "Carried from earlier handoffs" (about 40 bullets). Not re-copied.

- **`maintainer-lane.md` §"Starting a session from a handoff" step 2 gives the template as bare `AGENT_HANDOFF_TEMPLATE.md`; the validator needs `docs/dev/AGENT_HANDOFF_TEMPLATE.md`.** Re-observed this session: the bare name returned `template not found: AGENT_HANDOFF_TEMPLATE.md under the repo root`, exit 2. The previous handoff warned about it and the maintainer-lane text is unchanged. See the recurrences section. Not fixed (outside item 137's scope).
- **(Resolved, observed this session: `git branch -a` no longer lists them.) Two merged remote branches were reported:** `origin/chore/wiki-checkpoint-pass` (PR #189) and `origin/fix/llm-call-provenance` (PR #188), though the close-out text says the remote copy is auto-deleted on merge. Seen in `git branch -a` at session start; cause not examined (a stale remote-tracking ref without `fetch --prune`, or the repo's delete-on-merge setting being off, are both untested).
- `capture-smoke.yml` failed its last three monthly schedules (2026-08-01, 09-01, 10-01); cause not examined. `release.yml` and `docker.yml` have no workflow runs at all (item 171).
- (Resolved this session, owner's approvals in chat 2026-10-29.) The empty directory `.claude/worktrees/interesting-engelbart-27c56d` was removed; `stash@{0}` (an older draft of the Epic C C2 run-detail modal, superseded by `8bf95a6` / PR #148) was dropped; the local-only backup branch `docs/eval-redesign-pre-scrub` (tip `27bac3f`, the pre-rewrite history of PR #194) was deleted and is recoverable from the reflog for about 90 days.
- `origin/fix/eval-results-test-leak` still appeared in `git branch -a` after PR #192 merged (observed this session); cause not examined (a stale remote-tracking ref without `fetch --prune`, or delete-on-merge off).
- `scripts/check_docs_site_mermaid.py` reads a prebuilt `docs-site/out/` and does not check that it is current (see the recurrences section). The `docs-site/out/` on this machine is dated 2026-10-01.

---

## Recurrences observed this session → guardrail authored

The run's recurrences, each with its guardrail or an explicit "no mechanism authored". Every one is on the grouped owed list (group 6) and is surfaced to the owner by this handoff and by the orchestrator's end-of-session review.

1. **A planning statement taken from an item's text and put in an orchestrator brief without checking it against the code, three times (P0, P1, P3).** Recognized as a recurrence on the second and third instance; each was caught by an independent reviewer (for P3 the implementer noticed first). Full account in the `fix/specifics-check-nonbullet-lines` handoff. **No mechanism authored.** Nothing fails closed on a wrong fact in a brief. Declared gap.
2. **New tests that walk a temporary directory recursively without being listed in `tests/test_tree_walk_gate.py`, missed by the implementers' targeted checks, caught by the full gate (two instances: P4 and S2).** The existing gate test is the mechanism and it failed closed; repairs `4f780c22` and `9bcc3264`. **No new mechanism authored** for the miss in the targeted checks. Declared gap.
3. **The full gate held back by low memory for about two hours (00:10Z to 01:54Z), after an earlier gate was stopped by the harness (21:36Z).** A known class (earlier handoffs record the gate's preflight refusing on low memory). **No mechanism authored:** the gate's own preflight floor (1.00 GB) exists; the 2.5 GB start rule was the orchestrator's own and unenforced. Declared gap.
4. **The interrogative witness hook paused the first Edit or Write after each subagent hand-back** (item 169's class; a hand-back re-arms the witness). Each pause was cleared by re-running the identical call. **No mechanism authored on this run;** item 169 holds the class.
5. **A shared text copied verbatim into every handoff, with a check that compares the copy to the live template and records no template version, so any edit to a verbatim line blocks every handoff already written** (this branch's finding; the same class as item 135, copies drifting from their source). **No mechanism authored:** the plan's rule made this branch stop, and the way forward is the owner's choice among options A to D (group 6). Until one is chosen, the template cannot be corrected without blocking handoffs.
6. **First sightings recorded here, not recurrences as far as the record shows, and no mechanism:** (a) while assembling these handoffs, the `block-merge-to-main` hook refused a Bash command chain whose first merge was `git merge --no-edit origin/main` into a feature branch (the update-from-main direction); the block message did not say which segment matched, so **which segment matched is not verified**, and the escape hatch was not used (it is the owner's); the step was skipped on the orchestrator's word and the PRs' "behind base" state is handled on GitHub's side. (b) Merging a handoff branch forward conflicted once, in the append-only session ledger `docs/dev/ledger/596a34f4-eab1-451a-a441-128252ce16a5.jsonl`, because two branches had each appended a line; resolved by keeping both lines (the file is one physical shard per writing session, so concurrent appends on two branches collide).

---

## What this branch should build

**Nothing more on this branch.** Next session, in this order: (1) run the pointer check and `--event consumed` (First move); (2) read the run log `docs/dev/diagnosis/unattended-run-2026-12-09.md` and run `gh pr list`; (3) land the six PRs in stack order per `docs/dev/maintainer-lane.md`, each merge on the owner's go and each after `python -m scripts.ci_wait <n>`; (4) after the merges, `git checkout main && git pull --ff-only`, generate the pointer line for this handoff with `python scripts/print_handoff_pointer.py docs/dev/handoffs/handoff-template-drift.md`, verify that exact output with `python scripts/check_handoff_pointer.py "<output>"`, and prune the merged branches with the owner's OK; (5) review the grouped owed list in "Carried-forward observations" with the owner, group by group, to plan the next long session and its handoff.

---

## First move

Run the pointer check (the whole line, with its `Handoff:` prefix), then `--event consumed` on this handoff (template path `docs/dev/AGENT_HANDOFF_TEMPLATE.md`), then read the run log and run `gh pr list`. Run every check by its own exit code, never through a pipe, and run pytest with `PYTHONUTF8=1`. **Do not code first.**

---

## Binding rules — no discretion (copy verbatim — MANDATORY in every handoff)
<!-- verbatim -->

**These are not heuristics, and your judgment does not decide whether they apply
today.** Each one exists because an agent decided it did not apply, and was
expensively wrong. Read them as prohibitions, not as advice.

**1. Evidence before mechanism (charter C-7). If you did not SEE it, you did not
find it.**
- For a defect you cannot reproduce on demand, **the first commit on this branch
  is the instrument or the reproduction — never the fix.** The
  `require-evidence-before-fix` hook blocks production edits on a `fix/*` branch
  until `docs/dev/diagnosis/<branch-slug>.md` has a filled-in `## Observed`
  section. There is no escape hatch. `docs/**`, `tests/**` and `*.md` stay
  writable, so the way through is always open: **write down what you saw.**
- **Reading code and finding a plausible mechanism is a HYPOTHESIS.** Put it under
  `## Inferred` and label it as unproven. A fix for a real defect that isn't
  **the** defect still leaves the bug — and plausibility is exactly what makes you
  skip the check.
- **Never scope an instrument to the theory you are testing.** It will confirm
  your theory by hiding its rivals. Capture wider than you think you need.
- **Green CI is not evidence if the test needed a retry.** `pytest-rerunfailures`
  reports a fail-fail-pass as a bare `PASSED` with **no traceback anywhere in the
  log**.
- If you are not certain **from evidence**, say **"I have not verified this"** and
  **stop**. That sentence is always cheaper than the alternative.

**2. Durable before deep (charter C-8). The context window is not a store.**
- Write a hard-won fact — a measurement, a falsified hypothesis, an observed
  artifact — to its durable home **in the turn you learn it.** Not at close-out.
  The pre-close sweep *reconciles*; it must not *discover*.
- **Compaction is an unannounced data-loss event.** After one, reconcile against
  the repo and git — never continue from a summary as though it were the evidence.
- **A thin context is a handoff trigger, not a push-harder trigger.**

**3. Hooks are not obstacles (see `feedback_hook_discipline`).**
- **NEVER** bypass a hook on your own initiative. Never hand-create the file a hook
  checks for. Never skip a step that has no escape hatch. Escape hatches
  (`CLAUDE_ALLOW_MAIN_EDITS=1`, `CLAUDE_CONFIRM_MERGE=1`) are legitimate **only when
  the user explicitly directs their use** — never on your own judgment.
- If a hook blocks you: **surface the hook name and its message, and STOP.**

**4. Do not declare done. Verify done.** "Done" is the *output* of the pre-close
sweep, not an announcement. See the close-out checklist below.

**5. Corrupted input is a blocked gate (charter C-9).** Damaged, truncated, or
fingerprint-mismatched input is a blocked gate — surface it as your **first
output** and **STOP**; never silently reconstruct, however confident the
reconstruction feels. A `blocked` result from
`scripts/verify_doc_template.py --event consumed` on a handoff you're
consuming is exactly this case — three of the four confirmed silent
handoff-corruption events this rule exists for were an agent reconstructing
damaged text instead of saying so (see
`docs/dev/handoff-integrity-design.md` §2).

**6. Enumerate consumers before changing a contract (charter C-10).** Before
implementing any change to a **schema, a shared contract, or a widely-consumed
helper**, enumerate its consumers **grep-complete** — the whole tree, and every
name the thing goes by (symbol, string form, re-export, raw-SQL column, template
selector) — and **decide-and-document each site before the first edit.**
- **The ordering is the mechanism.** An enumeration written afterwards is a
  description of what you did. Written first, it is the thing that tells you the
  change is bigger than you thought.
- **A site you skip deliberately gets a written reason** under `## Deferred`. The
  same site skipped silently is a defect the next person finds.
- **Treat any hand-maintained consumer list as stale until you re-derive it** — it
  rots in *both* directions, naming sites already fixed and omitting sites that
  are not.
- The `require-consumer-enumeration` hook blocks edits to a gated surface (registry:
  `scripts/enforcement/blast_radius.py`) until
  `docs/dev/blast-radius/<branch-slug>.md` has a `## Consumers` section naming that
  surface. There is no escape hatch. That dossier's directory and `tests/**` stay
  writable, so the way through is always open: **write down who consumes it.**

---

## Hard constraints (copy verbatim — do not shorten)
<!-- verbatim -->

- Branch before any code edit (`require-feature-branch` hook enforces this)
- Quality gate before every commit: `ruff check .` + `mypy .` + `pytest`
- Every new Flask route: `_safe_username()` + `_within()` + `secure_filename()`
  — `route-security-lint` hook enforces this on `app.py` edits
- No LLM calls in `hardening.py`, `parser.py`, `generator.py`, `scraper.py`,
  `json_resume.py`, `corpus_to_json_resume.py`, or `pdf_render.py`
- `PROMPT_VERSION` must bump in the same commit as any prompt change
- New dependency = `pyproject.toml` entry + `CHANGELOG.md` entry
- If a hook blocks you: surface the hook name + error, do not bypass,
  wait for authorization
- Do not merge to `main` without explicit user confirmation
- One branch per session — close, merge, hand off before starting the next
- Capture-before-merge: land ALL of this branch's docs / memory / CHANGELOG /
  RELEASE_ARC-CHECKLIST / tracked-deferred / flaky-test captures **before** the merge.
  Never merge then open a follow-up branch for a one-file doc/memory edit — it
  re-triggers the `--no-ff` `.approved` marker-wipe ceremony. If a small item surfaces
  after you'd otherwise merge, the sweep isn't finished: fold it in and re-gate.

---

## Branch close-out checklist (do in this order before closing the window)
<!-- verbatim -->

0. **Pre-close sweep — BEFORE the gate, ON THE BRANCH (never post-merge).**
   Enumerate ALL close-out obligations and resolve each (or explicitly defer
   with the user) so the session closes ONCE: working changes consistent (no
   dangling refs); **session memory learnings written now** (post-merge
   memory/cleanup on `main` gets hook-blocked, forcing a repeat ceremony that
   steps on the next branch); loose ends resolved or deferred; **every trailing
   "track this" observation filed durably now OR written into the `Carried-forward
   observations` section above**; branches to prune identified; **this session's
   own `consumed`-event provenance-ledger file** (`docs/dev/ledger/<session>.jsonl`,
   written on `main` at session start when the incoming handoff pointer was
   consumed) **committed on this branch** — folded into an early commit, never
   left untracked and never given its own dedicated branch/PR (see
   `docs/dev/prov/SPEC.md` §5 step 3); **wiki-relevance check** — if this branch's
   own diff touches any path `scripts/wiki_relevance.py` (`is_wiki_relevant()`)
   classifies as wiki-relevant, run a scoped `/wiki-self-update` against just this
   branch's own diff and commit the wiki edit now, before opening the PR (same
   "committed before merge" discipline as memory/CHANGELOG, never a follow-up PR);
   if the touched file needed no page edit, say so explicitly rather than silently
   skipping the check; **any dev server or
   long-lived background process started this session terminated** before closing the
   window (check with `tasklist`/equivalent — an agent's own orphaned processes are
   exactly the failure mode carry-forward ledger item 20 documents). "Done" is the output
   of this sweep, not a declaration. NEVER merge and then open a follow-up branch for
   a doc / memory / note edit — that re-triggers the marker-wipe ceremony; fold it in
   before the merge.
1. Quality gate green: `ruff check .` + `mypy .` + `pytest`
2. Write the next-agent handoff at `docs/dev/handoffs/<branch-slug>.md` from
   this template (`docs/dev/AGENT_HANDOFF_TEMPLATE.md`), stamped per
   `docs/dev/prov/SPEC.md` §1, then validate it:
   `python scripts/verify_doc_template.py docs/dev/handoffs/<branch-slug>.md
   docs/dev/AGENT_HANDOFF_TEMPLATE.md --event generated --agent <agent>`. A
   `failed` result is authoring corruption in the handoff itself — fix the
   file, don't silence the check. **Do this ON THIS BRANCH, BEFORE the
   merge** — this is exactly what the Capture-before-merge hard constraint
   above already requires (the handoff is one of this branch's own docs),
   and `require-feature-branch` blocks writing it on `main` once this
   branch is gone, so there is no compliant way to do this step after
   merging.
3. Commit — message records what was done and why (or "no code change —
   verified" if the branch closed clean); the handoff file from step 2
   must be committed by this point too (its own commit or folded into this
   one — either way, both must exist before step 4)
4. **Land it through the PR channel — a local `git merge` to `main` is NEVER
   the flow.** `main` carries branch protection requiring a pull request plus
   six passing status checks (`strict: true`), so a local merge is rejected
   outright for a non-admin and, for an admin, silently bypasses those six
   checks. Squash and rebase merges are both disabled on the repo, leaving
   **merge commit** as the only method — deliberately: a squash rewrites SHAs
   and orphans the local commits it replaces (it already produced one zombie
   commit, `9f3c800`, before this was understood). Ask the user to confirm,
   then: `git push -u origin <branch>` → open the PR (`gh pr create`, or hand
   the user the URL) → **wait for the required checks with
   `python -m scripts.ci_wait <n>`** →
   `gh pr merge <n> --merge` (never `--squash` / `--rebase`) →
   `git checkout main && git pull --ff-only`. Use `--ff-only` so an unexpected
   divergence fails loudly instead of silently manufacturing a merge commit.
   **`scripts/ci_wait.py` is the single definition of "the PR is green" — never
   hand-roll a watcher, a poll loop, or a `gh pr checks … | jq` one-liner.** It
   exits **0** only when every required check passed *and* no test needed a
   retry; **3 = green-after-retries** (charter C-7 rule 3 — stop and look, do
   not merge on it reflexively), **1** a failing required check plus its log
   tail, **8** the deadline expiring, **2** a wrapper error. Two hand-rolled
   30-minute watches once ran to completion emitting *nothing* while a required
   check was already red — that silence is the failure this replaces.
   **Pushing is outward-facing on a public repo:** state what will become
   public — including any commits already on your local `main` that the remote
   does not have, since they ride along — and get explicit confirmation before
   the first push.
5. Prune the merged branch(es) with the user's OK — **but regenerate the
   pointer FIRST**, because it must cite `main`, and pruning a branch a
   pointer still names leaves the next session with an unresolvable
   reference (a correct C-9 halt, but a wasted first move). After the
   `pull --ff-only` in step 4: generate the one-line pointer with
   `python scripts/print_handoff_pointer.py
   docs/dev/handoffs/<branch-slug>.md` — never hand-type the branch or
   commit hash — then immediately verify that exact output with
   `python scripts/check_handoff_pointer.py "<output>"` before pasting
   anything (enforce the method, then check the result: a hand-typed hash
   was proven fabricated once — see
   `docs/dev/diagnosis/handoff-pointer-verification.md`). Then prune
   (`git branch -d <branch>`; the remote copy is auto-deleted on merge).
   Give the user the checked line **as copyable chat text**, as the
   **last act** before closing the window. Never paste the handoff file's
   content into chat; that reintroduces the corruption channel this
   pipeline exists to remove.
