# Run f1-followups, unit intro259

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Item 259, point 1. The item stays open for points 2 to 4 (`review259`). No paid call; no schema, route, prompt, golden
cell or guard changed.

## Observed

At `8fcf7c5c`, in a browser, one reviewed and one imported intro seeded as `onboarding/corpus_import.py` stores them:

- **The role card listed no intro at all when it was opened,** reviewed or not. This is in neither the item nor the
  brief. The new test's first red, before any change:

  ```text
  E   AssertionError: Locator expected to have count '2'
  E   Actual value: 0
  ============================= 3 failed in 31.32s ==============================
  ```

  A throwaway probe (not kept) recorded the requests: opening the card sent no `GET /experiences/1/summaries`, only the
  candidate-level one. Calling `refreshExperienceSummaries(1)` by hand then drew both rows.
- **Mechanism.** `_renderExperienceSummarySection` called the refresh while its section was still detached. The refresh
  finds its list with `document.getElementById`, found nothing, and returned before fetching. The call came in with
  `598aef8d`, which added the feature. The older tests missed it because each adds an intro first, and a save
  refreshes the list.
- With the listing fixed alone, both intros showed, and the pending one had no mark and no Accept: the item's point.
  All three tests failed again, on the missing `Pending` flag and the missing `Accept` button.

## What changed

`static/app.js`, which is not a gated surface. No new route, and `ui_pages/selectors.py` was not edited.

- `_loadCorpusDetail` fetches the intros once the card's body is on the page, and before it restores the scroll, since
  they sit above the bullets. Cost: one more local request each time a card is opened or reloaded; it is the request
  the code always meant to send. Callers of `_renderExperienceSummarySection`: `_renderCorpusDetail` only, whose only
  caller is `_loadCorpusDetail`.
- A pending intro shows `Pending` and `Accept`, as titles and bullets do. Accept is one
  `PUT /api/experience-summaries/<id>` that carries the words in the box with the flag, because leaving the box saves
  the text in a separate request that can land later. An emptied box is refused by the route (400) and stays pending.
- **"Accept all pending" does not cover intros, on purpose.** Item 59's fix keeps replaced Summary text as a pending
  intro, so a bulk accept would bring back words the person replaced. It would also need both bulk routes and the
  pending counts changed.

## Checked

- `tests/ux/regression/test_20261229_accept_pending_role_intro.py`, three tests: after Accept, the composition route
  offers the intro, which it did not before; Accept takes typed words while the box's own save is held; an emptied intro
  is not accepted. Looped as a whole file, reruns off: 20 of 20 runs passed, no ERROR line, 13 to 16 s each.
- The 16 browser files that use the corpus tab, reruns off: 73 passed, 0 pre-drain stalls. The whole browser tier was
  not run; that is the close-out's full gate.
- Looked at in a screenshot: the flag and Accept sit above `+ Label` and `Retire`.

## Found, not fixed, for the close-out to carry

1. **The corpus banner does not count pending intros. Seen:** with one pending intro and nothing else pending, it said
   "Your career corpus is ready." By reading, `pending_counts` and the card's own "N pending" count bullets and titles
   only, so nothing leads a person to an intro that waits.
2. By reading: "Accept all pending" on a role that also has a pending intro leaves the intro pending, and its message
   counts only bullets and titles.
3. By reading: the intro text boxes have no accessible name. They are now drawn on every opened card that has intros.

## Stops and refusals

The item-87 witness paused the first Write once; the same call was run again.

## Not seen

- An intro stored by a real import. The row was seeded with the values the import code writes.
- Item 59's kept Summary text, and an intro kept in Compose for one application. Both are pending rows of the same kind.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
