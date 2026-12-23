# Blast radius — chore-run-a3-commit-gate

> **Branch:** `chore/run-a3-commit-gate`
> **Status:** one dossier for the whole run. Each unit adds its own gated surface below before editing it. Unit
> `cites178`: enumeration complete.

---

## Surface

- **`docs/wiki/SCHEMA.md`** (unit `cites178`), §"Page conventions", the "Grounding for code claims" bullet only. It
  says a bare line cite is "ratcheted (existing ones are listed per page and may only go down)". The unit empties
  that list, so the bullet has to say a bare line cite fails. No other rule in the file changes.

---

## Enumeration

Run at `0268055b`, over the whole tree:

- `git grep -lE "wiki/SCHEMA\.md|SCHEMA\.md"`: the readers of the file. Most only name it as the wiki's rulebook.
- `git grep -nE "path:line|line cite|line number" -- docs/wiki ':!docs/wiki/log.md' agents commands skills llms.txt docs/dev/doc-style-guide.md docs/dev/documentation-architecture.md docs/dev/tooling.md`:
  every restatement of the cite rule.
- `git grep -nE "wiki_cites|ALLOWED_LINE_CITES"`: every user of the check. Outside `scripts/wiki_cites.py` and its
  test, `ALLOWED_LINE_CITES` appears in live instructions only at `commands/wiki-self-update.md:83`; the other hits
  are records (`docs/wiki/log.md`, items 166 and 178).
- `git grep -nE "check_page|check_tree|ratchet\("`: `scripts/wiki_cites.py` and `tests/test_wiki_cites.py` only.
- `git grep -n "wiki/SCHEMA" -- '*.py' '*.yml' '*.mjs' '*.json'`: eight hits. None parses the bullet: `blueprints/assistant.py`,
  `wiki_reminder_hook.py` and `wiki_freshness.py` name the file in comments, `blast_radius.py` gates it, and the
  tests use its path.

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `docs/wiki/SCHEMA.md:68-74` | update | The rule itself: cite a symbol or heading; a bare line cite fails, with no allowance. |
| 2 | `scripts/wiki_cites.py` | update | The mechanism: `ALLOWED_LINE_CITES` and `ratchet` go; each line cite is an E1 violation at its own line. |
| 3 | `tests/test_wiki_cites.py` | update | The ratchet's tests become the no-allowance tests, red first. Class names stay: item 166's `verified_by` names them. |
| 4 | `commands/wiki-self-update.md:80-90` | update | Describes E1 as "a ratchet in `ALLOWED_LINE_CITES`". |
| 5 | `agents/wiki-scribe.md:49-51` | update | Tells the writer to "prefer" a symbol; a line cite would now fail the gate. |
| 6 | `commands/wiki-ingest.md:37-38` | update | Same wording, same reason. |
| 7 | `agents/wiki-grounding-auditor.md:77` | no change | Already calls a bare line number a finding in itself. |
| 8 | `commands/wiki-audit.md:22-32`, `commands/wiki-lint.md:29,41`, `commands/wiki-query.md:24,35` | no change | Use `path:line` as the name of the cite form, and give no permission a page writer acts on; `wiki-query` files a page "per the SCHEMA". |
| 9 | `docs/wiki/index.md:40`, `docs/wiki/pages/docs-information-architecture.md:30`, `docs/wiki/pages/llm-wiki-design.md:24`, `docs/dev/documentation-architecture.md:40,103` | no change | Same: the name of the form, in a description. |
| 10 | The five pages with line cites (`diagnostics-console`, `document-rendering`, `education-degree-field-rendering`, `governance-extraction`, `route-surface`) | update | Every line cite becomes a symbol or heading cite. |
| 11 | `scripts/enforcement/blast_radius.py:110`, `scripts/wiki_relevance.py`, `scripts/wiki_freshness.py`, `blueprints/assistant.py` | no change | Name the path or the audience rules, not the cite rule. |

---

## Deferred

- `docs/wiki/log.md` and items 166 and 178 keep their old wording about the ratchet: they are records.

---

## Verification

- `tests/test_wiki_cites.py::TestTheRealTree` runs the check over every shipped page, so a line cite left on any page
  fails the gate and names the page and line.
- `git grep ALLOWED_LINE_CITES` after the change must hit records only.
