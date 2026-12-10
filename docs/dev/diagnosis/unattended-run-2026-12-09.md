# Run log — the unattended run of 2026-12-09

> **Purpose:** what this run did, package by package, with exit codes and PR numbers, so the owner
> and the next session can check it against git. Appended as each step finishes.
> **Audience:** `dev`.
> **Authoritative for:** nothing. The branches, dossiers and work items are the record; this is the index.

Owner approval (plan approved 2026-12-09): stacked branches, each pushed with a PR into `main`,
**nothing merged**; no paid model call; no dependency PR touched; no workflow dispatched; no tag.
`main` was `7f9fc66` at the start. Handoff consumed: `docs/dev/handoffs/repo-defects-sweep.md`
(pointer check exit 0; `consumed`, fingerprint `d59e86892f51`).

The orchestrating session plans and rules; subagents implement and review. Each subagent's full
report is under `docs/dev/diagnosis/unattended-run-2026-12-09/`. The orchestrator's resume page is
`CONTEXT.md` in that folder.

## Start — 2026-12-09T20:34Z

- Precondition check: tree clean except this session's ledger file; on `main`; no other local
  branch; no Python or pytest process running; 3.47 GB free.

## Package 0 — `chore/board-closes`

- Branch cut from `7f9fc66`.
- Implementer (Sonnet), `1c99e3a`: items 130, 131, 198, 195, 175, 179 and 191 closed, each on
  `verified_by` tests run on this tree (all passed); item 201 filed (repair for profile rows stale
  before item 130's fix). Board header: Open 26 / Closed 103 (was 32 / 96). Report:
  `unattended-run-2026-12-09/p0-implementer.md`.
- Reviewer (Sonnet, read-only): re-ran the evidence tests, all passed; three text errors found.
  Fix round 1, `6e9b69b`: item 191's "not covered" text was stale against item 194 (**the
  orchestrator's brief carried the stale wording**); item 198 said the local test installs the
  wheel (it unzips it; a real `pip install` runs in the CI job and in `release.yml`, which has
  never run); item 184's `blocked_on` named two closed items. The titles of 130 and 131 were left
  as filed.
- Wiki: no path in the branch diff is wiki-relevant (`is_wiki_relevant` returned none); verified
  no-edit.
- Gate at `7e8576f`: passed, first attempt (2.88 GB free at start). `gate: all steps passed.`,
  `GATE_EXIT=0`; 4400 passed, 9 skipped; UX 190 passed, 2 xpassed; 0 `RERUN` lines;
  `gate --result` PASSED on this tree.
- Handoff `docs/dev/handoffs/board-closes.md` assembled by script (Sonnet), validated
  (`generated`, fingerprint `dc4355025c46`), commit `3f28bce`. Pushed; **PR #222**.
- The interrogative witness paused an Edit or Write after each subagent hand-back (item 169's
  class); each cleared by re-running the identical call.

## Package 1 — `fix/judge-source-field-issuer` (item 196)

- Branch cut from `3f28bce`.
- PR #222 (`chore/board-closes`): `ci_wait` exit 0 by its own marker (`CIWAIT_EXIT=0`, GREEN, no
  absorbed reruns).
- Implementer (Opus): dossiers first (`c875a49`), red test (`62e84e4`, 1 failed), fix (`51464e5`),
  docs (`3702053`), report (`dac42db`). The renderer takes the `Certification` rows;
  `context_set["candidate"]["certifications"]` stays a list of names. No hard stop, no hook block.
- Reviewer round 1 (Sonnet, read-only) found: (1) the docs and dossiers said product corpus-mode
  prompts read `resume.text`; they do not when `career_corpus` is populated (**the orchestrator's
  brief and its question to the owner carried the same error**); (2) two readers missing from the
  consumer list; (3) a degree that already names its field printed the field twice, and a
  whitespace-only issuer printed a stray dash; (4) three untested shapes. It also compared tenure
  on 132 golden seeds before and after: identical.
