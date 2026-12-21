```toml
schema = 1
id = 245
kind = "item"
title = "The wiki-freshness reminder still says \"file(s) changed since the last ingest\" for the un-inspected count, and only names checkpoint passes"
status = "blocked"
decision_owner = "agent"
blocked_on = "run A2 or later: the reminder is a hook beside the merge guard, and run A1's limits allow one guard file (item 98's message) only"
branches = ["chore/run-loop-2026-12-19"]
refs = [
  "scripts/enforcement/adapters/wiki_reminder_hook.py:57-66",
  "scripts/wiki_freshness.py",
  "docs/dev/blast-radius/wiki-coverage-ledger.md",
  "docs/dev/work/items/0098-wiki-checkpoint-coverage-ledger.md",
]
summary = "Item 98's leftover: the post-commit nudge mislabels the un-inspected figure and omits the scoped pass's coverage record."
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
