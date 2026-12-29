# Run f1-followups, unit tuning113

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Item 113's findings UX-23 and UX-28, both done. The item stays open for the rest. No paid call: no eval and no A/B ran;
both routes were answered in the browser. No schema, prompt, golden cell or guard changed.

## Observed

At `3a3442ef`, in a browser. New file `tests/ux/regression/test_20261229_tuning_tab_keeps_place_and_text.py`; seven of
its nine tests failed on the page's behaviour, and the two that guard what must not change passed.

- **The reload after an eval opened Pipeline** (UX-23). The page showed `tab "Pipeline" [selected]`:

  ```text
  E   AssertionError: Locator expected to be visible
  E     - waiting for locator(".dash-pane[data-pane='quality'].active")
  ```

- **A refused switch was not possible: the constant changed under edited text, unasked** (UX-28):

  ```text
  E   AssertionError: Locator expected to have Value 'SYSTEM_PROMPT'
  E   Actual value: EXTRACTION_SYSTEM_PROMPT
  ```

- **"Load current text" replaced an edit without asking:** `assert 0 == 1` on the number of questions asked.
- Two things those tests stop short of, seen with a throwaway probe (not kept):

  ```text
  PROBE reload: constant SYSTEM_PROMPT chars before 3569 after 0
  PROBE sent under ['EXTRACTION_SYSTEM_PROMPT'] text is the edit of SYSTEM_PROMPT True
  ```

  So a reload emptied the text and reset the constant, and Run A/B did send one constant's text under another's name.

## What changed

All in `dashboard/templates/dashboard.html`, which is not a gated surface. The names it touches (`activateTab`,
`#tuneConstant`, `#tuneCandidate`, `#tuneLoadBtn`) have no reader outside that file but `test_dashboard_console.py`, which
reads the constant list (the axe test names the text box in a docstring). Nothing in the repo linked to `/_dashboard#…`, and no element has a tab's name as its id.

- **UX-23, the smaller of the audit's two forms: the tab is kept in the address** (`/_dashboard/#quality`), not a refresh
  without a reload. The results are drawn by the server, so the second form would mean a new route or a second renderer.
  A plain visit, or an unknown name after the `#`, opens Pipeline as before.
- The Tuning text and its constant are written once, as the page goes away, to the browser tab's `sessionStorage`. That
  differs from the Annotate draft, which uses `localStorage`: a prompt draft that came back weeks later would be a draft
  against a prompt that has since changed. The cost: closing the browser tab still loses it, and so would a crash.
- **UX-28: reload on a change, asking first when the text was edited.** Answering no puts the constant back, so text and
  constant can't differ when a paid run starts, and no second check at the run is needed. An empty box is left empty.
  Known cost: text pasted before the constant is chosen has to be copied, and pasted again after the switch; the question
  says so.
- "Reload the Quality tab" named an action that doesn't exist. It now says to reload the page, then open Quality.
- The candidate-text help says what a switch does and that the text survives a reload. `docs/dev/diagnostics.md` says the
  same, and loses one stale sentence: it still said the two tabs' cost copy disagrees, which item 134 closed.

## Found, not fixed, for the close-out to carry

1. By reading: the reload after an eval still discards other unsaved things on the page: job descriptions pasted for a
   bootstrap, and an A/B's score table (its two result files stay in `evals/results/`, and `python -m evals.tune` builds
   the table from them again). The suite, subset, fixture and grounding choices on Tuning go back to their defaults; the
   question before a run names the scope.
2. By reading: the `path:line` cites of the console in `docs/dev/diagnostics.md` (`:2354`, `:2494`, `:2902`, `:2979`,
   `:2120`, `:1283-1771`) were already stale before this unit and still are. One of the set was replaced by words.
3. `docs/wiki/pages/diagnostics-console.md` describes the Tuning tab, for the wiki pass.

## Checked

- The new file, looped as a whole with reruns off: 20 of 20 runs passed, 9 tests each, no ERROR line, 22 to 33 s a run.
  Two lanes ran side by side, so these runs were under some load.
- All 16 other browser files that open the console (axe among them), reruns off: 53 passed, once.
- `tests/test_dashboard_copy.py`: 25 passed.

## Stops and refusals

- The item-87 witness paused the first Write once; the same call was run again.
- `block-doubled-backslash` refused two Bash commands. Way through taken, as its message names: the Write tool, and a
  command without the pattern.
- `verify-binary-on-path` refused one command for `wmic`, which is not on this machine. Asked through PowerShell instead.

## Not seen

- A live eval or A/B finishing against the real routes, and any browser other than Chromium.
- The whole browser tier; that is the close-out's full gate.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
