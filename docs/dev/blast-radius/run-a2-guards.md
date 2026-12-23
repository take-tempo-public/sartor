# Blast radius — run-a2-guards

> **Branch:** `chore/run-a2-guards`
> **Status:** enumeration complete for unit commit226 (`gitutil.staged_files`) and unit precompact234
> (`docs/dev/prov/SPEC.md`), each written before its edit; the edits made as decided below. Later units add their
> surfaces as they reach them.

---

## Surface

Unit commit226 (item 226): `scripts/enforcement/gitutil.py`, the function `staged_files`, its git argv only: add
`--no-renames` so a file renamed and edited in one commit is listed under its new name (as an addition) instead of
dropped by the `ACM` filter. The signature, the default `diff_filter="ACM"`, the `pathspec` argument and the return
shape do not change. No other symbol in `gitutil.py` changes.

---

## Enumeration

Run on `chore/run-a2-guards` at `c729ad86`, whole tree (the Grep tool):

- `staged_files` (glob excluding `docs/dev/{handoffs,ledger,diagnosis,work}`): 7 code hits. The definition
  `scripts/enforcement/gitutil.py:68`; five calls (below); one test name, `tests/test_enforcement_core.py:795`
  (`test_allow_no_staged_files`, not a call). Doc hits: two earlier dossiers
  (`hook-guard-false-blocks.md`, `personal-detail-commit-guard.md`, which named this gap and deferred it, line 134)
  and `epic-a-chain-design-corrections.md:90`; no change for any.
- `diff-filter` and `_GIT_COMMIT_RE` in `scripts`, `hooks`, `.githooks`, `tests`: `gitutil.py:75` (this function),
  `gitutil.py:113` (`staged_blob_ids`, already `--no-renames`), the two guards' patterns
  (`block_personal_detail.py:62,105`, `ruff_changed.py:21,82`). No other git call filters the index this way.
- Aliases or re-exports: none (every call is `gitutil.staged_files(...)`).
- `.githooks/`: the pre-commit adapters call the guards' `git_precommit_check`, which call the same function
  (`ruff_changed.py:93`); no separate copy.

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `scripts/enforcement/gitutil.py:68` (`staged_files`) | update | Add `--no-renames` to its argv. |
| 2 | `scripts/enforcement/guards/block_secrets.py:88` | no change | Scans each listed path's staged content; a renamed file is now scanned under its new name, as a new file is. |
| 3 | `scripts/enforcement/guards/route_security_lint.py:89` | no change | Reads each staged path's content; a renamed blueprint is now linted like a new one. |
| 4 | `scripts/enforcement/guards/ruff_changed.py:84` | no change (the call); update the pattern at `:21` | The call gains renamed files; the commit pattern widens to `block_personal_detail.py:62`'s (the unit's second defect). |
| 5 | `scripts/enforcement/guards/ruff_changed.py:93` | no change | The git pre-commit path; gains renamed files the same way. |
| 6 | `scripts/enforcement/guards/validate_context.py:75` | no change | Validates each staged `context_*.json`; a renamed one is now validated. |
| 7 | `scripts/enforcement/gitutil.py:113` (`staged_blob_ids`) | no change | Already `--no-renames`; the two now agree. |

**Behaviour change, stated:** a pure rename (`R100`, no edit) is now listed too, so every caller checks the file as
if it were added. A pure rename of a file that already holds something a guard refuses is now refused at commit
time. That is how a new file is treated, and how `block-personal-detail` already reads renames.

### Unit precompact234 (item 234): `docs/dev/prov/SPEC.md`

