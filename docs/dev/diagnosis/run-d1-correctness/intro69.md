# Run d1-correctness, unit intro69

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.
Item 69. No paid call; no prompt template, schema, golden cell, rubric or guard changed.

## The evidence, re-checked at `5c5507aa`

Still true. `_active_intros_by_experience` in `blueprints/applications.py` filters on the candidate, the role's
`is_active` and the intro's `is_active`, and not on `is_pending_review`.

## Consumers, listed before the edit

By `git grep` for `_active_intros_by_experience`, `existing_intros`, `experience_summary_targets` and
`draft-experience-summaries`. `blueprints/applications.py` is not on the gated-surface list.

| Reader | What it does with the list | Decision |
|---|---|---|
| `blueprints/applications.py`, `draft_application_experience_summaries` | the route; passes it to the target builder | narrows; the fix |
| `blueprints/applications.py`, `_build_experience_summary_targets` | sets `existing_intros`; skips a role with no bullets and no intro | no edit; a role whose only material is an unreviewed intro is no longer drafted for, which is right |
| `analyzer.py`, `_experience_summary_targets_block` | prints `<existing_intros>` | no edit; the block is printed empty, as for a role with no intro |
| `evals/corpus_drafting_probe.py` | calls the same helper, to send what the route sends | no edit; follows the route |

Not fed by it: the Compose picker, the composition save, the rendered résumé and the keep route's own duplicate check
each run their own query.

## A pending intro of this application is excluded too

The code does have a per-application record, `composition_overrides.accepted_experience_summary_ids`, so the two cases
could be told apart. Every pending row is excluded all the same:

- The prompt calls these intros "the candidate has already written", and lets a draft cite one as evidence. A kept
  draft nobody has reviewed is the model's own text, so sending it back would let a draft stand on an earlier draft.
- The grounding source union already leaves out every pending intro, this application's included
  (`_experience_summary_groups` in `db/build_context.py`). A draft resting on one would cite text the grounding check
  does not have.

The kept intro still shows in the picker and renders for this application. Those read the record above and are unchanged.
The cost: when a person keeps a draft and then asks for new ones, the model does not see the kept line, so it may write
something close to it.

## Red first, then the fix

`tests/test_draft_experience_summaries.py::TestDraftExperienceSummariesRoute::test_a_pending_intro_is_not_sent_as_an_existing_intro`
seeds a reviewed intro, a pending one kept by another application, and a pending one this application kept, then reads
what the route hands the drafting call. Without the fix:

```text
E   AssertionError: assert {1: ['Ran the...'Kept here.']} == {1: ['Ran the...oup.'], 2: []}
E     {1: ['Ran the platform group.', 'Kept elsewhere.']} != {1: ['Ran the platform group.']}
E     {2: ['Kept here.']} != {2: []}
```

The query now also requires `is_pending_review == 0`. After it, the seven test files around the drafting, recommend,
composition, context and render code: 262 passed. Item 69 is closed, citing the test.

## Found, not fixed (for `closeout` to carry)

- **`/recommend-experience-summaries` has the same gap.** Its query (`blueprints/applications.py`) stages each active
  role's intros on `is_active` only, so another application's unreviewed intro is sent to the selector, which can
  recommend it. The picker and the composition save refuse it, so it does not render; the harm is a recommendation the
  person cannot see or use. Read from the code, not run. D5 in `docs/dev/blast-radius/role-summary-drafting.md` named
  this site; A3's later fix covered the picker, the save, the render and the grounding union, not this one. The brief
  gives this unit the drafting helper only.

## Stops and refusals

None.

## Not seen

- A real prompt sent with these targets (no paid call). The test reads what the drafting call is given.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
