# Run d1-correctness, unit skills240

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.
Item 240. No paid call; no prompt template, schema, golden cell, rubric or guard changed.

## The evidence, re-checked at `4b84ef18`

Still true. The `Skill` query in `db/build_context.py` (`build_context_set_from_db`) filters on the candidate only; the
experiences query above it and the education query below it filter on their lifecycle columns.

## Consumers, listed before the edit

By grep for `Skill` queries, `["skills"]` / `get("skills"`, `skill_items`, `existing_skill_names`,
`build_context_set_from_db(` and `assemble_source_union`. The changed list has two outputs: `candidate.skills`, and the
Skills section of `resume.text`.

| Reader | What it reads | Decision |
|---|---|---|
| `analyzer.py` `<candidate_profile>`, `Skills:` line | `candidate.skills` | narrows; the fix |
| `analyzer.py` `clarify`, "self-listed skills" | `candidate.skills` | narrows; the fix |
| every prompt that prints the résumé block | `resume.text` | narrows; the fix |
| `deterministic_analysis` (`resume_keywords`, `keyword_overlap`) | `resume.text` | narrows; an unaccepted skill no longer counts as a JD match |
| `hardening.assemble_source_union` | `resume.text` | narrows; right, see below |
| `blueprints/generation.py` `_apply_recommended_skills` | replaces `candidate.skills` from its own query | no edit; already accepted rows only |
| callers: `blueprints/analysis.py` (two), `blueprints/diagnostics.py`, `evals/bootstrap.py`, `evals/corpus_drafting_probe.py`, `evals/runner.py`, `scripts/smoke_phase_b1.py` | the whole context | no edit; the shape is the same |

Other `Skill` queries, not fed by this one: Compose's list, `recommend-skills` and the rendered résumé
(`corpus_to_json_resume.py`) already take `is_active=1, is_pending_review=0`. The Skills tab
(`blueprints/corpus/skills.py`) hides both states unless the request asks for them. The same two conditions are used here.

**The grounding source union narrows, and that is right.** `assemble_source_union` reads `resume.text`, whose Skills
section comes from this query. A skill the person rejected or has not reviewed is not their confirmed material, so a
draft that claims it should be flagged. The per-role intros in the same union already follow this rule
(`_experience_summary_groups`).

## Red first, then the fix

`tests/test_build_context_db.py::TestBuildContextSetFromDb::test_only_accepted_skills_reach_the_context` seeds an
accepted, a pending and a retired skill, builds the context, and searches all of it and the source union. Without the fix:

```text
E   AssertionError: assert ['Acceptedski...Retiredskill'] == ['Acceptedskill']
E     Left contains 2 more items, first extra item: 'Pendingskill'
```

The query now also requires `is_active == 1` and `is_pending_review == 0`. After it, the eight test files around the
context builder, the seeds and the application routes: 518 passed. Item 240 is closed, citing the test.

## Found, not fixed (for `closeout` to carry)

- **A corpus seed loses a skill's review state.** `scripts/export_corpus_seed.py` exports every `Skill` row, and
  `_skill_row` writes neither `is_active` nor `is_pending_review`; `evals/seed_import.py` then creates each one with the
  defaults, accepted and active. So in an eval run on an exported seed, a pending or retired skill still reaches the
  prompt. Read from the code, not run. It is eval tooling, not the app's own path, and changing it was not in this unit.
- `suggest-skills` still sends every skill name, in any state, as `<existing_skills>`. That is deliberate: it is the list
  of names not to propose again, not a claim about the person.

## What the change means for a user

- The context is built when a job is analyzed. A context saved before this fix keeps the skills it was built with.
- A skill accepted after the analysis is not in that context's résumé text or its source union. Compose and the rendered
  résumé read the database, so they show it. Skills suggested after the analysis already behaved this way.

## Stops and refusals

- `block-doubled-backslash` refused one shell script before it ran. Its message names the way through (Write and Edit),
  which was used.
- The item-87 witness paused the first Write; the same call was run again.

## Not seen

- A real prompt sent with this context (no paid call). The test reads the context the prompts are built from.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
