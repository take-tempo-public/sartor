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

| Package | Branch | Tip | Gate | PR | CI |
|---|---|---|---|---|---|
| P0 closes | `chore/board-closes` | `3f28bce` | passed at `7e8576f` | #222 | `ci_wait` 0 |
| P1 item 196 | `fix/judge-source-field-issuer` | `0fa1f6b` | covered by the tip gate at `0704747`, not its own tip | #223 | `ci_wait` 0 |
| P2 item 192 | `fix/seed-import-unknown-keys` | `ba5588c` | passed at `0704747` | #224 | `ci_wait` 0 |
| P3 item 197 | `fix/specifics-check-nonbullet-lines` | built, in review | none yet | none | none |

- **Now:** P3 built by Opus (dossiers `8f9c99b`, red `2ff8211`, fix `3e61777`, docs `f8816da`,
  report `c96128d`; detail in the run log). A Sonnet reviewer is running. **The open question for
  the ruling:** the fix skips every years claim, and the claims report runs only for golden cases,
  so an inflated years claim outside the golden set may be flagged by nothing. If the reviewer
  confirms it and says the tenure computation is callable here, send back: skip a years claim only
  when the source's dates support it, flag otherwise; if that is not cheap, keep the skip and
  record the hole as a decision the owner owes. Then: at most two fix rounds, wiki check (`python -m scripts.wiki_relevance` via `is_wiki_relevant` on
  `git diff --name-only <base>...HEAD`, then `python -m scripts.wiki_cites`, then a log entry in
  `docs/wiki/log.md`), update this file and the run log, commit.
- **Then P4** `feat/eval-keep-generated-text` (Opus) plus the extraction-retry look (Sonnet,
  read-only), built on P3's tip with targeted checks; then ONE gate at P4's tip covering P3 and P4.
- **Then stretch,** in order: S1 item 134, S2 item 139, S3 item 60, S4 template drift (LAST), then
  the final handoff, which deletes this file. Briefs are in the plan.
- **Gate rules:** start only at 2.5 GB free or more; `gate.sh <log>` in the session scratchpad
  writes `GATE_EXIT=`; evidence is that marker plus `python -m scripts.gate --result`. If the
  harness stops a gate for memory: look for the orphaned `python -m scripts.gate` process first
  (`Get-CimInstance Win32_Process`); the wrapper dies, the gate does not, and its red result on
  subprocess tests is not evidence. Do not restart on that tip; build on and gate at a later tip.
  If a tip gate is also stopped, stop gating, push nothing more, and tell the owner.
- **Per-branch close:** handoff by a Sonnet agent adapting `build_handoff_p2.py` in the
  scratchpad (model: the previous branch's handoff; carry its ledger byte-for-byte; validate last
  with `--event generated`; never edit after validating); a handoff written on an earlier branch
  is merged forward docs-only. Push, `gh pr create --base main`, `ci_wait` in the background with
  its own log and `CIWAIT_EXIT=` marker. A red required check is recorded, not re-run.
- **Subagent pattern that works:** the implementer writes dossiers first, red test, fix, targeted
  checks, a report file under this folder, and replies in 150 words; findings go back to the same
  implementer with SendMessage. The witness hook pauses the first Edit or Write after every
  hand-back (item 169): re-run the identical call.
- **Compactions:** the ledger recorded one at 2026-12-09T22:17:25Z (auto). State was re-read from
  git, `gh pr list` and this file; they agreed.

## Owner decisions (chat, 2026-12-09)

1. Item 196: fix the shared rendering in `db/build_context.py`. (Done, P1.)
2. Close 130, 131, 198, 195, 175, 179, 191 with a named test each. (Done, P0.)
3. Push each branch with a PR into `main`; merge nothing.
4. Stretch allowed: 134; 139 and 60; template drift (135, 177 point 11). Plan approval is the
   sign-off for editing the handoff template, two sites only. The charter is not edited.
5. Keep this file current.
6. The owner reviews the still-owed decisions **at the end of this session, after the merges**, to
   plan the next long session and its handoff. Present the full list in chat then, grouped by what
   each decision unblocks. Merges are the owner's go, PR by PR.

## Prohibitions

No paid model call. No merge, tag, workflow dispatch or Dependabot PR. No golden cell, facts file
or manifest hash edited. No model pin or prompt template change. No hook bypass. Production files
are edited with Edit and Write only.

## Owed at the start of the run

- **Before the paid calibration run:** its mode (assemble, generate, both); `scenario_misaligned`
  (accept about 1 cell in 5, or re-derive); the spend cap (floor $22.25 / $25.21); whether to look
  further at the extraction-retry rate once P4 reports.
- **Release console (item 3):** TestPyPI and PyPI pending publishers; the `testpypi` and `pypi`
  environments with a reviewer on `pypi`; GHCR visibility; `enforce_admins`; make "Wheel build +
  install smoke" a required check.
- **Item 7:** six remaining memory-consolidation decisions. **Epic 19:** close it, or keep it for
  items 30 and 57 (both watching).
- **Item 130 follow-up:** the held Notes user doc.
- **Close, keep or re-file:** item 140; item 25 (its premise is false); item 129; item 133.
- **CI and dependencies:** item 199; item 200; item 171 (19 Dependabot PRs open).
- **Launcher (item 145 branch 2):** the C-2 wording, the PEP 668 fallback, bare `sartor`, whether
  the name is free on PyPI.
- **Item 177** points 3, 8, 10, 12, 13. **Item 135's** charter line (`charter.md:206`).
- **Sequencing:** may item 184's run-size flags start before golden-v1 is frozen? Not verified.
- The longer carried list in the handoffs ("Decisions the owner owes") still stands.

## Owed, new this run (all of these are also in the P1 or P2 handoff)

- Merges of PRs #222, #223, #224, in order.
- Item 201: the repair for profile rows stale before item 130's fix. Build it, and when?
- Item 202: the `<career_corpus>` block the product prompts read carries no field of study and no
  certification issuer. Should it? Also there: the product rendering prints the field twice when
  the degree already names it, and the form placeholder invites that input.
- Close item 196 and item 192 (`watching`) after their PRs merge?
- Item 192's scope: widen the unknown-key refusal beyond education (the synthetic seed's skills
  carry five keys nothing reads; not filed)? Declared limit: malformed education shapes pass
  `validate_seed` and raise a raw `TypeError` in `import_seed`.
- Grounding and keyword-overlap figures from before P1 are not comparable with figures after it.
- Two orchestrator briefs this run carried a wrong fact (item 191's stale "not covered" text; "the
  product prompts read `resume.text`"), both caught by the independent reviewer. No fail-closed
  mechanism exists for that; declared gap.
- Memory: free RAM sat between 2.2 and 2.9 GB all run and one gate was stopped by the harness.

## Facts with no permanent home yet

- PR #216's red py3.13 check went green on attempt 2 of run `48255618096` (in the handoffs).
- Nothing else: everything from P0 to P2 is in the run log, the dossiers or the handoffs.

## Open reviewer findings

None.
