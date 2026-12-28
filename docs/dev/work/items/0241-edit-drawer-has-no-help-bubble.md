```toml
schema = 1
id = 241
kind = "item"
title = "The Edit drawer has no help bubble"
status = "closed"
decision_owner = "user"
branches = ["chore/run-loop-2026-12-19", "chore/run-d1-correctness"]
refs = [
  "templates/index.html:1272",
  "static/app.js:2560",
  "static/app.js:2710",
  "static/app.js:2790-2799",
  "docs/dev/work/items/0138-settings-drawer-has-no-help-bubble.md",
  "docs/dev/handoffs/run-loop-2026-12-18.md",
]
summary = "The Edit drawer's header carries a help control, for the résumé and the cover letter alike."
resolution = "_HELP_REGISTRY has an editDrawer entry; _initHelp needed no change. The help text is for the owner to confirm."
verified_by = [
  "tests/ux/regression/test_20261228_edit_drawer_help_bubble.py",
]
```

Filed on 2026-12-20 on `chore/run-loop-2026-12-19` (unattended run `loop-2026-12-19`, unit `file`), by the owner's
pick `a1-b-file` "File them in run A", quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md` (line
245). The line is `docs/dev/handoffs/run-loop-2026-12-18.md` part 1 line 27, quoted: "**The Edit drawer has no help
bubble.** Item 138 is closed (`0138:47`); not filed. `cf8dcd44` [254]". Item 138's entry: "the edit drawer
(`#editDrawer`) has the same shape and no help; nobody asked for it."

`blocked`, not `watching`: a user can meet it (every other panel and the Settings drawer carry the help control), and
the board is at its ceiling, so it is not started here.

## Seen (2026-12-20, read at `ddb7e65a`; not seen in a browser)

- `templates/index.html:1272`: `<aside id="editDrawer" class="settings-drawer hidden" role="dialog"`.
- `_initHelp` (`static/app.js:2790-2799`) walks `_HELP_REGISTRY` and accepts a block with class `settings-drawer`,
  finding its header by `.settings-drawer-header`. So the wiring item 138 built would serve this drawer too.
- `_HELP_REGISTRY` (`:2560`) has `settingsDrawer` (`:2710`) and no `editDrawer` key.

Not checked: whether `#editDrawer` has a `.settings-drawer-header`, and what the help text should say (help copy is the
owner's to confirm, as on item 138).

## Where it goes

Run D1, "Product correctness": "the Edit drawer help" (the program doc, "The program as revised, 2026-12-18
(current)"). Item 138's four UX tests are the pattern for the test that goes red first.

## Updates

### 2026-12-20 -- filed on `chore/run-loop-2026-12-19` (unit `file`)

### 2026-12-28 -- closed on `chore/run-d1-correctness` (run `d1-correctness`, unit `copy`)

Owner, question dialog, 2026-12-27, on this run's scope: "Run D1 whole (Recommended)". D1 lists "the Edit drawer help".

The drawer has the header and the title class `_initHelp` looks for, so the entry was the whole change. The help text is
quoted in `docs/dev/diagnosis/run-d1-correctness/copy.md` for the owner to confirm.
