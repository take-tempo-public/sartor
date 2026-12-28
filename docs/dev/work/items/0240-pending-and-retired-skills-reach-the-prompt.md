```toml
schema = 1
id = 240
kind = "item"
title = "Pending and retired skills still reach the prompt"
status = "closed"
decision_owner = "user"
branches = ["chore/run-loop-2026-12-19", "chore/run-d1-correctness"]
refs = [
  "db/build_context.py:104-109",
  "db/models.py:559-560",
  "docs/dev/handoffs/run-loop-2026-12-18.md",
  "docs/dev/work/items/0105-education-not-imported-from-corpus.md",
  "docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md",
]
summary = "build_context's Skill query had no lifecycle filter, so unaccepted and retired skills reached the LLM. Fixed."
resolution = "The query takes active, reviewed skills only, the same rule as Compose and the rendered résumé."
verified_by = [
  "tests/test_build_context_db.py::TestBuildContextSetFromDb::test_only_accepted_skills_reach_the_context",
]
```

Filed on 2026-12-20 on `chore/run-loop-2026-12-19` (unattended run `loop-2026-12-19`, unit `file`), by the owner's
pick `a1-b-file` "File them in run A", quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md` (line
245). The line is `docs/dev/handoffs/run-loop-2026-12-18.md` part 1 line 26, quoted: "**Pending and retired skills
still reach the prompt** (`db/build_context.py`, the `Skill` query): file it, fix it, or accept it. No item. `cf8dcd44`
[253]". Item 105's "Not done" says the same and that it is not item 105's.

`blocked`, not `watching`: a user can hit it (a skill they rejected, or one an import left for review, is offered to
the model as theirs), and the board is at its ceiling, so it is not started here.

## Seen (2026-12-20, read at `ddb7e65a`)

- `db/build_context.py:104-109`: `select(Skill).where(Skill.candidate_id == candidate.id).order_by(Skill.name)`, no
  lifecycle filter.
- Beside it, the experiences query filters `Experience.is_active == 1` (`:100`), and item 105's education query takes
  accepted rows only (`:120-122`, "A row an import left for review, and a retired row ... reach no prompt").
- `Skill` carries both lifecycle columns: `is_active` and `is_pending_review` (`db/models.py:559-560`).

Not run: a test that seeds a pending and a retired skill and reads the built context. That test, red, is the first
step of the fix.

## Where it goes

Run D1, "Product correctness": "pending and retired skills in the prompt" (the program doc, "The program as revised,
2026-12-18 (current)"). The owner's pick `a1-skills` reads "File and fix in run D"; the program doc does not print
that card's question, so that it is this line's card is inferred from its id and its pick, not read. A change to what reaches the prompt
widens or narrows the grounding source union; check `hardening.assemble_source_union` and the Skills tab's own
filter when fixing (consumers first, C-10).

## Updates

### 2026-12-20 -- filed on `chore/run-loop-2026-12-19` (unit `file`)

### 2026-12-27 -- closed by run `d1-correctness`, unit `skills240`

The owner's pick `a1-skills`: "File and fix in run D". The new test failed before the filter (the pending and the retired
skill were both in the context) and passes with it. The grounding source union narrows with the résumé text, which is
right: an unreviewed skill is not the person's confirmed material. Consumers, evidence and what is not covered:
`docs/dev/diagnosis/run-d1-correctness/skills240.md`.
