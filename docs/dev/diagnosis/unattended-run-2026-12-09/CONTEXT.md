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
| P3 item 197 | `fix/specifics-check-nonbullet-lines` | **review closed** after two fix rounds (`109535b` + wiki commit) | none yet; the P4 tip gate is to cover it | none | none |
| P4 item 194 prep | `feat/eval-keep-generated-text` | cut from P3's tip; Opus implementer dispatched | none yet | none | none |

- **CURRENT STEP, 2026-12-10T02:30Z (supersedes everything below in this list): THE TIP GATE
  PASSED AND #222, #223, #224 ARE MERGED.** Detail in the run log's last section. Gate 2 passed
  at `dd38e924` (4543 passed, 9 skipped; UX 195 passed, 2 xpassed; 0 reruns; `gate --result`
  PASSED), after gate 1 failed on unlisted recursive walks in two new test files (repaired on
  the introducing branches, merged forward). The owner merged-by-instruction #222 `570c62c`,
  #223 `33b4503`, #224 `9c02af9`; `main` is `9c02af9`. The owner said "keep going when the gate
  finishes". **Now:** one Sonnet agent (a) fast-forwards local `main`, (b) merges `origin/main`
  into `fix/specifics-check-nonbullet-lines` and forward up the stack (the tree at the tip must
  come out identical to the gated tree; check `git rev-parse HEAD^{tree}` before and after),
  (c) writes and validates a handoff on each of P3, P4, S1, S2, S3, merged forward, and the
  FINAL handoff on the tip (S4), which carries the full owed list and deletes this file.
  **Then the orchestrator:** push six branches, six PRs into `main` in stack order, `ci_wait`
  each, record exit codes; then, in chat, the owed list grouped by what each decision unblocks.
  After the owner merges the rest: `git checkout main && git pull --ff-only`, print and check
  the pointer for the final handoff, prune merged branches with the owner's OK. Items 196 and
  192 are still `watching`; closing them is the owner's call.
- **OLDER STEP, 01:50Z: ALL PACKAGES
  ARE BUILT. ONLY THE GATE, THE HANDOFFS AND THE PUSHES REMAIN.** S4
  `chore/handoff-template-drift` stopped by the plan's rule at `daa7a71c` (docs only; the
  template is unedited because the wanted edit blocks every older handoff on `consumed`; four
  options for the owner are on items 135 and 177). Stack, each cut from the one before:
  `main` <- #222 <- #223 <- #224 <- P3 <- P4 <- S1 <- S2 <- S3 <- S4 (tip, checked out).
  **Ungated and unpushed: P3, P4, S1, S2, S3, S4.**
  **Waiting on memory:** a background PowerShell wait reports `MEMWAIT_DONE` when free memory
  reads 2.6 GB twice a minute apart (it may be cut off by the tool's own time limit; if its
  output has no `MEMWAIT_DONE free=2.6+`, read memory by hand and relaunch it). **When memory
  allows and no agent is running:** `bash <scratchpad>/gate.sh <scratchpad>/gate-tip.log` in the
  background; evidence is `GATE_EXIT=0` in the log plus `python -m scripts.gate --result`; count
  `RERUN` lines. **After a pass:** one Sonnet agent writes six handoffs (P3, P4, S1, S2, S3 each
  on its own branch then merged forward docs-only up the stack; S4's is the FINAL handoff on the
  tip, carrying the full owed list and deleting this file), adapting `build_handoff_p2.py` and
  modelling on `docs/dev/handoffs/seed-import-unknown-keys.md`; each validated last with
  `--event generated`. Then push the six branches, PRs into `main` in stack order, `ci_wait`
  each (background, own log, `CIWAIT_EXIT=` marker). **If the gate fails for a real reason:**
  bisect by running the failing tests at each branch tip, send the fix to a Sonnet agent on the
  branch that introduced it, merge forward, gate again once. **If no gate has passed by
  04:34Z:** push nothing; write the final handoff on the tip saying every branch after #224 is
  built, reviewed, ungated and unpushed; present the owed list to the owner in chat.
