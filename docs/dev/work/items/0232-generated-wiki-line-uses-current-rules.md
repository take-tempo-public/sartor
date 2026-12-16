```toml
schema = 1
id = 232
kind = "item"
title = "The generated wiki-freshness line is recomputed with today's relevance rules, not the commit's"
status = "open"
decision_owner = "user"
branches = ["feat/wiki-coverage-ledger"]
refs = [
  "scripts/wiki_freshness.py:305",
  "scripts/verify_doc_template.py:540",
]
summary = "A later change to wiki_relevance.py makes an older, unedited handoff fail its consumed check."
```

Filed 2026-12-15 while landing run `loop-2026-12-15`, after the run's units had finished.

## Seen

`python scripts/verify_doc_template.py docs/dev/handoffs/run-loop-2026-12-15.md docs/dev/AGENT_HANDOFF_TEMPLATE.md
--event generated`, after `532622e6` added one path to `RELEVANT_OVERRIDES`:

```
verify_doc_template: FAILED
  line 59: does not match the tool's output at 1c98b44e52f8 (hand-typed or edited); the tool prints: ... 49 relevant / 0 covered / 49 un-inspected wiki-relevant file(s) at `1c98b44e52f8` ...
```

The handoff line said 48 and had not been touched. `measure_at` (`scripts/wiki_freshness.py:305-323`) reads the anchor and
the ledger from the named commit, but `is_wiki_relevant` is imported from the checked-out code (`:66`). The `consumed`
path calls the same check (`scripts/verify_doc_template.py:540`); that path was read, not run.

## What it means

Once option 2 is on `main`, any change to the classification (the classification test forces one whenever the wiki cites
a new script) can stop the next session at its first step (charter C-9) over a handoff nobody edited.

Choices, none built: at `consumed`, skip the recompute and rely on the ledger fingerprint; record the classifier's version
in the line and accept a mismatch only when it differs; or read the rules from the named commit.

## Updates
