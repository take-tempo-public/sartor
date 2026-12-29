# Run f1-followups, unit review259

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Item 259: points 3 and 4 fixed; point 2 reproduced and proposed, not built. No paid call.

## Consumers, listed before the edit

By `git grep` over the Python, `static/app.js`, the templates, the docs and the tests. None of the three files to
edit is on the gated-surface list.

| Site | Decision |
|---|---|
| `recommend_application_experience_summaries` (`blueprints/applications.py`) | the point 3 fix |
| `_fireRecommendExperienceSummaries` (`static/app.js`) | the route's one caller; same request and answer, no edit |
| The composition route, which reads the stored recommendation | already leaves out an intro it does not offer; no edit |
| `analyzer.recommend_experience_summaries` | gets fewer rows of the same shape; no prompt text changed |
| `_active_intros_by_experience`, `_experience_summary_groups` | already reviewed-only; no edit |
| `_skill_row` (`scripts/export_corpus_seed.py`) and the skill loop in `evals/seed_import.py` | the point 4 fix |
| `blueprints/diagnostics.py`, `evals/annotation.py`, `evals/bootstrap.py`, `evals/runner.py`, `evals/corpus_drafting_probe.py` | carry or load a whole seed; by grep, none reads a skill's keys; no edit |
| `render_seed` (`evals/golden_set.py`) | writes skills with neither key, which is what the export still writes for an accepted one; no edit |
| Committed seeds | counted: 1156 skills carry neither key, 2 carry the defaults (`true`, `false`); no meaning changes, no edit |
| `build_context_set_from_db` | already filters both flags (item 240); no edit |
| `merge_experience` | **not edited** (the owner's pick) |

## Observed, at `7922bad1`, before any change

- **Point 3 holds.** The route staged every active intro, so one kept, unreviewed, for another application reached the
  selector, while Compose's own list for this application left it out:

  ```text
  E   AssertionError: assert ['Growth-buil... role intro.'] == ['Growth-buil... role intro.']
  E     At index 1 diff: 'Kept elsewhere.' != 'Kept here.'
  ```

- **Point 4 holds.** A pending and a retired skill came back from an export and import as accepted:

  ```text
  E     {'Retired': (1, 0)} != {'Retired': (0, 0)}
  E     {'Pending': (1, 0)} != {'Pending': (1, 1)}
  ```

- **Point 2 holds.** After a merge the kept role has neither the other role's intros nor its Summary:

  ```text
  E   AssertionError: assert 'Reviewed intro.' in {''}
  E   AssertionError: assert 'Pending intro.' in {''}
  E   AssertionError: assert 'Summary text.' in {''}
  ```

## What changed

- **Point 3, the rule:** an intro is staged when it is active and either reviewed or kept for this application. That is
  what Compose's picker offers, and the test compares the two lists rather than restating the rule. No added query.
- **Point 4:** the export writes `is_active: false` or `is_pending_review: true` on a skill only when that is its state,
  and the import reads both, absent meaning accepted. The seed version stays 1. `source` is left alone, as the brief
  says. The park rule did not apply: `tests/test_golden_set.py` passed unedited (269) and no committed seed changed.
- **Point 2:** no change to `merge_experience`. One test, three cases, in `tests/test_corpus_merge_and_retire.py`, a
  strict expected failure. Whoever builds the proposal removes the marker.

## Proposal for the owner: what a role merge would keep (point 2)

Today "Merge into one" deletes the other role's intros and Summary, and the question it asks first does not say so.
There is no undo. Proposed:

1. **Every intro of the merged-in role moves to the role you keep,** after the ones already there. Each keeps its label,
   its tags and its state: accepted stays accepted, waiting stays waiting, retired stays retired.
2. **The same words are not kept twice,** compared as bullets are. If either copy was accepted, the one left is accepted.
3. **The role you keep keeps its own Summary.** If it has none, it takes the other role's. If both have one, the other
   role's text is kept as an intro waiting for review, unless an intro already holds those words.
4. **The question says so:** "The extra title becomes an alternate, the bullets and intros combine (duplicates dropped),
   and the corpus dates and Summary are kept."

- **Gain:** a merge loses no words. **Cost:** the kept role can show more intros to tidy, some of them pending.
- **Recommended: all four.** The smaller choice is point 4 alone, worded to say that the intros and Summary are deleted.
- **Not covered either way, by reading:** a merge is refused only when a generated run used the role. An application
  still being composed remembers its picks by role, so its picked intro is lost with the merged-in role.

## Checked

Beside `test_golden_set.py`: `test_seed_import.py` and `test_export_corpus_seed.py` 42 passed;
`test_recommend_experience_summaries.py`, `test_corpus_merge_and_retire.py`, `test_experience_summary_composition.py`,
`test_xfail_controls_gate.py`, `test_call_kind_route_telemetry.py` 55 passed, 3 xfailed; `test_annotation.py` 60,
`test_annotation_routes.py` 75, `test_education_review_state.py` 12 passed. `ruff` and `mypy .` clean. No page code
changed, so no browser test was run.

## Stops and refusals

Each was a way through named in the message, or a command that was not needed:

- `verify-binary-on-path`: `free` is not on this machine's `PATH`; the command was dropped.
- `block-long-bash-command`: a long heredoc; the scripts were written with the Write tool instead, as it says.
- The item-87 witness paused the first Write; the same call was run again.

## Not seen

- A real recommendation call; the model was stubbed.
- An export of a real corpus. A seed exported before this commit still reads a pending or retired skill as accepted:
  export it again before run C uses it.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
