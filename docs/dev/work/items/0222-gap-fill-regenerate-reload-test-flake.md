```toml
schema = 1
id = 222
kind = "item"
title = "UX flake: test_regenerate_survives_reload found the page at 'Select a user', not Compose, once in a full gate"
status = "watching"
decision_owner = "agent"
epic = 19
branches = ["feat/unattended-run-method"]
refs = [
  "tests/ux/regression/test_20260708_compose_gap_fill_regenerate.py",
  "ui_pages/wizard_compose.py",
]
summary = "Failed once in a full local gate (no gap-fill row in 5 s; page at Select a user); then passed 5 of 5 alone."
```

Filed on 2026-12-14 during the unattended run of that date (`docs/dev/diagnosis/unattended-run-2026-12-14.md`), on the
owner's answer "File the flake, gate again (Recommended)".

## Seen

- **The failure, once.** Full local gate on `feat/unattended-run-method` at `3576852d`, Windows, started
  2026-12-14T17:10:15Z with 3.68 GB free; the default tier passed; the UX tier read `1 failed, 220 passed, 4999
  deselected in 592.09s`, 0 ` RERUN` lines, `[ux] networkidle pre-drain: 2 stall(s) in 114 reach(es), 32.9 s
  waiting`. The test:
  `tests/ux/regression/test_20260708_compose_gap_fill_regenerate.py::test_regenerate_survives_reload`, at line 107,
  `expect(row).to_be_visible()` on `locator(".gap-fill-row").first`, `Expect "to_be_visible" with timeout 5000ms`.
  The accessibility snapshot in the failure shows the Tailor tab selected with "Select a user to begin, or add a new
  one to import your first résumé." and a live region reading "Analysis complete. Review it, then continue to clarify
  or skip to compose." So `_reach_compose` (`:41-50`) returned while the page was not on the Compose step.
- **The same file alone, five times in a row, nothing else running** (17:28:30Z to 17:30:03Z): `2 passed` each time,
  in 11.34 s, 40.56 s, 13.13 s, 10.81 s and 10.89 s.
- **The branch it failed on changes no app code, template or UX fixture** (`git diff --stat main...HEAD`: a
  session-start hook, docs, item files, one `scripts/wiki_relevance.py` entry, one unit-test file). The same test
  passed in the full gate of the tree now on `main` earlier the same day (Phase 1 of the run log).

## Not known

- Why the page was not on Compose. The 40.56 s run alone is four times the others and was not looked into.
- Whether the gate's ordering or load matters: it failed at 60% of a 221-test serial run and never alone.
- Any earlier failure: no item, diagnosis file or carry-forward line names this test (searched 2026-12-14).

## Next step

Read the next CI and local UX logs for this test id. A second failure is the trigger to instrument
`_reach_compose`'s step transitions before any fix (charter C-7).

## Updates

### 2026-12-14 -- filed on `feat/unattended-run-method`

Filed `watching`, as a child of epic 19 (the UX-suite flake epic). One failure in one full gate; 5 of 5 alone.
