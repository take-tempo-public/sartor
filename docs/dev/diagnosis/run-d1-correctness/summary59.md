# Run d1-correctness, unit summary59

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.
Item 59; the owner's pick `a1-59`, "Make the box save as a variant". No paid call; no prompt template, schema, golden
cell, rubric or guard changed.

## The item's three questions, answered by running code at `2484ee45`

A throwaway test seeded a role whose legacy column and one reviewed variant both held `VARIANT-TEXT`, then saved
`BOX-TEXT` through the box's own route:

```text
Q1 column: BOX-TEXT | variants: [('VARIANT-TEXT', True, False)]
Q2 context: BOX-TEXT False | VARIANT-TEXT True
Q2 render, chosen {} -> None
Q2 render, chosen {'1': 1} -> VARIANT-TEXT
```

1. **What a box edit did to the variant:** nothing. The two diverged, and nothing on the page said so.
2. **What the pipeline reads:** the variants only. The built context did not hold the box's text, and the rendered
   résumé showed the chosen variant, or no intro when none was chosen. So text typed in the box went nowhere.
3. **Is Alembic 0008 the only writer of the column?** No. Three others in the product write it:
   `create_experience` (the Add experience dialog's Summary) and `update_experience` (the box), both in
   `blueprints/corpus/experiences.py`, and `onboarding/corpus_import.py`, which writes the column and a pending
   variant together. `evals/seed_import.py` copies both. By `git grep` for `summary=` and `.summary =`; the first is
   also run by the red test below.

## Consumers, listed before the edit

By `git grep` for `Experience.summary`, `exp.summary`, `"summary"`, `ExperienceSummaryItem` and
`/api/experiences/`, over the Python, `static/app.js`, the templates and the tests. `blueprints/corpus/experiences.py`
and `static/app.js` are not on the gated-surface list.

| Site | Decision |
|---|---|
| `update_experience` (the box) | writes the variant; the fix |
| `create_experience` (the dialog) | writes the variant too. A widening of the brief: it is the same field, and left alone it would recreate the defect for every role added by hand |
| `_experience_detail_dict`, `_experience_summary_dict` in `blueprints/corpus/_shared.py`, `web_infra/openapi.py` | return the column; no edit, the shape is the same |
| `static/app.js`, `_saveExperienceField` | same request; now also reloads the intro list, so the new intro shows |
| `onboarding/corpus_import.py` | already writes both; no edit |
| `scripts/export_corpus_seed.py`, `evals/seed_import.py` | carry both; no edit |
| Compose picker, recommender, drafting call, `_experience_summary_groups`, `corpus_to_json_resume.py` | read variants; no edit, they now receive the box's text |
| `merge_experience` | does not carry the source role's intros; see "Found, not fixed" |

## What a save does now

`_save_role_summary` in `blueprints/corpus/experiences.py`:

- New words become an active, reviewed variant (`source='manual'`). Words a variant already holds add no copy; if that
  variant was pending or retired and the box's text changed, it becomes usable, because the person has just typed it.
- **No existing variant's text is changed.** An edit in place would have overwritten the only copy of the earlier
  wording, and an earlier application may have chosen that row. The cost: fixing a typo in the box leaves two intros on
  the card, and the older one must be retired by hand, or edited in the list instead.
- **`Experience.summary` still holds the box's last text.** The card fills the box from it, and dropping it would need a
  schema change. It feeds no prompt and no résumé.
- **No text in the column is lost.** Text only the column held, from box edits before today, is kept as a variant when
  the box is next changed or cleared. It lands pending, since the column does not record whether a person or an import
  wrote it. So the park rule (a schema change, or a path that drops stored text) does not apply.
- Clearing the box empties the column and leaves the variants alone.

Not changed: role intros stay opt-in. A saved intro reaches a résumé when "Add role intros" is on in Compose and that
intro is chosen. A role whose box was edited before today gets its variant at the next save of the box; nothing
backfills it.

## Red first, then the fix

`tests/test_role_summary_box_saves_variant.py`, without the change: 8 failed, 4 passed (the four hold what must not
change). The first failure:

```text
E   AssertionError: assert [] == [('Ran the pl... True, False)]
```

With it: 12 passed. The page's reload has a browser test,
`test_summary_box_save_appears_in_the_role_intro_list`; with that one line removed it failed with
`Locator expected to have Value 'Ran the platform group.'`. The whole file then ran 20 times with
reruns off: 20 of 20 passed, 4 tests each.
Seven neighbouring test files: 119 passed. `ruff` and `mypy .` are clean.

## Found, not fixed (for `closeout` to carry)

- **An imported role intro cannot be accepted from the page.** The import stores it pending. The intro list on the
  card has no Pending mark and no Accept, and neither "accept all" route in `blueprints/corpus/curation.py` touches
  intros, so it never reaches Compose or a résumé unless its words are typed into the box or added again. The route
  that could accept it exists (`PUT /api/experience-summaries/<id>`). Read from the code, not run. The text this unit
  keeps from the old column is in the same position.
- **Merging two roles drops the source role's intros and its Summary.** `merge_experience` moves titles and bullets,
  then deletes the source, and its intros go with it by cascade. Read, not run; it was so before this unit.
- **The box and the list can still differ:** editing an intro in the list does not change the box.

## Stops and refusals

None, apart from the item-87 witness pause on the first write, re-run as its message says.

## Not seen

- A real prompt or a paid draft using a box-saved intro.
- The owner's own database: how many roles hold text only in the old column was not counted.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
