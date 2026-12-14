# Run log — the unattended run of 2026-12-14

> **Purpose:** what the run did, step by step, with exit codes and pull request numbers, so the
> owner and the next session can check it against git. Appended as each step finishes.
> **Audience:** `dev`.
> **Authoritative for:** nothing. The branches, items and the handoff are the record; this is
> the index.

Session `e0b1aaa3-a38a-4ac4-b623-1388b30ee023`. Plan approved 2026-12-14 through `ExitPlanMode`.
The method is in [`../unattended-runs.md`](../unattended-runs.md). Times are UTC.

Approved: land last night's two branches as one pull request; then three stacked branches
(the method reference and compaction replay; item 205's strip; the picks and item 206). Each push,
pull request and merge on `ci_wait` exit 0. No paid call.

## Phase 0 — start

- Pointer check on `Handoff: docs/dev/handoffs/later-run-picks.md @ chore/later-run-picks
  (6b830b23)`: OK. Done in plan mode, before approval.
- `verify_doc_template.py … --event consumed`: exit 0, fingerprint `d5061e9796bd`. Done after
  approval, because plan mode forbids the write.
- Decisions page: 34 picks, none newer than 2026-12-13T11:30:27Z.

## Phase 1 — last night's two branches, one pull request

- `git merge main` into `chore/later-run-picks`: `23dbc676`. `git diff 6b830b23 HEAD` is empty.
- Free memory at gate start: 4.69 GB (it read 1.9 GB about an hour earlier). Two `python`
  processes started 07:23 local were running; they are not this session's and were left alone.
- **Gate on the tree of `23dbc676`: `GATE_EXIT=0`.** `4954 passed, 11 skipped in 490.92s`;
  `221 passed, 4965 deselected in 565.19s`; `[ux] networkidle pre-drain: 2 stall(s) in 115
  reach(es), 31.7 s waiting`; 0 ` RERUN` lines; `gate --result: PASSED on this tree`.
  Finished 16:19:15Z.
- The tip of `fix/call-log-append-lock` (`418266ff`) was not gated alone, on the owner's answer
  "One gate at the tip, one PR".
- Pushed. **PR #268.**
- `python -m scripts.ci_wait 268`: **exit 0**, `ci-wait: GREEN`; pre-drain `2 stall(s) in 115
  reach(es) … 2 deliberate, 0 unintended`.
- `gh pr merge 268 --merge`: merged as `bd68f3c4`. Done after branch A's first commit, for the
  reason in the next section.

## A plan-gate stamp, caught before the merge

Writing the pull request's body file while `chore/later-run-picks` was checked out stamped this
run's approval to that branch (`.approved-branch-…` read `branch=chore/later-run-picks`). The
gate retires an approval when its stamped branch merges, so merging #268 first would have
refused the first edit on branch A. Branch A was cut from `23dbc676` and its ledger commit made
before the merge; the stamp then read `branch=feat/unattended-run-method`. No marker was touched
by hand. **Change from the plan:** branch A starts from `23dbc676`, not from `main` after the
merge.

## Branch A — `feat/unattended-run-method`

- `f280cd39`: the session's ledger file. No gate: one ledger file.
- Red first: `tests/test_plan_replay_after_compaction.py`, 13 failed (the function did not
  exist).
- `plan_replay` in `scripts/enforcement/adapters/claude_context_hook.py`. Neither that file nor
  `plan_gate.py` is on the gated-surface list, so no consumer dossier.
- **A measurement changed the design.** Run against this session's own approved plan with a
  3,500-character cap, the replay cut off inside "Method for this run" and lost the stop rules
  and "Not in this run". The cap is now 7,000 with no dossier beside it and 3,500 beside one.
  Re-run: 6,027 characters, all four sections whole, exit 0.
- `docs/dev/unattended-runs.md`, item 221, `handoff-ledger-shrink-proposal.md`, this log.
- **Mutation check, first pass:** 10 of 13 mutants killed. One survivor was a real fault (a
  `# ` line ended a kept section, so a shell comment in a code block would have cut it), one
  needed a test (the dossier's share beside a plan), one is equivalent (an empty plan path
  fails the read and is caught either way).
- **The reviewer (Sonnet, read-only, told to refute) found, and these were fixed before the
  commit:**
  1. The heading list fitted this run's plan only. Checked by me against the eight newest plan
     files: four of them would have replayed nothing. The list now holds the headings those
     plans used, matched as whole words, and a plan that matches none gets a pointer to its
     file in place of silence.
  2. A plan edited after its approval was replayed as approved. It now gets the pointer.
  3. The frame called all the text the owner's. Only quoted text is; it now says so.
  4. The 10,000-character sum left out the epic banner and the threshold notice. The reviewer
     measured the existing dossier replay at about 270 characters over with both present, a
     fault from before this branch. The dossier's share now comes out of what is left; three
     new tests cover the combinations. The banner cannot appear on this machine (its branch
     is gone), so those tests use text of the measured sizes.
  5. The reference said the maintainer lane "binds it unchanged" while changing three of its
     steps. It now names the three, each as the owner's word in the plan.
  6. Item 221 and the reference cited item 108 for the owner's 2026-10-04 decision and listed
     options that are in no repo file. Both now cite
     `docs/dev/handoffs/chore-agent-doc-drift.md` and mark the wider reading as mine.
  7. A header clause promised something the reference does not contain. Cut.
- **Mutation check, second pass, after those fixes:** 18 of 19 killed. The survivor was a
  term the new sum had made redundant; it is removed. `60 passed` on the two test files. The
  live probe against this session's plan: exit 0, 6,093 characters, the four sections whole.
- **Reviewer points not acted on:** the plan file is read whole (plans are a few kilobytes);
  a session with no `CLAUDE_PROJECT_DIR` reads the `unknown` key, as the plan gate itself
  does; a linked worktree is not stamped by the plan gate (not said in the reference). Its
  "checked OK" list was not re-checked by me.

- `b3b4a6d1`: the branch's work. `e7734d56`: `main` merged in after #268 (no content change
  beyond `main`'s own).
- **Gate, first attempt, on `e7734d56`: STOPPED BY THE HARNESS.** Started 16:40:27Z; the
  gate's own preflight read 4.14 GB free. The harness's notice: "was stopped because the
  system is running low on memory … while the session was idle". The log ends in the default
  tier at 98%, with no failure line before it and no `GATE_EXIT` line. Read at 16:46:59Z:
  4.05 GB free; no gate, pytest or test-browser process left (process table searched by
  command line), so the wrapper's death took the gate with it this time. Nothing of this
  session's was running beside the gate. So the stop came with about 4 GB free at both ends,
  which is the highest reading on record for one.
- The owner's rule for this (2026-12-14, "Gate's own check, nothing beside it") is being
  followed: a 10-minute wait, then one retry.

- **Gate, retry, on `1c2225e9`: not stopped; FAILED on one real test.** Started 16:57:24Z
  after the wait, 4.05 GB free by the gate's preflight, nothing of this session's running.
  `1 failed, 4987 passed, 11 skipped in 380.11s`; 0 ` RERUN` lines; `gate: FAILED at
  pytest -m "not ux" -n auto (exit 1)`; the UX tier did not run. The failure,
  `tests/test_wiki_relevance_classification.py::test_every_top_level_entry_is_classified`:
  `Unclassified top-level entr(y/ies) for wiki-relevance: ['docs/dev/unattended-runs.md']`.
  This branch's defect: the new reference was not classified.
- The owner was present and asked a question at this point. Asked whether to fix and re-gate,
  the owner answered in chat: "continue this run as advised and we will hold a parallel
  conversation about improving these runs and tracking fable usage". The session's model was
  switched to Opus 5.5 by the owner (`/model opus`) before that answer.
- Fix: `docs/dev/blast-radius/unattended-run-method.md` first (the module is a gated surface;
  the guard refused the edit until it existed), then one entry in
  `scripts/wiki_relevance.py:KNOWN_RELEVANT_TOP_LEVEL`. The four test files that touch the
  module or the replay: `68 passed`.

- **Gate, third, on `3576852d`: FAILED in the UX tier on one test this branch does not touch.**
  Started 17:10:15Z, 3.68 GB free. Default tier passed. UX: `1 failed, 220 passed`, 0 ` RERUN`
  lines; `test_regenerate_survives_reload` found the page at "Select a user", not Compose.
  The file alone, five times: `2 passed` each (one run 40.56 s against about 11 s). Filed as
  item 222 (`watching`, epic 19).
- The owner, asked (question dialog): "File the flake, gate again (Recommended)". A fourth full
  gate runs on the commit that files item 222.
- The owner, chat, same time: "we are not using fable for orchestration and planning on this
  run because fable usage expired due to my not being able to track it. we will return to fable
  for some larger planning and orchestrating tasks, but opus mayb become the default depending
  on performnce over the next 2 days."

- **Gate, fourth, on `c312426b`: PASSED, then read STALE.** Started 17:31:43Z, 3.31 GB free.
  `gate: all steps passed.`, `GATE_EXIT=0`, 0 ` RERUN` lines, `[ux] networkidle pre-drain: 2
  stall(s) in 115 reach(es)`; `test_regenerate_survives_reload` passed. `gate --result` read
  STALE: at 17:32:01Z the PreCompact hook appended a `compacted` row (`trigger: auto`) to this
  session's ledger file, 18 s into the run, and that line is the only change from the gated
  commit. The four test files that read ledgers pass with it: `121 passed`.
- **The compaction (C-12):** a real one. This session's context was rebuilt from a summary that
  ends at the start of the fourth gate. **Correction:** this entry first said the context "still
  held the whole conversation afterwards". That was false, written from inside the rebuilt
  context without noticing it was one; corrected on branch B once the summary's end point was
  compared with the row's time. Everything after 17:32Z rests on tool output, git, this log or
  the plan file. Anything from before rests on the summary unless it was re-read; the work
  after it did not depend on any such fact.
- The owner, asked (question dialog): "Commit the row, push on this gate (Recommended)". A
  one-time exception for this branch: the pull request says the local gate ran on the commit
  before, and CI runs the full suite on the final tree.

- **Pushed** (`4b0d12fe`) as PR #269. Not merged: merges come after all building.

## Branch B — `fix/handle-strip` (item 205)

- **Measured first, for free** (`docs/dev/diagnosis/handle-strip.md`): the page shows both
  fields; of 189 leaked handles in the 2026-12-10 records, 181 sat in parentheses and 8, in 4
  sentences in 4 of 40 cells, were part of the sentence. A strip that only deleted them would
  break those 4: the plan's stop rule for this branch.
- The owner, asked (question dialog): "Ordinals for bare question ids (Recommended)".
- Built: `hardening.strip_prose_handles`, applied in `clarify`, `clarify_iteration` and
  `recommend_bullets` after the reply is parsed. No prompt change. Commits `70d5c818` (measurement
  and red tests) and `96f357e1` (the fix, CHANGELOG, item 205, one wiki sentence).
- Checks: 27 new tests; replay over the 188 kept snippets, `changed: 188`, no handle left in any,
  every output read by hand; `455 passed` across the related test files.
- Reviewer (Sonnet, read-only, told to refute): nine findings, reasoned without a shell. All
  inputs then run; all held (a doubled "the the", "(see q4)" left as "(see)", "word(q1)word"
  glued, ASCII ranges "(q1-q4)" missed, a capital after "e.g.", and the eval's recommend capture
  also reading stripped text). All fixed, 54 tests, replay output unchanged. A grounding auditor
  checked the wiki sentence and found the one before it overbroad; qualified.

- **Gate on `73120145`: PASSED on this tree.** Started 18:38:22Z, 2.93 GB free. Default tier
  `5042 passed, 11 skipped`; UX `221 passed`; 0 ` RERUN` lines; `[ux] networkidle pre-drain: 2
  stall(s) in 115 reach(es)`. `gate --result: PASSED on this tree`.
- **Pushed** as PR #270, based on branch A. Not merged: merges come after all building.

## Branch C — `chore/run-picks-2026-12-14`

- Decisions page re-read before the handoff: 34 picks, none newer than 2026-12-13T11:30:27Z.
- Items 34, 208 and 219 closed on the owner's picks, each with `verified_by` tests; item 219's
  point 5 filed as item 223 (deferred).
- Item 206: `docs/dev/record-errata.md`, with a pointer from `docs-ia-design.md` §3 rule 1 and
  its wiki page. Unenforced; the check stays on the item.
- Item 171, read only: #127 fails the format check alone ("10 files would be reformatted", run
  `48645328372`); a `release.yml` dispatch with `target = none` builds only
  (`release.yml:17-20`, `:138`). Options for the open questions written on the item.
