```toml
schema = 1
id = 98
kind = "item"
title = "Wiki freshness measures checkpoint-staleness, not page-staleness: scoped close-outs never credit the checkpoint, and agents report commit counts instead of the gate's figure"
status = "closed"
decision_owner = "agent"
branches = ["epic/b-render-ats", "feat/wiki-coverage-ledger", "chore/run-loop-2026-12-19"]
refs = [
  "scripts/wiki_freshness.py",
  "scripts/wiki_relevance.py",
  "scripts/enforcement/guards/block_merge_to_main.py",
  "docs/wiki/.last_ingest_sha",
  "docs/wiki/coverage.jsonl",
  "docs/wiki/log.md",
  "commands/wiki-self-update.md",
  "docs/dev/AGENT_HANDOFF_TEMPLATE.md",
  "scripts/verify_doc_template.py",
  "docs/dev/handoffs/feat-ats-conformance-b2-landed.md",
]
summary = "Drift only grows between full ingests; agents report commits, not the gate. Build: coverage ledger + generated figure."
verified_by = [
  "tests/test_wiki_freshness_gate.py::TestCoverageLedger::test_recorded_path_is_covered",
  "tests/test_enforcement_core.py::TestBlockMergeToMainUnit::test_stale_wiki_block_names_what_clears_it_today",
  "tests/test_wiki_freshness_gate.py::TestWikiFreshnessMain::test_stale_line_names_what_clears_it_today",
]
resolution = "Options 1 and 3 built (coverage ledger, generated figure); the merge guard's and the CLI's block text now name the un-inspected count and the scoped pass's record. The reminder's wording is item 245."
```

**Owner direction (2026-08-15, design-sprint sync):** "1 & 3 it is. add it to the board and we
can test with it and some open ledger items before running the epics." — i.e. this item is
one of the first cards the factory runs against sartor, ahead of Epics C/D/E.

## The defect, measured (not reasoned)

Two wiki-update mechanisms exist and **only one moves `.last_ingest_sha`**:

- The **full loop** (`/wiki-ingest`, full `/wiki-self-update`) diffs `.last_ingest_sha..HEAD`,
  edits pages, and advances the checkpoint.
- The **scoped per-branch close-out check** — the "incremental" step the close-out checklist
  mandates — diffs only the branch's own slice, edits pages, logs a verdict to `log.md`, and
  **by its own rule never advances the checkpoint** ("advancing would misrepresent the backlog
  as checked", C-12 — see every `log.md` entry from 2026-07-30 `65b0f88` onward, including the
  2026-08-14 B2 entry).

