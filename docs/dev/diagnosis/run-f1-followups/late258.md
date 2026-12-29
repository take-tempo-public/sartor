# Run f1-followups, unit late258

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Item 258, point 2, the generate only. No paid call; no schema, prompt, golden cell or guard changed.

## Observed

At `6c41b661`, in a browser. Analyze, Compose and Template are driven for profile one, Generate is clicked, the request
is held, the run is ended, and then the request is let go. Only the LLM entry points are stubbed.

- **The late answer opens step 6 with the old run's document**, in all three ways a run ends on the page: another
  profile selected, "Start new tailoring", and the wordmark (home, no profile selected). From the `-vv` output, with
  the local folder cut:

  ```text
  E     {'context': '...late_one_258\\context_20261228_232510_iter1.json'} != {'context': ''}
  E     {'step': 6} != {'step': 1}
  E     {'iteration': 1} != {'iteration': 0}
  E     {'generated': '# Late_One_258\n\n## Summary\n\nStubbed positioning summary, ...
  ```

- **A late failure does it too.** With the request answered 400, or cut off, the error window opened over the other
  profile: `Locator expected to be hidden / Actual value: visible` on `#errorModal`.
- The two controls passed before the fix and have to go on passing: a slow generate still lands when nothing changed,
  and when the same profile is selected again.

The reproduction is committed on its own, before the fix: `test_20261228_late_generate_is_dropped.py`.

## Consumers (C-10), searched before the edit, written down after it

`static/app.js` is not a gated surface. `git grep` over everything but docs:

- `_resetRunState` is called by `startNewTailoring` and by `onUserSelect` when the profile changes (`goHome` and a
  profile delete end there). Selecting the same profile again does not call it.
- `_runGenerationOnce` is called twice, both in `runGeneration`, which stops when it returns nothing. So a dropped answer
  is not followed by the "your edits would be lost" question or by the second request.
- `_runGen` is a new name with no other reader.

## What changed

- `static/app.js`: `_resetRunState` raises a counter, `_runGen`. `_runGenerationOnce` reads it before the wait and
  compares it after, both when the answer comes and when the request throws. If it moved, nothing is rendered, no path is
  adopted and no error window opens.
- **One line beyond the counter:** a dropped answer sets the status to "Ready" if nothing else has written a status
  since. Going home writes none, so without it the status stays on "Generating" for good. Seen with the line taken out:
  `Locator expected to have text 'Ready' / Actual value: Generating`.

## What the person sees when a late answer is dropped

Whatever they moved on to, unchanged. The "Generating" banner stays until the old request ends, then goes, and the
status says "Ready". No message says that the document is finished. **It is not lost:** the server saved it with its
application, and two of the tests open it again by resuming that application. A late failure is dropped as silently.

## Checked

- The new file, looped as a whole with reruns off: 20 of 20 runs passed, 7 tests each, no ERROR line, 0 stalls, 40 to
  52 s a run.
- 21 neighbouring browser files (home, new run, profile switch and delete, resume, refine, regenerate, overwrite confirm,
  wizard rail, busy states, output surface), reruns off: 72 passed, 0 pre-drain stalls. The whole browser tier was not
  run; that is the close-out's full gate.

## Found, not fixed, for the close-out to carry to the owner

1. **Two other ways to change the run still let the late document in. Seen**, with a throwaway probe (not kept), after the
   fix:
   - **Analyzing a second posting** from step 1 while the generate is out. The page went to step 6 with application 2's
     id and application 1's document and context file.
   - **Resuming another application** while the generate is out. The page kept application 1's id and took application
     2's context file and document.

   `runAnalysis` and `resumeApplicationIntoWizard` do not call `_resetRunState`, so the counter does not move. Raising it
   there too would be one line each, beside the `_dropPendingRefinement` calls. The plan limits this unit to a counter
   set in `_resetRunState`, so it was not done. **The item stays open for this.**
2. **The three sibling sites are not done**, as the brief says: analyze (`runAnalysis`), cover letter
   (`_runGenerateCoverLetterOnce`) and refine. They have the same shape. Read, not run.
3. By reading: a second generate cannot be started until the dropped one ends, because its button stays disabled; the
   dropped one also hides the busy banner when it ends, even if the new run is analyzing. Both are older than this unit.
4. By reading: a dropped answer does not refresh Pipeline. If Pipeline is the open tab, its row is out of date until the
   tab is opened again.

## Stops and refusals

The item-87 witness paused the first Write once; the same call was run again.

## Not seen

- A real, slow model call. The request was held in the browser and answered by the real route with a stubbed model.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