- Item 177: the pick's condition is not met; unchanged. Item 213: the `robert` card checked and
  reported; nothing edited.
- `docs/dev/unattended-runs.md` reworded as one method among several (owner, 2026-12-14).
- Reads sent to two Haiku subagents (the `robert` grep, item 177's list); each claim used was
  re-checked by the session. The `robert` reader missed that a full personal name is in 3
  tracked files; found by the session's own check and reported on item 213.

- **Gate on `4bd0560f`: stopped by the session harness for low memory.** Started 18:59:12Z;
  the notice: "stopped because the system is running low on memory", "while the session was
  idle". The log ends at 48% of the default tier with no failure. At 19:02:21Z: free memory
  3.17 GB; the only `python.exe` was the isidium MCP server started at 07:23 (not this
  session's); no browser process. By the owner's rule: a 10-minute wait, then one retry on the
  commit that records this stop.

- **Gate retry on `fa483dbe` (19:12:46Z, 3.15 GB free; after the 10-minute wait, the only
  `python.exe` the isidium MCP server): FAILED on one test.** `1 failed, 5041 passed`, 0
  ` RERUN` lines: `test_every_top_level_entry_is_classified`, "Unclassified ...
  ['docs/dev/record-errata.md']". **The same defect as branch A's**, and the session's own:
  both times the test was run before the commit and passed, because it lists `HEAD`'s tree,
  where a new file is not yet present.
- **C-11, a recurrence, so a mechanism on this branch:** the test now also lists files that
  are staged, or untracked and not ignored, so running it before a commit sees a new file.
  Shown: a throwaway untracked `docs/dev/zz-untracked-probe.md` turned it red, and was
  deleted. The new doc is classified (`scripts/wiki_relevance.py`), after this branch's
  consumer dossier `docs/dev/blast-radius/run-picks-2026-12-14.md`.
- **A compaction row at 19:20:10Z** (`trigger: auto`), 21 s after that gate ended
  (`GATE_END 2026-12-14T19:19:49Z` in its log). **It rebuilt this session's context from a
  summary**, which ends with the gate's failure being read. Corrected in place on
  2026-12-14 near 19:40Z, before this branch merged: the entry first said the context held no
  summary later than 17:31Z and that the compaction was during the gate. Both were false, and
  the first is the same wrong claim this log corrected at 17:32 (a rebuilt context does not
  look rebuilt from inside). Found by matching the summary's last event to the row's time.
  The fix, classification and test change after it were made from files, not from memory.
- A third gate on the fix. The memory-stop retry is spent, so a memory stop now parks the
  branch NOT GATED.
- **Third gate on `bb0828dd` (19:22:51Z, 3.56 GB free): passed.** `5043 passed, 11 skipped`;
  UX `221 passed`; 0 ` RERUN` lines; `gate --result: PASSED on this tree`. Then the handoff
  (`6699dd89`, docs only), push, **PR #271** (base `fix/handle-strip`).

### Landing

- **#269:** `ci_wait 269` exit 0 (GREEN; no absorbed reruns; pre-drain 2 deliberate stalls,
  0 unintended). Merged `2ffcf13b`. GitHub moved #270's base to `main` at 19:42:15Z.
- **#270: `ci_wait 270` exit 2 (ERROR). The run stopped here, as the plan says.** The six
  required checks were `not registered yet`; `gh pr checks` said `no required checks reported
  on the 'fix/handle-strip' branch`. Cause, read and not guessed: `.github/workflows/ci.yml:6-7`
  runs only for pull requests to `main`. #270 was opened on branch A, so only `verify` ran on
  it, and the base move starts no run. **The run method itself caused it**: its build order
  opens each pull request on the branch before. Filed as item 224, with options. Not seen in
  any earlier record. #270 and #271 were left open; nothing pushed or merged.
- **The owner, in chat (exact time not recorded; the reopen followed it):** "yes, close and reopen #270 then #271. and track what happened that
  broke this session". `gh pr close 270`, `gh pr reopen 270` (21:09:33Z, 21:09:35Z); the six
  checks listed `pending` 20 s later. About 1 h 27 min stopped, base move to answer.
- **Tracked on this branch, before #271 merges:** item 224; one sentence in
  `docs/dev/unattended-runs.md` build order step 4 (and the line after it qualified); the
  wiki log's no-edit check repeated; this entry; the handoff.

**Corrections to the approved plan's text**, found while re-deriving figures:

- The plan says a gate "passed" at 2.21 GB on 2026-12-09. The record says it "ran to
  completion" and failed on one real test, with the browser tier not run
  (`unattended-run-2026-12-09.md:326-331`). It was not stopped for memory, which is the point
  the figure was used for.
- The reviewer's count "4 of 17 branches gated at their own tip" is not re-checked and is not
  used in the reference.

**Slips, disclosed:**

- One `sed` on a tracked file (`handoff-ledger-shrink-proposal.md`, one phrase), against this
  run's own rule of Edit and Write tools only.
