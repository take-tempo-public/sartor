# Run loop-2026-12-19, unit wiki98

Branch `chore/run-loop-2026-12-19`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-19.md`.

The owner's picks this unit acts on, quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`:
`a1-guards` "Yes, all, test first" (line 243), and the program's run A1 row (line 489): "98 after its wording fix".
`a2-calib` "Adopt the rule; both modes once in run C" (line 260), the rule itself at line 273.

## Item 98: what clears the block today (read, not guessed)

- `scripts/wiki_freshness.py` `check()` (`:277-282`) returns `drift < BLOCK_THRESHOLD` (75), where `drift` is
  `drift_count()`, the **un-inspected** count: wiki-relevant paths changed since `.last_ingest_sha`, minus those a
  `docs/wiki/coverage.jsonl` record lists at their current blob (`_cover`, `:237-250`).
- So two things clear it: a scoped pass's coverage record (`python scripts/wiki_freshness.py record ...`,
  `commands/wiki-self-update.md` step 8, which does **not** move `.last_ingest_sha`), or a full pass, which does.
- The guard's message (`scripts/enforcement/guards/block_merge_to_main.py:225-231` at `7549198e`) said "{drift}
  file(s) stale vs HEAD" and "Run /wiki-self-update ... or /wiki-ingest ... to advance docs/wiki/.last_ingest_sha
  before merging to main". Both halves are stale: the figure is un-inspected paths, and the scoped pass's way
  through is the record, not a checkpoint advance.
- The same stale sentence sits in three more places: `wiki_freshness.py`'s CLI STALE line (`main`, `:613-618`), its
  module docstring ("the only way through is ... to genuinely advance the checkpoint"), and the assertion message of
  `tests/test_wiki_freshness_gate.py::test_this_repos_wiki_is_fresh_enough_to_merge`.
