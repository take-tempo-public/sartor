<!-- provenance: schema=1 session=8c2927c4-0a09-4b1b-abb3-ccd1902cc822 branch=chore/handoff-ledger-shrink commit=aaf741cb actor=amodal1 agent=anthropic/claude-opus-5-5 generated_at=2026-12-15 -->

# Agent handoff — the W-1.4 handoff shrink: rule, template, size check and the owner list; written on `chore/handoff-ledger-shrink`

**Branch to create:** none until the owner approves a new plan. If this branch's PR is still open, landing it comes first.
**Base branch:** `main`

> - **Session `8c2927c4-0a09-4b1b-abb3-ccd1902cc822`** consumed `docs/dev/handoffs/run-queue-loop.md` (`0b449e16`) and worked attended, on one plan the owner approved through `ExitPlanMode`.
> - **The owner's words:** the opening prompt, "let's do the handoff shrink first to improve the context for this session"; question dialog: "Rule + owner list now (Recommended)", "Yes, 150 lines (Recommended)"; chat: "when do we do the sitting for the overnight session?" (answered: after this branch lands, in a fresh session), "yes, continue the shrink, sitting in a fresh session", and "be sure to run adverserial checks over this migration and rewrite so that nothing is lost or poorly migrated".
> - **This is the first handoff in the new shape.** Its carried section is the owner list in full, a board pointer and this session's own block, within 150 lines.
> - **This file is written before the PR is opened.** It cannot know whether it merged: read `git log --oneline -6 main` and `gh pr list --state all --author "@me" --limit 3` first.
> - **No paid eval or probe.** No tag, release workflow, Dependabot PR, prompt or model-pin change.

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

