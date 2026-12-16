# Blast radius — wiki-coverage-ledger

> **Branch:** `feat/wiki-coverage-ledger`
> **Status:** enumeration complete for unit b1 (item 98 option 1), written before the first
> edit, 2026-12-15, run `loop-2026-12-15`. Unit b2 (option 2) extends it for the handoff template
> and `scripts/verify_doc_template.py` before touching either.

---

## Surface

- `scripts/wiki_freshness.py`. New: the coverage-ledger reader and writer (`load_ledger`,
  `coverage`, `append_record`, the `record` subcommand), and the `Coverage` result
  (`relevant` / `covered` / `uninspected`). Changed: `drift_count()` returns the **un-inspected**
  count (relevant paths since `.last_ingest_sha` minus those a ledger record covers), and
  `main()` prints `N relevant / M covered / K un-inspected`. `check()` keeps its
  `(ok, drift)` shape and threshold; `drift` is now K. `last_ingest_sha()` and
  `BLOCK_THRESHOLD` are unchanged; `.last_ingest_sha` stays the full-pass anchor.
- `docs/wiki/coverage.jsonl` (new, created empty): the ledger. Schema version 1, defined in
  `scripts/wiki_freshness.py` (one home) and described in `docs/wiki/SCHEMA.md`.
- `docs/wiki/SCHEMA.md` (gated, schema): one row in "File layout" and one bullet in "Source
  model" naming the ledger. No page-contract rule changes.
- `commands/wiki-self-update.md`: step 8 gains the scoped-pass branch (append a ledger record
  with the tool; do not advance the checkpoint).

**Coverage rule (the design decision every consumer below inherits):** a relevant path P is
covered when a ledger record lists P with a blob id equal to P's blob at HEAD (a record's
`null` blob matches P absent at HEAD). Content equality, not commit ancestry: a record stays
true exactly as long as the file it inspected is unchanged, and a later edit to P un-covers it
with no bookkeeping. Cost: the blob at HEAD comes from the same single `git diff --raw` that
already lists the changed paths, so coverage adds **zero** git calls over today, plus one read of
the ledger file. `record` costs one `git ls-tree` at the tip for all its paths.

---

## Enumeration

Run on `feat/wiki-coverage-ledger` at `003aed45` (= `origin/main`), from the repo root, with
`git grep -l -F "<name>"` (tracked files only), then `git grep -n` on the code hits:

