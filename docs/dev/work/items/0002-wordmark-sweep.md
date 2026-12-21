```toml
schema = 1
id = 2
kind = "item"
title = "Wordmark sweep owed on docs/wiki/ and docs/dev/reviews/"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-19"]
refs = ["docs/dev/RELEASE_CHECKLIST.md:1294-1308", "docs/dev/doc-style-guide.md"]
summary = "~107-file wiki + reviews-archive wordmark cleanup deliberately deferred to opportunistic fold-in, not a branch."
verified_by = [
  "tests/test_doc_lints.py::test_5_4_wordmark_skips_excluded_paths",
]
resolution = "Closed on the owner's pick a1-b-fixed: the wordmark lint excludes docs/wiki/ and docs/dev/reviews/ as this item required. The sweep itself stays opportunistic."
```

Migrated from `RELEASE_CHECKLIST.md`'s Carry-forward ledger. User-facing
surface already swept (`chore/scorecard-and-docs-voice`, 39 occurrences). The
wiki (agent-regenerated, cited pages — a bulk rewrite would churn provenance)
and the reviews archive (signed, pinned — rewriting archived text is worse
than leaving it) are deliberately left for opportunistic correction whenever
one of those files is next edited for another reason.

## Updates

### 2026-07-28 — filed during chore/work-item-tracking (migrated, not new)

### 2026-08-04 — constraint recorded for the Final March wordmark lint

The Final March (epic 39, sprints D1/D4) designs and implements a mechanical
wordmark lint. Per the adversarial review of that plan: the lint MUST inherit this
item's exclusions (`docs/wiki/`, `docs/dev/reviews/`) or it goes red on the ~107
deliberately-unswept legacy files this item exists to leave alone. The sweep
itself stays opportunistic — this item's status is unchanged.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-fixed` (round 1, "The owner's picks, 2026-12-18"): "Close all" (rec.). This item is on the card's list ("Close as already fixed").
- **Run:** A1, close as fixed (unit `closes`), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-20 -- closed (run `loop-2026-12-19`, unit `closes`)

The owner's pick `a1-b-fixed`: "Close all" (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, "Close as already fixed"; recorded on this item by unit `picks`). Re-read at `223050db`. Where a bullet says the test fails, that was run with the fix mutated out in memory (the repo untouched). Evidence: `docs/dev/diagnosis/run-loop-2026-12-19/closes.md`, "Item 2".

- `scripts/doc_lints.py:77` excludes both folders. With the prefixes emptied, or the wiki prefix dropped, the test fails (`AssertionError`). `docs/dev/reviews/` is also a record (`scripts/doc_registry.py` `RECORD_PREFIXES`), so it is excluded twice; dropping only that prefix leaves the test green.
- Not done, and not claimed: the ~107-file sweep. It stays opportunistic, as this item always said.
