```toml
schema = 1
id = 260
kind = "item"
title = "Two gaps beside the Edit drawer (run F1), and app log lines that should stop once a migration disables the loggers (run E)"
status = "blocked"
decision_owner = "agent"
blocked_on = "run E (concurrency and data, a fix/* branch, evidence first) for the loggers, point 3; per the revised program"
branches = ["chore/run-d1-correctness", "chore/run-f1-followups"]
refs = [
  "static/app.js",
  "docs/user/iterating.md",
  "db/migrations/env.py",
  "docs/dev/diagnosis/run-d1-correctness/copy.md",
  "docs/dev/diagnosis/run-d1-correctness/repair201.md",
  "docs/dev/handoffs/run-d1-correctness.md",
]
summary = "The drawer's two gaps are fixed. Left, for run E: a migration disables the app's loggers."
```

Filed on 2026-12-28 on `chore/run-d1-correctness`, at the close-out of run `d1-correctness`, on the owner's pick
"Bundle into 4 items (Recommended)" (question dialog, 2026-12-28). It bundles lines 8 and 10 of part 1 of
`docs/dev/handoffs/run-d1-correctness.md` as that handoff stood at `8bb894b1`.

`blocked`, not `open`: each part was recommended for a named later run, and neither is started here.

## For run F1: beside the Edit drawer (read, not run; unit `copy`)

1. **Refine on a composed application does not ask about unsaved typed edits,** while `docs/user/iterating.md` and the
   drawer's hints say it does. The next Generate asks, so nothing is lost there.
2. **The drawer has no Escape, no Tab trap and no focus return,** though it is marked `aria-modal`.

## For run E: the loggers (unit `repair201`)

3. **In a checkout, Sartor's own log lines should stop at the first request that opens the database,** because the
   migration step (`fileConfig` in `db/migrations/env.py`) disables the loggers that exist and sets root to WARNING.
   **Observed:** the disabled loggers. **Not observed:** a running server going quiet. Run `d1-correctness` also met
   the test side of the same cause: a migration test in the same worker switched off a logger another test reads.

## What would close it

Points 1 and 2: a browser test each, then the fix, or the docs and hints corrected to what the page does. Point 3: a
running server seen going quiet (or seen not to), then `disable_existing_loggers=False` or its equivalent, with a
test that a logger made before the migration still emits after it.

## Updates

**2026-12-29, run `f1-followups`, unit `drawer260`: points 1 and 2 are done, both seen in a browser first.** Refine on a
composed application asks about unsaved typed edits, with the dialog Generate already used. In the Edit drawer, Escape
closes it, Tab stays inside it, and focus returns to the button that opened it. Eight browser tests in
`tests/ux/regression/test_20261229_edit_drawer_keys_and_refine_gate.py`; the evidence, and what was found beside it, is in
`docs/dev/diagnosis/run-f1-followups/drawer260.md`. Point 3, the loggers, is run E's, so the item stays open.

### 2026-12-29 -- found beside the drawer (run `f1-followups`, unit `closeout`)

1. **Seen, the owner's call:** "Use edits as baseline" saves the text, but the page still counts it as unsaved, so the next
   Generate asks again. The likely fix also changes what a later Discard goes back to.
2. By reading: the Settings drawer listens on itself, so Escape after a click on its plain text should do nothing.
3. The docstring of `tests/ux/regression/test_20261228_edit_drawer_help_bubble.py` still says that the Edit drawer has no Tab
   trap and no Escape.

Detail: `docs/dev/diagnosis/run-f1-followups/drawer260.md`. `blocked_on` now names only what is left, the loggers.
