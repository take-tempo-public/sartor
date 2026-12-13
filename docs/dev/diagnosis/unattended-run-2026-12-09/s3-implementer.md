# S3 implementer report: `fix/corpus-count-retired` (item 60)

Branch `fix/corpus-count-retired`. Role: Sonnet implementer. No stop rule fired; no hook blocked an edit.

## Commits

| Commit | What |
|---|---|
| `fee5dc88` | `docs/dev/diagnosis/corpus-count-retired.md` with filled `## Observed` (code sites and browser reproduction) |
| `46c9b224` | red test `tests/ux/regression/test_20261209_corpus_count_retired.py` (5 cases) |
| `58ab55d1` | fix in `static/app.js` (`_corpusLiveCountText`) |
| (this report's commit) | item 60 update, `CHANGELOG.md` line, this report |

## What each showed, from what

Defect state, with every role retired and "Show retired" ticked (observed in headless Chromium, UX tier, temp DB):

- **Count** `#corpusCount`: "0 experiences". From `_corpusLiveCountText()` (`static/app.js` 4032-4035 before the change), which filters `_corpusExperiences` to `is_active !== false`. Written at `_renderCorpusList` (5269) and in the in-place card refresh (5936).
- **Hint** `#corpusEmptyHint`: "Click a card to expand and edit titles + bullets...", the NON-empty text. From `_renderCorpusList` branching on `_corpusExperiences.length === 0` (5271), the total including retired rows. The list is not empty, so the hint is right.
- **Cards**: two, both `.corpus-card.retired`, from the same total list. The server returns retired roles only with `?include_retired=1` (`blueprints/corpus/experiences.py:84-85`), which the ticked box adds.

So the item's phrase "empty hint" is slightly off: the hint is correct; the disagreement is the count against the cards. The count is live-only on purpose (comment at `static/app.js:4029-4031`), so neither reading is wrong; the count had no word for the retired cards. The seam also shows in a mix: one live plus one retired reads "1 experience" above two cards.

## Fix

`_corpusLiveCountText()` appends ` · N retired` when the loaded list carries retired roles ("0 experiences · 2 retired"). Six changed lines in one function; both callers pick it up. The count remains live-only. The suffix can only appear with the box ticked.

## Tests (node ids and counts)

All ids are `tests/ux/regression/test_20261209_corpus_count_retired.py::test_corpus_count_names_the_retired_cards_the_list_shows[<case>]`, cases `no-roles`, `retired-only-unticked`, `retired-only-ticked`, `mix-unticked`, `mix-ticked`.

- Red, on HEAD before the fix: `2 failed, 3 passed in 68.38s`, exit 1. Failures: `retired-only-ticked` (`Actual value: 0 experiences`) and `mix-ticked` (`Actual value: 1 experience`). Single-case re-run of `retired-only-ticked` (after moving the hint assertion above the count): exit 1, card count, retired-card count and hint assertions passed, count assertion failed.
- Green, after the fix: `5 passed in 33.64s`, exit 0, first attempt, no `RERUN` line in the log.
- Logs: `C:\Users\<acct>\AppData\Local\Temp\claude\s\836646682840\scratchpad\s3-red.log`, `s3-red2.log`, `s3-green.log` (scratch, not committed; the numbers above are copied from them).
- Only this test file was run. The whole UX suite was not run (instruction). Not verified: other UX tests that tick "Show retired" (`tests/ux/regression/test_20260629_corpus_retire_and_busy.py`) were not run; a grep found no test asserting the count text other than the new one.

## Sandbox confirmed before running

`ux_app` (`tests/ux/conftest.py:132-167`) points `db.session.DEFAULT_DB_PATH` at a `tmp_path` SQLite and `CONFIGS_DIR`, `OUTPUT_DIR`, `RESUMES_DIR` and `ANNOTATION_ROOT` at `tmp_path` dirs. The test seeds only through `get_session()` into that temp DB. No `.api_key`, no model call.

## Checks (each by its own exit code, output to a file, no pipe)

- `python -m ruff check .`: exit 0
- `python -m ruff format --check .`: exit 0 (459 files already formatted)
- `python -m mypy .`: exit 0 (`Success: no issues found in 475 source files`)
- `python scripts/work_items.py check`: exit 0 (`OK (203 files)`)
- Gate (`python -m scripts.gate`) not run by this implementer; that is the orchestrator's step.

## User-facing text changed

One string: the corpus count gains a suffix, ` · N retired`, only when retired roles are displayed. Style follows the existing meta line (`N bullets · N pending`). `docs/user/` and `docs/dev/*.md` grep for the old text ("0 experiences", "N experiences", `corpusCount`, `_corpusLiveCountText`) found no quote; no screenshot caption quotes it. Not checked: the PNG screenshots themselves for a visible count.

## Docs

- Item 60: dated 2026-12-09 update added; status left `watching`.
- `CHANGELOG.md`: a `### Fixed` entry at the top of `[Unreleased]`.

## Owed to the orchestrator

- **Wiki.** `scripts/wiki_relevance.py` classifies `static/app.js` as wiki-relevant. `docs/wiki/pages/frontend-wizard.md` lines 96-101 describe the count as "N experiences" counting only active roles; it should gain a sentence on the retired suffix. I did not edit the wiki (scribe and auditor are the orchestrator's step) and did not run `scripts.wiki_cites`. Not verified: other wiki pages beyond a grep of `docs/wiki/pages` for `corpusCount`, `_corpusLiveCount`, `toggleCorpusRetired`, `live roles`.
- **Noticed, not changed.** With the box unticked and only retired roles, the hint reads "No experiences yet. Click + Import résumé..." even though retired roles exist. Outside this item; recorded in the item update.
- **Gated surfaces.** None touched: `static/app.js` is not gated (`scripts/enforcement/blast_radius.py:46-49`); `ui_pages/selectors.py` is gated (`blast_radius.py:142`) so no selector was added, the test uses ids directly (`#corpusCount`, `#corpusEmptyHint`, `#corpusShowRetired`) and the existing `Corpus.CARD`. Consumers of `_corpusLiveCountText`: two call sites (`static/app.js` `_renderCorpusList`, in-place card refresh), no other JS, template or test reads the count text (grep).

## Process hygiene

Mid-task a permission classifier refused one shell-run Python edit of the new test file; I redid it with the Edit tool (run prohibition: Edit and Write only). No production file was ever edited by script.

Leftover processes after the last test: no headless Chromium, no pytest, no Flask server (the test server is an in-process thread). A process listing shows only the two `isidium` MCP `python.exe` processes (PIDs 33528 and 12848, started 12:00 today, present before my first test run) and the owner's normal Chrome windows (present before my first run); none are mine.

`docs/dev/ledger/*.jsonl`: not modified, nothing staged from it.
