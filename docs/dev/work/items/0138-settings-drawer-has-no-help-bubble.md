```toml
schema = 1
id = 138
kind = "item"
title = "The Settings drawer has no help bubble"
status = "closed"
decision_owner = "user"
branches = ["feat/docs-assets-enforcement", "feat/settings-help-bubble", "chore/later-run-picks"]
resolution = "The Settings drawer header carries a help control. Built on feat/settings-help-bubble; its commit reached main through PR #264. PR #263 was closed without a merge of its own."
verified_by = [
  "tests/ux/regression/test_20261213_settings_help_bubble.py::test_drawer_header_carries_the_help_control",
  "tests/ux/regression/test_20261213_settings_help_bubble.py::test_help_opens_above_the_drawer_and_closes_by_mouse",
  "tests/ux/regression/test_20261213_settings_help_bubble.py::test_escape_closes_the_help_and_keeps_the_drawer",
  "tests/ux/regression/test_20261213_settings_help_bubble.py::test_help_control_is_in_the_drawer_tab_cycle",
]
refs = [
  "static/app.js:2383",
  "templates/index.html:1316",
]
summary = "_initHelp attaches only to .cb-panel; Settings is a drawer, so it gets no (i) bubble or Learn more link."
```

**Observed (2026-10-01, `feat/docs-assets-enforcement`, read in code):** `_initHelp`
returns early unless the block has class `cb-panel` (`static/app.js:2383`). The Settings
drawer is `<aside id="settingsDrawer" class="settings-drawer">`
(`templates/index.html:1316`), with no `cb-panel` inside it, so it has no help bubble.

Carried as a declared gap since the `user-docs` handoff. **Owner decision, 2026-10-01:** not
built in D4; filed here. Adding it is a product change (a new bubble, copy, and a "Learn
more" target), so whether it's wanted is the owner's call.

### 2026-10-02 — re-parented out of epic 39 (`chore/release-v1.1.0`)

Epic 39 merged as PR #150 and closed. The owner directed its open children to stand on their own under Open, rather than hold the epic open.

### 2026-12-13 -- the owner's pick on the decisions page (`feat/first-run-account-name`)

Owner, decisions page, saved 2026-12-13 07:14 UTC: "Build in a later run". Recorded only: owner, question dialog, 2026-12-12, on picks that ask for work outside this run's four branches, "Record only (Recommended)". Nothing was done on this item in this run.

### 2026-12-13 -- built, as an open PR for the owner to read (`feat/settings-help-bubble`)

Owner, question dialog, 2026-12-13, on this run's scope: "Item 138 Settings help". Carried from the previous session: "Leave those two as open PRs (Recommended)".

- **Built:** `_initHelp` (`static/app.js`) accepts a `.settings-drawer` block and places the (i) after the title in its header; a `settingsDrawer` entry in `_HELP_REGISTRY`; a `### Settings` section in `docs/user/walkthrough.md` as the "Read more" target.
- **Two things the drawer being a dialog required:** `#helpModal` joins the raised `z-index` rule of the confirm and error dialogs (`static/style.css`); without it the help's close button is covered (the test reported `settings-drawer-body` under the pointer when the rule was taken out). And the drawer's Tab trap now reads visible controls at each keypress: with no profile selected its last control was the hidden delete button, so Shift+Tab from the first control did nothing (a scratch probe: 19 controls, 4 hidden, the last one hidden).
- **Tests:** `tests/ux/regression/test_20261213_settings_help_bubble.py` (four, each red before the build; the fourth stayed red until the trap fix), and one more scan in `tests/ux/a11y/test_axe_smoke.py` with the help open over the drawer.
- **Not done:** the edit drawer (`#editDrawer`) has the same shape and no help; nobody asked for it. What Tab did from the last visible control before the trap fix was not observed.
- **Stays open:** its decision owner is the user, and the PR is theirs to read and merge.

### 2026-12-13 -- closed on the owner's word (`chore/later-run-picks`)

Owner, question dialog, 2026-12-13: "Close item 138". The four tests named in `verified_by` are in the tree on `main`
(`tests/ux/regression/test_20261213_settings_help_bubble.py`). I read their names in the file and did not run them
today; the UX tier that holds them passed in the gate of `test/db-isolation` earlier in this session (`221 passed`).
