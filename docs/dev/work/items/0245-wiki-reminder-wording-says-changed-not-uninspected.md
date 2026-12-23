```toml
schema = 1
id = 245
kind = "item"
title = "The wiki-freshness reminder still says \"file(s) changed since the last ingest\" for the un-inspected count, and only names checkpoint passes"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-19", "chore/run-a2-guards"]
refs = [
  "scripts/enforcement/adapters/wiki_reminder_hook.py:57-66",
  "scripts/wiki_freshness.py",
  "docs/dev/blast-radius/wiki-coverage-ledger.md",
  "docs/dev/work/items/0098-wiki-checkpoint-coverage-ledger.md",
]
summary = "Item 98's leftover: the post-commit nudge mislabels the un-inspected figure and omits the scoped pass's coverage record."
resolution = "The reminder names the figure un-inspected, in the merge guard's words, and takes what clears it from wiki_freshness.CLEAR_HINT (the scoped pass's record step included). _TYPED_FIGURES unchanged."
verified_by = [
  "tests/test_hook_witnesses.py::TestWikiReminder::test_the_figure_is_named_for_what_it_counts",
  "tests/test_hook_witnesses.py::TestWikiReminder::test_it_names_the_scoped_pass_in_the_guards_own_words",
]
```

Filed on 2026-12-20 on `chore/run-loop-2026-12-19` (unattended run `loop-2026-12-19`, unit `wiki98`), when item 98
closed on its guard-message fix. This is the half of item 98's wording debt the run's limits left alone: the
blast-radius dossier `docs/dev/blast-radius/wiki-coverage-ledger.md` ("Deferred", sites 6 and 7) named the merge guard
and this reminder together; unit `wiki98` fixed site 6 only.

## Seen (read at `7549198e`)

- `scripts/enforcement/adapters/wiki_reminder_hook.py:57-66`: the figure is `drift_count(root, sha)`, which since item
  98 option 1 is the **un-inspected** count (relevant paths since the anchor minus those a `docs/wiki/coverage.jsonl`
  record covers). The text calls it "{changed} file(s) changed since the last ingest ({short})", and suggests only
  `/wiki-ingest` or `/wiki-self-update`, never the scoped pass's `python scripts/wiki_freshness.py record`.
- The merge guard and the CLI now share `scripts/wiki_freshness.py` `CLEAR_HINT` for that sentence (unit `wiki98`);
  the reminder could take the same constant.
- Harm: a non-blocking nudge, so nothing is refused on it. A reader may take the number for commit-distance drift,
  the misreading item 98 was filed against.

## To do

A test on the reminder's text first (it names "un-inspected" and the `record` step), then the wording. The hand-typed
figure check in `scripts/wiki_freshness.py` (`_TYPED_FIGURES`) still matches "file(s) changed since the last ingest",
so a pasted old-shape nudge stays refused in a handoff; keep that pattern while old text can still be quoted.

## Updates

### 2026-12-22 -- fixed and closed (run `a2-guards`, unit `wiki245`)

Opened at the unit's start, closed at its end. Red first (`4 failed, 13 passed`), then the wording: `wiki may be stale: N un-inspected wiki-relevant file(s) since the last full ingest (<sha8>)`, `, large enough to run the loop` at or above the reminder's threshold, then `CLEAR_HINT` and the `/wiki-lint` pointer; after, `88 passed` with the freshness gate's tests. A pasted nudge of either shape is still a typed figure (`_TYPED_FIGURES` unchanged, now tested against both). Live on this repo the hook said 40, the CLI's un-inspected figure at the same moment. Seen and not fixed: the reminder's own commit pattern misses `git -C <dir> commit` (item 226's class). Evidence: `docs/dev/diagnosis/run-a2-guards/wiki245.md`.
