# Board reduction — options for each open item, 2026-12-16

> **Status:** an options report for the owner. No item's status was changed here.
> **Branch:** `docs/board-reduction-options` (run `loop-2026-12-16`, unit `board`), cut from `main` at `cf74a5fe`.

---

## What this is

The board reads **Open 23 / 10 ceiling** (`docs/dev/work/BOARD.md:5`). This report covers every file with
`status = "open"`: 20 items and 3 epics (19, 36, 180). Each one gets one recommendation (close, defer, watching, blocked
or keep), the evidence a reader can check, and what the change needs. The owner's pick for this unit was
"Options report only (Recommended)". Every status change below is a proposal, and so is every new item.

**Read from `main` (`cf74a5fe`)**, so the item files do not yet show the four other branches of this run (PRs
#283, #284 and #285, and `i209`'s parked branch). Where one of those changes the picture, the run queue is cited.

## A finding first: item 34 is already closed, so epic 36 can close now

The brief asked this unit to propose closing item 34 with
`tests/test_ux_stub_coverage.py::test_every_blueprint_binding_get_client_is_stubbed_in_the_ux_harness` as
`verified_by`. **That already happened on 2026-12-14** (`chore/run-picks-2026-12-14`): item 34's file reads
`status = "closed"` with that test and `test_the_walk_actually_finds_something` as `verified_by`
(`docs/dev/work/items/0034-corpus-blueprints-get-client-unpatched-in-ux-harness.md:6-11`). It does not rule out
the plan's pick; it only means the "close item 34" half is done. Both children of epic 36 are now closed (item 20 on
2026-08-09, item 34 on 2026-12-14), so the epic is closable today.

## A choice for the owner before the table: "open" or "blocked" for an item that waits on you

Thirteen of the 23 are `decision_owner = "user"`, and for most of them the next step is the owner's answer, not an
agent's work. The schema lets a `blocked` item carry `blocked_on` ("what the block is") and `decision_owner`
("who"), and only `open` items count toward the ceiling (`docs/dev/work/SCHEMA.md:62`, `:152-158`). Items 3 and 97
already use `blocked` for an owner decision (`BOARD.md`, "Blocked").

- **Gain:** the open count then shows what an agent can work on; the owner's queue is one list, under Blocked.
- **Risk:** it lowers the count without one decision being made. An item that sits in Blocked can be forgotten.
  The ceiling is advisory and counts only `open` (`SCHEMA.md:152-158`), so nothing would show the owner's queue
  growing.
- **Recommendation:** use `blocked` where the item already holds the options and only the pick is missing (marked
  **Blocked** below). Keep `open` where an agent can do the next step, or where a C-11 mechanism is owed.

## Item by item