- Fix round 1: red tests `0963b74` (7 failed), dossier `e2ba44d`, fix `e1b64c2`, docs `389372a`.
  The implementer confirmed finding 1 by building the prompt prefix with no model call, and
  corrected one part of finding 2 (`quantification_rate` is computed on generated text only;
  `specificity_density` moves 0.556 to 0.667 in the `primary_fallback` case). Final formats:
  `- B.S. — Computer Science, Lakeshore University (2013)` and
  `- Phlebotomy Certificate — Clinical Skills Council, 2013`. Targeted pytest 777 passed; ruff,
  format, mypy exit 0.
- Observed on the way, not changed: `<career_corpus>`, which the product prompts do read, carries
  no field of study and no certification issuer. Recorded as a decision the owner owes.
- A narrow re-review of the fix round was dispatched, because the education line gained a ` — `
  joiner after the first tenure comparison.
- Re-review (Sonnet): on all 135 seeds no difference in tenure, role count, the claims report,
  fabricated specifics, grounding overlap or date grounding; keyword overlap shifts in 95 seeds, as
  disclosed; hostile rows (dates inside a field or an issuer) are not read as roles or ranges. It
  found three leftover sentences still saying product prompts read the text in corpus mode, and
  that the "degree already names the field" rule made the judge's source differ from the product's
  rendering and dropped real fields in edge cases.
- Fix round 2 (final): **the orchestrator reversed its own instruction** and had the dedupe
  removed. Red `a38fafd` (2 of 3 pinned rows failed), fix `88cb5e8` (the line calls
  `json_resume.education_position_text` directly; the helper is deleted; the shared function is
  unchanged), docs `a621d44`. Targeted pytest 776 passed; ruff, format, mypy exit 0. The
  orchestrator read the final diff of `db/build_context.py` and the shared function.
- Observed, not changed: the product rendering prints the field twice when the degree already
  names it. In item 202 and the dossier.
- Wiki: `db/build_context.py` and `evals/TUNING_LOG.md` are wiki-relevant. A read-only triage
  found no stale sentence and no line cite of the file; `python -m scripts.wiki_cites` exit 0.
  Logged in `docs/wiki/log.md` as verified no-edit, with its limits stated.
- Item 202 filed (the `career_corpus` block lacks field and issuer); board regenerated, Open 27;
  `work_items check` OK (202 files).
