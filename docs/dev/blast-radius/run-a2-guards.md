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

---

## Deferred

- **`git -C <dir> commit` is matched but judged on the session's index**, not `<dir>`'s: `staged_files` takes no
  `cwd`. `block-personal-detail` states the same limit (`block_personal_detail.py:36-38`). Not changed here; the
  unit's defect is the pattern's width, and the two guards stay level. Recorded on item 226.

---

## Verification

A test per behaviour, red first: `staged_files` on a throwaway repository with a renamed-and-edited file staged must
list its new name, and a deletion must still be left out; `ruff-changed` must act on `git -C <dir> commit` and
`git -c k=v commit`. Then the live-hook reproduction (`repro226.py`) re-run, and the enforcement suites, which
exercise all five callers.
