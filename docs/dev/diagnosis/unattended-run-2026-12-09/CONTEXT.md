# Working context — unattended run of 2026-12-09

> **Purpose:** what the orchestrating session needs to resume after a context compaction. Rewritten
> in place at every step; content leaves as it lands in a dossier, an item file or a handoff.
> Deleted in the final handoff commit.
> **Audience:** `dev`.
> **Authoritative for:** nothing. The plan, git and the run log are the record.

**Plan (approved 2026-12-09):** `~/.claude/plans/do-not-write-anything-purrfect-sun-of-596a34f4-eab1-451a-a441-128252ce16a5.md`.
Re-read it after any compaction, then this file, then `git log --oneline -8`, `git status`, `gh pr list`.
**Run log:** `docs/dev/diagnosis/unattended-run-2026-12-09.md`. **Session:** `596a34f4-eab1-451a-a441-128252ce16a5`.
**Run started:** 2026-12-09T20:34Z. Start no new package after 2026-12-10T04:34Z.

## State

- **Package:** P1 `fix/judge-source-field-issuer` (item 196), cut from P0's tip `3f28bce`.
  Implementer (Opus): dossiers `c875a49`, red `62e84e4`, fix `51464e5`, docs `3702053`, report
  `dac42db`. Review round 1 (Sonnet) found four things; fix round 1: red `0963b74`, dossier
  `e2ba44d`, fix `e1b64c2`, docs `389372a` (777 targeted tests passed; ruff, format, mypy 0).
  Re-review (Sonnet): tenure, role count, claims report, specifics and grounding identical on all
  135 seeds; found three leftover wrong sentences and that the field dedupe diverged from the
  product rendering. Fix round 2 (final): red `a38fafd`, dedupe removed `88cb5e8` (the line now
  calls `json_resume.education_position_text` directly), docs `a621d44`; 776 targeted tests, ruff,
  format, mypy all 0. **Review closed.** Wiki: verified no-edit, logged in `docs/wiki/log.md`.
  Item 202 filed (board Open 27).
- **P1 IS NOT GATED AND NOT PUSHED.** Its gate at `25c20a3` was stopped by the harness for low
  memory one minute in; the orphaned run finished red (153 failed, 45 errors, almost all in tests
  that spawn git or shell subprocesses); six of the failed files (76 tests) pass in a normal
  shell, so that run is not evidence. The harness said not to restart unasked. **Do not start a
  gate on P1's own tip.** Plan fallback in force: build P2 with targeted checks, then ONE gate at
  the stack tip (start only at 2.5 GB free or more; if it is stopped again, stop gating, leave the
  ungated branches unpushed, and say so in the handoff and to the owner).
- **Still owed for P1 once a tip gate passes:** its handoff `docs/dev/handoffs/judge-source-field-issuer.md`
  on the P1 branch (Sonnet; adapt `build_handoff_p0.py`; model on `board-closes.md`; say the
  branch is gated at a descendant tip, not its own), merged forward docs-only into the later
  branches; push; PR; `ci_wait`.
- **P2 `fix/seed-import-unknown-keys` (item 192): built and reviewed.** Cut from P1's tip
  `a9f989c`. Implementer (Sonnet): dossier `fb25024`, red `71b7e5a`, fix `dfcfba0`, docs
  `a154c86`; reviewer found five things; fix round 1 `ef1d881` (an every-key import test that
  catches a removed read; the golden round-trip control restored on a skill key; limits stated).
  446 targeted tests, ruff, format, mypy all 0. Wiki: verified no-edit, logged. Education only.
- **Now:** ONE gate at P2's tip, covering P1 and P2 (log `gate-p2.log`, marker `GATE_EXIT=`;
  after any memory stop look for the orphaned gate process first). If it passes: handoffs for P1
  (on the P1 branch, then merged forward docs-only) and P2, push both, PRs, `ci_wait` each. If it
  is stopped or fails for the environment again: stop gating, push nothing more, keep building
  P3 and P4 locally with targeted checks, and tell the owner.
- **Then:** P3 `fix/specifics-check-nonbullet-lines` (Opus, item 197), P4
  `feat/eval-keep-generated-text` (Opus) plus the extraction-retry look (Sonnet), then stretch.
- After a memory stop, check for orphaned `python -m scripts.gate` / pytest processes
  (`Get-CimInstance Win32_Process`) before doing anything else; the wrapper dies, the gate does not.
- **P0 `chore/board-closes`: DONE.** Gate passed at `7e8576f` (4400 passed, 9 skipped; UX 190
  passed, 2 xpassed; 0 reruns; `gate --result` PASSED). Handoff `3f28bce`, validated
  (`generated`, fingerprint `dc4355025c46`). Pushed; **PR #222**; `ci_wait 222` exit 0
  (`CIWAIT_EXIT=0`, GREEN, no absorbed reruns).
- Helper scripts in the session scratchpad: `gate.sh <log>` (writes `GATE_EXIT=`),
  `build_handoff_p0.py` (the handoff assembler to adapt per branch).
- Older P0 notes follow.
- **P0 detail:** cut from `main` `7f9fc66`.
- **Last completed step:** implementer `1c99e3a` (seven closes, item 201, board Open 26 / Closed
  103); reviewer re-ran the evidence tests (all passed) and found three text errors; fix round 1
  `6e9b69b` corrected them (item 191's stale "not covered" text, which came from the orchestrator's
  own brief; item 198's "installs" wording; item 184's `blocked_on`). Review closed, no open findings.
- **Next action:** wiki-relevance check on the branch diff, full gate (log marker `GATE_EXIT=`),
  then the handoff (Sonnet, script-assembled), push, PR, `ci_wait`. Then cut P1 from this tip.