- **OLDER STEP, 01:45Z:** S3
  `fix/corpus-count-retired` (item 60) is built on S2's tip and accepted with no fix round (run
  log, "Stretch 3"). Stack: `main` <- #222 <- #223 <- #224 <- P3 <- P4 <- S1 <- S2 <- S3;
  **P3, P4, S1, S2, S3 are ungated and unpushed** (memory 1.96 to 2.45 GB since 00:10Z, rule is
  2.5). **Now:** S4 `chore/handoff-template-drift` (Sonnet; items 135 and 177 point 11; it must
  STOP if the template change would make earlier handoffs fail a `consumed` check). **Then, in
  this order:** (1) the gate at the tip the moment memory reads 2.5 GB or more with no agent
  running (`gate.sh gate-tip.log`); (2) one Sonnet agent writes the five or six owed handoffs,
  each on its own branch and merged forward docs-only, adapting `build_handoff_p2.py`; (3) push,
  PRs into `main`, `ci_wait`; (4) the final handoff on the tip, which carries the full owed list
  and deletes this file. If no gate has run by 04:34Z: push nothing more, write ONE final
  handoff on the tip that says every branch after #224 is built, reviewed, ungated and unpushed,
  and tell the owner. **Owed by the owner, new from S3:** the two neighbouring corpus-count
  states recorded on item 60.
- **OLDER STEP, 01:35Z:** S2
  `fix/capture-cleanup-demo-state` (item 139) is built on S1's tip and accepted after two fix
  rounds and a final safety check (run log, "Stretch 2"; caveats on item 139). Stack:
  `main` <- #222 <- #223 <- #224 <- P3 <- P4 <- S1 <- S2; **P3, P4, S1, S2 are ungated and
  unpushed** because free memory has stayed under 2.5 GB since 00:10Z (1.96 to 2.45). **Next:**
  S3 `fix/corpus-count-retired` (item 60, Sonnet; its UX regression test needs Chromium, so run
  only that one test, not the suite), then S4 (template drift, last). Re-read memory at each
  hand-back; the moment it reads 2.5 GB or more with no agent running, run ONE gate at the
  current tip (`gate.sh gate-tip.log`), then one Sonnet agent writes every owed handoff (each on
  its own branch, merged forward docs-only), push, PRs, `ci_wait`. If no gate can run before the
  window closes (04:34Z): push nothing more, write the final handoff saying so, tell the owner.
  **Owed by the owner, new from S2:** decide whether the snapshot's database read should open
  read-only (WAL sidecar effect not verified); nothing else.
- **OLDER STEP, 00:45Z:** S1
  `fix/console-smoke-cost-copy` (item 134) is built on P4's tip and its review is closed (run
  log, "Stretch 1"). The stack is now `main` <- P0 #222 <- P1 #223 <- P2 #224 <- P3 <- P4 <- S1,
  and P3, P4, S1 are **ungated and unpushed**. **Next: ONE gate at S1's tip covering all three**
  (`gate.sh gate-s1.log`; start only at 2.5 GB free; marker `GATE_EXIT=`; then
  `python -m scripts.gate --result`). After a pass: one Sonnet agent writes the three handoffs
  (P3 on its branch, merged forward; P4 on its branch, merged forward; S1), adapting
  `build_handoff_p2.py`; push the three; PRs into `main`; `ci_wait` each. Then S2 (item 139), S3
  (item 60), S4 (template drift, last), final handoff. If memory stays under 2.5 GB, go on to S2
  with targeted checks and say so.
  **New owed item for the owner from S1:** paste the corrected cost figures into `AGENTS.md:274`
  and `docs/dev/architecture.md:980` (text on item 134); the one-fixture cost bands are not
  verified for a real seeded fixture.