| # | Owner | Recommendation | Evidence (checkable) | What the change needs |
|---|---|---|---|---|
| **7** PX-46 memory consolidation | user | **Close** | What is left: the 44 FOLD files, already item 176 (`deferred`); the STALE flags; the close itself, "the owner's" (`0007-px46-memory-consolidation.md:450`). | A memory sweep has no falsifiable artifact, so `closure_exception` named by the owner. Move the STALE-flags line onto item 176 first so it is not lost. |
| **19** UX-flake epic | agent | **Watching** | Children: 27, 28, 29, 31 `closed`; 30, 57, 222 `watching` (`grep '^status'` over the child files). No child is open. The owner's pick of 2026-12-13 was "Keep open, item 30 fix next" (`0019-ux-flake-solution-sprint.md`, last entry). | The owner's word, since it reverses a pick of 12-13. The epic already carries `guardrail` (it was reopened), so `watching` is valid. Item 30's fix would reopen it. |
| **36** Final March epic A | agent | **Close** | Both children closed: item 20 (`0020-legacy-generate-reachable-without-freeze.md:6`), item 34 (`0034-…md:6`). Item 36's own 12-13 entry: "both children of this epic are done or tracked elsewhere (item 67)". | `verified_by`, as epics 37 to 39 carry it (`0037-epic-b-render-ats.md:13-16`): the children's tests, `tests/ux/regression/test_20260809_wizard_rail_frozen_gate.py::test_step5_rail_is_locked_until_compose_freezes_the_composition` and `tests/test_ux_stub_coverage.py::test_every_blueprint_binding_get_client_is_stubbed_in_the_ux_harness`. |
| **50** C-7/C-10 enforced by Claude Code only | user | **Deferred** | `scripts/enforcement/adapters/git_hook.py` routes six guards, neither evidence nor consumer enumeration (`0050-…md:21-29`). The harm it names lands at extraction ("At extraction: a governance package … is not portable"), and extraction waits on item 97 (`blocked`). The owner's pick on 2026-12-13 was "Keep open". | `blocked_on = "the governance-extraction decision, item 97"`; the owner's word, since it reverses a pick. Alternative: keep, and route the two guards through `git_hook.py` (a guard edit: interactive, not in a run). |
| **98** wiki coverage ledger | agent | **Keep** | Option 2 built in run 12-15 (unit b2). Left: the merge guard's and reminder's wording; no ledger record yet from a real scoped pass (`0098-…md`, last entry). | The next agent step is a guard-wording edit, which a run may not make. An interactive session. |
| **105** education not imported | agent | **Close**, and file the side effect | PR #264 (`feat/education-import-review`) **merged 2026-12-14T01:35Z** (`gh pr list --state all --head feat/education-import-review`) and is on `origin/main`. The item still says "Open PR". | `verified_by = ["tests/test_education_import_trace.py::test_stage_3_an_upload_writes_roles_skills_and_a_pending_education_row"]`. The measured side effect on roles (5 of 12 calls, `evals/TUNING_LOG.md`) stays the owner's choice: a new `user` item, `blocked` on it. |
| **107** account-naming step | agent | **Blocked** | The owner chose "Design the new flow now", then "Wait for me" for the sitting (`0107-…md`, last entry). | `blocked_on = "the design sitting, with the owner present"`. |
| **145** launcher | agent | **Keep** | The owner, 2026-12-13: "Keep open, own run next". Not in this run (plan, "Not in this run"). | Nothing. |
| **171** Dependabot policy | user | **Blocked** | The options table is written (`0171-…md`, 2026-12-14 entry). **19** Dependabot PRs are open today (`gh pr list --state open`; the summary says 16). | `blocked_on = "the owner's picks from the 2026-12-14 options table"`; correct the count in `summary`. The ruff branch (#106, #127) is free agent work once picked. |
| **177** repo defects from the memory sweep | agent | **Keep** | Two of its defects are still true today: `evals/README.md:141` says "All four rubrics" and `evals/rubrics/` holds 7 files; `python -m scripts.check_doc_links` exits 1. | Free, small, agent work: a good unit for a later run. Close when fixed, with the link check or a test as `verified_by`. |
| **180** eval redesign epic | agent | **Keep** | The owner, 2026-12-13: "Keep open" (`0180-eval-redesign-build-order.md`, last entry). Open children: 194 and 209; eight children `blocked` (137, 184 to 190; `grep '^status'` over files with `epic = 180`). | Nothing. It closes when its children do. |
| **194** eval dataset v1 finish | agent | **Keep** | The 73-cell read is green on PR #283 (queue: `r194 green`). Next: item 209's spill, then a paid generate-mode calibration (`0194-…md`, 12-13 entry). | Nothing. Its next steps wait on the owner (209's spill, spend), but it holds the epic's live work. |
| **199** capture-smoke never passed | user | **Blocked** | The schedule is off (`.github/workflows/capture-smoke.yml:23-28`); three choices are written (a key, a key-free path, no schedule). | `blocked_on = "the owner's pick of the three"`. |
| **201** repair stale profile rows | user | **Blocked** | Measured 2026-12-13: 1 of 4 profiles stale on this machine (`0201-…md`, last entry). Two options written. | `blocked_on = "the owner's pick: repair once at start-up, or wait for the next Settings save"`. |
| **205** handles ship in prose | agent | **Close**, and file the remainder | The deterministic strip is built (`hardening.strip_prose_handles`, `tests/test_handle_strip.py`); no handle left over the 188 kept snippets (`0205-…md`, 2026-12-14 entry). What is left is a prompt change and a paid probe, the owner's call. | `verified_by` from `tests/test_handle_strip.py`: the closer picks a test that fails without the wiring, not only the function. The remainder (the model still writes handles; `recommend` pays a retry) as a new `user` item, `deferred` on a paid probe. |
| **206** correct a record | user | **Blocked** | The errata file exists (`docs/dev/record-errata.md`); open is which check, if any, makes it bind (`0206-…md`, last entry). | `blocked_on = "the owner's pick of the two checks, or none"`. Unenforced until then (C-11), as the item says. |
| **207** invalid first replies | user | **Blocked** | The free metadata read is on PR #285 (queue: `r207 green`): no truncation; the invalid replies sit in `pair--` fixtures. Reading the replies needs a paid probe. | After #285 merges, `blocked_on = "a paid probe, the owner's spend"`. |
| **209** banned-phrase search | user | **Blocked** | Unit `i209` parked: the trap is in 2 cells, and a cell-only edit fails `check_suite`'s invariants; correcting it needs `facts/ux-design.json` or the builder, and paid regeneration (queue: `i209 parked`). | `blocked_on = "the owner's decision on the spill (filed on item 209, branch fix/item-209-resume-only-banned-search)"`. |
| **215** reused application id | user | **Blocked** | Options written: migrate, guard the routes, or accept (`0215-…md:45`). "Decide before 1.1.0." | `blocked_on = "the owner's pick, before 1.1.0"`. |
| **216** CI on Linux only | user | **Blocked** | The question is written (`0216-…md:23`). | `blocked_on = "the owner's answer: which OS, which tier, before 1.1.0 or not"`. |
| **217** CodeQL never blocks | user | **Blocked** | **311** open alerts today: **48 high**, 38 medium, 225 with no security severity (`gh api "repos/{owner}/{repo}/code-scanning/alerts?state=open" --paginate`). The item says 276 / 46 on 2026-12-08. | `blocked_on = "the owner's two answers"`; update the counts. |
| **221** memory stop, no guard | user | **Keep** | A recurrence: five stops recorded (`0221-…md`, 2026-12-15 entry). The rule is prose in `docs/dev/unattended-runs.md`; `grep -n -i memory scripts/run_queue.py` finds nothing. | C-11 owes a mechanism or a stated reason there is none, so it stays in view. A guard is agent work once the owner picks its shape. |
| **224** stacked PRs get no CI | user | **Keep** | A recurrence (`0224-…md`, 2026-12-14 entry). Option 1 is prose in `docs/dev/run-unit-orientation.md` §2 ("A branch that will be pushed comes from `main`"); option 4 (`ci_wait` naming the cause) is not built; `grep -n "224\|stacked" scripts/run_queue.py scripts/run_loop.py` finds nothing. | As 221: a mechanism is owed (C-11). Recommendation: option 4, plus a `run_queue` refusal of a pushed unit whose PR base is not `main`. |

## The count, if every recommendation were taken

- Close 4 (7, 36, 105, 205); watching 1 (19); deferred 1 (50); blocked 10 (107, 171, 199, 201, 206, 207, 209,
  215, 216, 217).
- Two new items, neither open: 105's side effect (`blocked`, user) and 205's remainder (`deferred`, user).
- **Open after: 7** (98, 145, 177, 180, 194, 221, 224), under the ceiling of 10.

Without the `blocked` reclassification (the choice above), the closes and the other moves alone give **17**.

## Not done here, and not seen

- No item's status, summary or count was changed (the owner's pick).
- Item 105's test was named from its file, not run here; whether it fails without the fix was not checked.
- For item 205, the strip tests were not read whole; which one fails without the wiring is the closer's to find.
- The CodeQL count was read from the API today and not compared alert by alert with 2026-12-08's.
- The `watching`, `blocked` and `deferred` sections were not reviewed: this unit covers `open` only.
