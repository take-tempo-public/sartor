# Blast radius — run-a3-commit-gate

> **Branch:** `chore/run-a3-commit-gate`
> **Status:** one dossier for the whole run. Each unit adds its own gated surface below before editing it. Unit
> `cites178`: enumeration complete.

---

## Surface

- **`docs/wiki/SCHEMA.md`** (unit `cites178`), §"Page conventions", the "Grounding for code claims" bullet only. It
  says a bare line cite is "ratcheted (existing ones are listed per page and may only go down)". The unit empties
  that list, so the bullet has to say a bare line cite fails. No other rule in the file changes.
- **`docs/dev/prov/SPEC.md`** (unit `stamp44`), sections 3 and 4 only. Section 3 defines the `generated` and `failed`
  events by what the check covers, and the check now also covers the stamp's `commit=`. Section 1's meaning of
  `commit=`, the stamp's fields, the event names and the row's fields do not change.
- **`scripts/enforcement/blast_radius.py`** (unit `govtext`), one new entry in `ACKNOWLEDGED_NOT_GATED`, for
  `scripts/enforcement/__init__.py`. `GATED`, `GATED_PREFIXES`, `FAN_IN_THRESHOLD` and `classify` do not change, so
  what the gate fires on does not change.
- **`scripts/enforcement/gitutil.py`** (unit `commit50`), one new function, `staged_changes`: every path the commit
  adds, changes or deletes, less what a merge brings in unchanged. **Additive only**: no existing function, signature
  or constant changes. `staged_files` cannot serve: it drops deletions, quotes a name outside ASCII, gives `[]` when
  git fails, and lists everything `main` changed when a merge is concluded by `git commit`.

---

## Enumeration

Run at `0268055b`, over the whole tree:

- `git grep -lE "wiki/SCHEMA\.md|SCHEMA\.md"`: the readers of the file. Most only name it as the wiki's rulebook.
- `git grep -nE "path:line|line cite|line number" -- docs/wiki ':!docs/wiki/log.md' agents commands skills llms.txt docs/dev/doc-style-guide.md docs/dev/documentation-architecture.md docs/dev/tooling.md`:
  every restatement of the cite rule.
- `git grep -nE "wiki_cites|ALLOWED_LINE_CITES"`: every user of the check. Outside `scripts/wiki_cites.py` and its
  test, `ALLOWED_LINE_CITES` appears in live instructions only at `commands/wiki-self-update.md:83`; the other hits
  are records (`docs/wiki/log.md`, items 166 and 178).
- `git grep -nE "check_page|check_tree|ratchet\("`: `scripts/wiki_cites.py` and `tests/test_wiki_cites.py` only.
- `git grep -n "wiki/SCHEMA" -- '*.py' '*.yml' '*.mjs' '*.json'`: eight hits. None parses the bullet: `blueprints/assistant.py`,
  `wiki_reminder_hook.py` and `wiki_freshness.py` name the file in comments, `blast_radius.py` gates it, and the
  tests use its path.

Unit `stamp44`, run at `64d538d1`:

- `git grep -n "prov/SPEC"` over `*.py`, `*.mjs`, `*.yml` and `*.md`, and `git grep -n "event generated"`: the readers
  of the SPEC and the callers of the check.
- `git grep -ln "verify_doc_template"` over code: only `tests/test_verify_doc_template.py` and
  `tests/test_wiki_freshness_gate.py` import it.
- Every committed handoff's stamp, tested with `git merge-base --is-ancestor <commit> HEAD`: one stamped handoff fails,
  `scroll-flake-ci-data-rerun-policy.md`, stamped `commit=PENDING`.
- Every doc with a `generated` ledger row: 209, one of them outside `docs/dev/handoffs/`.

Unit `govtext`, run at `17680311`:

- `git grep -nE "ACKNOWLEDGED_NOT_GATED|FAN_IN_THRESHOLD"` and `git grep -nE "blast_radius import|enforcement\.blast_radius"`:
  the readers of the registry.
- `git grep -nE "from scripts\.enforcement import|import scripts\.enforcement\b" -- '*.py'`: the importers of the
  package, and `_non_test_fan_in()` from the audit test, which gives `scripts/enforcement/__init__.py` **7**.

Unit `commit58`, run at `348b2eab`. No gated surface; `fingerprint` is shared, so its users were listed:

- `git grep -nE "\bfingerprint\(|latest_generated_fingerprint|read_ledger" -- '*.py'`: `scripts/verify_doc_template.py`
  and its test. `evals/annotation.py` has its own function of the same name.

Unit `commit50`, run at `8fbe958b`:

- `git grep -nE "gitutil" -- '*.py'`: the importers of the module, listed in rows 29 to 33 (`run_queue.py` and
  `plan_gate.py` only name it in a comment). `staged_changes` had no hit, so the name was free.