- **The full gate for this branch did NOT pass, and the run is not evidence.** Started at
  `25c20a3` (21:36:05Z, 2.82 GB free by the gate's own preflight). About a minute later the
  harness stopped the background command: "stopped because the system is running low on memory",
  with a note not to start it again unasked. The wrapper shell died; the gate process (`python -u
  -m scripts.gate`) and its pytest workers did not, and kept writing the log. It was left to
  finish, not restarted. Result in the log: `153 failed, 4167 passed, 55 skipped, 45 errors in
  249.57s`, `gate: FAILED at pytest -m "not ux" -n auto (exit 1)`, 0 `RERUN` lines; the UX tier
  never ran. The failures sit almost entirely in tests that spawn git or shell subprocesses
  (`test_enforcement_core.py` 56, `test_plan_approval_scoping.py` 35, `test_evidence_gate.py` 14,
  `test_consumer_enumeration_gate.py` 12, `test_handoff_pointer.py` 11 and others).
  Checked afterwards in a normal shell: `tests/test_handoff_pointer.py`,
  `test_call_kind_telemetry.py`, `test_doc_links.py`, `test_bash_backslash_collapse.py`,
  `test_evidence_gate.py` and `test_data_root.py`, 76 passed, exit 0. So those failures do not
  reproduce on this tree. Why they failed in the orphaned run is **inferred, not shown**: the
  parent shell was gone. `gate --result` reads STALE (it still holds the P0 pass at `7e8576f`).
- Decision: no second gate on this branch's own tip. Package 2 is built on top with targeted
  checks and one gate runs at the stack tip. **This branch is committed locally and not pushed.**
  Its handoff waits for that gate.

## Package 2 — `fix/seed-import-unknown-keys` (item 192)

- Branch cut from P1's tip (ungated; stated, not hidden).
- Implementer (Sonnet): dossier with its own observation and a key table over 133 committed seeds
  (`fb25024`), red tests (`71b7e5a`), fix (`dfcfba0`), docs (`a154c86`). `validate_seed` refuses an
  education key the importer does not read; the synthetic seed's `area` ("Computer Science")
  became `field` and its null `study_type` was removed. Education only: the same seed's skills
  carry five keys nothing reads, left alone and not filed. No golden file changed
  (`evals/golden_set.py` is one docstring sentence).
- Reviewer (Sonnet, read-only): the allowed-key set is a hand-copied literal checked only against
  the exporter (it deleted an importer read in a scratch copy and no test failed); the golden
  round-trip control had lost its proof; `candidate_id` is now refused; malformed education
  shapes are skipped by the check; one wrong commit label. Sound: an exported seed with every
  education column filled validates; all 135 seed files validate; the rename is right.
- Fix round 1, `ef1d881`: a test that fills every allowed education key and asserts each lands
  (shown to fail when the `notes` or `display_order` read is removed from a scratch importer);
  the control restored on a skill `source` key; the limits written down. Targeted pytest 446
  passed; ruff, format, mypy exit 0. No second review (small, test-only round).
- Wiki: three wiki-relevant paths; one page mentions the fixture directory only;
  `python -m scripts.wiki_cites` exit 0. Logged as verified no-edit.

## One gate at the stack tip, covering packages 1 and 2

- **Gate at `0704747` (`fix/seed-import-unknown-keys`): passed, first attempt** (2.71 GB free by
  the gate's preflight). `gate: all steps passed.`, `GATE_EXIT=0`; `pytest -m "not ux" -n auto`
  4419 passed, 9 skipped; `pytest -m ux` 190 passed, 2 xpassed; 0 `RERUN` lines; `gate --result`
  PASSED on this tree, HEAD `0704747`. Package 1 is **not** gated at its own tip; this tree holds
  every one of its commits, and its handoff says so.
- Handoffs (Sonnet, script-assembled, each validated last): package 1 `0fa1f6b` on its own branch
  (`generated`, fingerprint `407f65c0008d`), merged forward docs-only as `43d8b83`; package 2
  `ba5588c` (`generated`, fingerprint `60beb3c5b6ff`). The handoff agent took the list of
  `resume.text` readers from `CONTEXT.md`, and worded package 2's control-arm recurrence from the
  commit and the report.
- Pushed both. **PR #223** (`fix/judge-source-field-issuer`), **PR #224**
  (`fix/seed-import-unknown-keys`). `ci_wait` started for each.
- **A context compaction** is in the ledger at 2026-12-09T22:17:25Z (`trigger: auto`). State was
  re-read from `git log`, `git status`, `gh pr list` and `CONTEXT.md` before going on; they agreed.
  `CONTEXT.md` was then rewritten in compact form.

## Package 3 — `fix/specifics-check-nonbullet-lines` (item 197)

- Branch cut from package 2's tip `ba5588c`.
- PR #223 and PR #224: `ci_wait` exit 0 for each by its own marker (`CIWAIT_EXIT=0`, GREEN, no
  absorbed reruns).
- Implementer (Opus): dossiers `8f9c99b`, red tests `2ff8211` (10 failed), fix `3e61777`, docs
  `f8816da`, report `c96128d`. The check now also reads prose lines (not a bullet or heading, ends
  in `.`, `!` or `?`, at least four words) and skips years claims matched by the claims report's
  `_YEARS_CLAIM_RE`; `total_bullets` still counts bullets only; new keys `total_prose_lines`,
  `per_prose_line`, `years_claims_skipped`; one dashboard tile's text changed. Targeted pytest 629
  passed; ruff, format, mypy exit 0. Measured with no model call: no flag changes on the 132
  golden fixtures (0 before, 0 after), 264 prose lines now read, 125 years claims skipped; cover
  letters not measured.
- **Raised by the implementer, and following from the orchestrator's brief:** the claims report
  runs only for golden cases, so an inflated years claim outside the golden set may now be flagged
  by nothing. Sent to the reviewer as its first attack point.
- The implementer signed its commits `Co-Authored-By: Claude Opus 5.5`, not the Fable line the
  brief gave. Left as is: it is the accurate attribution.
- Reviewer (Sonnet, read-only) dispatched.
- **Review round 1 (Sonnet, at `c96128d`)** confirmed the implementer's concern and found more:
  `compute_claims_report` has one caller (`evals/runner.py`, golden-v1 only) and is not a metric,
  so an inflated "15 years" outside the golden set went from flagged to unflagged; the skip also
  dropped non-tenure durations; the "0 before, 0 after" measurement was two effects cancelling
  (99 of 132 fixtures flag with the skip off); prose false scans (address lines, numbered lists)
  and misses (a summary with no final stop, a wrapped paragraph's first line); the dashboard
  dropped the prose results; five of nine red tests failed on a missing key. No product code
  calls the check.
- **Ruling:** the change may only remove false alarms and add separate signal. **Fix round 1:**
  dossier `43e2ab3`, red `0784b89` (16 failed), fix `fa74348`, docs `e69ef17`. A years figure is
  skipped only when `_claims_tenure` returns `ok` and the claim is within the claims report's own
  limit (one shared helper); `as_of` and `experiences` are optional keywords, and without `as_of`
  behaviour is as before the branch; the pre-existing keys are bullet-only and prose results sit
  in new keys.
- **Re-review (Sonnet, `c96128d..e69ef17`):** rule A sound on every boundary tried (no inflated
  claim skipped; without `as_of` every case equals pre-branch); pre-existing keys identical to
  the pre-branch function on 438 text pairs; the doc figures reproduce (125 skipped, 264
  paragraphs, 0 prose flags). Left: no test of the runner's wiring; the limit pinned loosely;
  vacuous `.get` assertions; a wrapped bullet's continuation line read as prose; four undeclared
  prose limits.
- **Fix round 2 (final):** tests `41626c8`, fix `6fb87d6`, docs `109535b`. All six items landed
  (implementer's report; this round was not independently re-reviewed, the plan's cap being two
  rounds): a stubbed `run_suite` wiring test, 14 flagged against a limit of 13.75, a sibling pin
  with `as_of`, direct key indexing, the continuation-line fix, four limits declared. ruff,
  format, mypy exit 0; targeted pytest 667 passed.
- **Declared limits that stay:** a non-tenure duration within tenure ("5 years of data") is
  skipped; an address line ending in a full stop is read; a summary with no final stop is missed;
  job-ad facts in a letter can flag; a wholly bold or italic line is not read; a numbered list is
  read only if its last item ends in a full stop; a line starting with an em dash, `+` or `>` is
  read as prose.
- Wiki: one page edited (`generation-and-grounding`, one bullet), audited SUPPORTED 6 of 6 by a
  fresh auditor; `python -m scripts.wiki_cites` exit 0; logged in `docs/wiki/log.md`.
- Two more context compactions are in the ledger for this branch. State was re-read from git
  each time.
- **Not gated yet.** One gate at package 4's tip is to cover packages 3 and 4.

## Package 4 — `feat/eval-keep-generated-text` (item 194 preparation)

- Branch cut from package 3's tip.
- **Extraction-retry look (Sonnet, read-only): `b53a4ff`,** `docs/dev/diagnosis/extraction-retry-rate.md`. 13 rejected of 28 first-pass extraction calls (24 cells plus 4 pairs; the plan's "13 of 24" counts cells only); 12 of 13 are the handle-leak guard on `keyword_placement` prose, the 13th has no run log; truncation ruled out. On the owner's word ("make it so"): item 203 filed (the call log omits the rejection reason), item 140 updated, the decision recorded in `CONTEXT.md`.
- Implementer (Opus): dossier `8fc4a4c`, red tests `c5745e9` (7 failed, 2 passed), change
  `93834d7`, docs `1881d88`, report `7f29206`. Each run writes
  `<out_dir>/<timestamp>.texts/<trace_id>/` holding each fixture's generated résumé and cover
  letter and any judge reply that gave no usable grade; records gain `generated_resume_path`,
  `generated_cover_letter_path`, `sidecar_errors` and, when a reply is kept,
  `judge_raw_reply_path` or `distinctiveness_raw_reply_path`. The two readers of the results
  directory glob `*.jsonl` non-recursively and needed no change; the results tree is ignored
  (`.gitignore:62`).
- **Review round 1 (Sonnet):** consumers, stored paths, same-second runs and the write-failure
  path sound. Found: `_grade` could raise before its raw reply was kept (a bare fence, a JSON
  list); a lone surrogate lost the text and left a 0-byte file; an empty or missing text gave a
  0-byte file with a path; a long `out_dir` lost every sidecar and the truncated error hid the
  reason; non-ASCII ids collapsed to near-identical stems; a zero-record run left its texts; no
  tests for these. One claim (the clarify-skip record lacks the keys) was wrong: under a stub it
  carries them.
- **Fix round 1:** red `e6db832`, fix `09f2b63`, docs `0a64f91`. **Re-review (Sonnet):** old and
  new judge path identical in score, reasons, status and message on 24 reply shapes; the only
  differences are the kept raw reply and the distinctiveness reply now unstripped; every call
  site catches the new exception; cleanup removes only the run's own directory.
- **Fix round 2 (final, tests and docs only):** tests `8f5a615`, docs `604eb2a`; each new test
  shown to fail under its mutation (implementer's report). ruff, format, mypy exit 0; targeted
  pytest 457 passed. The orchestrator then corrected two stale comments in `evals/runner.py`
  (wording only; ruff and format exit 0).
- **Declared limits:** relative sidecar path up to 167 characters, so a Windows `out_dir` longer
  than about 90 characters can fail to write texts (the record survives, with the reason); text
  left by a cancel mid-fixture has no record.
- Wiki: one sentence added to `eval-harness` for the sidecar directory and keys; audit result
  and the log entry are in `docs/wiki/log.md`. `python -m scripts.wiki_cites` exit 0.
- **Gate:** free memory read 1.99 GB at 2026-12-10T00:10Z, under the 2.5 GB start rule; no
  process of this session was running. The gate waits for memory.

## Stretch 1 — `fix/console-smoke-cost-copy` (item 134)

- Started while the gate for packages 3 and 4 waited on memory (1.96 to 2.08 GB free).
- Implementer (Sonnet): dossier and red test `441afe3`, fix `053ee43`, docs `17c638a`. Figures
  from `evals/runner.py --estimate` (no client, key or network call; confirmed by the reviewer at
  `runner.py:3069`): smoke floor $0.3431, full $0.5406; the Tuning run is the same plan twice.
- **Review (Sonnet):** confirmed the floors and the 2x; found a lost space in the help text
  ("groundingsignals"), the one-fixture Tuning confirm overstated about threefold, the annotate
  confirm unverified, no "floor" wording and under 2% headroom on one figure, stale
  `evals/README.md` figures.
- **Fix round 1:** red `cc92ada` (15 of 16 failed), fix `45bd137`, docs `78868bb`. One template
  table `window.SARTOR_EVAL_COST`, one wording ("from about $A to $B"), bands at the floor plus
  10% rounded up; the test derives the table from `estimate_spend`.
- **Re-review (Sonnet):** no high or medium finding; all seven bands hold against their floors,
  the worst-case fixture included; the table script runs clean in node; no selector the UX suite
  uses changed. Low: the tests read the template as text and do not run the script; an unread
  table entry has equal bounds; the one-fixture bands rest on synthetic fixtures while those
  actions run on a real seeded fixture (caveat restored on item 134).
- **Owed by the owner:** `AGENTS.md:274` and `docs/dev/architecture.md:980` still carry the old
  figures; paste-ready text is in the dossier and on item 134.
- Wiki: verified no-edit, logged. Targeted checks exit 0 (ruff, format, mypy, pytest 249).

## Stretch 2 — `fix/capture-cleanup-demo-state` (item 139)

- Built while the gate still waited on memory (1.98 to 2.45 GB free through this package). The
  script was never run, by rule: this machine holds the owner's real data.
- Implementer (Sonnet): diagnosis `d6ea674c`, red `4534aa41`, fix `f80c4b97`, docs `bed773e5`:
  cleanup in a `finally`, plus one exact-keyed delete of the demo candidate (database-level
  cascades, confirmed by the reviewer across all 30 tables with two surviving users).
- **Review 1 rejected it:** cleanup would destroy a pre-existing `demo` user, even on a run that
  failed before creating anything; a file error skipped the database deletion and masked the
  original error; a locked directory was reported removed.
- **Fix round 1** (`639471c0`, `a5f494e7`, `2505e916`): snapshot before setup, delete only what
  the run created, isolated cleanup steps, `--purge-demo`. **Review 2:** the run still modified
  pre-existing state (seed overwritten, new files and rows added to existing ones); an unreadable
  path counted as absent; the purge flag could be abbreviated.
- **Fix round 2, final** (`4ae32515` red, 17 failed; `448c301c`; `26d64ba2`): a default run
  refuses to start (exit 2, nothing written or deleted) when any demo state exists or a check
  cannot be read; `--keep-user` reuses and deletes nothing; `--purge-demo` purges at the start
  and stops if it cannot finish; `allow_abbrev=False`. ruff, format, mypy exit 0; 59 tests.
- **Final read-only safety check (a third reviewer; not a fix round):** all seven points
  confirmed; caveats recorded on item 139 (the snapshot's database read is not opened read-only
  and WAL sidecar effects are not verified; no runtime guard on an empty `DEMO_USER`; symlinked
  demo paths untested; a second Ctrl-C skips remaining cleanup).
- Wiki: verified no-edit, logged.

## Stretch 3 — `fix/corpus-count-retired` (item 60)

- Implementer (Sonnet): diagnosis `fee5dc88`, red `46c9b224` (5 cases, 2 failed), fix
  `58ab55d1`, docs `ea6603ca`. With every role retired and "Show retired" ticked the count read
  "0 experiences" (live roles only, `static/app.js:_corpusLiveCountText`) beside visible cards.
  The count now appends " · N retired". Green: 5 passed, no rerun; that one UX file was run
  alone. ruff, format, mypy exit 0.
- **Review (Sonnet, by reading; no browser run):** sound; no other reader of the count; the test
  polls on conditions. No fix round. Two neighbouring states left as found and recorded on item
  60 for the owner (unticked with every role retired says "No experiences yet"; the onboarding
  banner can say the corpus is ready beside "0 experiences · N retired").
- The orchestrator filled two stale placeholders in the diagnosis file and added one sentence to
  the wiki's `frontend-wizard` page, audited SUPPORTED 6 of 6.

## Stretch 4 — `chore/handoff-template-drift` (items 135 and 177 point 11): STOPPED by the plan's rule

- Implementer (Sonnet): `daa7a71c`, docs only. **The template was not edited.**
- What it established: `verify_doc_template.py --event consumed` compares a handoff's verbatim
  sections with whatever template path is passed (the working tree's file) and records no
  template version. Probe on a scratch copy of the template with the two wanted edits
  (`:320` step 1 to `python -m scripts.gate`; `:228` to the `AGENTS.md` section reference), with
  the ledger directory pointed at a scratch copy: `board-closes`, `judge-source-field-issuer`,
  `seed-import-unknown-keys` and `repo-defects-sweep` all pass against the unedited template and
  are all BLOCKED (exit 1) against the edited one. `git status` clean after the probe.
- So any edit to a verbatim line blocks every handoff written before it, including the ones this
  run still has to write. Recorded for the owner on items 135 and 177, with four options
  (re-stamp; edit last; check each handoff against the template at its own commit; leave it).
- Not reviewed by a second agent: no production or contract file changed.
- Wiki: the branch's diff is docs under `docs/dev/` only; nothing wiki-relevant.

## State at 2026-12-10T01:50Z: all packages built; the gate has not been able to start

- Built, reviewed and **ungated, unpushed**: P3 `fix/specifics-check-nonbullet-lines`, P4
  `feat/eval-keep-generated-text`, S1 `fix/console-smoke-cost-copy`, S2
  `fix/capture-cleanup-demo-state`, S3 `fix/corpus-count-retired`, S4
  `chore/handoff-template-drift` (docs only). Each was cut from the one before.
- Free memory read between 1.96 and 2.45 GB at every reading since 00:10Z; the start rule is
  2.5 GB (the one gate started lower this run was stopped by the harness and its orphan finished
  red on subprocess tests). No process of this session was running at any of those readings.
- A background wait is watching for two readings of 2.6 GB a minute apart. When it reports, ONE
  gate runs at the stack tip.

## The gate at the stack tip, and the first three merges (2026-12-10, 01:54Z to 02:25Z)

- **01:54Z, the owner said "run the gate now"** (chat). Started at `c9eacc3d` with 2.21 GB free,
  under the 2.5 GB rule the orchestrator had been holding to. It ran to completion.
- **Gate 1 at `c9eacc3d`: FAILED, one real failure.** `GATE_EXIT=1`; `pytest -m "not ux" -n auto`
  1 failed, 4542 passed, 9 skipped; the UX tier did not run. The failure:
  `tests/test_tree_walk_gate.py::test_every_walk_in_tests_and_scripts_is_listed_with_its_exact_count`,
  `unlisted or wrong count: {'tests/test_capture_cleanup.py': 1, 'tests/test_eval_runner.py': 3}`.
  Two packages added tests that walk a temp directory recursively and did not list the walks.
  The implementers' targeted checks could not see it: the rule lives in its own gate test.
- **Repair (Sonnet), on the branches that introduced the walks:** `4f780c22` on
  `feat/eval-keep-generated-text` (3 walks listed), `9bcc3264` on
  `fix/capture-cleanup-demo-state` (1 walk listed); merged forward by ordinary merges
  (`be34f000`, `97c04d6b`, `3213f95f`, `dd38e924`). The rule and its scanner are unchanged. The
  gate test passes on each of the six branches; 19 other list-style gate tests pass at the tip.
- **Gate 2 at `dd38e924` (`chore/handoff-template-drift`): PASSED.** `gate: all steps passed.`,
  `GATE_EXIT=0`; 2.93 GB free at its preflight; `pytest -m "not ux" -n auto` 4543 passed, 9
  skipped; `pytest -m ux` 195 passed, 2 xpassed; 0 `RERUN` lines;
  `gate --result: PASSED on this tree -- exit 0, failed step None, HEAD dd38e92`. This tree holds
  every commit of P3, P4, S1, S2, S3 and S4; none of those branches was gated at its own tip.
- **02:15Z, the owner said "merge 222, 223 and 224"** (chat). Each read `MERGEABLE CLEAN` and was
  merged with a merge commit, in order: #222 `570c62c`, #223 `33b4503`, #224 `9c02af9`. `main`
  is `9c02af9`. Local `main` was not touched while the gate ran.
- The owner also said "keep going when the gate finishes" (chat): handoffs, pushes, PRs and CI
  waits for the remaining six branches follow without a further check-in. Merges stay the
  owner's, PR by PR.

## Handoffs, pushes, PRs and CI (2026-12-10, 02:30Z to 02:56Z)

- **A hook block, surfaced and not worked around.** The handoff agent's first step was to merge
  `origin/main` into the oldest remaining branch. `block-merge-to-main` (bash-dispatcher) refused
  it: "BLOCKED (block-merge-to-main): git merge/push targeting main or master. `main` is
  PR-only ...". The agent stopped; the hatch was not used; the step was dropped (the stack's
  content already includes everything #222 to #224 merged; it lacks only `main`'s three merge
  commits). Reported to the owner in chat, with the question whether a merge of `main` INTO a
  feature branch should match that hook.
- **Six handoffs (Sonnet, script-assembled, each validated last with `--event generated`):**
  `specifics-check-nonbullet-lines` (`af665a4e81ec`), `eval-keep-generated-text`
  (`46fa0f6af8b8`), `console-smoke-cost-copy` (`5c0fc0d681da`), `capture-cleanup-demo-state`
  (`ee46e2040dd9`), `corpus-count-retired` (`26c57d2f9215`), and the final one,
  `handoff-template-drift` (`fea43491e435`), which carries the cumulative ledger and the full
  owed list. Stamped `anthropic/claude-sonnet-5-5`, the agent that assembled them. `CONTEXT.md`
  was deleted in the final handoff's commit after a line-by-line check against it.
  `git diff --name-only dd38e924 chore/handoff-template-drift` lists no path outside `docs/`.
- **Pushed six branches; six PRs into `main`, in stack order:** #225
  `fix/specifics-check-nonbullet-lines` (`4b305202`), #226 `feat/eval-keep-generated-text`
  (`d1b73adf`), #227 `fix/console-smoke-cost-copy` (`29f33daf`), #228
  `fix/capture-cleanup-demo-state` (`8e07dce1`), #229 `fix/corpus-count-retired` (`6bf7f5df`),
  #230 `chore/handoff-template-drift` (`8f8729df`).
- **`python -m scripts.ci_wait` for each: exit 0** by its own marker (`CIWAIT_EXIT=0`, GREEN) on
  all six. Each PR read `MERGEABLE CLEAN` at 02:56Z. On #225 every listed check passed,
  including the non-required docs-site build and CodeQL.
- **Nothing after #224 is merged.** The merges, in stack order, are the owner's.
- This entry was committed after #230's checks passed, so #230's head moved by one docs commit
  and its checks ran again; that result is reported to the owner in chat, not here.
- The run's window: started 2026-12-09T20:34Z; all building finished by 01:50Z; closed 02:56Z.

## Landing the rest, and the two closes (2026-12-10, after 02:56Z)

- **The owner said "merge them when CI is green"** (chat). #225 `2a17125`, #226 `529c2cc`, #227
  `3f8cbb5`, #228 `a4184cf` and #229 `54a25eb` were merged in that order with merge commits,
  each reading `MERGEABLE CLEAN` at the time.
- **#230 read `BEHIND`.** Its branch was updated from `main` on GitHub's side
  (`gh pr update-branch 230`; head `e6097826`), on the orchestrator's reading that the owner's
  instruction covered it; said to the owner in chat. `ci_wait 230` then exited 0 (GREEN, no
  absorbed reruns) and it merged as `d54e548`.
- Local `main` fast-forwarded to `d54e548`. Pointer, printed by the script and checked (exit 0):
  `Handoff: docs/dev/handoffs/handoff-template-drift.md @ main (d54e5484)`. That handoff was
  written before these merges, so its "merge the six PRs" line is done.
- **The owner said "prune them and close 196 and 192"** (chat). Nine merged local branches were
  deleted with `git branch -d`. Items 196 and 192 are closed on `chore/close-196-192`, each with
  the tests named in its `verified_by` (19 passed on `d54e548`). The plan gate had retired the
  run's approval when its last branch merged; a short plan for this change was approved first.
