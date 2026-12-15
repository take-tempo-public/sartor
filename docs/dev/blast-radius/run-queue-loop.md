# Blast radius — run-queue-loop

> **Branch:** `feat/run-queue-loop`
> **Status:** enumeration complete, written before the edit to `scripts/wiki_relevance.py`.

---

## Surface

`scripts/wiki_relevance.py`, the `KNOWN_RELEVANT_TOP_LEVEL` frozenset: one entry added,
`"docs/dev/run-unit-orientation.md"` (the fixed orientation each unit of a long run reads). No
function changes. `is_wiki_relevant()` already returns True for that path by its default branch,
checked on this branch before the edit:
`python -c "from scripts.wiki_relevance import is_wiki_relevant as f; print(f('docs/dev/run-unit-orientation.md'), f('scripts/run_queue.py'), f('scripts/run_loop.py'), f('docs/dev/diagnosis/run-x.md'), f('docs/dev/diagnosis/run-x.queue.json'))"`
printed `True False False False False`.

So the two new scripts need no entry (`scripts/` is a mixed prefix; neither is cited by a wiki
page), and the run logs and queue snapshots go under `docs/dev/diagnosis/`, which is already an
irrelevant prefix and a record prefix (`scripts/doc_registry.py` `RECORD_PREFIXES`). A new
`docs/dev/runs/` directory, as the plan first named, was not made: it would have needed new rules
in both classifiers for one live file among many records.

---

## Enumeration

`git grep -l -E "wiki_relevance|KNOWN_RELEVANT_TOP_LEVEL|is_wiki_relevant" -- '*.py' '*.yml' '*.yaml' '*.toml' '.githooks/*' 'commands/*' 'agents/*' 'skills/*'`:
9 files, the same nine `docs/dev/blast-radius/run-picks-2026-12-14.md` found.

---

## Consumers

- **`scripts/wiki_relevance.py`** (the surface). Decision: add the entry, commented like its
  neighbours.
- **`scripts/wiki_freshness.py`**: calls `is_wiki_relevant()`. No change: the answer for this
  path is unchanged (True before and after).
- **`scripts/enforcement/blast_radius.py`**: lists the module as gated. No change.
- **`tests/test_wiki_relevance_classification.py`**: asserts every top-level entry is
  classified; it is the test this entry satisfies. No change.
- **`tests/test_blast_radius_classification.py`, `tests/test_consumer_enumeration_gate.py`,
  `tests/test_hook_witnesses.py`, `tests/test_tree_walk_gate.py`, `tests/test_ci_wait.py`**:
  name the module or its symbols for their own reasons; none reads the set's contents for this
  path. No change.

---

## Deferred

None.
