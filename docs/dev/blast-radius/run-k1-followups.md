# Blast radius — run-k1-followups

> **Branch:** `chore/run-k1-followups`
> **Status:** `lock255`'s section is complete. A later unit that reaches a gated surface adds its own.

## Surface

**Unit lock255:** `scripts/wiki_relevance.py`, one new name in `KNOWN_RELEVANT_TOP_LEVEL`: `image-constraints.lock`, a new
file in the repo root. No function changes. The file joins `Dockerfile` and `pyproject.toml` in the same set.

The run's plan says no file it names is gated. That is true of the files it names; it did not foresee that a new root file
needs a line here.

---

## Enumeration

On the tree at `dd80e6b6` plus this unit's staged files, 2026-12-25, `git grep -l <name>` over the whole tree:

| Name | Files | What is left without records (handoffs, dossiers, ledger, items, changelogs, the wiki's log) |
|---|---|---|
| `wiki_relevance` | 255 | 22, of which three import it |
| `is_wiki_relevant` | 191 | 6 |
| `filter_relevant` | 10 | 2: the module and its test |
| `KNOWN_RELEVANT_TOP_LEVEL` | 21 | 2: the module and its test |

---

## Consumers

| # | Site | Decision | Rationale |
|---|---|---|---|
| 1 | `scripts/wiki_relevance.py`, `KNOWN_RELEVANT_TOP_LEVEL` | **update** | one name added |
| 2 | `scripts/wiki_relevance.py`, `is_wiki_relevant()` | no change | it never reads this set; an unlisted root file is already relevant by default, so no answer changes |
| 3 | `tests/test_wiki_relevance_classification.py` | no change | the only reader of the set: it fails while the new file is unlisted, and fails again if the file goes and the name stays |
| 4 | `scripts/wiki_freshness.py:67` | no change | calls `is_wiki_relevant()` only (row 2) |
| 5 | `tests/test_hook_witnesses.py:16` | no change | calls `is_wiki_relevant()` only (row 2) |
| 6 | `docs/dev/maintainer-lane.md`, `docs/dev/AGENT_HANDOFF_TEMPLATE.md` and the other pages that name the module | no change | they name the function or the file, never the list |

**Not gated, listed because the signature changed:** `tests/image_check.py`'s `probe_failures()` takes the pinned versions as a
second argument. Its callers are `check_contents()` in the same file and `tests/test_image_check.py`; both are updated.
CI's image job runs the module by its command line, which is the same.

---

## Deferred

Nothing deferred.

---

## Verification

`tests/test_wiki_relevance_classification.py` compares the set with the files in the tree in both directions, so a missing or a
stale name fails it.

**The order was wrong the first time.** The line was first added by a script run in the shell, which the edit guard cannot
see. The commit hook refused it. The edit was reverted, this page was written, and the line was added again with the Edit tool.