- `git grep -nE "(evidence_before_fix|consumer_enumeration)( import|\.decide)|import .*(evidence_before_fix|consumer_enumeration)" -- '*.py'`:
  the callers of the two guards' `decide`, which gains an optional third argument. Three test files import a guard;
  the Claude adapters load both by name and call `claude_check`.
- `git grep -nE "git_precommit_check|git_hook\.main" -- '*.py'`: the users of the `pre-commit` route.

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `docs/wiki/SCHEMA.md:68-74` | update | The rule itself: cite a symbol or heading; a bare line cite fails, with no allowance. |
| 2 | `scripts/wiki_cites.py` | update | The mechanism: `ALLOWED_LINE_CITES` and `ratchet` go; each line cite is an E1 violation at its own line. |
| 3 | `tests/test_wiki_cites.py` | update | The ratchet's tests become the no-allowance tests, red first. Class names stay: item 166's `verified_by` names them. |
| 4 | `commands/wiki-self-update.md:80-90` | update | Describes E1 as "a ratchet in `ALLOWED_LINE_CITES`". |
| 5 | `agents/wiki-scribe.md:49-51` | update | Tells the writer to "prefer" a symbol; a line cite would now fail the gate. |
| 6 | `commands/wiki-ingest.md:37-38` | update | Same wording, same reason. |
| 7 | `agents/wiki-grounding-auditor.md:77` | no change | Already calls a bare line number a finding in itself. |
| 8 | `commands/wiki-audit.md:22-32`, `commands/wiki-lint.md:29,41`, `commands/wiki-query.md:24,35` | no change | Use `path:line` as the name of the cite form, and give no permission a page writer acts on; `wiki-query` files a page "per the SCHEMA". |
| 9 | `docs/wiki/index.md:40`, `docs/wiki/pages/docs-information-architecture.md:30`, `docs/wiki/pages/llm-wiki-design.md:24`, `docs/dev/documentation-architecture.md:40,103` | no change | Same: the name of the form, in a description. |
| 10 | The five pages with line cites (`diagnostics-console`, `document-rendering`, `education-degree-field-rendering`, `governance-extraction`, `route-surface`) | update | Every line cite becomes a symbol or heading cite. |
| 11 | `scripts/enforcement/blast_radius.py:110`, `scripts/wiki_relevance.py`, `scripts/wiki_freshness.py`, `blueprints/assistant.py` | no change | Name the path or the audience rules, not the cite rule. |

Unit `stamp44`, consumers of `docs/dev/prov/SPEC.md` and of `--event generated`:

| # | Site | Decision | Rationale |
|---|---|---|---|
| 12 | `scripts/verify_doc_template.py` `main`, `check_stamp_commit` | update | The mechanism. `consumed` and the no-event mode are not changed. |
| 13 | `tests/test_verify_doc_template.py` | update | `test_generated_does_not_need_a_stamp` pinned the old rule and is replaced by the new tests. |
| 14 | `tests/test_wiki_freshness_gate.py` (calls `main`) | no change | No event is passed, so the stamp is not checked. |
| 15 | `.claude/workflows/n1-baseline.mjs`, `docs/dev/AGENT_HANDOFF_TEMPLATE.md`, `docs/dev/maintainer-lane.md` | no change | Each says to stamp per section 1 and to fix the doc on `failed`. Still true. |
| 16 | `tests/test_ledger_spool.py` (reads the SPEC) | no change | Looks for the hook-written event names, which stay. |
| 17 | `docs/dev/ledger/README.md`, `docs/dev/work/SCHEMA.md`, `docs/governance/charter.md`, `scripts/work_items.py`, `scripts/enforcement/ledger_spool.py`, `scripts/enforcement/blast_radius.py` | no change | Cite the SPEC for the schema or the consume rule; neither changes. |
| 18 | The 209 docs already generated | no change | `generated` is not run on them again. |

Unit `govtext`, consumers of `scripts/enforcement/blast_radius.py`:

| # | Site | Decision | Rationale |
|---|---|---|---|
| 19 | `tests/test_blast_radius_classification.py` (reads every table) | no change | The audit. `test_no_stale_acknowledgements` refuses an entry under 8 importers, and the package has 7, so the entry alone fails it. Row 20 is what makes the entry true; the test is not loosened. |
| 20 | `scripts/enforcement/guards/block_record_rewrite.py` (its `record_rules` import) | update | Run A2 respelled this import only to stay at 7 (`docs/dev/diagnosis/run-a2-guards/record206.md`, "A repair after the first full gate"). With the package classified, the import goes back to the form its sibling guards use, and the count is 8. Same module object, no behavior change. |
| 21 | `scripts/enforcement/guards/require_consumer_enumeration.py` (imports `Surface`, `classify`) | no change | `classify` never reads `ACKNOWLEDGED_NOT_GATED`. |
| 22 | `scripts/flake_rates.py`, `docs/governance/enforcement.md`, `AGENTS.md`, `CLAUDE.md`, `docs/dev/AGENT_HANDOFF_TEMPLATE.md` | no change | Name the registry or its threshold; none lists the acknowledged entries. |

