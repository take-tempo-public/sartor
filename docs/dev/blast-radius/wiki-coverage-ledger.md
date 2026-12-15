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

## Verification

- The existing freshness, merge-guard and reminder tests run with no ledger file, so they pin
  "no ledger means K = N, same exit codes" (sites 6, 7, 9, 10).
- New tests in `tests/test_wiki_freshness_gate.py`, red before the code: a covered path drops K;
  an edit after the record un-covers it; a deletion record covers an absent path; a record for
  a non-relevant path is refused; a malformed or wrong-schema line fails loudly; `main()` prints
  the three figures.
- After the change, on this repo: `python scripts/wiki_freshness.py` must report 48 relevant,
  0 covered, 48 un-inspected (the before-figure), or the change altered the gate and b1 parks.
