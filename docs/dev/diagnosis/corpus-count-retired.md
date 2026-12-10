# Diagnosis — corpus count reads "0 experiences" while retired cards render (item 60)

> **Status:** reproduced in a browser on HEAD (last four `## Observed` bullets); the cause is the cited code. Which of the two readings is "right" is a judgement under `## Inferred`.
> **Branch:** `fix/corpus-count-retired`

---

## Symptom

In the Career Corpus tab, when every role is retired and "Show retired" is ticked, the list renders the retired cards while the count beside the checkbox reads "0 experiences". The two numbers on the same screen disagree (work item 60, filed from a review reading, never seen in a browser).

---

## Observed

- The count text is computed by `_corpusLiveCountText()`, which filters `_corpusExperiences` to `e.is_active !== false` and prints that number: `static/app.js:4032-4035`.
- The count is written into `#corpusCount` by `_renderCorpusList()` at `static/app.js:5269` and again by the in-place card refresh at `static/app.js:5936`; both call the one function, so a fix in the function reaches both.
- The hint in `#corpusEmptyHint` is branched by `_renderCorpusList()` on the TOTAL list length, retired rows included: `if (_corpusExperiences.length === 0)` at `static/app.js:5271` selects the "No experiences yet. Click + Import résumé..." text; anything else selects "Click a card to expand and edit titles + bullets." at `static/app.js:5277`.
- The cards are drawn from the same total list: `_corpusExperiences.forEach(... _renderCorpusSummary(exp))` at `static/app.js:5278-5280`; a retired role gets the `corpus-card retired` class at `static/app.js:5293-5296`.
- The list fetch asks the server for retired roles only when the box is ticked (`_corpusListQuery()`, `static/app.js:4025-4027`); the route drops them otherwise: `if not include_retired: q = q.filter(Experience.is_active == 1)` at `blueprints/corpus/experiences.py:84-85`. So with the box unticked the list holds live roles only and count and hint cannot disagree; the disagreement needs the box ticked and at least one retired role.
- The card for a retired role carries a `RETIRED` flag, so the list is not silent about retirement; the count is: its text has no word for retired roles (`static/app.js:4034`).
- The project's own wording of the intent: the count is "live roles only" so the user is not told they have more experience than can reach a résumé (comment at `static/app.js:4029-4031`). The count is therefore deliberately live-only; the hint is correct that the list is not empty.

- Reproduced in headless Chromium against the real routes (temp DB, temp config dirs, no model call; fixture `ux_app` at `tests/ux/conftest.py:132-167`). Command, run on HEAD with the new test and no production change: `PYTHONUTF8=1 python -m pytest tests/ux/regression/test_20261209_corpus_count_retired.py -m ux -q -p no:cacheprovider` -> exit 1, `2 failed, 3 passed in 68.38s`. The two failures are the ticked cases `retired-only-ticked` and `mix-ticked`; the passes are `no-roles`, `retired-only-unticked`, `mix-unticked`.
- The `retired-only-ticked` case (two retired roles seeded, none live, box ticked), single-case re-run on HEAD, `tests/ux/regression/test_20261209_corpus_count_retired.py:118` fails after the line-113 card-count assertion (2), the line-114 `.corpus-card.retired` count assertion (2) and the line-117 hint assertion (`Click a card to expand`) have passed:

```
E   AssertionError: Locator expected to have text '0 experiences · 2 retired'
E   Actual value: 0 experiences
E       33 × locator resolved to <span id="corpusCount" class="edit-hint">0 experiences</span>
FAILED ...::test_corpus_count_names_the_retired_cards_the_list_shows[retired-only-ticked]
============================= 1 failed in 35.04s =============================
```

  So on HEAD, with every role retired and the box ticked, the screen shows two cards flagged retired, the non-empty hint, and the count `0 experiences`.
- The `mix-ticked` case (one live and one retired role, box ticked) on HEAD, full-run log: `Actual value: 1 experience` with two cards rendered, `tests/ux/regression/test_20261209_corpus_count_retired.py:117` (line number of the full run, before the hint assertion was moved above the count). The seam is therefore not limited to the retired-only case.
- Cases that agree on HEAD (passed in the same run): no roles at all (`0 experiences`, hint `No experiences yet.`, no cards); retired-only with the box unticked (the route returns no rows, so `0 experiences`, hint `No experiences yet.`, no cards); a mix with the box unticked (`1 experience`, one card).

---

## Falsified

Nothing was falsified on this branch: the first reading of the two code sites matched what the red test showed.

---

## Inferred

The count is not wrong and neither is the hint; they answer different questions (how many live roles / is the list empty). The defect is that the count carries no word for the retired cards the list shows. The observations above show the two outputs and the code behind them; "neither is wrong, the count lacks a word" is a judgement from the code comment at `static/app.js:4029-4031`, not an observation.

---

## Falsification

A UX test that seeds a candidate whose only roles are retired, ticks "Show retired", and asserts the count text names the retired roles must fail on HEAD (count reads "0 experiences" with cards present). If it passes on HEAD the hypothesis is dead and no fix is made.

---

## The fix

Commit `58ab55d1`, after the red test `46c9b224` (2 of 5 cases failed): `_corpusLiveCountText` in `static/app.js` appends " · N retired" when the loaded list holds retired roles. The count stays live-only. Nothing else changed.

**Left as found, for the owner** (read from the code by the reviewer, not changed here):

- With "Show retired" unticked and every role retired, the server sends no roles, so the count reads "0 experiences" and the hint reads "No experiences yet", and nothing says retired roles exist.
- With the box ticked and every role retired, the onboarding banner tests the total list length, so it can read "Your career corpus is ready" beside "0 experiences · N retired". That behaviour predates this branch.

---

## Acceptance bar

The retired-only/ticked case, and the mixed/ticked case, show a count that names the retired cards; the no-roles, retired-only/unticked and live-only cases show the same text as before. The test must pass on a first attempt with no rerun.
