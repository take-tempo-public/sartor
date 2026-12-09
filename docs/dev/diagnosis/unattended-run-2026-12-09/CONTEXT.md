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

- **Package:** P1 `fix/judge-source-field-issuer` (item 196), cut from P0's tip `3f28bce`. Opus
  implementer dispatched with the plan's P1 brief. Next: reviewer, rule, wiki check, gate, handoff
  (Sonnet; model on `docs/dev/handoffs/board-closes.md`, carrying its ledger), push, PR.
- **P0 `chore/board-closes`: DONE.** Gate passed at `7e8576f` (4400 passed, 9 skipped; UX 190
  passed, 2 xpassed; 0 reruns; `gate --result` PASSED). Handoff `3f28bce`, validated
  (`generated`, fingerprint `dc4355025c46`). Pushed; **PR #222**. `ci_wait 222` running in the
  background; its log is `ciwait-222.log` in the session scratchpad, marker `CIWAIT_EXIT=`. Record
  the exit code in the run log when it lands; a red check is recorded and not re-run.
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