- At `7549198e`, `python scripts/wiki_freshness.py`: `OK — 63 relevant / 13 covered / 50 un-inspected ...`, exit 0.
  `docs/wiki/coverage.jsonl` holds 4 records (the item's 2026-12-15 "no record has been written yet" no longer holds).

## Red first

Two new tests, run on the unchanged tree (`python -m pytest -k names_what_clears_it_today
tests/test_enforcement_core.py tests/test_wiki_freshness_gate.py`): `2 failed, 340 deselected`.

- `tests/test_enforcement_core.py::TestBlockMergeToMainUnit::test_stale_wiki_block_names_what_clears_it_today`:
  `E   AssertionError: assert '75 un-inspected' in 'BLOCKED (block-merge-to-main): docs/wiki/ is 75 file(s) stale vs
  HEAD (>= the 75-file merge=publish threshold ...`
- `tests/test_wiki_freshness_gate.py::TestWikiFreshnessMain::test_stale_line_names_what_clears_it_today`:
  `E   AssertionError: assert 'python scripts/wiki_freshness.py record' in 'wiki_freshness: STALE ... 75 relevant / 0
  covered / 75 un-inspected ... to advance docs/wiki/.last_ingest_sha before merging to main; /wiki-lint for the drift
  report.\n'`
- A first run of the CLI test passed `encoding="utf-8"` and failed on a decode instead (`TypeError: argument of type
  'NoneType' is not iterable`: the child prints cp1252 on this machine). Removed, matching the existing CLI tests.

## The fix (item 98)

- `scripts/wiki_freshness.py`: new `CLEAR_HINT`, the one sentence saying what clears a block (a scoped
  `/wiki-self-update` plus `python scripts/wiki_freshness.py record`, or a full pass that advances
  `.last_ingest_sha`). The CLI's STALE line uses it; the module docstring's "only way through" sentence says the same.
- `scripts/enforcement/guards/block_merge_to_main.py` (the one guard file the run allows, pick `a1-guards`): the
  wiki block now reads "docs/wiki/ has {N} un-inspected wiki-relevant file(s) since the last full ingest", then
  `CLEAR_HINT`, then the no-bypass line, which now also names `python scripts/wiki_freshness.py` for the three
  figures. The module docstring's matching sentence was updated too. Only the message changed: `check()`, the
  threshold and when the guard fires are untouched.
- `tests/test_wiki_freshness_gate.py::test_this_repos_wiki_is_fresh_enough_to_merge`: its failure text no longer
  repeats the old instruction (it points at the CLI output, which now carries the hint).
- A consumer of the old wording, found by grep before closing: `_TYPED_FIGURES` in `scripts/wiki_freshness.py`
  refuses hand-typed drift figures in handoffs, and matched the old guard shape ("stale vs HEAD"). The new shape
  ("N un-inspected") is matched by its existing `\d+ un-inspected` pattern; a parametrized case pins it
  (`test_a_hand_typed_figure_is_refused`, the guard's new sentence). The old patterns stay, since old text can still
  be quoted.
- After the fix: both test files `341 passed, 2 skipped`; `python -m ruff check .` clean; `python -m mypy .`
  `Success: no issues found in 507 source files`.

## Item 98 closed; item 245 filed

- Closed with `verified_by` the two new tests and item 65's `test_recorded_path_is_covered`. Item 65 was closed by
  unit `closes` (its entry: with `_cover` covering nothing, `assert (3, 0, 3) == (3, 2, 1)`), so the original
  complaint, drift that only grows between full ingests, no longer holds.
- **Item 245 filed** (`blocked`, run A2 or later): the reminder hook
  (`scripts/enforcement/adapters/wiki_reminder_hook.py:57-66`) still calls the un-inspected count "file(s) changed
  since the last ingest" and names only checkpoint passes. It is the blast-radius dossier's site 7, deferred there
  beside the guard (site 6). Not edited here: the run's limits allow one guard file, and the reminder is a hook beside
  it. Closing 98 without filing it would have left that debt in a closed item only.
- `python -m scripts.work_items check`: `work_items: OK (245 files)`; `board --write`: `Open 8 / 10 ceiling | Blocked
  29 | Deferred 13 | Watching 43 | Epics 7 | Closed 152`.

## The paid-run rule (pick `a2-calib`)

New section "Paid runs: freeze the inputs first" in `docs/dev/unattended-runs.md`, after "When not to run
unattended"; the header's "Authoritative for" names it. The two rules are in the owner's terms as the program doc
records them (line 273), with the pick and the `a1-cap-calib` note quoted. Labelled **unenforced**, with what would
enforce it: `evals/runner.py` refusing a full paid run while the dataset manifest says `draft` (checked:
`evals/golden_set.py:55` `STATUSES = ("draft", "frozen")`; `evals/golden/golden-v1/manifest.json:1692` `"status":
"draft"`), and `run_loop.py --dry-run` refusing a plan that allows spend when the brief has no staleness section.
Neither is built. Two sentences of a first draft were cut because they went beyond the source: one said what caused
the owner's question, the other said what a "full run" excludes. The page now says the rule leaves "full run"
undefined. `python scripts/doc_lints.py`: `0 blocks, 22 warning(s)` (none on this page).

## Gate

Free memory at the fast gate's start: 2.84 GB (`Win32_OperatingSystem.FreePhysicalMemory`). The gate's result lines
go in the card (the entry is committed before the gate).

## Stops and refusals

The item-87 witness paused the first Edit once (and its sibling in the same batch); re-run, as designed. No other
refusal.

## Not seen

- The guard's new message in a real blocked push: no push to `main` was made (the run never merges). Seen only
  through `decide()` in the test fixture repo.
- The reminder hook's output (not changed).
- Whether `docs/dev/tooling.md` or the wiki quote the old guard text: grep for "stale vs HEAD" finds only
  `RELEASE_CHECKLIST.md:2132` (a historical record, left) and the docs-site build output. `scripts/wiki_freshness.py`
  is wiki-relevant; the `closeout` unit's wiki pass owns that check.