Surface: SPEC.md's **"Hook-originated events"** `compacted` field list (gains `session_branch`, present only when it
differs from `branch`) and its **"Where a hook-originated receipt goes"** paragraph (a `compacted` receipt also goes
to the spool when the session's last own turn, read from the transcript, was on another branch). The owner's pick of
2026-12-22 (`docs/dev/diagnosis/run-a2-guards/precompact234.md`). Nothing else in SPEC.md changes; `plan-archived`'s
routing does not change.

Enumeration, at `eb8d57fa`: `grep -rln "prov/SPEC"` (code and live docs; records under `docs/dev/{diagnosis,handoffs,
ledger,work/items,blast-radius}` left out as history), `grep -rn "untracked spool\|.claude/state/ledger"` for prose
restating the routing, and `grep -rn compacted scripts/` for readers of the row.

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 8 | `docs/dev/prov/SPEC.md:107-109, 115-124` | update | The field list and the routing paragraph; the surface. |
| 9 | `scripts/enforcement/adapters/claude_context_hook.py:178-230` (`record_compaction`) | update | The writer; the fix. |
| 10 | `scripts/enforcement/adapters/claude_context_hook.py:159-175` (`compaction_count`) | no change | Reads both shards, so a row in either place is counted. |
| 11 | `scripts/enforcement/ledger_spool.py:1-27, 55-59` (`hook_shard`, docstring) | update the docstring only | `hook_shard`'s routing and signature stay (the plan gate calls it, and the plan gate is not edited). The module docstring names the writers' rule; it gains one sentence pointing at the compaction exception. |
| 12 | `scripts/enforcement/plan_gate.py:291-294` | no change | `plan-archived` keeps the trunk-only rule; out of item 234. |
| 13 | `scripts/verify_doc_template.py` | no change | Its reads ignore hook-originated events (SPEC.md:103-105); a new field on one is invisible to it. |
| 14 | `tests/test_ledger_spool.py:171-206` | no change | Requires the writers to call `hook_shard(` and SPEC.md to name each event in backticks; both still hold. |
| 15 | `CHANGELOG.md:943-944` | no change | A released entry, a record; the unreleased section gets the new entry at close-out. |
| 16 | the other `prov/SPEC` citers (handoff template, maintainer lane, charter, work schema, `work_items.py`, `require_consumer_enumeration.py`, `blast_radius.py`, `tests/test_close_out_copies_in_step.py`, older dossiers, design docs) | no change | Each cites SPEC.md for the stamp, the `consumed` event or the shard path, none for hook-receipt routing. |

### Unit wiki245's follow-on (item 226's class): `scripts/enforcement/gitutil.py`, a new `GIT_COMMIT_RE`

The owner's instruction of 2026-12-22 ("add the shared commit pattern then proceed to unit 8"). Surface: one **new**
public constant in `gitutil.py`, the pattern `block_personal_detail.py:62` and `ruff_changed.py:26` each hold a copy
of. No existing symbol in `gitutil.py` changes, so its current importers are untouched. Enumeration, at `0dfb47e1`:
every compiled pattern in `scripts/` on a line naming a commit (the Bash `grep -rn "commit" --include=*.py scripts/`
filtered to `re.compile`: four hits, rows 18 to 21), and the two private names in `tests/` (no test names either).

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 17 | `scripts/enforcement/gitutil.py` (new `GIT_COMMIT_RE`) | add | The one definition, with the comment the copies carried. |
| 18 | `scripts/enforcement/guards/block_personal_detail.py:62, 105` | update | Drop the private copy, use the shared one; same pattern, no behaviour change. |
| 19 | `scripts/enforcement/guards/ruff_changed.py:26, 87` | update | The same. |
| 20 | `scripts/enforcement/adapters/wiki_reminder_hook.py:38, 45` | update | Its narrower pattern (`git`, whitespace, `commit`) missed `git -C <dir> commit` (observed, `wiki245.md`). Behaviour change, stated: a command that only mentions the word (`git log --grep commit`) can now draw the nudge; it refuses nothing. |
| 21 | `scripts/wiki_freshness.py:390` (`_TYPED_COMMITS`) | no change | Matches typed "N commits behind" figures in prose, not a git command. |

### Unit record206 (item 206): the guard roster, for a new `block-record-rewrite`

Surface: a new guard joins the Edit|Write dispatcher and the git pre-commit adapter. None of the files below is in
the gated registry (checked: `scripts/enforcement/blast_radius.py` lists `guards/result.py`, `gitutil.py`,
`evidence.py`, `blast_radius.py` under `scripts/enforcement/`; none of them is edited here), but the roster is a
shared list several tests pin, so it is enumerated before the first edit, as the plan asks. `scripts/gate.py` is
**not** edited: the gate's half is a pytest test inside the gate's existing `pytest -m "not ux"` step (decision and
reason in `docs/dev/diagnosis/run-a2-guards/record206.md`), so `_STEPS` and the doc lint's `GATE_STEP_TOKENS` stay.

Enumeration, at `53d7106f`: `grep -rn "_GUARD_ORDER\|seven guards\|seven Edit"` (code and live docs), and
`grep -n "interrogative-witness\|validate-context"` over the adapters, the four roster tests and `tooling.md` (the
two names every Edit|Write roster carries).

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 22 | `scripts/enforcement/record_rules.py` (new) | add | The one rule module: frozen classes, the judgement, the errata override, the branch check. |
| 23 | `scripts/enforcement/guards/block_record_rewrite.py` (new) | add | The PreToolUse and pre-commit adapters over row 22. |
| 24 | `scripts/enforcement/adapters/claude_hook.py:45-61` (`_GUARD_MODULES`), `:13` (docstring count) | update | Register the name; the docstring's "seven guards" becomes eight. |
| 25 | `scripts/enforcement/adapters/claude_dispatcher.py:4-8, 52-61` (`_GUARD_ORDER`, docstring) | update | Add before `interrogative-witness`, which stays last so every real guard has spoken before its pause. |
| 26 | `scripts/enforcement/adapters/git_hook.py:25-62` (`_pre_commit`) | update | Route the guard's `git_precommit_check`, so the rule binds a commit by any tool, and `tests/test_enforcement_coverage.py` derives it as tool-agnostic. |
| 27 | `tests/test_enforcement_core.py:1349-1358` | update | The pinned Edit|Write set gains the name. |
| 28 | `tests/test_governance_hooks_gate.py:181-223, 326-335` | update | `BLOCKER_RULE_NAMES` (15 to 16, with the count's message) and `DISPATCHED_GUARD_NAMES`. The owner's pick `a1-206` and answer 4 ("Both") are the deliberate change the message asks for. |
| 29 | `tests/test_enforcement_coverage.py:41-65` (`_BINDS_NON_CLAUDE_AGENTS`) | update | `block_record_rewrite: True` (row 26 makes it so; the test derives it from `git_hook.py`'s imports). |
| 30 | `tests/test_dispatcher_guard_errors.py:181-199` | no change | Iterates `_GUARD_ORDER`, so the new guard gets the malformed-input cases with no edit. |
| 31 | `docs/dev/tooling.md:18, 46, 62-71` | update | The live roster: the dispatcher's count and a row for the guard. |
| 32 | `docs/dev/record-errata.md` | update | The "Unenforced" paragraph, and a new section for owner-approved rewrites (the override). |
| 33 | `CLAUDE.md:204` ("the seven Edit\|Write guards"), `docs/governance/enforcement.md:148, 268` (the reach table's git-hook list, "runs seven guards") | **deferred** | See Deferred. |

---

### Unit exit4docs (item 224): `docs/dev/AGENT_HANDOFF_TEMPLATE.md`, step 4's list of `ci_wait` exits

The change: one clause, the same words in both copies, added to the list of exits in close-out step 4:
`**4** a pull request whose base is not \`main\`, so no required check will ever report on it: not green, and
nothing is watched`. The owner approved it on 2026-12-21 (item 224's Updates; the brief's unit 10). The words follow
`scripts/ci_wait.py:123, 131, 632-638` (`EXIT_BASE_NOT_MAIN`, "NOT GREEN - base is not main").

Searches, 2026-12-23: `git grep -n -I -l "ci_wait"` outside the record folders (37 files);
`git grep -n -I "8 the deadline\|exit 8\b"`; `git grep -n -I "AGENT_HANDOFF_TEMPLATE" -- scripts tests`.

| # | Consumer | What it reads | Decision |
|---|---|---|---|
| 34 | `docs/dev/AGENT_HANDOFF_TEMPLATE.md:375-380` (verbatim close-out block, step 4) | the list of exits 0, 3, 1, 8, 2 | **Edit**: add exit 4 between 1 and 8. |
| 35 | `docs/dev/maintainer-lane.md:79` (the canonical step 4) | the same list, worded a little longer | **Edit**: the same clause, the same place. |
| 36 | `tests/test_close_out_copies_in_step.py` | step numbers 0 to 5 in both, and that each command the template's step gives is in the lane's step | No change: the clause adds no command (`main` is a code span whose first word is no tool). Run after the edit. |
| 37 | `scripts/verify_doc_template.py` (`--event generated`, `--event consumed`) | a handoff's verbatim sections against the template **as it was at the handoff's own stamped commit** (`docs/dev/prov/SPEC.md` section 4) | No change. A handoff stamped before this commit is checked against the old text, so no merged handoff starts failing. This run's own handoff is written after the edit and reproduces the new text. |
| 38 | every handoff under `docs/dev/handoffs/` generated from the template | a copy of the block | **Not edited**: records (and frozen by unit record206's guard). Covered by row 37. |
| 39 | `tests/test_verify_doc_template.py:429, 456, 468, 557, 993`, `tests/test_n1_pipeline.py:692, 706` | the template's path, headings and verbatim markers | No change: no heading or marker moves. Run after the edit. |
| 40 | `scripts/doc_lints.py:266`, `scripts/wiki_relevance.py:230`, `scripts/print_handoff_pointer.py:3` | the template's path | No change. `wiki_relevance` classes the template as wiki-relevant: the close-out's scoped wiki pass decides whether a page needs an edit. |
| 41 | `docs/dev/run-unit-orientation.md:111-112` | its own list of `ci_wait` exits | No change: it already names exit 4 ("a base that is not `main`, so no CI will run"). |
| 42 | `agents/git-flow.md:19`, `docs/dev/unattended-runs.md:86, 186, 279, 344`, `docs/dev/architecture.md:356` | `ci_wait` by name, or "exit 0" only | No change: none lists the exits. |
| 43 | `scripts/ci_wait.py` module docstring, `tests/test_ci_wait.py`, `scripts/run_queue.py`, `tests/test_run_queue.py` | the code and its own drift test | No change: the code is the source the docs now follow. |

Negative result: no other doc lists the exits (`git grep "8 the deadline"` finds the two copies only).

## Deferred

- **`git -C <dir> commit` is matched but judged on the session's index**, not `<dir>`'s: `staged_files` takes no
  `cwd`. `block-personal-detail` states the same limit (`block_personal_detail.py:36-38`). Not changed here; the
  unit's defect is the pattern's width, and the two guards stay level. Recorded on item 226.
- **`CLAUDE.md:204` and `docs/governance/enforcement.md:148, 268` (row 33) go stale by one guard** when
  `block-record-rewrite` lands: each counts or lists the Edit|Write and git-hook guards. Neither file is in the
  plan's approved list, a governance doc is the owner's to amend, and the owner is away for this unit. Not edited;
  listed for the owner at close-out with unit witness169's finding on `enforcement.md:179-181`. `enforcement.md:268`
  already points to `docs/dev/tooling.md` as the live roster, which is updated.

---

## Verification

A test per behaviour, red first: `staged_files` on a throwaway repository with a renamed-and-edited file staged must
list its new name, and a deletion must still be left out; `ruff-changed` must act on `git -C <dir> commit` and
`git -c k=v commit`. Then the live-hook reproduction (`repro226.py`) re-run, and the enforcement suites, which
exercise all five callers.
