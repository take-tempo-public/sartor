# Run item5-fix, unit fix5

Branch `chore/run-item5-fix`. The run's brief is `docs/dev/diagnosis/run-item5-fix.md`. The work is item 5's fix. No
paid call; no prompt, golden cell, rubric or guard changed.

## Consumers, listed before the first edit

Searched by route path, function name, answer key and error text, over `*.py`, `*.html`, `*.js` and `*.md`.

| What | Who reads it | Decision |
|---|---|---|
| `_resolve_bootstrap_pin` | collate, `_resolve_bootstrap_path` | rule unchanged; load, Save, Score and the list now call it directly |
| `_resolve_bootstrap_path` | load, Save, Score, `_load_bootstrap_doc`; `TestBootstrapPinIntegrity` | kept: that test pins item 13's guard through it |
| `GET …/fixtures` | `loadFixtures` in `dashboard.html`; `TestFixturesList` | left a stale fixture out, so the page could never show the reason; see "Widened" |
| `GET …/fixture/<u>/<slug>` | `loadFixture` in `dashboard.html`; route and browser tests | 404 to 409 for a stale pin; the page read only `error`, now `detail` too |
| `POST …/fixture/<u>/<slug>` | `save` in `dashboard.html`, which Collate calls first | the page already shows `detail`; the answer's keys are unchanged |
| `POST …/score` | `scoreGrounding`, through `sartorEval.stream` | already shows `error` and `detail` for any non-200 |
| `POST …/collate` | `collate` in `dashboard.html` | unchanged |
| `_patch_annotation_scores` | the Score route only | gains the fingerprints |
| scores in `annotations.json` | the brief in `evals/annotation.py`; `evals/runner.py` writes them through `patch_grounding_scores_by_text` | the runner's scores are not in the bootstrap, so Save must not erase them |
| `bootstrap_fingerprint` | the resolver, `build_annotation_template`, `evals/README.md` | README's description updated |

None is on the gated-surface list.

## What changed

- **Fault 1.** The Score route stores the bootstrap's new fingerprint with the scores, only when the annotations carried
  the old one. A file with no fingerprint stays without one.
- **Fault 2.** Save takes the three score fields, `bootstrap_source` and `bootstrap_fingerprint` from the server's
  files, never from the browser. Where the bootstrap has no score, the saved file's is kept.
- **The 409.** Load, Save and Score answer a stale pin as Collate does. A fixture with no bootstrap stays 404. The page
  shows the reason under the status line.

## Widened, each with a failing test first

1. **Save refuses a draft of another bootstrap (409).** Save now writes the current fingerprint itself, so without this
   check it would have vouched for the mismatch item 13's guard exists to refuse. The check compares the bullets,
   skills, their postings and the questions with the pinned bootstrap's.
2. **The page no longer restores such a draft.** Otherwise Save would refuse it every time. It used to compare counts
   only.
3. **Score writes nothing if the bootstrap or the pin changed while it ran.** It would have overwritten the newer file
   and then vouched for it.
4. **A stale fixture stays in the list, marked "stale".** It was left out, so nobody could open it and see the reason.
5. **A restored draft shows the scores.** The file kept them, but the editor hid them until the next load.

## Red, then green

Run with the production code unchanged and both markers off: `11 failed, 64 passed` (routes) and `3 failed` (browser).
This is also the check that the two pinned tests fail without the fix; the tests did not change after it. Lines:

- `test_fixture_still_loads_after_save_then_score`: `assert 404 == 200`
- `test_scores_survive_a_save_after_unsaved_edits`: `assert [None, None] == [0.9, 0.9]`
- a stale pin on load, Save and Score: `assert 404 == 409`, three times
- the stale fixture in the list: `assert [] == [('alice-bootstrap', 'alice', True)]`; in the browser, the option never came
- a draft of another bootstrap: `assert 200 == 409`; in the browser, the status did not contain "New template"
- a bootstrap swapped while scoring: `assert 'event: error' in 'event: start…'`, twice
- the eval runner's scores: `assert [None, None] == [None, 0.4]`

The shown scores (point 5) had no red line of their own in that run: the test stopped at its earlier assertion. With
only that change taken out, in a throwaway worktree, the test fails at `assert 'NLI 0.9' in ...`.

Two tests passed before the fix, on purpose, as they pin what must not change: the first Save keeps the bootstrap the
page opened, and scoring adds no fingerprint to a file without one.

## Checks

- Route, annotation and containment tests: 141 passed. `mypy .` clean.
- The browser file, whole: 20 runs of 20 passed, no reruns allowed, four at a time.
- The other browser tests that use the Annotate tab or its run lock: 16 passed.
- The fast gate's lines and free memory at its start are in the unit's card.

## Stops and refusals

- `block-long-bash-command` refused one command for its length. Its message names the way through (a script file run by
  path), which was taken.
- The item-87 pause fired once; the identical call was re-run.

## Not seen

- **What happened to `robert-bootstrap`.** It is not in this clone, and the item says so.
- The real scoring models; the same stub as in `repro5` stood in.
- A crash between Score's two writes (bootstrap, then annotations). It would leave the pin stale, which load now says.
- **Found, not fixed:** the page says "Reload to discard" a restored draft, but the Reload button only refreshes the
  fixture list (`loadFixtures`), so the draft stays. Read in the code, not driven. It is on no item yet; `closeout`
  should file it or carry it in the handoff.
- The wiki paragraph "A known fault in this pin" is now out of date; it is `closeout`'s.