Consequence: **drift is monotonic by design.** Scoped passes keep the *pages* current but never
credit their coverage back to the checkpoint, so `wiki_freshness.py`'s count only grows until a
full pass. Verified at `a85a559`: `python scripts/wiki_freshness.py` → `OK — 33 file(s) changed
since the last ingest (< 75-file block threshold)`; the 33 (listed via
`git diff --name-only f42b2ea HEAD` piped through `is_wiki_relevant()`) are every relevant path
touched since the 2026-08-10 full pass — **all of which the scoped passes already inspected**
(B2's alone edited 7 pages against them). The number is true for what it measures
(checkpoint-staleness) and misleading for what every reader takes it as (page-staleness).

**Coupled reporting defect:** agents report a raw commit count (`git rev-list --count
<sha>..HEAD`) as if it were the gate's measure — "64-commit un-ingested window"
(`feat-ats-conformance-b2-landed.md`), "73 commits behind" (2026-08-15 sync chat) — and predict
the gate will fire on the Epic B PR. It will not (33 < 75, exit 0). `log.md` 2026-08-08 records
the same class ("predicting a drift count instead of running the classifier"), so this is a
**recurrence** and under charter C-11 obligates a mechanism, not a note. Cost: catch-up ingests
run against a misread number that then report they weren't needed.

**Owner's assumptions, checked:** (a) "incremental should mean the gate never fires unless
something is wrong" — correct as a goal, not how it is built. (b) "33 accumulated = incremental
is missing things" — no: not evidence of misses; evidence that coverage is recorded in prose no
gate reads. (c) "`.last_ingest_sha` is poorly configured; the close-out steps on its own toes" —
yes: a scalar SHA cannot represent per-slice coverage.

## What to build (owner-selected: options 1 + 3)

1. **Coverage ledger replaces the scalar checkpoint as the gate's source of truth.** Each scoped
   close-out appends a schema-versioned record — branch range (`base..tip`), relevant paths
   inspected, per-path verdict (`edited` / `verified-no-edit`), pages touched — to a JSONL under
   `docs/wiki/` (charter I-14-style: schema before tool). `wiki_freshness.py` computes drift as
   *relevant paths since the last full ingest **minus** paths covered by ledger records* and
   prints `N relevant / M covered / K un-inspected` — the count finally means "un-inspected
   relevant paths", and a clean incremental close-out drives it to ~0. `.last_ingest_sha` stays
   as the full-pass anchor.
2. **Generated, never hand-typed drift figure (the C-11 mechanism for the reporting recurrence).**
   `wiki_freshness.py --json`; the handoff template's wiki-freshness line is *generated* from it
   (the same discipline as `print_handoff_pointer.py`), and `verify_doc_template.py` refuses a
   hand-typed drift number. Any agent statement of drift that is not the tool's output is
   non-committable.

**Consumers to enumerate before the first edit (C-10):** `wiki_freshness.py` is imported by
`scripts/enforcement/guards/block_merge_to_main.py` and re-run by
`tests/test_wiki_freshness_gate.py`; the reminder hook `hooks/wiki-freshness-reminder.sh`
computes the same drift; `commands/wiki-self-update.md` / `wiki-ingest.md` / `wiki-lint.md`
write the log and checkpoint; the handoff template + `verify_doc_template.py` carry the
reported figure. Blast-radius dossier owed on the implementing branch.

## Updates

### 2026-08-15 — filed during the item-97 design-sprint sync (on `epic/b-render-ats`)

Filed at the owner's direction after the measurement above. Diagnosis also captured in session
memory `reference-wiki-checkpoint-ratchet-defect`. Not implemented; queued as an early factory
test card alongside other open ledger items, ahead of Epics C/D/E.

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:23 UTC: "Build in a later run". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded only. Not built in this session.

### 2026-12-15 -- option 1 built (`feat/wiki-coverage-ledger`, run `loop-2026-12-15`, unit b1)

Built option 1. Consumers were enumerated first in `docs/dev/blast-radius/wiki-coverage-ledger.md`.
- **The ledger.** `docs/wiki/coverage.jsonl` (schema `LEDGER_SCHEMA = 1` in `scripts/wiki_freshness.py`) is appended by `python scripts/wiki_freshness.py record`, which reads each path's blob at the inspected commit.
- **Coverage rule.** A relevant path counts as covered while its blob at HEAD matches a record. The CLI prints `N relevant / M covered / K un-inspected`, and `check()`/`drift_count()` return K.
- **Bad lines.** A ledger line that does not parse covers nothing and makes the CLI exit 1.
- **Docs.** `docs/wiki/SCHEMA.md` and `commands/wiki-self-update.md` step 8 describe the scoped pass's record.
- **Figure unchanged.** The ledger starts empty. On `003aed45` the figure was 48 before and is 48 / 0 / 48 after, with the same path set (compared path for path).
- **Tests.** The new tests in `tests/test_wiki_freshness_gate.py` were red first (16 failed). 13 code mutations each turned a test red.

Not done here, and still owed: option 2 (unit b2: `--json`, the generated handoff drift line, the `verify_doc_template.py` refusal); the merge guard's and the reminder's wording; `maintainer-lane.md` step 0 naming the `record` subcommand. No record has been written yet: the first comes from the next scoped pass. Status stays `open`.

### 2026-12-15 -- option 2 built (`feat/wiki-coverage-ledger`, run `loop-2026-12-15`, unit b2)

Built option 2. The dossier `docs/dev/blast-radius/wiki-coverage-ledger.md` gained its b2 section (consumers 19-31) before the first edit to the template or the validator.
- **The figure at a commit.** `measure_at()` reads the anchor and the ledger as committed at one commit, so the figure can be recomputed later. `python scripts/wiki_freshness.py --json` and `--line` print it (`--at`, default `HEAD`). The plain CLI, `check()` and `drift_count()` are untouched: on `6a1128a5` the guard figure is still 48 / 0 / 48.
- **The refusal.** The handoff template carries `<!-- generated-line: wiki-freshness -->` in "What just landed" (no verbatim section touched). `scripts/verify_doc_template.py` then runs `check_doc_line()` on the handoff, on every event: exactly one `**Wiki freshness**` line, measured at the stamp's commit, equal to the tool's output there; and no drift figure typed elsewhere in the known shapes. Over the 214 committed handoffs those shapes hit 2 lines, both real typed figures.
- **Tests.** The new tests were red first. A mutation check of the new code ran against them; the run log entry has the result.

Still open: the merge guard's and the reminder's wording (a guard that governs the run, so not edited in it); a paraphrased figure passes; no ledger record has been written yet, so the coverage path has not run on a real scoped pass. Status stays `open`.

### 2026-12-20 -- the block message reworded; closed (run `loop-2026-12-19`, unit `wiki98`)

The owner's picks: `a1-guards` "Yes, all, test first", and the program's run A1 row, "98 after its wording fix" (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, lines 243 and 489). Evidence: `docs/dev/diagnosis/run-loop-2026-12-19/wiki98.md`.

- **What clears the block today** (read from `scripts/wiki_freshness.py`, `check()` and `_cover`): the un-inspected count falls below 75 through a scoped pass's coverage record (`python scripts/wiki_freshness.py record`, `commands/wiki-self-update.md` step 8), or a full pass that advances `.last_ingest_sha`.
- **The fix.** `scripts/wiki_freshness.py` gains `CLEAR_HINT`, which says both. The merge guard's block (`block_merge_to_main.py`, `_wiki_freshness_result`) and the CLI's STALE line both use it, and the guard now says "{N} un-inspected wiki-relevant file(s) since the last full ingest" instead of "file(s) stale vs HEAD". The two module docstrings that said "the only way through is ... to genuinely advance the checkpoint" now say the same.
- **Red first.** The two tests in `verified_by` failed on the unchanged tree: `assert '75 un-inspected' in 'BLOCKED (block-merge-to-main): docs/wiki/ is 75 file(s) stale vs HEAD ...'` and `assert 'python scripts/wiki_freshness.py record' in 'wiki_freshness: STALE ... to advance docs/wiki/.last_ingest_sha before merging to main ...'`.
- **The original complaint no longer holds.** Item 65 closed on 2026-12-20 (unit `closes`) on the same mechanism: with `_cover` covering nothing, `test_recorded_path_is_covered` fails (`assert (3, 0, 3) == (3, 2, 1)`). `docs/wiki/coverage.jsonl` now holds 4 records from scoped passes, so the "no record has been written yet" above no longer holds. At `7549198e` the CLI read `63 relevant / 13 covered / 50 un-inspected`.
- **Left, and where it lives.** The reminder hook's wording (the dossier's site 7) is item 245, not edited here: the run's limits allow one guard file. A paraphrased drift figure in a handoff still passes `check_doc_line`; `scripts/wiki_freshness.py` states that limit at `_TYPED_FIGURES` (C-0), so it is not filed again.