| Name searched | Files | Of which code / config / tests |
|---|---|---|
| `wiki_freshness` | 112 | `scripts/wiki_freshness.py`, `scripts/wiki_relevance.py` (docstring), `scripts/flake_rates.py:213` (comment), `scripts/enforcement/guards/block_merge_to_main.py`, `scripts/enforcement/adapters/wiki_reminder_hook.py`, `tests/test_wiki_freshness_gate.py`, `tests/test_enforcement_core.py`, `tests/test_wiki_cites.py:6` (docstring) |
| `drift_count` | 40 | `scripts/wiki_freshness.py`, `wiki_reminder_hook.py:45,53`, `tests/test_wiki_freshness_gate.py` |
| `last_ingest_sha` | 89 | adds `.gitattributes:33`, `blueprints/assistant.py:74`, `pyproject.toml:238`, `recall/source.py:11,40`, `tests/test_hook_witnesses.py`, `tests/test_packaging.py:120`, `tests/test_recall_boundary.py:128`, `tests/test_wiki_source.py` |
| `BLOCK_THRESHOLD` | 11 | `block_merge_to_main.py:140`, `tests/test_enforcement_core.py:53`, `tests/test_wiki_freshness_gate.py` |
| `changed since the last ingest` (the figure's wording) | 12 | `scripts/wiki_freshness.py`, `wiki_reminder_hook.py`, the rest prose (`docs/wiki/log.md`, a dossier) |
| `wiki_reminder_hook` | 9 | `scripts/enforcement/adapters/hook.py`, `tests/test_hook_witnesses.py` |
| `wiki-freshness-reminder` | 45 | `.claude/settings.json` (via `hook.py`), `tests/test_governance_hooks_gate.py`; rest prose |

The rest of each count is prose: handoffs, diagnosis files, ledger shards, work items, earlier
dossiers, review archives, `CHANGELOG.md`, `docs/wiki/log.md`. None of them computes a figure.

Readers of the `docs/wiki/` directory (a new file lands there):
`git grep -n -E "docs/wiki|wiki_dir|WIKI_DIR" -- 'scripts/*.py' 'recall/*.py' 'docs-site/*.ts'`.
Every reader is path-specific: `recall/sources/wiki_source.py:83` globs `pages/*.md`;
`scripts/wiki_cites.py` reads `pages/*.md`, `overview.md`, `index.md`; `scripts/doc_lints.py`
reads `docs/wiki/pages/`; `pyproject.toml:238` packages `.last_ingest_sha`, `*.md`,
`pages/*.md`. **No reader globs the whole directory, so `coverage.jsonl` is read by nothing
but `wiki_freshness.py`.** `scripts/wiki_relevance.py` excludes `docs/wiki/`, so the ledger's own
commits never count as drift.

Measured before any edit: `python scripts/wiki_freshness.py` printed
`wiki_freshness: OK — 48 file(s) changed since the last ingest (< 75-file block threshold).`
with `.last_ingest_sha` = `63cad259` (223 commits behind `003aed45`).

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `scripts/wiki_freshness.py` | update | the surface: ledger reader/writer, `coverage()`, `drift_count()` = K, `main()` prints N/M/K. |
| 2 | `docs/wiki/coverage.jsonl` | update (new, empty) | the ledger. Empty on this branch, so K = N and no guard sees a different number tonight. |
| 3 | `docs/wiki/SCHEMA.md` "File layout", "Source model" | update | the wiki's file list must name the new file; the schema itself lives in code. |
| 4 | `commands/wiki-self-update.md` step 8 | update | where a scoped pass is told what to write; without it nothing ever appends a record. |
| 5 | `.gitattributes:33` | update | add `coverage.jsonl text eol=lf` beside `.last_ingest_sha`, so a Windows checkout appends LF lines. |
| 6 | `scripts/enforcement/guards/block_merge_to_main.py:140-141,214-231` | no change | imports `check` and `BLOCK_THRESHOLD`; both keep their shape. `drift` becomes K, which equals N while the ledger is empty. Its message wording ("file(s) stale vs HEAD") is deferred, see below. |
| 7 | `scripts/enforcement/adapters/wiki_reminder_hook.py:45-66` | no change | calls `last_ingest_sha(root)` and `drift_count(root, sha)`; signature unchanged, value becomes K. Wording deferred, see below. |
| 8 | `tests/test_wiki_freshness_gate.py` | update (tests only) | new ledger tests, red first; existing tests unchanged and must stay green (they pin the no-ledger behavior). |
| 9 | `tests/test_enforcement_core.py:53,119-125,647-702` | no change | builds checkpoint repos with no ledger, so K = N; these are the regression check that the merge guard is unchanged. |
| 10 | `tests/test_hook_witnesses.py:65,101` | no change | same: a checkpoint with no ledger. |
| 11 | `blueprints/assistant.py:74`, `recall/source.py:11,40`, `tests/test_wiki_source.py` | no change | read `.last_ingest_sha` as the recall tier's rebuild anchor, not drift; the anchor is unchanged. |
| 12 | `pyproject.toml:238`, `tests/test_packaging.py:120` | no change | the ledger is dev-side only and stays out of the wheel; packaging lists explicit globs, none matching `*.jsonl`. |
| 13 | `tests/test_recall_boundary.py:128` | no change | forbids the literal in recall tier code; this branch adds none there. |
| 14 | `scripts/enforcement/adapters/hook.py`, `.claude/settings.json`, `tests/test_governance_hooks_gate.py` | no change | route to the reminder hook by name; nothing about the name changes. |
| 15 | `commands/wiki-ingest.md`, `commands/wiki-lint.md`, `commands/wiki-query.md`, `agents/wiki-scribe.md`, `agents/compliance-witness.md`, `commands/compliance-witness.md` | no change | read or advance `.last_ingest_sha` only, which stays the full-pass anchor. A full pass makes older records moot by itself (the relevant set restarts), so no truncation step is needed for correctness. |
| 16 | `docs/dev/maintainer-lane.md:69` | no change (b1) | step 0 says to run a scoped pass and log "verified no-edit"; the command now says what a scoped pass writes. Whether step 0 should name the `record` subcommand is b2's call, with the template change. |
| 17 | `docs/dev/AGENT_HANDOFF_TEMPLATE.md`, `scripts/verify_doc_template.py` | deferred to b2 | option 2, both gated; b2 extends this dossier before editing them. |
| 18 | `CHANGELOG.md` [Unreleased] | update | user-visible tool output changes. |
| 19 | `scripts/wiki_relevance.py` (`RELEVANT_OVERRIDES`) | update (after the run; the owner's choice of 2026-12-15: "follow your reccomendation for #98") | add `scripts/wiki_freshness.py`, which `docs/wiki/SCHEMA.md` now cites. Consumers: `scripts/wiki_freshness.py:66,165,491` (the count the merge guard and the reminder hook read; a change to this script now counts), `tests/test_wiki_relevance_classification.py` (requires the list to equal what the wiki cites), `tests/test_hook_witnesses.py:16` (imports `is_wiki_relevant`, asserts other paths). |

---

## Deferred

- **Merge guard and reminder wording (sites 6, 7).** Both still say "file(s) changed since the
  last ingest" / "stale vs HEAD" while the number is now the un-inspected count. Not edited:
  the run's plan forbids editing a guard that governs the run, and the reminder is a hook
  beside it. While the ledger is empty the old wording is still literally true. Owed to b2 or a
  later branch; b2 owns the generated drift line, which is the same sentence.
- **Seeding the ledger from `docs/wiki/log.md`'s prose "verified no-edit" entries.** Not done:
  it would lower the figure the merge guard reads during this run (plan stop rule for B), and
  a record built from prose would have no blob read at the time of inspection, which is the
  hand-typed figure item 98 exists to end. Records start with the next scoped pass.
- **Ledger growth.** Records are never pruned. Reading is one linear parse; at today's rate
  (about one scoped pass per merged branch) that is a few hundred lines a year. A full pass
  could truncate it; not built, because nothing needs it for correctness.

---

## Unit b2 (item 98 option 2): the generated drift line

Written before the first edit to either gated file, 2026-12-15, at `6a1128a5`.

### Surface

- `scripts/wiki_freshness.py`. New, nothing existing changes: `measure_at(repo_root, rev)`
  (the figure at one commit, read entirely from git objects: the anchor and the ledger as they
  are at that commit, so anyone can recompute it later), `format_line()`, `--json` and
  `--line` (both measure at `--at`, default `HEAD`), and `check_doc_line()`, the checker
  `verify_doc_template.py` calls. The plain CLI, `coverage()`, `drift_count()` and `check()`
  are untouched, so the merge guard and the reminder read exactly what they read after b1.
- `scripts/verify_doc_template.py` (gated by the computed fan-in audit, consumers below). New
  template marker `<!-- generated-line: <kind> -->`. A template carrying it makes `main()`
  (both events and the no-event mode) run that kind's checker on the doc. `validate()` is
  unchanged: it stays a pure function of two texts, which every existing test relies on. An
  unknown kind is an error, never skipped. The one kind, `wiki-freshness`, is imported lazily
  from `scripts/wiki_freshness.py`, so the validator stays usable on any template without it.
- `docs/dev/AGENT_HANDOFF_TEMPLATE.md` (gated, contract). The marker and one guidance comment
  go into "What just landed", a non-verbatim section. **No verbatim section changes**, so no
  handoff in flight changes its verbatim check. A consumed handoff is checked against the
  template at its stamp commit (item 135), so every handoff stamped before this commit is
  never asked for the line.

**The rule the checker enforces (`check_doc_line`):** the doc holds exactly one line starting
`**Wiki freshness**`; it names the commit it was measured at, which must be the commit the
doc's stamp names (when the doc has one); and it must equal, character for character, what
`format_line(measure_at(that commit))` prints. Any other line stating a drift figure in the
known shapes is refused. The shapes: `N relevant / M covered`, `N un-inspected`,
`N file(s) changed since the last ingest` / `stale vs HEAD`, and `N commits behind` /
`un-ingested` / `window` on a line that also says ingest, wiki or checkpoint.

**Measured before building:** the shape detector run over all 214 committed handoffs
(`docs/dev/handoffs/*.md`) hits 2 lines, both real hand-typed figures:
`feat-ats-conformance-b2-landed.md:163` ("the wiki checkpoint is 64 commits behind") and
`fix-plan-approval-marker-pr-merge.md:140` (a pasted "20 file(s) changed since the last
ingest"). No false hit. Neither file is re-checked: both are stamped before the marker exists.

**Cost:** `measure_at` makes 4 git calls (`rev-parse`, two `git show`, one `git diff`), once
per validator run on a template carrying the marker; nothing on any other template.

### Enumeration

Run at `6a1128a5` with `git grep -l -F` (tracked files), then `git grep -n` on the code hits.

| Name searched | Files | Code / config / tests |
|---|---|---|
| `verify_doc_template` | 278 | `scripts/verify_doc_template.py`, `tests/test_verify_doc_template.py` (the only importer: `git grep -n -E "from scripts.verify_doc_template\|import verify_doc_template"`), `.claude/workflows/n1-baseline.mjs:144,558` (runs it `--event generated`), `scripts/wiki_relevance.py:152` (classifies the file wiki-relevant); comments only in `evals/annotation.py:450`, `claude_context_hook.py:228`, `ledger_spool.py:25`, `plan_gate.py:280`, `work_items.py:28`, `tests/test_c12_disclosure_gate.py:209`, `tests/test_handoff_pointer.py:130`, `tests/test_close_out_copies_in_step.py:120-122` (a string fixture), `tests/test_tree_walk_gate.py:47` |
| `AGENT_HANDOFF_TEMPLATE` | 277 | `tests/test_verify_doc_template.py` (`TestRealTemplate`, the 150-line test), `tests/test_close_out_copies_in_step.py:29` (reads the verbatim close-out block), `tests/test_n1_pipeline.py:706`, `.claude/workflows/n1-baseline.mjs:324,556`, `scripts/doc_lints.py:257` (a reviewed exception), `scripts/enforcement/blast_radius.py:117` (registry), `require_consumer_enumeration.py:23` (comment), `print_handoff_pointer.py:3` (docstring), `scripts/wiki_relevance.py:229` |
| `generated-line` | 0 | none: the marker name is new |
| `--json`, `--line` on `wiki_freshness` | 0 code | only item 98 and `epic-b-render-ats-close.md:168` (prose naming the plan) |

Other templates the validator is run on: `docs/dev/handoffs/EPIC_SPRINT_BRIEF_TEMPLATE.md`
(n1 pipeline). It carries no marker, so nothing changes for it. The rest of each count is
prose: handoffs, ledger shards, dossiers, work items, CHANGELOG.

### Consumers (b2)

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 19 | `scripts/wiki_freshness.py` | update | `measure_at`, `format_line`, `--json`, `--line`, `check_doc_line`; existing functions untouched. |
| 20 | `scripts/verify_doc_template.py` | update | the marker and the checker dispatch in `main()`; `validate()` unchanged. |
| 21 | `docs/dev/AGENT_HANDOFF_TEMPLATE.md` "What just landed" | update | the marker plus a guidance comment naming the command; no verbatim text touched. |
| 22 | `tests/test_verify_doc_template.py` | update (tests only) | new marker tests, red first. `TestRealTemplate` and the 150-line test call `validate()`, which is unchanged, so they stay green. |
| 23 | `tests/test_wiki_freshness_gate.py` | update (tests only) | `measure_at`, `--json`, `--line`, `check_doc_line`, red first. |
| 24 | `tests/test_close_out_copies_in_step.py:29` | no change | reads the verbatim close-out block, which is not edited. |
| 25 | `tests/test_n1_pipeline.py:706`, `.claude/workflows/n1-baseline.mjs` | no change | the pipeline validates sprint briefs against `EPIC_SPRINT_BRIEF_TEMPLATE.md`, which has no marker; its terminal handoff is the closing agent's, and that agent now owes the line like any other. |
| 26 | `scripts/doc_lints.py:257` | no change | a reviewed exception keyed on "No LLM calls in", a verbatim line not edited. |
| 27 | `scripts/enforcement/blast_radius.py:117` | no change | the registry entry's rationale still holds (no verbatim edit). |
| 28 | `scripts/wiki_relevance.py:152,229` | no change | both files stay wiki-relevant; the wiki-relevance check before the push covers them. |
| 29 | `docs/dev/handoffs/README.md:10` | update | the validator line gains one sentence on the generated wiki-freshness line. |
| 30 | `CHANGELOG.md` [Unreleased] | update | a new refusal in the handoff validator. |
| 31 | every committed handoff | no change | stamped before the marker, so checked against a template without it (item 135's rule). |
| 32 | `scripts/verify_doc_template.py` `main()`, `--event consumed` (item 232, the owner's "yes, fix item 232") | update | a doc whose fingerprint equals its last `generated` record skips the generated-line checkers; no record or a mismatch runs them as before. `generated` and no-event modes are unchanged. Callers of the consumed path: `docs/dev/maintainer-lane.md` step 2 and the handoff template's verbatim block (same command, no edit). `.claude/workflows/n1-baseline.mjs` runs `--event generated` only. Also updated: the module docstring, `docs/dev/handoffs/README.md`, `tests/test_verify_doc_template.py`, `CHANGELOG.md`. |

### The branch refuter (b2, one read-only Sonnet reviewer over `003aed45..36bbd714`)

Five findings, all low; the reviewer had no shell, so each was re-checked here before acting.
- **Quoted paths (b1's parser).** The old `git diff --name-only` (no `-z`) quoted a path with
  non-ASCII characters or quotes, and the quoted string matched no irrelevant prefix, so it
  counted as relevant. The `-z` parse sees the real path. With an empty ledger the figure can
  therefore only drop, and only for such paths. Checked: no tracked path in this repo has
  one (`git ls-files` filtered for non-ASCII or `"`: none). The 48 = 48 path-for-path
  comparison stands. Not changed: the new count is the correct one.
- **No rename test.** Added `test_a_renamed_path_counts_under_its_new_name`. It kills
  `step = 1`.
- **`record` from a subdirectory, and a path absent at both ends.** Run from a subdirectory,
  `record` wrote a stray ledger under it with null blobs. A typo path was recorded as an
  inspected deletion. Fixed: `record` resolves the repo top, `ls-tree` runs `--full-tree`,
  and a path at neither base nor tip is refused.
- **`--json` `ok` ignored a ledger error, and the CHANGELOG said a bad line "fails the
  check".** Fixed: `ok` is false on a ledger error, matching the CLI's exit code. The
  CHANGELOG now says the merge gate counts every path and the CLI exits 1. `check()`
  (guard-facing) is unchanged.
- **A stampless doc skipped the stamp comparison.** Fixed: `check_doc_line` refuses a doc
  with no stamp commit.

The four fixes' tests fail against `36bbd714`'s `wiki_freshness.py` and pass after.

### Deferred (b2)

- **Merge guard and reminder wording (sites 6, 7)** stay deferred: the run's plan forbids
  editing a guard that governs the run. The generated line uses the tool's own words, so the
  handoff no longer depends on the guard's wording.
- **`maintainer-lane.md` step 0 naming the `record` subcommand (site 16):** not edited. Step 0
  tells the closer to run a scoped `/wiki-self-update`, and that command's step 8 (b1) says to
  append the record. Restating it in step 0 would be a second home for the same instruction.
- **Paraphrased figures.** The detector catches the known shapes only; "the wiki is about
  fifty files out of date" passes. Stated, not papered over (C-0): the gate is on the line's
  presence and truth, and on the shapes seen so far.

---

## Verification

- The existing freshness, merge-guard and reminder tests run with no ledger file, so they pin
  "no ledger means K = N, same exit codes" (sites 6, 7, 9, 10).
- New tests in `tests/test_wiki_freshness_gate.py`, red before the code: a covered path drops K;
  an edit after the record un-covers it; a deletion record covers an absent path; a record for
  a non-relevant path is refused; a malformed or wrong-schema line fails loudly; `main()` prints
  the three figures.
- After the change, on this repo: `python scripts/wiki_freshness.py` must report 48 relevant,
  0 covered, 48 un-inspected (the before-figure), or the change altered the gate and b1 parks.