**Stream:** Epic E, `epic/e-release` (board 40): the open-item drawdown before the 1.1.0 alpha, plus the eval redesign (epic 180). This branch is process tooling (item 225's handoff shrink), not a stream branch.
**Sequencing rule:** strictly sequential, one branch at a time.
**Blocked until this stream tags:** the 1.1.x epic series.

- ~~PRs #215 to #272~~ ✓ merged (#272 is `feat/run-queue-loop`, item 225's queue and loop).
- **`chore/handoff-ledger-shrink`** ← this branch. Its PR is opened after this file is committed.
- Next: **the sitting for the first real overnight run on the loop**, in a fresh session with the owner present (owner list line 1). Then for the owner to choose.

**The release is 1.1.0, unchanged.** **Do not start the cut, the version bump or the CHANGELOG cut.** **Do not push a tag or dispatch `release.yml` or `docker.yml`.** **Do not run any paid eval or probe**: no spend is approved. **Do not merge any Dependabot PR.** **Do not hand-edit a golden cell, a facts file or a manifest hash.** **Do not rewrite a record**; corrections go in `docs/dev/record-errata.md`.

---

## What just landed on `main`

**Branch `chore/handoff-ledger-shrink` (not merged when written):**

1. `0f684cb5`: the session's ledger file (`consumed`).
2. The shrink itself (see `git log main..` for the commit ids):
   - charter W-1.4 amended (`docs/governance/charter.md:441`), with its mirrors in `maintainer-lane.md` step 0 and `enforcement.md`;
   - the handoff template's carried section reshaped, with a `<!-- max-lines: 150 -->` marker;
   - `scripts/verify_doc_template.py` refuses a section over its template's marker. It counts to the next section's heading and skips `~~~` fences. 13 new test functions (17 cases), red first; a mutation pass killed 8 of 8;
   - the consumer dossier `docs/dev/blast-radius/handoff-ledger-shrink.md`;
   - the migration record `docs/dev/diagnosis/handoff-ledger-shrink-migration.md`, with the 341-row `verdicts.tsv` beside it;
   - the proposal marked adopted; item 225, `unattended-runs.md`, CHANGELOG and the wiki log (verified no-edit).
3. This handoff.

**What was seen, and no more** (2026-12-15, local Windows):

- **Gate:** python -m scripts.gate on aaf741cb's tree: `gate: all steps passed.`, `5174 passed, 11 skipped in 429.15s`, UX `221 passed, 5185 deselected`, no ` RERUN` line, 2.98 GB free at start, `gate --result: PASSED on this tree`.
- **Old handoffs still consume:** over the 198 stamped handoffs, `main`'s checker and the new one fail the same 6 (pre-existing verbatim mismatches) with identical error text, each checked against its stamp-commit template (scratch script `all_handoffs.py`). `run-queue-loop.md` passes against `577f1da1`'s template.
- **Adversarial checks** (the owner's request): one refuter on the rewrite found a size-check bypass, a gap in who settles earlier declared lines, a stale ledger home and loose figures. All were fixed, the bypass with tests that are red first. Two refuters on the 309 drop or pointer verdicts moved 27. One fidelity refuter on the written list found 20 defects; all were corrected. Detail is in the migration record.

**Not seen:**

- **CI on this branch.** Not run when this was written.
- **A session consuming a handoff in the new shape.** This file is the first.
- **Whether the 398 frozen declared-not-filed lines hold anything the owner list should carry.** That is unit A3's job (list line 1).

---

## Carried-forward observations (owner decisions in full; everything else on the board)

### 1. Awaiting the owner's decision (newest first)

The source lines in [brackets] are in `docs/dev/handoffs/run-queue-loop.md` at `0b449e16`; each line's verdict is in `docs/dev/diagnosis/handoff-ledger-shrink-migration/verdicts.tsv`. Line 1 is this session's; the rest were consolidated from the previous handoff's 341 owner-facing lines.

1. **The sitting for the first real overnight run** (item 225). The candidate units and nine questions are only in `run-queue-loop.md` "What this branch should build" item 2; units A1 and A2 (rule, template, size check) are built here, so A3 is the shrink's only unit left. `3283f461` [104]
2. **`MEMORY.md` over the hook's 17.1 KB target** (about 20.9 KB; 24.4 KB load limit); cut it (item 7 territory). `3283f461` [106]
3. **The board is over its ceiling** (25 open against 10): a reduction sprint is due. `3283f461` [107]
4. **Item 224:** how stacked pull requests get CI (options and a recommendation on the item). `e0b1aaa3` [123]
5. **Item 205, the other half:** the model still writes the handles, and `recommend` still pays a retry when a rationale leaks; a prompt change needs a paid before-and-after probe. The eval leak report now counts cleaned text for `clarify.reasoning` and the recommend rationales, so its counts there no longer measure the model (the call log's guard rejections still do). `e0b1aaa3` [124]
6. **Item 206:** which check, if any, makes `record-errata.md` bind (a guard on record paths, or a quoted-words check). `e0b1aaa3` [125]
7. **Item 171:** the Dependabot options table (docs-site minor and patch bumps auto or manual, framework bumps, the ruff branch, release-path majors, when to add the merge queue). Recommended first: the ruff branch, free and fully observed. Nobody has looked at how `scripts/ci_wait.py` behaves with a queue. `e0b1aaa3` [126, 280]
8. **A full personal name in 3 tracked files** (two 2026-06 review records, one test fixture). Item 213 is closed (`0213:155`, "Worth the owner's look, not changed"); nothing open holds it. `e0b1aaa3` [127]
9. **Start the harness with `CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1`?** Gain: gates are not stopped mid-run; risk: real memory pressure reaches the whole machine. Not offered as a choice as of `e0b1aaa3`, and not tried; item 221 does not hold it (its 2026-12-14 answer chose a different rule, "Gate's own check, nothing beside it"). `e0b1aaa3` [128]
10. **May eval runs go wider than one worker** now the call-log lock exists? A paid run; item 208 is closed and leaves it undecided. `513ad30c` [152]
11. **Item 220 was filed `deferred` by an agent:** confirm or change the status. `513ad30c` [155]
12. **GitHub's vulnerability notice and the open Dependabot PRs** (44 vulnerabilities as reported then; 19 PRs): not looked into. `513ad30c` [157]
13. **PR #264's reviewer findings, unfixed on `main`:** a school seeded from Settings is offered again; the update route re-activates a rejected row; the import report counts accepted and pending together; no length cap on an institution name (`docs/dev/blast-radius/education-import-review.md:134-146`). No item. `cbd7348b` [215]
14. **PR #264's CodeQL failure** (6 new alerts, 2 errors) was never looked at; item 217 covers CodeQL policy, not this run. `cbd7348b` [216]
15. **Item 62's leftovers** (item closed, `0062:274-277`): `switchTopTab`'s raw cancel line is, by the probe, not what stops a moving scroll (left as it is); four smooth `scrollIntoView` sites ignore `prefers-reduced-motion`; the old first instrument's CI behaviour never observed. `cbd7348b` [218]
16. **Item 30:** read the `[ux] stall-record` lines of the next CI run that stalls; for the two other stalling tests, loop them as they are or add the instrument first; the `fix/*` branch the owner picked is not started. `cbd7348b`, `9aa81270`, `c23c39fc` [219, 502, 646]
17. **Item 105 / PR #264:** the side effect on roles. Options: accept it (the text is kept, as a role intro awaiting review); a second short call for education alone (about one more Haiku call an import); read the parsed Education section without AI; more prompt arrangements (six calls an arm did not separate them). Also: keep or undo the change that stops a retired education row reaching the prompt. `cf8dcd44` [248, 249]
18. **Pending and retired skills still reach the prompt** (`db/build_context.py`, the `Skill` query): file it, fix it, or accept it. No item. `cf8dcd44` [253]
19. **The Edit drawer has no help bubble.** Item 138 is closed (`0138:47`); not filed. `cf8dcd44` [254]
20. **Item 107:** the import-before-create design sitting, with the owner present. `780263a8` [276]
21. **Item 194:** read the 73 unread cells (free; a fault found is put to the owner before any paid regeneration); which fixtures go in each tier and the freeze; item 209's branch; the generate-mode calibration spend (floor $25.21); whether to try `AUTHOR_EFFORT = "low"` (the owner kept `medium`; a different effort mixes recorded settings across cells unless all are regenerated); whether the cut-off sales-senior request billed (only the provider's usage page can say). `780263a8` and the item 194 sessions [279, 748, 771, 809, 1033, 1034]
22. **Item 215, application id reuse:** migrate, guard the 21 routes, or accept as a limit; decide before 1.1.0. `780263a8` [281]
23. **Items 216, 217, 218** (item 200's split): a Windows or macOS CI job; triage of the 46 high CodeQL alerts and whether CodeQL blocks; a Dependabot `docker` entry for the base image digest. `780263a8` [282, 841, 1010]
24. **Item 201:** repair stale profile rows once at start-up, or leave it to the next Settings save (measured then: 1 of 4 profiles has a candidate row that differs from its config, on email, phone and Notes) (item 130's follow-up; item 130 is closed). `780263a8` [283, 974, 996]
25. **Item 177:** points 8, 10 and 13 are the owner's calls; points 9 and 12 need a design; point 3 (build the `min_*_score` thresholds `evals/README.md` says are not enforced, `0177:99-101`); `CLAUDE.local.md:30`, the owner's private file. `780263a8` [284, 984, 1083]
26. **Item 7:** the 12 merged memory files, held and not deleted because most of their sentences are absent from their survivors: delete or keep (`0007:431`; nothing is done until answered); whether to apply the sweep's STALE flags; closing item 7 and deleting the backup folder `memory-backup-2026-10-18`. The 44 FOLD files are item 176's (line 59). The 15 FOLD and 2 PARTIAL files are deleted and batches C and D audited (`0007:429-430`). `780263a8` [285, 1084]
27. **Item 199:** the screenshot schedule is stopped; a key, a key-free path, or no schedule for good. `780263a8` [286, 1009]
28. **Picks recorded and still to run** (each quoted on its item): item 98 "Build in a later run"; item 207 "Read the replies in a later run, then report"; item 36 "Have the next run read the children and report"; item 19 "Keep open, item 30 fix next"; item 145 "Keep open, own run next"; item 209, whose four golden cell edits have the owner's go ("Go, on its own branch later", `0209:63-65`) and whose paid re-judge needs its own spend ask. Items 212 and 208 are closed; 206's errata file and 205's strip are built. `780263a8`, `c23c39fc` [287, 648]
29. **Item 133's limits, kept when it closed:** an empty leftover folder or a same-named file does not refuse a name (the stricter reading is a one-line change); nothing in the product removes leftovers; the busy-database delete's message names an open file, and the lock is held about six seconds. `e14eb9d9` [311, 312, 313]
30. **Profiles already under `Example` or `Bundled` in another letter case** are not flagged or migrated. `105db186` [351]
31. **The backslash spelling of the account path in history:** count it only if the owner changes their mind about leaving history alone. Item 213 is closed. `105db186` [352]
32. **Four older handoffs still hold the local account path:** scrub them or leave them (item 213 is closed). `105db186` [369]
33. **`chore/board-reduction-options` (the board options page):** still wanted? `105db186` [375]
34. **Item 220:** should the judge request cache what repeats (the graded material first, with a cache marker)? A judge-prompt change: the owner, with a calibration check. `9aa81270` [456]
35. **Item 46:** is the changed control arm what the owner wants? It now proves the readers can see a partial file when one exists; it no longer proves they would catch a window as short as a real `write_text` leaves on a fast machine. Making that strong is a larger change, a seam inside `write_context_atomic` (production code). And how many green py3.13 runs close the item? `9aa81270` [476, 477]
36. **Should `--event generated` also check the stamp's commit?** Not built. `e265219a` [536]
37. **A shell write to a tracked file is seen by no guard:** is a mechanism worth building? `e265219a` [539]
38. **`work_items check` accepts closing an item whose decision owner is the user:** worth a check? `e265219a` [540]
39. **The merge guard's over-blocks** (a merge beside `tar -C` or `cd`, inside `bash -c` with a variable, in a `git` command holding a backslash). Item 210 is closed: "Discuss when back" (`0210:48`). Also: was closing the third hole and the review's three bypasses without asking acceptable, and is the over-block the fix added a trade the owner accepts? `ab3743fb`, `c23c39fc` [586, 612]
40. **Judge-to-judge agreement** (item 189, blocked): decide after item 209; the follow-ons (consistency only; re-check Haiku 4.5's status before step 9). `c23c39fc` and later [613, 1027, 1058]
41. **Item 25 is closed:** write `threaded=True` explicitly (the C-1 loopback posture)? It was never asked. The diagnostics-run freeze it reported has no other home (`0025:57`). `c23c39fc` [661]
42. **Items 197 and 60:** close or keep watching (each needs a falsifiable `verified_by`); item 197's narrower rule (hold the years half, or keep the prose half only?); the proposed help wording for `dashGroundedness` and `dashTileFlagged` looks unapplied (apply it, or leave it?); the rendered tile and the "Other lines" table were not checked in a browser; item 60's two corpus-count states. `chore/handoff-template-drift` [803, 816, 835, 945]
43. **Keep or leave the raw judge replies for parsed grades** (about 900 files a full run)? `chore/handoff-template-drift` [812]
44. **May item 184's run-size flags start before golden-v1 is frozen?** Item 184 holds the block, not the question. `chore/handoff-template-drift`, `chore/board-closes` [818, 978]
45. **Item 3's console steps** (TestPyPI and PyPI pending publishers, the environments and reviewer, GHCR visibility, `enforce_admins`), **and making "Wheel build + install smoke" a required check** (not on item 3; `gh api` lists six required checks without it). The first TestPyPI run needs a pre-release version in `pyproject.toml`, which is part of the cut. Seen and not examined, for the same console: PR #218 merged with its docs-site build failing, and PRs #216 to #218 merged a minute apart without update-branch, which under strict protection needs an admin (`enforce_admins` is off; inferred from the merge parents, not confirmed). `fix/corpus-prompt-field-issuer`, `handoff-next-session`, `chore/handoff-template-drift`, `chore/release-rehearsal-path`, `fix/wheel-install` [750, 784, 822, 979, 1002, 1008]
46. **Item 10 and the alpha:** waits on items 3 and 7 and the owner's alpha go (epic 40). `chore/handoff-template-drift` and earlier [823, 1090]
47. **Item 192 is closed** with these "not settled by this close" (`0192:54`): widen the unknown-key refusal beyond education (five unread skill keys)? Keep the `candidate_id` refusal on a hand-made seed? `chore/handoff-template-drift`, `fix/seed-import-unknown-keys` [828, 958, 960]
48. **Item 139's caveats:** should the snapshot's database read open the database read-only (WAL unverified)? `--purge-demo` deletes by name alone: accept, or add a guard? The monthly screenshot workflow runs this script and was not re-checked after the refuse-to-start change (with item 199). The rest is in `docs/dev/diagnosis/capture-cleanup-demo-state.md`. `chore/handoff-template-drift` [834, 883, 884, 888]
49. **Item 145, branch 2's start:** the C-2 wording, the PEP 668 fallback, whether bare `sartor` runs `up`, whether `sartor` is free on PyPI, separate native and container data. `chore/handoff-template-drift` and earlier [847, 1089]
50. **The orchestrator-brief class** (statements copied from an item's text unchecked): a mechanism, and what shape? `chore/handoff-template-drift` [852]
51. **The tree-walk miss:** should an implementer's targeted check list always include the repo-wide gate tests? `chore/handoff-template-drift` [853]
52. **Item 180, steps 8 and 9:** how a pair is graded, and whether results pool across pairs and cells. Item 194 findings 1 and 2 session [1035]
53. **Before relying on them:** the DDaT ladders other than software developer and the OGL v3.0 text are unread; the O*NET name may not be used in the possessive, and other prose in the repo may still use it (a grep would show). Item 194 findings 1 and 2 session [1037]
54. **Item 137, what is left:** the A/B (step 11); subagent pins; moving off Haiku 4.5; the `analyze_*` user-prefix breakpoint; a model override on `POST /api/tune/run`; `_load_baseline_scores` ignores `eval_mode`; a gate for "every baseline view skips candidates". Earlier sessions [1059, 1060, 1069, 1071, 1073]
55. **Eval-harness calls, each the owner's:** the four "lean" statements and the flows group (accept or revise) [1044]; a bad `--max-spend` exits 2 like a grading failure (accept or a distinct code) [1045]; how the dashboard shows a slash-bearing `case_id` (step 8) [1048]; judge rows keep `run_id ""` [1052]; `cost_usd` on iteration records includes `iterate_clarify` (align or leave) [1053]. Earlier sessions
56. **Small owner calls with no item:** carry the producer-id recipe to spolia as a proposal [1050]; trim the dashboard's embedded raw rows (about +28 KB, by arithmetic, not measured) [1051]; compare the prompt lock against `origin/main`'s copy (fragile on shallow CI clones), or accept a hand-edited lock [1054]; gate the mypy-strict roster for a new root module [1056]; verify the 89 top-level eval result files before they seed an A/B baseline [1064]; delete `evals/results/_test_stubs_quarantine` (337 files) [1068]; a dedicated error for an unlisted model, not a credential-looking `LLMConfigurationError` (the cost: 19 handlers keyed on `LLMResponseError`) [1075]; the Pipeline tab mixes eval and product spend [1081]. Earlier sessions
57. **Item 52:** make the gate refuse or warn on untracked files (a local gate passed while CI failed). Earlier sessions [1057]
58. **Items 168, 178, 65 (the wiki):** the scribe overstated again, the auditors' catch rate unmeasured, one data point for the Sonnet auditor; which mechanism for line cites whose content moved; the freshness counter re-diverges on the next scoped pass. Earlier sessions [1049, 1076, 1077, 1078]
59. **Item 176 (deferred by the owner):** the 44 fold-ins and 26 unhomed leftover lines. Earlier sessions [1085]
60. **An app-side race:** Save-and-continue during an in-flight arrival draft can lock Generate behind "You changed your composition after approving it". No item. Earlier sessions [1086]
61. **May agents use the harness's `EnterWorktree` location inside the repo? And a gate for the per-branch wiki obligation** (changes `scripts/gate.py`, a gated surface)? Earlier sessions [1088, 1091]

### 2. The board

`docs/dev/work/BOARD.md` is the home of every other open observation. Header when written: **Open 25 / 10 ceiling -- OVER** | Blocked 5 | Deferred 11 | Watching 45 | Epics 7 | Closed 125. **The board is over its ceiling; a reduction sprint is due** (line 3 above).

### 3. This session's own block (`8c2927c4`)

- **The previous handoff's own blocks** (its 38 "declared, not filed" blocks, 398 entries, lines 111–1178) were **not settled here**, by the owner's pick "Rule + owner list now (Recommended)". They are frozen: `run-queue-loop.md` at `0b449e16`, lines 91–1181, sha256 `41f35f2ba3a2638dce2dc69bf750a278766b70d0b76228790ce8612180c80b6a`. Settling them is unit A3, owed on item 225. The next session copies nothing from them.
- **Lines dropped from the owner list:** 227 of the 341 (133 answered, 49 records, 45 duplicates), each with its evidence and the refuter's verdict in `verdicts.tsv`.
- **Subagents, all Sonnet and read-only:**
  - three classifiers;
  - two refuters on the verdicts;
  - one fidelity refuter on the list;
  - one refuter on the rewrite.
  Their claims that changed anything were checked: items 7, 25, 62, 192, 209 and 210, and `gh api` for the required checks.
- **Not checked:** whether the 284 upheld verdicts would survive a third reader.
- **Shell writes to tracked files, which no guard sees:**
  - `cat >>` appends to `tests/test_verify_doc_template.py` (two test classes) and `docs/wiki/log.md`;
  - `cp` of the verdict table, then two Python rewrites of it (two account-path quotes reworded; line 105 reclassified);
  - `ruff format`;
  - a mutation script that rewrote `scripts/verify_doc_template.py` in place and restored it, byte-identical each run;
  - this handoff, assembled by a scratch script (`handoff/build.py`) from the template's verbatim sections, the migration record's list and its own text.
- **Plan deviation, declared:** the plan said I would check every drop myself. Adversarial refuters checked all 309 instead, and I re-checked the overturns that changed anything.
- **The witness pause** fired after each subagent hand-back and after the owner's messages, and was cleared each time by re-running the identical call. Once it refused a sibling Edit in a batch; the edit was re-run. `verify-binary-on-path` refused one command (`wmic` is not on PATH); it was redone without it.
- **Memory:**
  - `feedback-cumulative-open-ledger` was rewritten for the amended rule, with its index line.
  - `MEMORY.md` is at 20.2 KB; the hook asked again for it to go below 17.1 KB (line 2). Not done.
- **Wiki:** a verified no-edit pass was logged in `docs/wiki/log.md`. The checkpoint was not advanced.
- **Compaction:** two `compacted` rows (trigger `auto`): 2026-12-15T08:00:01Z, while the gate ran, and 09:13:23Z, after this handoff's first commit (`26a7153a`). The session-start hook reported each rebuild from a summary. After the second, the push, merge and pointer were done from git and the tools' own output; this file's facts come from git, the migration record and the gate log, not from memory.
- **This handoff's commit lands after the local gate** (on `aaf741cb`) and is covered by CI, not by a second local gate (item 52's gap).
- **Scratch only** (session scratchpad): the readers', refuters' and fidelity tables, `inventory.py`, `mutate.py`, `all_handoffs.py`, the gate log and `handoff/`.
- **Processes:** the gate is the only long process I started, and it has exited. `tasklist` shows one `python.exe` (PID 32472, about 10 MB), not this session's and not touched. No dev server was started.

---

## Recurrences observed this session → guardrail authored

1. **A rule meant to keep things in attention became a copy nobody read** (the W-1.4 class: the previous four handoffs each said the carried blocks were unread). **Mechanism authored on this branch:** `scripts/verify_doc_template.py` refuses a carried section over 150 non-blank lines, driven by the template marker; tests in `tests/test_verify_doc_template.py`. **Not covered:** whether the right lines were kept, and whether a session settles the previous handoff's own block. Both stay unenforced, and `enforcement.md` says so.
2. **A pointer to a closed item lost its ask** (the classifiers did it 7 times; the refuters caught it). Recognized as a member of the known class "a hand-maintained pointer rots" (charter C-10). **No mechanism authored.** One possible guard: `work_items check` refusing a close whose text says something is "not settled" or "still to be discussed". Not built: it is a guard on a schema I did not enumerate this session. Surfaced to the owner here, unenforced.
3. **Shell writes to tracked files** (carried class, owner list line 37). No mechanism. Unenforced.

---

## What this branch should build

**Nothing new is approved.** What is approved and unfinished: landing this branch.

1. **This branch's PR,** if it is not on `main`: `python -m scripts.ci_wait <n>`; on exit 0, `gh pr merge <n> --merge`. On 3, 1, 8 or 2: stop and report.
2. **The sitting for the first real overnight run on the loop** (owner list line 1), in a fresh session with the owner present. The draft units and nine questions are in `docs/dev/handoffs/run-queue-loop.md`, "What this branch should build" item 2, with three changes. Unit A is now only A3, migrating the frozen declared-not-filed lines, and may need splitting. Question 4's W-1.4 parts are answered (several runs; a size check at 150). Question 8's answer is that the run's handoff uses the new shape.

Not approved and not to be started without the owner: any paid run, any prompt or model-pin change, any real loop run, amending charter W-1 Posture, the launcher (item 145), any migration for item 215, the cut.

Scope is bounded to the above. Do not expand beyond it.

---

## First move

Run the pointer check (the whole line, with its `Handoff:` prefix). Then `python scripts/verify_doc_template.py <this file> docs/dev/AGENT_HANDOFF_TEMPLATE.md --event consumed --agent <agent>`. Read `git log --oneline -6 main` and `gh pr list --state all --author "@me" --limit 3`. Then hold the sitting: write a plan at `~/.claude/plans/<slug>.md` with the owner's answers quoted, and show it before touching any file. **Do not code first.** When you write your own handoff, carry part 1 forward, dropping a line only with its evidence, and settle this file's part 3.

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

**3. Hooks are not obstacles (see `AGENTS.md`, "Branch before code changes").**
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
- Quality gate before every commit: `python -m scripts.gate`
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
1. Quality gate green: `python -m scripts.gate`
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
   exits **0** only when every required check passed, no test needed a retry
   *and* the UX tier reported no unintended pre-drain stall; **3 = green, but
   stop and look**: a test needed a retry, or the UX tier's pre-drain report
   shows a stall outside the tests that stall on purpose (charter C-7 rule 3 —
   do not merge on it reflexively), **1** a failing required check plus its log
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
