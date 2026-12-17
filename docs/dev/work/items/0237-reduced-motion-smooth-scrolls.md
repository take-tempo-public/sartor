```toml
schema = 1
id = 237
kind = "item"
title = "The app's own smooth scrolls ignored prefers-reduced-motion"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-18"]
refs = [
  "static/app.js",
  "docs/dev/work/items/0062-scroll-creep-xfail-flips-xpass-between-runs.md",
  "docs/dev/diagnosis/run-loop-2026-12-18.md",
  "docs/dev/diagnosis/run-loop-2026-12-18/motion.md",
]
verified_by = [
  "tests/ux/regression/test_20261217_reduced_motion_scrolls.py::test_wizard_scroll_is_instant_under_reduced_motion",
  "tests/test_reduced_motion_scroll_sites.py::test_no_scroll_hard_codes_smooth_behavior",
  "tests/test_reduced_motion_scroll_sites.py::test_the_helper_is_used_where_the_scrolls_are",
]
summary = "Five scrolls in static/app.js passed behavior 'smooth' whatever the reduced-motion setting."
resolution = "One helper, `_scrollBehavior()`, returns 'auto' under `prefers-reduced-motion: reduce`; all five sites use it."
```

Filed and closed on 2026-12-17 on `chore/run-loop-2026-12-18` (unattended run, unit `motion`). Item 62's closing
entry left it open, unfiled: "none of the four smooth `scrollIntoView` sites honours `prefers-reduced-motion`".

**What was seen.** The CSS honours the setting (`static/style.css`'s `prefers-reduced-motion` blocks); the scrolls
the app makes itself did not. The brief named four `scrollIntoView` sites (`_wizardRender`, the iteration
interview's scroll to its questions, two in `scrollToFirstPending`). The source check found a fifth, `goHome()`'s
`window.scrollTo({ top: 0, behavior: 'smooth' })`. Under `reduced_motion="reduce"` the wizard's call passed
`behavior='smooth'` and the page was still at 0 straight after it, with the panel's top at 400 (red run, quoted in
the unit's entry).

**Fix.** `_scrollBehavior()` in `static/app.js`, read per call, used at all five. The `Element.prototype.scrollIntoView`
and `window.scrollTo` wrappers (item 62) are untouched: an `'auto'` scroll does not arm their smooth-scroll hold,
which is right, since nothing is moving.

**Not seen:** the iteration-interview and Corpus sites in a browser (the source check covers them); a CI run.
