# The carried ledger's first migration: one owner list, a frozen remainder

> **Purpose:** the record of moving `docs/dev/handoffs/run-queue-loop.md`'s carried ledger to the
> shape charter W-1.4 asks for since 2026-12-15. It holds the consolidated list of what awaits the
> owner, the account of every line in and out, the adversarial checks run on it, and the pin for
> the part not yet migrated.
> **Audience:** `dev` — the owner, and the session that writes the next handoff or migrates the
> remainder (unit A3).
> **Authoritative for:** the owner list as of 2026-12-15, and the verdict on each of the 341 source
> lines (`handoff-ledger-shrink-migration/verdicts.tsv`). The live list after this is the latest
> handoff's part 1 (charter W-1.4).

Branch `chore/handoff-ledger-shrink`, session `8c2927c4`. The owner's answers, quoted: "Rule +
owner list now (Recommended)"; "Yes, 150 lines (Recommended)"; and, mid-run, "be sure to run
adverserial checks over this migration and rewrite so that nothing is lost or poorly migrated".

## The source, pinned

- `docs/dev/handoffs/run-queue-loop.md` at `0b449e16`, lines 91–1181: the carried section, 78
  blocks. sha256 of those lines as git stores them (joined with `\n`, trailing `\n`):
  `41f35f2ba3a2638dce2dc69bf750a278766b70d0b76228790ce8612180c80b6a`.
- **341 owner-facing entries** (top-level `- ` or `N. ` lines) in the 40 blocks headed "Still owed
  by the owner", "Decisions the owner owes" or "Decisions the owner made". Migrated here.
- **398 "declared, not filed" entries** in 38 blocks (first at line 111, last at 1178). **Frozen,
  not migrated.** They are unit A3: each still-open line goes onto an item or into the owner list,
  and each settled line is closed with its evidence, with counts in and out reconciled.
- 2 preamble entries (lines 97, 99: the "changes from the previous handoff" note, both about PRs
  #270 and #271, which have merged). Not carried.

## How each line was judged

1. Three read-only Sonnet readers classified the 341 entries: OPEN, ANSWERED (with evidence),
   ON-ITEM (the item and the place it records the ask), DUPLICATE (of a newer line), RECORD (a
   decision already made).
2. Deterministic checks: every inventory line appears exactly once across the three tables (341 =
   341; none missing, extra or repeated), and every DUPLICATE names a target that is itself kept
   or settled (0 unresolved).
3. **Two adversarial refuters**, told to treat every non-OPEN verdict as wrong until its evidence
   proved it right, checked all 309: 284 upheld, 10 overturned, 15 partly wrong. Their findings
   moved 27 lines. Most were ON-ITEM verdicts that pointed at a closed item (items 25, 62, 138,
   192, 208, 210, 213), where the ask would have dropped out of sight. Others found an item that
   did not hold the ask at all (item 221 and the harness setting; item 3 and the wheel-smoke
   required check). I re-checked the overturns for items 25, 192, 210 and 62 against the item
   files and `gh api` before applying them. Where a refuter offered a softer class (RECORD for item
   133's three limits), the line was kept OPEN.
4. After the refuters, I moved three more ON-ITEM lines whose item is closed (996 on item 130; 352
   and 369 on item 213) into the list.

5. Line 105 (the shrink's own three questions) was answered in this session and is marked so.
6. A script checks that every OPEN and ON-ITEM source line is cited in the list below, none
   missing.
7. **A third adversarial refuter read every list line against its full source entries.** It found
   the drops sound (it sampled 113 of the 122 dropped rows that hold a question or "owner",
   "decide", "pick", "confirm" or "whether"). In the written lines it found 7 high, 6 medium and
   7 low defects: options and second questions dropped (lines 17, 39, 49), item 7's line stale
   and missing its one open decision (26), an answered go re-asked (28), two asks merged (42), a
   wrong session (52), and dropped caveats and figures. All 20 are corrected. I checked the high
   ones against `0007:429-431`, `0209:63-65` and the source lines first. Six dropped lines (280,
   883, 884, 888, 945, 979) carried detail the list now holds, so they are cited beside the line
   that holds it, though their own class stays as judged.

**Result:** 341 in = 53 OPEN + 61 ON-ITEM, which together make the 61 lines below (an item's lines
are merged into one that names them all) + 133 ANSWERED + 49 RECORD + 45 DUPLICATE (227 dropped,
each with evidence a refuter upheld, or this session's answer for 105). Every line's verdict,
evidence and refuter note is in `verdicts.tsv`.

**Not checked:** whether the 284 upheld verdicts would survive a third reader. The refuters read
item headers and the cited lines, not every item in full.

## Awaiting the owner's decision (61 lines, newest first)

Each line names its source session (or, for the oldest blocks, the handoff that carried it) and the
source lines in `run-queue-loop.md` it consolidates.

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
