```toml
schema = 1
id = 36
kind = "epic"
title = "Final March epic A - main-app function + UX"
status = "closed"
resolution = "Both children are closed: item 20 on 2026-08-09, item 34 on 2026-12-14. Closed on the owner's pick at the close-out of run loop-2026-12-16, 2026-12-16."
verified_by = [
  "tests/test_ux_stub_coverage.py::test_every_blueprint_binding_get_client_is_stubbed_in_the_ux_harness",
]
decision_owner = "agent"
branches = ["epic/a-app-core"]
refs = ["docs/dev/RELEASE_ARC.md"]
summary = "Corpus polish + soft-retire; compose wait gate + bullet editing; role-summary drafting; prior-apps move."
```

First epic of the owner-approved v1.1.0 Final March (2026-08-04). Scope, sprint
briefs (A1–A4), acceptance criteria, cadence, and session-model prescriptions live
in `RELEASE_ARC.md` §"v1.1.0 Final March" — this item points, per SCHEMA rule, and
tracks live status only. Sprints: A1 corpus polish (+ `fix/experience-soft-retire`),
A2 compose/tailor UX (+ item 20), A3 `draft_experience_summaries` (+ item 34's
harness patch), A4 prior applications → Pipeline. Children: items 20, 34.

## Updates

### 2026-08-04 — filed during chore/v11-march-kickoff

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:21 UTC: "Have the next run read the children and report". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded only. The children were not read in this session.

### 2026-12-13 -- the children read against the tree (`chore/later-run-picks`)

Owner, decisions page: "Have the next run read the children and report". Read by one Sonnet subagent, read-only; I
checked the lines marked "checked" below against the tree myself. No test was run for this.

- **Item 20** (legacy `generate()` reachable by the rail): already `closed` (2026-08-09). The rail gate is in the
  tree: `static/app.js:7742`, `if (step === 5 && (!_compositionFrozen || _compositionStale)) return false;` (checked).
  The server fallback it left is item 67, `watching`: a direct POST with no frozen composition still reaches
  `generate()` (`blueprints/generation.py:1245`, checked).
- **Item 34** (corpus blueprints' `_get_client` not stubbed in the UX harness): reads `watching`, and the tree has the
  fix. `tests/ux/stubs.py:45-54` lists eight blueprint modules, the corpus ones among them, and `stubs.py:500-501`
  patches each (checked). `tests/test_ux_stub_coverage.py:90`,
  `test_every_blueprint_binding_get_client_is_stubbed_in_the_ux_harness`, fails if a blueprint that binds
  `_get_client` is missing from the list (the name checked; the test's body is the reader's account). The reader dates
  the fix to `7d3ff33e` (Epic A, sprint A3). Item 34's file was never updated to say so.
- **For the owner:** item 34 can be closed with that test as its `verified_by`. Its status is not changed here: the
  pick asked for a report. With that, both children of this epic are done or tracked elsewhere (item 67).

### 2026-12-16 -- closed on the owner's pick (`chore/close-run-loop-2026-12-16`)

The board-reduction report (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:18-26`) found both children
closed: item 20 on 2026-08-09, item 34 on 2026-12-14. At the run's morning close-out (session `dba396da`), the owner,
asked which of the report's picks to act on, chose "Epic 36 only". Status `open` to `closed`, with item 34's test as
`verified_by`.

The close-out gate then failed on `tests/test_work_items.py::TestRealBacklogDeferralEpic::test_epic_a_item_is_a_real_open_epic`
(`assert 'closed' != 'closed'`), a consumer of this epic's status that was not listed before the change. The test
existed to keep the `BOARD_DEFERRAL.md` marker honest, and that marker is gone. The owner, asked, chose
"Tie test to marker (Recommended)": the check now runs only while the marker exists, like its sibling test.
