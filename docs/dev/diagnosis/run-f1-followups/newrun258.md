# Run f1-followups, unit newrun258

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Item 258, point 1. The item stays open for point 2 (`late258`). No paid call; no schema, prompt, golden cell or guard
changed.

## Observed

At `109385b1`, in a browser, with the proposal made by the page itself (analyze, compose, generate, refine at step 6)
and only the LLM entry points stubbed:

- **Three ways on to another application keep the last one's proposal**, with its Accept button: "Start new
  tailoring"; analyzing a second posting from step 1 without it; resuming another application. All three failed the
  same way:

  ```text
  E   AssertionError: assert ['One targete...cept\nRetire'] == []
  ======================== 3 failed, 1 passed in 34.00s =========================
  ```

- The second way is in neither the item nor the brief. The resume path was "read, not run" there; it is now seen.
- **Accept writes the change to the wrong application, and the server takes it.** `page228` had this by reading. A
  throwaway probe (not kept) refined application 1, started a new run and clicked Accept on application 2's Compose:

  ```text
  POST /api/applications/2/accept-refinement 200
  {"application_id":2,"summary_text":"PROPOSED-258 backend engineer who mentors the team.","target_kind":"summary"}
  ```

- The fourth test, resuming the **same** application, passed before the fix and has to go on passing. The proposal is
  only on the page, so clearing it there would lose it.

## Consumers (C-10), listed before the edit

`static/app.js` is not a gated surface. `git grep` for `_composeLoopbackNote` and `_composeRefinementProposal` finds them
in `static/app.js` and, outside docs, in `tests/ux/regression/test_20261213_profile_switch_page_state.py` only.

- **Set** in `_submitSurgicalRefinement`. **Cleared** in `onUserSelect` on a change of profile, and by the banner's own
  Got it, Accept and Retire. **Read** by `_renderComposeLoopbackBanner` and `loadComposition`.
- **Where the application on the page changes** (every write of `_composeApplicationId`): `_resetRunState` (its callers
  are `startNewTailoring` and `onUserSelect`), `runAnalysis` when its answer lands, and `resumeApplicationIntoWizard`.
  These three are the whole set to cover.
- The profile-switch test pins that selecting the same profile again keeps both, and that another profile clears them.

## What changed

- `static/app.js`: a new `_dropPendingRefinement` clears the note and the proposal. It is called from `_resetRunState`
  (so `onUserSelect` loses its own two lines), when an analysis lands, and on resuming an application other than the one
  on the page.
- A failed analysis drops nothing: the old application is still the one on the page.
- New file `tests/ux/regression/test_20261228_pending_refinement_ends_with_its_run.py`, four tests: the three ways on,
  and the way back to the same application.

## Checked

- The new file, looped as a whole with reruns off: 20 of 20 runs passed, 4 tests each, no ERROR line. Runs 2 to 20 took
  33 to 36 s. **Run 1 took 116 s and passed; why is not known.** Its log shows no stall and no error, and nothing timed it
  more finely.
- 13 neighbouring browser files (profile switch, new run, resume, refine, compose after freeze, wizard rail, happy path),
  reruns off: 35 passed, 0 pre-drain stalls. The whole browser tier was not run; that is the close-out's full gate.

## Found, not fixed, for the close-out to carry

By reading `static/app.js`, not run:

1. **"Your answers are saved" can follow the same two paths.** `_composeAnswersLoopback` is cleared by `_resetRunState`,
   but not when an analysis lands or on resuming another application. It is a banner with no Accept, so nothing is
   written to the wrong application.
2. **A refinement still being drafted when a new run starts lands afterwards.** `_submitSurgicalRefinement` sets the two
   variables and goes to Compose when its answer comes. The brief puts refine's late answer out of scope for `late258`;
   this is what it would show.

## Stops and refusals

The item-87 witness paused the first Write once; the same call was run again.

## Not seen

- Accept on a bullet proposal, as against a summary, in another application.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
