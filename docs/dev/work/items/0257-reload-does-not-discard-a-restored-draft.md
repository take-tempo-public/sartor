```toml
schema = 1
id = 257
kind = "item"
title = "The Annotate tab says Reload discards a restored draft, and it does not"
status = "open"
decision_owner = "agent"
refs = [
  "dashboard/templates/dashboard.html",
  "docs/dev/diagnosis/run-item5-fix/fix5.md",
]
summary = "The Reload button only refreshes the fixture list, so a browser draft can't be thrown away from the page."
```

## Observed

Read in `dashboard/templates/dashboard.html` by run `item5-fix` (units `fix5` and `closeout`, 2026-12-27); not driven in a
browser:

- `loadFixture` restores a saved draft and says "Restored an unsaved draft from this browser — Save to persist it, or
  Reload to discard it."
- The Reload button (`#fixtureReload`) calls `loadFixtures()`, which rebuilds the picker's list. It does not touch the
  open document or the stored draft. Its own help text says so: "Reload refreshes the list."
- `_clearDraft()` has one caller, a successful Save. Reloading the browser page restores the draft again.

So a user who wants the saved labels back has no way to get them from the page, and is told there is one.

**What would close it:** a control that really discards the draft and loads the saved file, or a message that does not
promise one; with a browser test that restores a draft, uses it, and sees the saved labels.
