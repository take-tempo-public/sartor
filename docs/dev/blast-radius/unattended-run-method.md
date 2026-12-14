# Blast radius — unattended-run-method

> **Branch:** `feat/unattended-run-method`
> **Status:** enumeration complete, written before the edit to `scripts/wiki_relevance.py`.

---

## Surface

`scripts/wiki_relevance.py`, the `KNOWN_RELEVANT_TOP_LEVEL` frozenset: one entry added,
`"docs/dev/unattended-runs.md"`. No function changes; `is_wiki_relevant()` already returns
True for that path by its default branch (`scripts/wiki_relevance.py:257-267`), as the branch's
wiki-log entry recorded before this edit.

Why the edit: the gate's retry on this branch (2026-12-14T16:57:24Z, HEAD `1c2225e9`) failed
`tests/test_wiki_relevance_classification.py::test_every_top_level_entry_is_classified` with
`Unclassified top-level entr(y/ies) for wiki-relevance: ['docs/dev/unattended-runs.md']`. The
new reference was added under `docs/dev/` without a classification decision.

---

## Enumeration

Searched with `git grep -l -E "wiki_relevance|KNOWN_RELEVANT_TOP_LEVEL|is_wiki_relevant"` over
`*.py`, `*.yml`, `*.yaml`, `*.toml`, `.githooks/*`, `commands/*`, `agents/*`, `skills/*`. Nine
files. Markdown mentions (handoffs, blast-radius dossiers, the wiki log) are records or prose
and read nothing from the module.

---

## Consumers

- **`scripts/wiki_relevance.py`** (the surface itself). `KNOWN_RELEVANT_TOP_LEVEL` is read by
  nothing inside the module; `is_wiki_relevant()` does not consult it. Decision: add the entry,
  with a comment in the same form as its neighbours.
- **`tests/test_wiki_relevance_classification.py:66,118-124`**: reads `KNOWN_RELEVANT_TOP_LEVEL`
  to check every top-level entry is classified, and that no listed entry is stale. Decision:
  this is the test that went red; the added entry exists, so neither check can fail on it.
- **`scripts/wiki_freshness.py:47`**: imports `is_wiki_relevant` only. Its answer for this path
  is unchanged (True before and after). Decision: no change.
- **`tests/test_hook_witnesses.py:16`**: imports `is_wiki_relevant` only. Unchanged answer.
  Decision: no change.
- **`scripts/enforcement/blast_radius.py:23,168`**: names the module in a docstring and in its
  gated-surface list. Reads no value from it. Decision: no change.
- **`tests/test_blast_radius_classification.py:3`, `tests/test_ci_wait.py:16`,
  `tests/test_consumer_enumeration_gate.py:7`**: docstrings that name the module as a design
  model. Decision: no change.
- **`tests/test_tree_walk_gate.py:49`**: lists the classification test's one directory walk.
  The edit adds no walk. Decision: no change.

**Negative result:** no workflow, hook, command, subagent or skill file names the module.

---

## Deferred

None.
