# Run f1-followups, unit drawer260

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Item 260, points 1 and 2. The item stays open for point 3 (the loggers, run E). No paid call; no schema, prompt, golden
cell or guard changed.

## Observed

At `fe925c7f`, in a browser: a real run to step 6 with only the LLM entry points stubbed, the drawer opened with its own
button, the text typed with keys. New file `tests/ux/regression/test_20261229_edit_drawer_keys_and_refine_gate.py`;
seven of its tests failed on the page's behaviour:

- **Refine never asked.** With typed text in the editor, Refine went straight to Compose. The dialog did not open
  (three tests: cancel, use, discard):

  ```text
  E   Error: element(s) not found
  E     - waiting for locator("#editModal:not(.hidden)")
  ```

- **Escape did nothing in the drawer** (three tests, one of them after closing the help):
  `Locator expected to be hidden / Actual value: visible` on `#editDrawer`.
- **Tab left the drawer** from the editor, its last control: `assert '' == 'help-icon-editDrawer'`.
- **Closing the drawer left focus nowhere.** The eighth test first failed on its own missing stub (the cover-letter
  call, a 500), not on the page. With the stub added and the old `static/app.js` put back, it failed as it should:
  `assert '' == 'btnOpenCoverEditDrawer'`.

## Consumers (C-10), searched before the edit, written down after it

`static/app.js` is not a gated surface. `git grep` over the page code, the tests, `ui_pages/` and `scripts/`:

- `submitRefinement`: the Refine button and Ctrl+Enter in the note. `_submitSurgicalRefinement` is called by it and,
  directly, by `test_20260708_review_surface_and_flows.py`; its body is unchanged.
- `_gateEditsBeforeAction`: `runGeneration`, `submitRefinement`, `runIterateClarify`. Unchanged.
- `openEditDrawer`: the two "Edit before downloading" buttons, and two tests that call it. `closeEditDrawer`: Close, the
  backdrop, and `openEditDrawer` itself when it changes editor.

## What changed

- `submitRefinement` asks before it chooses between its two paths, so both ask once. The dialog's words read right here
  and were left alone: they already say that approving changes in Compose starts a version without the edits.
- The drawer's keys are handled on the document while it is open, not on the drawer as Settings does. A click on the
  drawer's own text puts focus on the page body, and Escape there would not have reached the drawer. A dialog open over
  the drawer (its help) keeps its keys. Each editor names the one button that opens it, and closing goes back there.
- The drawer's help text left out Refine because Refine did not ask; it now names it. `docs/user/iterating.md` already
  said so and needed no edit.

## Checked

- The new file, looped as a whole with reruns off: 20 of 20 runs passed, 8 tests each, no ERROR line, 0 stalls, 51 to
  65 s a run.
- `test_20261228_edit_drawer_help_bubble.py` passes unchanged (5 tests).
- 20 neighbouring browser files (axe, happy path, output, help, refine scope, overwrite confirm, unsaved guard, profile
  switch, late generate, pending refinement), reruns off: **72 passed, 1 failed**, 0 stalls. The failure is finding 1
  below, not this change. The whole browser tier was not run; that is the close-out's full gate.

## Found, not fixed, for the close-out to carry

1. **Two analyses finished in the same second share one context file, and the first application is lost to resume.**
   `hardening.save_context_set` names the file `context_<date>_<time to the second>.json`, per profile, and writes over
   what is there. Met as a failure of `newrun258`'s `test_resuming_another_application_does_not_offer_it`: the Resume
   button stayed hidden for 15 s. A throwaway probe (not kept) then set the clock:

   ```text
   PROBE pinned True same file True first resumable before True after False
   PROBE pinned False same file False first resumable before True after True
   ```

   The failed run's own file names were not kept, so that it was this and nothing else is an inference. A person would
   need two analyses of one profile landing in one second, such as two tabs; a real one takes many seconds.
   `save_iteration_context` builds its name the same way, with the iteration added (read, not run). The fix belongs in
   `hardening.py`, a gated surface outside this unit. **What was changed here is the test only:** it now waits for the
   second to pass between its two analyses, and says why, so that the full gate and CI do not meet it by chance. It then
   passed 20 of 20 runs, and its whole file once.
2. **"Use edits as baseline" does not stop the next question. Seen:** after Refine and Use, the page still counts the
   text as unsaved, so the next Generate opens "Your edits aren't saved yet" again over edits that were saved, and
   closing the tab would warn too. By reading, Generate and the follow-up questions have had this all along; Refine now
   shares it. Likely fix: `_saveEdits` moves the page's baseline to the saved text, which also changes what a later
   Discard goes back to, so it is a decision and not only a fix.
3. By reading: the Settings drawer listens on itself, so Escape after a click on its plain text should do nothing.
4. The docstring of `test_20261228_edit_drawer_help_bubble.py` still says the drawer has no Tab trap and no Escape. The
   brief asked for that file to pass unchanged, so it was not edited.
5. `docs/wiki/pages/editing-and-refining.md` and `frontend-wizard.md` describe this area, for the wiki pass.

## Stops and refusals

- The item-87 witness paused the first Write once; the same call was run again.
- `block-doubled-backslash` refused one Bash command. Way through taken, as its message names: the Edit and Write tools.

## Not seen

- The drawer with a screen reader, or in a browser other than Chromium.
- Refine on an application never approved in Compose: its question moved a few lines up and was not driven here.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