- **Stack so far:** none pushed. **PRs:** none. **Gates:** none run.

## End of session (owner, chat, 2026-12-09)

The owner will review the still-owed decisions **at the end of this session, after the merges**, to
plan the next long session and its handoff. So:

- Keep the owed list current as the run goes: the plan's "Still owed" section is the starting set;
  add every new decision, open question or filed item a package produces to "Owed, new this run"
  below, in the turn it appears.
- The final handoff carries the full list (the plan's set plus this run's additions), under
  "Decisions the owner owes".
- When the run ends, present that list to the owner in chat, grouped by what each one unblocks.
- Merges are the owner's go, PR by PR; nothing here authorizes one.

## Owed at the start of the run (copied from the plan so it lives in the repo)

- **Before the paid calibration run:** its mode (assemble, generate, both); `scenario_misaligned`
  (accept about 1 cell in 5, or re-derive); the spend cap (floor $22.25 / $25.21); whether to look
  further at the extraction-retry rate once P4 reports.
- **Release console (item 3):** TestPyPI and PyPI pending publishers; the `testpypi` and `pypi`
  environments with a reviewer on `pypi`; GHCR visibility; `enforce_admins`; make "Wheel build +
  install smoke" a required check.
- **Item 7:** six remaining memory-consolidation decisions. **Epic 19:** close it, or keep it for
  items 30 and 57 (both watching).
- **Item 130 follow-up:** the held Notes user doc (the stale-row repair is item 201, below).
- **Close, keep or re-file:** item 140; item 25 (its premise is false); item 129; item 133.
- **CI and dependencies:** item 199 (API key secret, key-free demo import, or drop the schedule);
  item 200 (Windows/macOS jobs, 46 CodeQL alerts, Docker digest); item 171 (Dependabot policy; 19
  PRs open).
- **Launcher (item 145 branch 2):** the C-2 wording, the PEP 668 fallback, bare `sartor`, whether
  the name is free on PyPI.
- **Item 177** points 3, 8, 10, 12, 13. **Item 135's** charter line (`charter.md:206`).
- **Sequencing:** may item 184's run-size flags start before golden-v1 is frozen? Not verified.
- The previous handoff's longer carried list (`docs/dev/handoffs/repo-defects-sweep.md`,
  "Decisions the owner owes") still stands and is carried byte-for-byte into each handoff.

## Owed, new this run

- Item 201 (filed in P0): a one-time repair for profile rows stale before item 130's fix. Build
  it, and when?
- **From P1 (item 196), observed by the implementer by building the prompt prefix with no model
  call:** in corpus mode the product prompts do not read `resume.text`; they read
  `<career_corpus>`, which carries no field of study and no certification issuer, and
  `<candidate_profile>` has certification names and institutions only. So the product model is
  never shown those two facts. Should it be? (A prompt-input change: its own branch, consumer
  list and eval.) **Filed as item 202.**
- Also in item 202 and the P1 dossier: the product rendering prints the field twice when the
  degree already names it, and the degree placeholder in `static/app.js` invites that input. Fix,
  or leave?
- **Correction owed to the owner (said in chat already):** the orchestrator's question for item
  196 said the shared fix "changes product prompt input". That was wrong for corpus mode. The real
  readers of `resume.text`: the eval judge, the grounding/claims sources, keyword overlap, and
  fallback paths only (`analyzer.py:1616-1626`, `:3311-3312`, `blueprints/generation.py:1906-1912`,
  `blueprints/analysis.py:763-766`). In the `primary_fallback` case `specificity_density` moves
  (0.556 to 0.667 on one sample).
- **From P2 (item 192), not addressed and not filed:** the synthetic seed's skills carry five keys
  (`display_order`, `is_active`, `is_pending_review`, `source`, `tag_links`) that neither the
  exporter nor the importer reads; the new refusal covers education only. Widen it to every
  entity? Also a declared limit: `validate_seed` accepts a non-list `educations` or a non-dict
  entry and `import_seed` then raises a raw `TypeError`. And a stated decision: a hand-made seed
  carrying `candidate_id` in an education is now refused.
- Item 192 is `watching`; close it after its PR merges?
- Close item 196 after its PR merges? (`verified_by`: the tests in
  `tests/test_build_context_db.py` added on this branch.)

## Owner decisions (chat, 2026-12-09)

1. Item 196: fix the shared rendering in `db/build_context.py`.
2. Close 130, 131, 198, 195, 175, 179, 191 with a named test each.
3. Push each branch with a PR into `main`; merge nothing.
4. Stretch allowed: 134; 139 and 60; template drift (135, 177 point 11). Plan approval is the
   sign-off for editing the handoff template, two sites only. The charter is not edited.
5. Keep this file current.

## Prohibitions

No paid model call. No merge, tag, workflow dispatch or Dependabot PR. No golden cell, facts file
or manifest hash edited. No model pin or prompt template change. No hook bypass. Production files
are edited with Edit and Write only.

## Facts with no permanent home yet

- PR #216's red py3.13 check went green on attempt 2 of run `48255618096`: a pass on retry, so the
  item 46 timing flake is unproven and live.
- PR #218 merged with two failed non-required checks: the docs-site build job and the CodeQL
  results check. Why the docs-site build failed on that PR was not examined; it passed on `main`.
- PRs #216 to #218 merged a minute apart without `update-branch` (each merge commit's second
  parent is the branch's own tip). Under `strict: true` that needs an admin; `enforce_admins` is
  off. Inferred from the parents, not confirmed.
- The other agent's local branches (`chore/repo-defects-sweep`, `fix/retired-applications-findable`)
  were gone at the start of this run; only `main` existed.

## Open reviewer findings

None.

## Ruled out

Nothing yet.