Unit `commit58`, consumers of `scripts/verify_doc_template.py` `fingerprint` and `latest_generated_fingerprint`:

| # | Site | Decision | Rationale |
|---|---|---|---|
| 23 | `scripts/verify_doc_template.py` `main` | no change | `fingerprint(path)` now calls the new `fingerprint_bytes`; same value for the same file. |
| 24 | `tests/test_verify_doc_template.py` | no change | Its CRLF and LF test pins the value's rule and passes unchanged. |
| 25 | `scripts/enforcement/guards/block_stale_handoff_stamp.py` | new | The commit check: uses both functions, restates neither. |

Unit `commit50`, consumers of `scripts/enforcement/gitutil.py` and of the two guards' `decide`:

| # | Site | Decision | Rationale |
|---|---|---|---|
| 26 | `scripts/enforcement/gitutil.py` | update | Gains `staged_changes`. It raises `StagedReadError` when git fails, as `staged_blobs` does, so a caller cannot take a failed read for an empty commit. |
| 27 | `scripts/enforcement/path_rules.py` | new | The loop over paths, in one place: both guards use it now, and `pr50` can use it for a pull request's files. |
| 28 | `guards/require_evidence_before_fix.py`, `guards/require_consumer_enumeration.py` | update | `decide` takes an optional `branch`; without it, it looks the branch up as before. Each gains `git_precommit_check`. |
| 29 | `adapters/claude_hook.py`, `claude_dispatcher.py`, `claude_context_hook.py`, `wiki_reminder_hook.py` | no change | They call `claude_check`, `git_branch` or `repo_root`; none changes. |
| 30 | `guards/block_merge_to_main.py`, `block_personal_detail.py`, `block_record_rewrite.py`, `block_secrets.py`, `block_stale_handoff_stamp.py`, `require_feature_branch.py`, `route_security_lint.py`, `ruff_changed.py`, `validate_context.py` | no change | They keep the function they use; a deleted file has no content for them to read. |
| 31 | `adapters/git_hook.py` | update | Routes both guards at `pre-commit`. |
| 32 | `tests/test_evidence_gate.py`, `tests/test_consumer_enumeration_gate.py`, `tests/test_c12_disclosure_gate.py` | no change | They call `decide` with two arguments. |
| 33 | `tests/test_commit_guards_item226.py`, `test_personal_detail_commit_guard.py`, `test_shared_commit_pattern.py` | no change | They use the existing functions. |
| 34 | `tests/test_enforcement_coverage.py`, `docs/governance/enforcement.md`, `docs/dev/tooling.md`, `.githooks/README.md`, `.githooks/pre-commit`, `CONTRIBUTING.md` | update | They state which guards run at `pre-commit`. |

Unit `closeout`: `scripts/wiki_relevance.py`, one path added to `RELEVANT_OVERRIDES`. No signature changes. Searched for
`wiki_relevance`, `RELEVANT_OVERRIDES` and `is_wiki_relevant` over every tracked `*.py`, `*.yml`, `*.json`, `*.toml` and
`.githooks/`.

| # | Site | Decision | Rationale |
|---|---|---|---|
| 35 | `scripts/wiki_freshness.py` (its two call sites) and the merge guard behind it | no change | They call `is_wiki_relevant`; the new path now counts as drift until a pass covers it. This branch's pass records it. |
| 36 | `tests/test_wiki_relevance_classification.py` | no change | `test_relevant_overrides_equal_wiki_cited_mixed_files` demands the entry, since a page cites the file. |
| 37 | `tests/test_hook_witnesses.py` | no change | Asks about `analyzer.py` only. |
| 38 | `scripts/enforcement/blast_radius.py`, `tests/test_blast_radius_classification.py`, `tests/test_consumer_enumeration_gate.py`, `tests/test_ci_wait.py`, `tests/test_tree_walk_gate.py` | no change | They name the file and do not read the set. |

---

## Deferred

- `docs/wiki/log.md` and items 166 and 178 keep their old wording about the ratchet: they are records.
- `--event generated` does not read the template at the stamp's commit, so a branch that stamps a handoff before
  committing its own template edit still passes `generated` and blocks on `consumed` (SPEC section 4, stated limits).
  The run's plan fixes the check as "resolve and be `HEAD` or an ancestor".
- The importer counts quoted in the registry's older entries are behind the measured ones (`analyzer.py` says 13, the
  audit gives 18). No test reads them, and line 5 of the handoff is about one entry only.

---

## Verification

- `tests/test_wiki_cites.py::TestTheRealTree` runs the check over every shipped page, so a line cite left on any page
  fails the gate and names the page and line.
- `git grep ALLOWED_LINE_CITES` after the change must hit records only.
- Unit `stamp44`: `tests/test_verify_doc_template.py::TestGeneratedChecksTheStampsCommit`, end to end on a throwaway
  repository.
- Unit `govtext`: `tests/test_blast_radius_classification.py`, red with row 20 and no entry, green with both.
