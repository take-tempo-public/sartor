# Run d1-correctness, unit copy

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.

## Consumers (C-10), listed before the edit

`static/app.js` is not a gated surface.

- **`_setBusy`:** 27 calls in `static/app.js` (13 raise the banner, 14 clear it), counted with
  `git grep -n "_setBusy("`: 30 lines less the definition and two comments. So the item's 27 stands, and the "22" it
  quotes was wrong or old. No other file in the product calls it. None changes: only the text after the label does.
- **The text** "please wait, don't navigate away": built in one place. Comments in `static/app.js` quote it, and so does
  `docs/wiki/pages/frontend-wizard.md:305` (the close-out's wiki pass). No page under `docs/user/` quotes it. Browser
  tests match the labels, not this text.
- **`body.cb-busy`:** no rule in `static/style.css`, no reader in `templates/` or `ui_pages/`. One test asserted the
  class: `test_20260629_corpus_retire_and_busy.py`.
- **`_HELP_REGISTRY`:** read by `_initHelp`, `openHelpModal`, the tour functions and `tests/test_help_learn_more.py`.
  `#editDrawer` has the `.settings-drawer-header` and `.cb-modal-title` that `_initHelp` looks for
  (`templates/index.html:1276-1277`), so a new entry is enough.

## What changed

- **Item 63, closed.** The banner reads "<label> — keep this page open until it finishes." It was "please wait, don't
  navigate away". The class toggle is gone. Four comments and one in `static/style.css` that called the banner blocking are
  corrected.
- **Item 241, closed.** `_HELP_REGISTRY` has an `editDrawer` entry; its link goes to Step 6 of the walkthrough. One control
  serves the résumé and the cover letter. The accessibility scan now also scans the Edit drawer, which it never did; it is
  clean.
- **Item 177, points 10 and 13 corrected, point 8 listed.** The places are in the item's update. Item 177 stays open.
- **Item 206's quote check, built.** Point 13 needs erratum rows in `docs/dev/record-errata.md`. A tripwire test fails on the
  first one and asks for that check to be built then. It is in `tests/test_record_rules.py`; no guard file changed. Status
  unchanged.

## For the owner to confirm: the help text

> Change the wording yourself, in the résumé or the cover letter, whichever you opened. The preview follows as you type, and
> the download uses your text. Closing the editor keeps your changes. Editing here uses no AI and doesn't change your Career
> corpus. If you generate again or ask for follow-up questions with changes you haven't saved, Sartor asks whether to use
> them as the new starting point, discard them or cancel.

Each sentence was checked against `static/app.js` by reading: `_wireLiveEditPreview`, `downloadResume`,
`downloadCoverLetter`, `closeEditDrawer`, `_gateEditsBeforeAction` and its two callers there.

## Red first

```text
playwright._impl._errors.TimeoutError: Locator.wait_for: Timeout 15000ms exceeded.
  - waiting for locator("#editDrawer .settings-drawer-header #help-icon-editDrawer") to be visible
AssertionError: assert 'Testing busy...avigate away.' == 'Testing busy... it finishes.'
AssertionError: the errata table is empty, or is no longer parsed
```

All five help tests failed, and the banner test. Its click on Settings while the banner shows was not reached in the red run;
by reading, it would have passed, because the page was never blocked. The quote check's seven cases passed as written; the
three kinds of refusal are among them.

## Loops, reruns off

- The new file as a whole: every run passed, at least 20 of 20 (the count is on the card).
- The banner's file ran 6 of 6 with it. Its banner test is an edited test, not a new one.

## Found, not fixed, no item filed (the board is at its ceiling)

1. **Refine no longer asks about unsaved edits, and three texts say it does.** For an application with a composition,
   `submitRefinement` returns before `_gateEditsBeforeAction`. `docs/user/iterating.md` ("If you edited the preview first:
   asking for a refinement ...") and the drawer's two hints ("the baseline for the next refine / iterate round") say
   otherwise. The next Generate does ask, so nothing is lost there. Read, not run. The new help text leaves Refine out.
2. **The Edit drawer has no Escape and no Tab trap,** though it is marked `aria-modal="true"`, and closing it does not move
   focus back to the button that opened it. Read, not run. The Settings drawer has all three.

## Stops and refusals

Each was followed as its own message says; none was bypassed.

- `interrogative-witness` paused the first edits once; the same edits were run again.
- `block-doubled-backslash` refused a command that wrote test code; the Edit tool was used.
- `block-long-bash-command` refused the command that edited the records; the Write tool was used.
- `work_items.py check` refused to close item 241 without the owner's words; the scope answer is quoted there.

## Not seen

- The banner on a phone-sized window, and the published docs page the help links to (a test checks the heading exists).
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
