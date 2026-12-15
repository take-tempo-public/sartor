# Blast radius — handoff-ledger-shrink

> **Branch:** `chore/handoff-ledger-shrink`
> **Status:** enumeration complete before the first edit to a gated surface (2026-12-15).

---

## Surface

- `docs/dev/AGENT_HANDOFF_TEMPLATE.md`, the `## Carried-forward observations (...)` heading and
  its guidance comment. The heading text changes, and the section body gains a machine-read
  `<!-- max-lines: 150 -->` marker. No `<!-- verbatim -->` section changes.
- `scripts/verify_doc_template.py`, `validate()`, which gains a line-limit check driven by that
  marker. It is not a gated surface itself; it is listed because the template is gated only for
  its sake.
- Charter W-1.4 (`docs/governance/charter.md:441-459`), the rule the template mirrors. It is not
  gated by path.

## Enumeration

Run on `main` at `0b449e16`. Handoffs, ledger shards, `CHANGELOG.md` and the wiki log are
excluded as records:

```
git grep -n -i -e 'W-1\.4'                        -> charter (4), SCHEMA.md (4), unattended-runs.md:277,
                                                     item 0225 (2), enforcement.md:133-134,
                                                     compliance-log.md (2), the proposal doc (6)
git grep -n -i -e 'carry-forward discipline'      -> AGENT_HANDOFF_TEMPLATE.md:130, RELEASE_CHECKLIST.md:508,
                                                     maintainer-lane.md:66, charter.md:441
git grep -n -i -e 'still-open subset'             -> template :125 :127, maintainer-lane.md:66, charter.md:444, proposal
git grep -n -i -e 'still-open ledger'             -> maintainer-lane.md:66
git grep -n -i -e 'Carried-forward observations'  -> template :125, maintainer-lane.md:66, item 0082:38 (historical)
git grep -n -i -e 'cumulative open ledger'        -> template :125 only
git grep -n -i -e 'carried-forward' -e 'carry-forward' -e 'max-lines' -- scripts tests docs/wiki/pages .github evals
                                                  -> no code parses the carried heading; 'max-lines' 0 hits;
                                                     docs/wiki/pages/governance-extraction.md:118 names the
                                                     "cumulative carry-forward" rule
git grep -ln verify_doc_template -- scripts tests -> verify_doc_template.py; tests/test_verify_doc_template.py,
                                                     test_close_out_copies_in_step.py, test_c12_disclosure_gate.py,
                                                     test_tree_walk_gate.py, test_handoff_pointer.py; comments only in
                                                     claude_context_hook.py:228, ledger_spool.py:25, plan_gate.py:280,
                                                     work_items.py:28; wiki_relevance.py:152 (path list)
```

## Consumers

| # | Site | Decision | Rationale |
|---|---|---|---|
| 1 | `docs/dev/AGENT_HANDOFF_TEMPLATE.md:125-141` | update | The heading and guidance follow amended W-1.4; the `max-lines` marker is the check's input. |
| 2 | `scripts/verify_doc_template.py` `validate()` | update | Adds the limit check. It reads the limit from the template text it is given, so on `consumed` the limit is the one in force at the doc's stamp commit. |
| 3 | Every handoff already written (213 files under `docs/dev/handoffs/`) | no change | `consumed` validates against the template at each handoff's own commit (`template_at_stamp_commit`). That template has the old heading and no marker, so the renamed heading and the limit do not reach them. A test pins this. |
| 4 | `docs/governance/charter.md:441-459` (W-1.4) | update | The rule itself. The lighter W-clause amendment rule applies: one `[src: …]` rationale line. |
| 5 | `docs/dev/maintainer-lane.md:66` | update | It restates "renders the FULL still-open ledger"; it must say the new three parts. |
| 6 | `docs/governance/enforcement.md:134` | update | It says W-1.4 "is a written rule, not a gate"; the size part is now a gate. The rest stays unenforced, and the edit says so. |
| 7 | `docs/dev/work/SCHEMA.md:153-183` | no change | It cites W-1.4 for the ~8–10 ceiling and the RELEASE_CHECKLIST relocation, and both are kept. |
| 8 | `docs/dev/RELEASE_CHECKLIST.md:508` | no change | It cites W-1 for "one authoritative home"; the amendment keeps that. |
| 9 | `docs/dev/unattended-runs.md:277` | update | It calls the change "a draft"; it is now adopted. |
| 10 | `docs/dev/diagnosis/handoff-ledger-shrink-proposal.md` | update | Header marked adopted, with the owner's answers. |
| 11 | `docs/dev/work/items/0225-long-runs-fresh-context-per-unit.md:77` | update | A dated entry: A1 and A2 are built here; A3 (migrating the frozen declared-not-filed lines) is owed. |
| 12 | `docs/wiki/pages/governance-extraction.md:118` | decide in the wiki pass | It names the "cumulative carry-forward" rule; the scoped wiki pass checks the sentence. |
| 13 | `tests/test_verify_doc_template.py` | update | New tests for the limit, red first. `TestRealTemplate` reads the real template, so the renamed heading is checked there. |
| 14 | `tests/test_close_out_copies_in_step.py` | no change | It compares only the close-out section's commands; that section is untouched. |
| 15 | `test_c12_disclosure_gate.py`, `test_tree_walk_gate.py`, `test_handoff_pointer.py` | no change | They name the script as a path or run it on fixtures, without the carried heading. The gate runs them. |
| 16 | Comment-only mentions (`claude_context_hook.py:228`, `ledger_spool.py:25`, `plan_gate.py:280`, `work_items.py:28`) | no change | Each refers to ledger or fingerprint behaviour, which is unchanged. |
| 17 | `scripts/wiki_relevance.py:152` | no change | It lists the script as wiki-relevant, which is why the wiki pass runs. |
| 18 | `docs/governance/compliance-log.md:80,196`, item `0082:38`, `CHANGELOG.md` history | no change | Dated records; they are not rewritten. |
| 20 | `docs/dev/maintainer-lane.md:65` (found by the rewrite review, after the first edit) | update | It still named `RELEASE_CHECKLIST.md`'s ledger as the home a "track this" note is filed into; the board has been the home since 2026-07-28, and the new carried section has no "everything open" part. |
| 21 | `docs/dev/handoff-integrity-design.md:132-133` (found by the review) | no change | A dated comparison of Sartor's tooling with spolia's at the time it was written; not a rule anyone follows. |
| 22 | `docs/dev/prov/SPEC.md:207` (found by the review) | no change | It tells a session with no branch to name a stray ledger file in the carry-forward ledger. That is a provenance rule this branch does not change, and the file is its own gated schema. |
| 23 | `scripts/verify_doc_template.py` `parse_headings` (`~~~` fences) | update | The review showed a `##` inside a `~~~` fence ended the count. It now skips `~~~` fences too, which every structural check also uses. Over the 198 stamped handoffs, `main`'s checker and the new one fail the same 6 with identical error text. |
| 19 | Memory note `feedback-cumulative-open-ledger` (outside the repo) | update at close-out | It states the old rule; a stale memory note misleads the next session. |

## Deferred

- **Migrating the 398 "declared, not filed" bullets** of `run-queue-loop.md` to items is unit A3,
  by the owner's answer "Rule + owner list now (Recommended)". The new handoff freezes them by
  commit, line range and content hash.

## Verification

- A consumed handoff stamped before the marker, at more than 1,000 carried lines, still passes
  (test). The real `run-queue-loop.md` consumes after the change (run by hand).
- `TestRealTemplate` and the gate's doc lints run on the edited template.
- An adversarial reviewer reads the charter, template and check diff against this table.
