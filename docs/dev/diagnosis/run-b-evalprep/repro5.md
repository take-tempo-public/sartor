# Run b-evalprep, unit repro5

Branch `chore/run-b-evalprep`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`. The work is item 5's
reproduction. **It still fails, in two separate ways. Nothing was fixed**: no production code, prompt, `PROMPT_VERSION`
or golden cell changed, and no paid call was made.

## Observed

A throwaway browser probe drove the real Annotate tab and routes, with the scorer replaced by a stub that returns
0.9 (NLI) and 0.8 (MiniCheck) for every bullet. After each step it read the files and the HTTP answers.

| Order | `annotations.json` scores at the end | Result |
|---|---|---|
| fill, Save, Score | present | **locked**: `POST …/score 200`, then `GET fixture/alice/alice-bootstrap 404`; editor closed |
| fill, Score, Save, Collate | **null** | Collate's own Save answers 404 |
| Score, fill, Save, Collate | present | works |
| fill, Save, Collate (never scored) | null, as expected | works |
| no fingerprint in the file: re-open, Score, Save, Collate | present | works |
| no fingerprint in the file: re-open, **edit**, Score, Save, Collate | **null** | Score put 0.9 and 0.8 in the file; the Save erased them |

"No fingerprint" is a file from before 2026-08-01, made here by deleting the key. The last two rows differ only in the edit.

### Fault 1: Save, then Score, locks the fixture

1. The page's document carries `bootstrap_fingerprint`, a hash of the whole bootstrap file (`evals/annotation.py:448`).
2. Scoring rewrites that same bootstrap file with the scores in it (`blueprints/diagnostics.py`, `annotation_score_grounding`).
3. `_resolve_bootstrap_pin` finds the hash changed and returns no path, so load answers 404 "No bootstrap.json for this
   fixture". The wording is wrong: the file is there.

The scores and verdicts are still on disk, but load refuses the fixture, and Save and Score go through the same resolver.
The existing test missed it because it builds its document without a fingerprint.

### Fault 2: a restored draft saves null scores

`loadFixture` (`dashboard/templates/dashboard.html`) runs again after scoring. If the browser holds an unsaved draft with
the same number of bullets and skills, it replaces the scored document with the draft, which was taken before scoring. The page says
"Restored an unsaved draft". The next Save writes the nulls, and the route accepts them.

## The pinned tests

Both are strict xfails that must turn green, and lose their markers, in the fix:

- `tests/test_annotation_routes.py`, `test_fixture_still_loads_after_save_then_score`
- `tests/ux/regression/test_20261226_grounding_score_persistence.py`

Checked both ways: `7 passed, 2 xfailed` as committed; with `--runxfail` they fail at the invariant,
`assert 404 == 200` and `assert [None, None] == [0.9, 0.9]`.

## Proposed fix (not made)

- **Fault 1:** in the score route, when the annotation's fingerprint matched before the rewrite, store the new one with
  the scores. The guard from item 13 keeps its full strength. Also have load, Save and Score report a stale pin as
  collate does (409), not as a missing file.
- **Fault 2:** in `annotation_save`, fill the score fields from the pinned bootstrap instead of trusting the browser. That
  covers a draft and a second open tab alike. The restored draft also carries the old fingerprint, so the route must keep
  the current one, or the fixture locks as in fault 1. The two faults are best fixed together.

**Until then:** score a fixture before filling in any verdict. That order works.

## Not seen

- **What happened to `robert-bootstrap`.** It is not in this clone. Both the draft code (`3848f792`, 2026-07-11) and the
  fingerprint (`85362595`, 2026-08-01) are newer than the first sighting (2026-07-09), so neither explains that one.
- The real scoring models were not run; a stub stood in. The faults are in what happens after scoring.
- A second open tab was not driven; that it would also save nulls is inferred from the route.
- `patch_grounding_scores_by_text`, the eval runner's own write-back, was read and not driven.

## Stops and refusals

- None in this unit. The files were written through the shell, so the item-87 pause was not met.
- The probe was deleted. Free memory at the fast gate's start and its result are in the unit's card.