- **OLDER STEP, 00:15Z:** P4 is built
  and its review is closed after two fix rounds (tip: the wiki-and-run-log commit after
  `604eb2a`; detail in the run log, "Package 4"). **Next: ONE gate at this tip covering P3 and
  P4** (`gate.sh gate-p4.log` in the scratchpad; marker `GATE_EXIT=`; then
  `python -m scripts.gate --result`). Free memory read 1.99 GB at 00:10Z, under the 2.5 GB rule:
  re-read it, start only at 2.5 GB or more, and if it stays low go on to stretch S1 with targeted
  checks and gate later at a later tip. After a pass: Sonnet agent writes the P3 handoff on the
  P3 branch (merge forward docs-only) and the P4 handoff, adapting `build_handoff_p2.py`; push
  both; PRs into `main`; `ci_wait` each. Then stretch S1 to S4, then the final handoff.
- **OLDER STEP:** P3 is finished except gate, handoff, push
  and PR (detail in the run log, "Package 3"). P4 is with an Opus implementer (the plan's P4
  brief); the extraction-retry look (Sonnet, read-only, writes
  `docs/dev/diagnosis/extraction-retry-rate.md`) runs after the implementer hands back, on the
  same branch. Then reviewer, ruling, wiki check, ONE gate at P4's tip, handoffs for P3 (on the
  P3 branch, merged forward docs-only) and P4, push both, PRs, `ci_wait`.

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

## Owed, from the extraction-retry look (owner said "make it so", chat 2026-12-09)

Evidence: `docs/dev/diagnosis/extraction-retry-rate.md` (`b53a4ff`), read by the orchestrator.
Carry all of this into P4's handoff and the end-of-session review.

- **This replaces the start-of-run line "whether to look further at the extraction-retry rate".**
  The cause is known for 12 of 13: the handle-leak guard, a `b` bullet id in `keyword_placement`
  prose. It is item 140's leak (item 140 now carries a dated update). **Decision, before the paid
  calibration run:** reduce it at the source (a prompt change and a `PROMPT_VERSION` bump, own
  branch, eval before and after) or accept about one retry per two cells and budget for it
  ($0.0939 in retries plus $0.0896 in rejected first replies on the last sweep).
- **Check first, not verified:** whether item 140's prompt fix was already in `prompt_version`
  `2026-10-17.2`, the version the sweep ran under.
- **Item 203 (filed, open, agent):** the call log does not record why a reply was rejected. Small
  build on `analyzer.py` (gated; consumer list first). Best landed before the paid run.
- **Count correction:** 13 rejected of 28 first-pass calls (24 cells plus 4 pairs; 0 of the pairs).
  "13 of 24" counts cells only; cite the diagnosis file.
- **Seen and not examined** (in item 203): every extraction row reports 0 cached input tokens
  though a code comment says the retry hits the cache; the 4 pair fixtures may run with the guard
  inert.

## To discuss with the owner later: package 3 (item 197), the orchestrator's concerns

The owner asked (chat, 2026-12-09) for these to be captured for a later discussion. They go into
P3's handoff under "Decisions the owner owes" and are raised in chat at the end-of-session review.
Update each line as the reviewer and the fix rounds settle it; do not delete a concern because it
was fixed, mark it settled and say how.

1. **Years claims may now be checked by nothing outside the golden set.** The fix makes
   `compute_fabricated_specifics` skip every years-of-experience figure, on the item's own
   suggestion ("leave years figures to the claims report"). The claims report runs only for golden
   cases. Before the fix this check flagged an inflated "15 years" whenever "15" was not in the
   source; it also flagged true ones, which was the defect. Trading a false alarm for a blind spot
   is not obviously a gain. Where exactly the blind spot is (which eval suites, any product
   surface) is with the reviewer; **not yet verified**.
2. **This came from the orchestrator's brief, the third time this run.** The brief repeated the
   item's candidate fix as the design without asking where the claims report runs. The implementer
   noticed and said so. Same class as the two wrong facts in the P0 and P1 briefs: a planning
   statement taken from an item's text and not checked against the code.
3. **The better rule may be a design choice, not a bug fix.** Skipping a years figure only when
   the source's dates support it needs a tenure computation and a date to count to (`as_of`, item
   195's subject). In an eval the date comes from the payload; anywhere else it is "today". That
   is a behaviour decision about a shared deterministic check, and it may be more than this branch
   should decide unattended.
4. **The prose-line rule is a heuristic.** "Not a bullet or heading, ends in `.`, `!` or `?`, at
   least four words" will miss a summary with no final full stop and may scan a date or contact
   line that happens to end in one. How often either happens on real generated text is unmeasured:
   the golden fixtures' stored résumés showed no flag change at all (0 before, 0 after), which may
   mean the measurement cannot show anything, and cover letters were not measured.
5. **Comparability breaks again.** `fabricated_specifics` counts change from this commit (264 more
   lines read, 125 years claims skipped on the golden set), on top of P1's break in grounding and
   keyword-overlap figures. The paid calibration run should come after both, and nothing measured
   before today should be compared with it.
6. **Is this worth landing before the calibration run at all?** The check is warn-only and item
   197 is `watching`. If the narrower rule is not cheap, the options are: land the prose-line half
   only and leave years figures flagged as before; land both with the blind spot declared; or hold
   the branch. The orchestrator's lean, before the review is in: the prose-line half is a clear
   gain; the years half should land only with the narrower rule.

**After the review (reviewer's report, at `c96128d`; uncommitted note, commit with the next step):**

- Concern 1 is **confirmed**: `compute_claims_report` has one caller (`evals/runner.py` about
  2109, golden-v1 only) and is not a metric; `compute_fabricated_specifics` runs for every suite
  (`runner.py` about 419) and in `evals/corpus_drafting_probe.py`; no product or dashboard code
  calls it. A direct call showed an inflated "15 years" going from flagged to unflagged.
- New from the review: the skip also dropped non-tenure durations ("5 years of data"); the
  implementer's "0 before, 0 after" was two effects cancelling (99 of 132 fixtures flag with the
  skip off); prose false scans on address lines and numbered lists; prose misses on a summary with
  no final stop and on a wrapped paragraph's first line; the dashboard drops the prose results;
  five of nine red tests failed on a missing key, not on behaviour.
- **Ruling sent as fix round 1** (the principle: only remove false alarms and add separate signal;
  no blind spot; existing keys keep their meaning): (A) skip a years figure only when
  `hardening._claims_tenure` returns `ok` and the claim is within it, with `as_of` an optional
  keyword threaded from the runner and a default that means the old behaviour; (B) the old
  top-level keys stay bullet-only and prose results live only in the new keys, so the existing
  metric and trend stay comparable; (C) small prose fixes only, the rest written down as declared
  limits; (D) the dashboard tells the truth about what it shows; (E) a measurement that can show
  something. If any part is not small, the implementer stops that part and keeps the old
  behaviour. After the reply: one narrow re-review, at most one more fix round.
- Still for the owner: concern 3 (the narrow rule is a behaviour choice about a shared check;
  it is being built safe-by-default, but the owner may prefer to hold the years half), concern 4's
  remaining limits, concern 6 (land before the calibration run or not).

**Fix round 1 came back (implementer's report, not yet independently checked):** dossier
`43e2ab3`, red `0784b89` (16 failed), fix `fa74348`, docs and report `e69ef17`. Rule A built as
specified, sharing one helper with the claims report (`CLAIMS_TENURE_TOLERANCE_YEARS`); `as_of`
passed for every suite but tenure is readable only for seeded and golden fixtures; bullet keys
pinned by `test_top_level_keys_equal_the_pre_branch_result`; bullet keys identical on 132/132
golden fixtures, 125 summary years claims verified and skipped, prose 264 paragraphs and 0 flags.
Declared limits: "5 years of data" within tenure is skipped; full-stop addresses are read; a
summary with no final stop is missed; job-ad facts in a letter can flag. ruff, format, mypy, 661
tests exit 0. Wiki and help-text wording proposed in `p3-implementer.md`. **A Sonnet re-review
of `c96128d..e69ef17` is running.** Next: rule on it (one more fix round at most), then the wiki
check (the wiki page `generation-and-grounding.md:120` says bullets only: needs a scoped
scribe-and-auditor pass), run log, commit, then P4.

## Facts with no permanent home yet

- PR #216's red py3.13 check went green on attempt 2 of run `48255618096` (in the handoffs).
- Nothing else: everything from P0 to P2 is in the run log, the dossiers or the handoffs.

## Open reviewer findings

None.
